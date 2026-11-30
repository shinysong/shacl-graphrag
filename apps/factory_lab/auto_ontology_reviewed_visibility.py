"""Worker-only official native retrieval visibility check, not recall scoring."""
import json
from pathlib import Path


def verify(folder):
    import yaml
    from auto_ontology.server.model_interchange.schemas import AutoOntologyModelDocument
    from auto_ontology.utils.retriever import get_semantic_objects_retriever, close_retrievers
    from .auto_ontology_bridge import _save, _hash

    folder = Path(folder)
    plan = json.loads((folder / 'reviewed-plan.json').read_text())
    exported = (folder / 'native-export.yaml').read_bytes()
    document = AutoOntologyModelDocument.model_validate(yaml.safe_load(exported))
    if (len(document.data_layer.databases) != 1 or
            len(document.data_layer.databases[0].schemas) != 1 or
            document.data_layer.databases[0].schemas[0].database_name != plan['database_name']):
        raise ValueError('Native reviewed export scope differs')
    schema = document.data_layer.databases[0].schemas[0]
    columns = {(t.name, c.name): c for t in schema.tables for c in t.columns}
    attributes = {}
    for term in document.semantic_layer.terms:
        for attribute in term.columns_attributes:
            attributes.setdefault(attribute.column_id, []).append(attribute)
    checks = []
    receipt = {'scope': 'targeted_attribute_id_visibility_not_natural_question_recall',
               'status': 'running', 'canonical_export_sha256': _hash(exported),
               'checks': checks}
    path = folder / 'reviewed-visibility.json'
    _save(path, receipt)
    try:
        retriever = get_semantic_objects_retriever()
        if retriever.vdb.metadata_filter_format != 'dict':
            raise ValueError('Reviewed visibility requires the native pgvector dict filter')
        for field in plan['projected_field_descriptions']:
            column = columns.get((field['table'], field['column']))
            text = field['interpretation']
            if column is None or column.description != text:
                raise ValueError('Reviewed physical description was not retained in native export')
            matches = [a for a in attributes.get(column.id, []) if a.description == text]
            if len(matches) != 1:
                raise ValueError('Reviewed semantic description was not retained unambiguously')
            attribute = matches[0]
            check = {'entry_id': field['entry_id'], 'attribute_id': attribute.id, 'status': 'started'}
            checks.append(check)
            _save(path, receipt)
            # Native API and genuine embeddings are used. Restrict to the exact
            # new attribute to test index visibility rather than ranking quality.
            hits = retriever.query(text, top_k=1, vdb_kwargs={'where': {
                'database_name': plan['database_name'], 'id': attribute.id}})
            check['hits'] = hits
            _save(path, receipt)
            if (len(hits) != 1 or str(hits[0]['metadata'].get('id')) != attribute.id or
                    hits[0]['metadata'].get('database_name') != plan['database_name'] or
                    ' '.join(text.split()) not in ' '.join(hits[0]['text'].split())):
                raise ValueError('Reviewed attribute is not visible with its expected text')
            check['status'] = 'verified'
        receipt['status'] = 'verified'
        _save(path, receipt)
        return {'status': 'verified', 'checked_fields': len(checks), 'scope': receipt['scope'],
                'sha256': _hash(path.read_bytes()), 'canonical_export_sha256': _hash(exported)}
    except Exception as exc:
        receipt.update(status='failed', error_class=type(exc).__name__)
        _save(path, receipt)
        raise
    finally:
        close_retrievers()
