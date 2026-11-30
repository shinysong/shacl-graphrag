"""Lossless receipts for the pinned upstream's native ReAct episode API.

This module does not start a model, grant access, approve meaning, or retry.
The eventual isolated worker supplies the EpisodeResult and frozen bindings.
It deliberately does not use REST's flattened answer to establish SQL execution.
"""
from copy import deepcopy
from hashlib import sha256
import json

from .auto_ontology_bridge import UPSTREAM_COMMIT


VERSION = 'auto-ontology-question-result-1'


def _json_copy(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def _binding(value):
    required = {'workspace_id', 'revision', 'draft_digest', 'source_sha256',
                'semantic_sha256', 'access_scope_sha256'}
    if not isinstance(value, dict) or set(value) != required:
        raise ValueError('Exact workspace, source, semantic and access bindings required')
    if not isinstance(value['workspace_id'], str) or not value['workspace_id']:
        raise ValueError('Workspace identifier required')
    if type(value['revision']) is not int or value['revision'] < 1:
        raise ValueError('Positive workspace revision required')
    for key in required - {'workspace_id', 'revision'}:
        text = value[key]
        if not isinstance(text, str) or len(text) != 64 or any(
                c not in '0123456789abcdef' for c in text):
            raise ValueError('Bindings require lowercase SHA256 values')
    return dict(value)


def _submission(value):
    if value is None:
        return None
    response = value.db_response
    return {'sql': value.sql, 'response': value.response,
            'assumptions': value.assumptions,
            'db_response': None if response is None else {
                name: deepcopy(getattr(response, name, None)) for name in (
                    'result', 'sliced', 'error', 'statement', 'numeric_kinds',
                    'values_digest', 'sql_correction')}}


def episode_receipt(result, *, question, binding, upstream_commit=UPSTREAM_COMMIT):
    """Retain native evidence; distinguish an unrun query from executed emptiness.

    ``statement`` is populated by the pinned native _run_sql. Its budget-only
    submit branch instead returns result=[] with no statement. These are native
    API observations, not authenticated database receipts or semantic truth.
    No submission never means the source lacks an answer.
    """
    if upstream_commit != UPSTREAM_COMMIT:
        raise ValueError('Native episode receipt requires the inspected upstream pin')
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
        raise ValueError('Question must contain 1..6000 characters')
    binding = _binding(binding)
    raw = _json_copy({'reason': result.reason, 'tool_calls': result.tool_calls,
                      'trajectory': result.trajectory,
                      'submission': _submission(result.submission)})
    if (not isinstance(raw['reason'], str) or
            type(raw['tool_calls']) is not int or raw['tool_calls'] < 0 or
            not isinstance(raw['trajectory'], list) or
            any(not isinstance(item, dict) for item in raw['trajectory'])):
        raise ValueError('Invalid native episode envelope')
    status = 'unfinished'
    row_count = None
    rows = None
    warning = None
    submitted = raw['submission']
    if getattr(result, 'prediction', None) is not None:
        # This adapter is SQL-only. Do not silently throw away a prediction.
        raise ValueError('Prediction episodes require a separate receipt adapter')
    if submitted is not None:
        sql, response = submitted['sql'], submitted['db_response']
        if not isinstance(sql, str) or not isinstance(submitted['response'], str):
            raise ValueError('Invalid native submission')
        if not sql.strip() and response is None:
            status = 'catalog_answer'
        elif not sql.strip() or response is None:
            status = 'execution_unverified'
        elif response['error']:
            status = 'execution_failed'
        elif (response['statement'] is None and response['result'] == [] and
              response['sliced'] is False and not response['sql_correction']):
            status = 'accepted_not_run'
        elif response['sql_correction']:
            status = 'execution_unverified'
            warning = 'Native submission has a SQL correction; preserve without repairing.'
        elif isinstance(response['statement'], str) and response['statement'].strip():
            # Native successful QueryResponse encodes records as one JSON string.
            # Do not silently coerce malformed/unknown response shapes to zero rows.
            payload = response['result']
            if isinstance(payload, list) and len(payload) == 1 and isinstance(payload[0], str):
                try:
                    decoded = json.loads(payload[0])
                except (ValueError, TypeError):
                    decoded = None
                if isinstance(decoded, list) and all(isinstance(r, dict) for r in decoded):
                    rows = decoded
                    row_count = len(rows)
                    status = 'executed_rows' if rows else 'executed_empty'
                else:
                    status = 'execution_unverified'
            else:
                status = 'execution_unverified'
        else:
            status = 'execution_unverified'
    tools = [deepcopy(item) for item in raw['trajectory'] if item.get('role') == 'tool']
    return {'format': VERSION, 'upstream_commit': upstream_commit,
            'upstream_license': 'Apache-2.0', 'api': 'react.loop.run_episode',
            'question': question, 'binding': binding, 'status': status,
            'answer': submitted['response'] if submitted else None,
            'rows': rows, 'returned_row_count': row_count,
            'retrieval_observations': [item for item in tools if item.get('name') == 'retrieve'],
            'tool_observations': tools, 'native': raw,
            'native_sha256': sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False,
                                              allow_nan=False).encode()).hexdigest(),
            'cost': {'status': 'unreconciled', 'reported_usd': None,
                     'note': 'Reconcile with the existing gateway ledger; absence is not zero.'},
            'warning': warning,
            'limitations': [
                'Native API result, not independently authenticated execution evidence.',
                'Catalog certification is not workspace execution permission.',
                'Unfinished or empty results do not establish source absence.',
                'Conformance, question interpretation and factual truth are not established.',
                'Context, source and access bindings must be enforced by the invoking worker.',
                'Native AI trajectory text may be clipped upstream; original gateway receipts required.',
            ]}
