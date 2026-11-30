"""Build a separate native catalog version from reviewed physical-field meanings.

No imports, embeddings, network calls or approvals happen here. The original
export remains unchanged. Unsupported/unreviewed semantic content is enumerated
in the receipt, never silently converted into certified facts or executable SQL.
"""
from copy import deepcopy
import hashlib
import json
import uuid

import yaml

from .workspace_extensions import import_auto_ontology
from .workspace_database_adapter import DatabaseWorkspaceAdapter
from .preparation import digest


def build(row, native_export, *, reference_source_sha256):
    draft = row['draft']
    if (draft.get('adapter') != 'registered-database-1' or
            draft['database']['snapshot_sha256'] != reference_source_sha256 or
            digest(draft) != row['digest']):
        raise ValueError('Reviewed model requires the exact registered source')
    parsed = import_auto_ontology(native_export, base_workspace_digest=row['digest'],
        source_hashes={s['name']: s['sha256'] for s in draft['sources']})
    if parsed['unresolved_references']:
        raise ValueError('Unresolved native references cannot be versioned')
    document = deepcopy(parsed['raw_document'])
    # Unknown content remains in the original export, but must not be silently
    # omitted from the new model by a permissive upstream Pydantic default.
    if any(u['reason'] not in {'sql_or_analysis_preserved_not_executed',
                              'join_expressions_preserved_not_executed',
                              'upstream_policy_not_inherited',
                              'physical_key_names_preserved_not_promoted'} for u in parsed['unsupported']):
        raise ValueError('Unsupported native properties require an explicit adapter')
    databases = document['data_layer'].get('databases', [])
    if len(databases) != 1:
        raise ValueError('One native source database is required')
    database = databases[0]
    schemas = database.get('schemas', [])
    if len(schemas) != 1 or schemas[0].get('name', '') not in ('', 'main'):
        raise ValueError('Only one unambiguous SQLite schema is supported')
    schema = schemas[0]
    tables = schema.get('tables', [])
    by_name = {t['name']: t for t in tables}
    sources = {s['name']: s for s in draft['sources']}
    if len(by_name) != len(tables) or set(by_name) != set(sources):
        raise ValueError('Native physical tables differ from reviewed source')
    if any(s['sha256'] != reference_source_sha256 for s in sources.values()):
        raise ValueError('Reviewed source table fingerprints differ')
    base_sha = hashlib.sha256(native_export).hexdigest()
    seed = json.dumps([row['id'], row['revision'], row['digest'], base_sha], separators=(',', ':'))
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, seed)
    name = namespace.hex

    def identity(kind, old):
        return str(uuid.uuid5(namespace, kind + ':' + old))

    old_ids = {x['source_id'] for x in parsed['concepts'] + parsed['fields']}
    original_keys = {t['name']: deepcopy(t.get('pk', [])) for t in tables}
    original_fks = deepcopy(document['data_layer'].get('foreign_keys', []))
    columns = {}
    for table_name, table in by_name.items():
        table['id'] = identity('table', table['id'])
        table['description'] = ''
        table['pk'] = deepcopy(sources[table_name]['primary_key'])
        actual = {c['name']: c for c in table.get('columns', [])}
        if len(actual) != len(table.get('columns', [])) or set(actual) != set(sources[table_name]['headers']):
            raise ValueError('Native physical columns differ from reviewed source')
        for column_name, column in actual.items():
            column['id'] = identity('column', column['id'])
            column['description'] = ''
            columns[(table_name, column_name)] = column
    database['id'] = identity('database', database['id'])
    schema['id'] = identity('schema', schema['id'])
    schema['database_name'] = name
    # Only source-declared single-column foreign keys are imported. Generated
    # native joins and semantic FKs require their own relationship review.
    foreign_keys = []
    for table_name, source in sources.items():
        declarations = source.get('foreign_keys', [])
        if any(fk.get('seq') != 0 for fk in declarations):
            raise ValueError('Composite foreign keys require a separate reviewed adapter')
        for fk in declarations:
            src = columns.get((table_name, fk.get('from')))
            dst = columns.get((fk.get('table'), fk.get('to')))
            if src is None or dst is None:
                raise ValueError('Implicit or unresolved foreign-key columns are unsupported')
            foreign_keys.append({'source_column_id': src['id'], 'target_column_id': dst['id']})
    terms, applied, pending = [], [], []
    entries = {(e['source']['file'], e['source']['column']): e for e in draft['entries']}
    if len(entries) != len(draft['entries']) or set(entries) != set(columns):
        raise ValueError('Reviewed fields must cover the physical source exactly')
    for table_name, table in by_name.items():
        attributes = []
        for column in table['columns']:
            entry = entries[(table_name, column['name'])]
            DatabaseWorkspaceAdapter._validate_decision(entry)
            if entry['source']['sha256'] != reference_source_sha256:
                raise ValueError('Reviewed field fingerprint differs')
            if entry['status'] != 'approved':
                pending.append({'entry_id': entry['id'], 'status': entry['status']})
                continue
            text = entry['interpretation']
            if not isinstance(text, str) or len(text) > 4000:
                raise ValueError('Approved fields require a bounded reviewed meaning')
            column['description'] = text
            attribute = {'id': identity('attribute', entry['id']), 'name': column['name'],
                         'description': text, 'column_id': column['id']}
            attributes.append(attribute)
            applied.append({'entry_id': entry['id'], 'table': table_name,
                            'column': column['name'], 'column_id': column['id'],
                            'attribute_id': attribute['id'], 'interpretation': text})
        if attributes:
            terms.append({'id': identity('term', table_name), 'name': table_name,
                          'description': '', 'represents': [table['id']],
                          'columns_attributes': attributes})
    semantic = {'terms': terms, 'concepts': [], 'semantic_fks': [],
                'sql_attributes': {'manual': [], 'table': [], 'sql': [], 'bridge_table': []},
                'custom_analyses': []}
    model = {'data_layer': {'databases': [database], 'foreign_keys': foreign_keys, 'joins': []},
             'semantic_layer': semantic, 'zones': []}
    new_ids = {database['id'], schema['id'], *(t['id'] for t in tables),
               *(c['id'] for c in columns.values()), *(t['id'] for t in terms),
               *(a['id'] for t in terms for a in t['columns_attributes'])}
    if old_ids & new_ids:
        raise ValueError('New semantic version overlaps existing identities')
    encoded = yaml.safe_dump(model, allow_unicode=True, sort_keys=False).encode()
    checked = import_auto_ontology(encoded, base_workspace_digest=row['digest'],
        source_hashes={s['name']: s['sha256'] for s in draft['sources']})
    if checked['unresolved_references']:
        raise ValueError('Generated reviewed model references are unresolved')
    excluded = [{'path': '$.data_layer.joins', 'reason': 'native_join_proposals_not_reviewed',
                 'value': document['data_layer'].get('joins', [])},
                {'path': '$.data_layer.foreign_keys', 'reason': 'replaced_from_registered_source_declarations',
                 'value': original_fks},
                {'path': '$.data_layer.databases.schemas.tables.pk', 'reason': 'replaced_from_registered_source_declarations',
                 'value': original_keys},
                {'path': '$.semantic_layer', 'reason': 'replaced_with_reviewed_physical_field_meanings_only',
                 'value': document.get('semantic_layer', {})},
                {'path': '$.zones', 'reason': 'upstream_policies_not_access_grants',
                 'value': document.get('zones', [])}]
    receipt = {'format': 'native-reviewed-model-plan-1',
        'status': 'built_not_imported_or_embedded', 'workspace_id': row['id'],
        'revision': row['revision'], 'draft_digest': row['digest'],
        'source_sha256': reference_source_sha256, 'base_semantic_sha256': base_sha,
        'model_sha256': hashlib.sha256(encoded).hexdigest(), 'database_name': name,
        'database_id': database['id'], 'projected_field_descriptions': applied,
        'unapplied_fields': pending, 'excluded_semantics': excluded,
        'access': 'No access grant or query execution approval is created.',
        'relationship_scope': 'Source-declared single-column foreign keys only; not a semantic relationship approval.',
        'limitations': ['Only physical field meanings are projected; relations, calculations, concepts and zones are not approved by this transformation.',
                        'Native import, embedding flush and retrieval visibility must be separately executed and checked.',
                        'Pending/excluded field review is separate from source access and does not hide physical schema.']}
    return {'model_yaml': encoded, 'receipt': receipt}
