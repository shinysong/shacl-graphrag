"""Explicit RDF projection of one saved native connector result, no SQL approval.

Pure boundary: the service must load the operation from its own immutable store,
restore the registered snapshot and supply the current native binding. Projection
declarations are reviewed interpretations, never inferred source semantics.
"""
from copy import deepcopy
import json
import math
import re

from .auto_ontology_question_result import _binding
from .workspace_query_projection import (
    MAX_ROWS, MAX_COLUMNS, _require, _fingerprint, _partition, project_observations,
)


def build(operation, *, current_binding, execution_index, projection_spec, ontology_bytes):
    binding = _binding(current_binding)
    _require(isinstance(operation, dict) and operation.get('kind') == 'question'
             and operation.get('state') == 'completed', 'Completed saved question required')
    for identifier in (binding['workspace_id'], operation.get('id')):
        _require(isinstance(identifier, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,128}', identifier),
                 'Invalid saved identifier')
    _require(operation.get('workspace') == binding['workspace_id']
             and operation.get('revision') == binding['revision'], 'Question workspace/version differs')
    trace = operation.get('result')
    _require(isinstance(trace, dict) and trace.get('mode') == 'native_database_question'
             and trace.get('engine') == 'auto-ontology' and trace.get('phase') == 'returned'
             and trace.get('binding') == binding, 'Question source/semantic/access binding differs')
    executions = trace.get('sql_executions')
    _require(isinstance(executions, list) and type(execution_index) is int
             and 0 <= execution_index < len(executions), 'Select an observed connector execution')
    execution = executions[execution_index]
    _require(isinstance(execution, dict) and execution.get('status') == 'returned'
             and isinstance(execution.get('sql'), str) and bool(execution['sql'].strip()),
             'Selected SQL did not return an observed result')
    encoded = execution.get('records_json')
    _require(isinstance(encoded, str) and len(encoded.encode()) <= 1024 * 1024,
             'Selected result exceeds bounded JSON limit')
    def reject_constant(value):
        raise ValueError('Nonfinite result value')
    def finite_float(value):
        decoded = float(value)
        _require(math.isfinite(decoded), 'Nonfinite result value')
        return decoded
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, 'Duplicate JSON result key')
            result[key] = value
        return result
    rows = json.loads(encoded, parse_constant=reject_constant, parse_float=finite_float,
                      object_pairs_hook=unique_object)
    names = execution.get('result_columns')
    _require(isinstance(names, list) and 1 <= len(names) <= MAX_COLUMNS
             and all(isinstance(n, str) and n for n in names) and len(set(names)) == len(names),
             'Unambiguous native result columns required')
    _require(isinstance(rows, list) and len(rows) <= MAX_ROWS
             and type(execution.get('row_count')) is int and execution['row_count'] == len(rows)
             and all(isinstance(row, dict) and set(row) == set(names) for row in rows),
             'Native result rows/count/columns disagree or exceed bounds')
    # An output expression's physical lineage is not known from SQL text alone.
    outputs = {name: {'category': 'native_observed_output',
                     'expression': {'op': 'native_sql_output', 'name': name}}
               for name in names}
    observation_id = 'native-' + _fingerprint({'question_operation_id': operation['id'],
                                              'execution_index': execution_index})
    rendered = project_observations(rows, outputs, workspace_id=binding['workspace_id'],
        execution_operation_id=observation_id, projection_spec=projection_spec,
        ontology_bytes=ontology_bytes, execution_artifact={})
    manifest = {'binding': binding, 'question_operation_id': operation['id'],
        'question_operation_sha256': _fingerprint(operation), 'execution_index': execution_index,
        'observation_execution_id': observation_id,
        'connector_execution_sha256': _fingerprint(execution),
        'sql': execution['sql'], 'parameters': deepcopy(execution.get('parameters')),
        'returned_count': len(rows), 'native_question_status': trace.get('native_status'),
        'source_column_lineage': 'not_inferred_from_generated_sql',
        'scope': 'selected_saved_connector_result_not_complete_source_or_final_answer',
        'rows_are': 'immutable_query_result_observations_not_physical_entity_identity',
        'unselected_columns': sorted(set(names) - rendered['seen_names']),
        'null_omissions': rendered['nulls'], 'triple_origins': rendered['mapping'],
        'projection_complete': True,
        'completeness_scope': 'declared_projection_of_selected_saved_result_only'}
    result = {'format': 'native-question-projection-1', 'profile': 'rdfs',
        'status': 'pending', 'approval': 'not_granted', 'policy': 'advisory',
        'source_binding': 'caller_must_verify_saved_store_and_current_revision',
        'projection_spec': deepcopy(projection_spec), 'manifest': manifest,
        'projection_data': _partition(rendered['data_raw'], triples=len(rendered['data'])),
        'projection_semantics': _partition(rendered['semantic_raw'], triples=len(rendered['semantics'])),
        'ontology': rendered['ontology'],
        'combined_input': _partition(rendered['combined'], triples=rendered['triple_count'])}
    result['fingerprint'] = _fingerprint(result)
    return result
