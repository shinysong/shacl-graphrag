"""Validate owned native receipts before selecting a question catalog.

These are local provenance checks, not authenticated execution certificates or
claims about natural-question recall. Current native export is checked by worker.
"""
import hashlib
import json
import re
import yaml

from .auto_ontology_bridge import UPSTREAM_COMMIT


def validate(reference, source_id, binding, export, read):
    sha = lambda data: hashlib.sha256(data).hexdigest()
    previous = json.loads(read(reference / 'receipt.json', 1024 * 1024))
    if (previous.get('status') != 'returned_requires_review' or
            previous.get('upstream_commit') != UPSTREAM_COMMIT or
            previous.get('source_id') != source_id or
            previous.get('source_sha256') != binding['source_sha256'] or
            sha(export) != binding['semantic_sha256']):
        raise ValueError('Native reference differs from frozen question binding')
    stages = previous.get('stages', [])
    def returned(name):
        found = [s for s in stages if s.get('stage') == name]
        if len(found) != 1 or found[0].get('status') != 'returned':
            raise ValueError('Required native stage did not return exactly once')
        return found[0].get('result')
    descriptor = returned('official_scoped_native_export')
    ids = descriptor['catalog_ids']
    name = previous['connector_binding']['database_name']
    if (not isinstance(ids, list) or len(ids) != 1 or
            not isinstance(ids[0], str) or not re.fullmatch(r'[a-f0-9-]{36}', ids[0]) or
            not isinstance(name, str) or not re.fullmatch(r'[a-f0-9]{32}', name) or
            descriptor.get('sha256') != sha(export) or descriptor.get('bytes') != len(export)):
        raise ValueError('Native catalog identity/export descriptor invalid')
    mode = previous.get('mode')
    if mode == 'semantic':
        returned('official_catalog_and_embedding_ingest')
        returned('official_semantic_compile')
        meaning = 'native_catalog_only'
    elif mode == 'reviewed':
        review = {k: binding[k] for k in ('workspace_id', 'revision', 'draft_digest', 'source_sha256')}
        if (previous.get('format') != 'auto-ontology-reviewed-invocation-1' or
                previous.get('review_binding') != review or
                previous.get('semantic_status') != 'imported_embedding_flush_reported' or
                any(s.get('status') != 'returned' for s in stages)):
            raise ValueError('Reviewed native import is incomplete or stale')
        plan = json.loads(read(reference / 'reviewed-plan.json', 1024 * 1024))
        model = read(reference / 'reviewed-model.yaml', 8 * 1024 * 1024)
        base = read(reference / 'base-native-export.yaml', 8 * 1024 * 1024)
        if (plan.get('format') != 'native-reviewed-model-plan-1' or
                plan.get('status') != 'built_not_imported_or_embedded' or
                any(plan.get(k) != v for k, v in review.items()) or
                plan.get('database_name') != name or
                plan.get('model_sha256') != sha(model) or
                previous.get('model_sha256') != sha(model) or
                plan.get('base_semantic_sha256') != sha(base)):
            raise ValueError('Reviewed native plan/input provenance differs')
        imported = returned('official_reviewed_model_import')
        flushed, pending = imported.get('embeddings', {}), imported.get('pending_embed', {})
        if (imported.get('database_ids') != ids or flushed.get('skipped') is not False or
                any(type(flushed.get(k)) is not int or flushed[k] < 0 or flushed[k] != pending.get(k)
                    for k in ('data_rows', 'semantic_rows')) or not flushed.get('data_rows')):
            raise ValueError('Reviewed native embedding flush was not confirmed')
        visibility = returned('official_reviewed_attribute_visibility')
        raw = read(reference / 'reviewed-visibility.json', 8 * 1024 * 1024)
        report = json.loads(raw)
        fields = plan.get('projected_field_descriptions')
        checks = report.get('checks')
        scope = 'targeted_attribute_id_visibility_not_natural_question_recall'
        if (not isinstance(fields, list) or not isinstance(checks, list) or
                visibility.get('status') != 'verified' or report.get('status') != 'verified' or
                visibility.get('scope') != scope or report.get('scope') != scope or
                visibility.get('sha256') != sha(raw) or
                visibility.get('canonical_export_sha256') != sha(export) or
                report.get('canonical_export_sha256') != sha(export) or
                type(visibility.get('checked_fields')) is not int or
                visibility['checked_fields'] != len(fields) or len(checks) != len(fields) or
                len({c.get('entry_id') for c in checks}) != len(checks) or
                {c.get('entry_id') for c in checks} != {f.get('entry_id') for f in fields} or
                any(c.get('status') != 'verified' for c in checks)):
            raise ValueError('Reviewed native targeted visibility evidence differs')
        document = yaml.safe_load(export)
        databases = document['data_layer']['databases']
        if (len(databases) != 1 or databases[0]['id'] != ids[0] or
                len(databases[0]['schemas']) != 1 or
                databases[0]['schemas'][0]['database_name'] != name):
            raise ValueError('Reviewed canonical catalog scope differs')
        schema = databases[0]['schemas'][0]
        columns = {(t['name'], c['name']): c for t in schema['tables'] for c in t['columns']}
        attributes = [a for term in document['semantic_layer']['terms']
                      for a in term.get('columns_attributes', [])]
        by_entry = {c['entry_id']: c for c in checks}
        for field in fields:
            column = columns[(field['table'], field['column'])]
            text = field['interpretation']
            matching = [a for a in attributes if a.get('column_id') == column['id']
                        and a.get('description') == text]
            check = by_entry[field['entry_id']]
            hits = check.get('hits')
            if (not isinstance(text, str) or not text.strip() or
                    column.get('description') != text or len(matching) != 1 or
                    check.get('attribute_id') != matching[0]['id'] or
                    not isinstance(hits, list) or len(hits) != 1 or
                    hits[0].get('metadata', {}).get('id') != check['attribute_id'] or
                    hits[0].get('metadata', {}).get('database_name') != name or
                    not isinstance(hits[0].get('text'), str) or
                    ' '.join(text.split()) not in ' '.join(hits[0]['text'].split())):
                raise ValueError('Reviewed visibility does not support the applied attribute')
        meaning = 'reviewed_overlay'
    else:
        raise ValueError('Unsupported native reference mode')
    return {'catalog_ids': ids, 'database_name': name, 'meaning_application': meaning}
