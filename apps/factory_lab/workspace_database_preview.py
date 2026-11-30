"""Read-only table samples from a workspace's immutable registered snapshot.

This display action does not approve fields or change saved five-row samples.
It accepts a bound table name only, never SQL, paths or a browser-selected source.
"""
from .workspace_database import DatabaseSourceError, _quote

ACTION = 'database_preview'
FIELDS = {'id', 'revision', 'table'}
SAMPLE_LIMIT = 10


def handle(service, body, row):
    adapter = service._database()
    draft = adapter.restore(row['draft'])
    table = body['table']
    if not isinstance(table, str):
        raise DatabaseSourceError('Choose a registered workspace table')
    source = next((s for s in draft['sources'] if s['name'] == table), None)
    if source is None:
        raise DatabaseSourceError('Choose a registered workspace table')
    database = draft['database']
    registry = adapter.registry
    record = registry._record(database['source_id'])
    if (record['source_id'] != database['source_id'] or
            record['snapshot_sha256'] != database['snapshot_sha256']):
        raise DatabaseSourceError('Database source version changed')
    # Registry checks snapshot integrity and uses a query-only in-memory handle.
    # The restored draft binds schema/counts; fetch ten rows from this table only.
    with registry._connection(registry._data(record)) as con:
        catalog = registry._catalog(con)
        if table not in catalog or catalog[table] != source['columns']:
            raise DatabaseSourceError('Database source binding or schema changed')
        sample = registry._rows(con.execute(
            f'SELECT * FROM {_quote(table)} LIMIT ?', (SAMPLE_LIMIT,)))
    return {'source_id': database['source_id'],
            'snapshot_sha256': database['snapshot_sha256'], 'table': table,
            'columns': source['columns'], 'row_count': source['row_count'],
            'sample': sample, 'sample_limit': SAMPLE_LIMIT,
            'scope': 'whole_snapshot_table_with_bounded_sample'}
