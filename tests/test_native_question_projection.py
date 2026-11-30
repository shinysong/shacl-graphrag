"""Authored selected-result boundaries, not model QA or source truth."""
from copy import deepcopy
import json

import pytest
from rdflib import Graph, RDF, URIRef

from apps.factory_lab.native_question_projection import build


NS = 'urn:factory-lab:semantics:'


def inputs():
    binding = {'workspace_id': 'workspace', 'revision': 3,
               **{k: 'a' * 64 for k in ('draft_digest', 'source_sha256',
                                       'semantic_sha256', 'access_scope_sha256')}}
    rows = [{'code': '한국어', 'quantity': 2}, {'code': '한국어', 'quantity': None}]
    execution = {'sql': 'SELECT code,quantity FROM records', 'parameters': None,
                 'status': 'returned', 'row_count': 2, 'columns': ['code', 'quantity'],
                 'result_columns': ['code', 'quantity'], 'records_json': json.dumps(rows)}
    operation = {'id': 'question', 'workspace': 'workspace', 'revision': 3,
                 'kind': 'question', 'state': 'completed', 'result': {
                     'mode': 'native_database_question', 'engine': 'auto-ontology',
                     'phase': 'returned', 'binding': binding, 'native_status': 'executed_rows',
                     'sql_executions': [execution], 'answer': 'Preserved original answer'}}
    spec = {'row_class_iri': NS + 'Row', 'columns': [
        {'output_name': 'code', 'predicate_iri': NS + 'code', 'datatype': 'text'},
        {'output_name': 'quantity', 'predicate_iri': NS + 'quantity', 'datatype': 'integer'}],
        'null_policy': 'omit_with_manifest', 'subject_policy': 'execution_row_ordinal',
        'interpretation': 'Explicit output observations, not physical entities',
        'limitations': ['Authored fixture, no complete-source or truth claim']}
    return operation, {'current_binding': deepcopy(binding), 'execution_index': 0,
        'projection_spec': spec, 'ontology_bytes': (
            f'<{NS}Row> <http://www.w3.org/2000/01/rdf-schema#subClassOf> <{NS}Observation> .').encode()}


def test_native_projection_preserves_authority_lineage_and_nulls():
    operation, kwargs = inputs(); before = deepcopy((operation, kwargs))
    result = build(operation, **kwargs)
    assert build(operation, **kwargs) == result
    assert (operation, kwargs) == before
    assert result['format'] == 'native-question-projection-1'
    assert result['approval'] == 'not_granted' and result['policy'] == 'advisory'
    manifest = result['manifest']
    assert 'approved_query_artifact_sha256' not in manifest
    assert manifest['source_column_lineage'] == 'not_inferred_from_generated_sql'
    assert manifest['returned_count'] == 2
    assert len(manifest['null_omissions']) == 1
    assert manifest['null_omissions'][0]['output_name'] == 'quantity'
    graph = Graph().parse(data=result['combined_input']['text'], format='nt')
    assert len(list(graph.subjects(RDF.type, URIRef(NS + 'Row')))) == 2
    assert result['projection_data']['triple_count'] == 3
    assert operation['result']['answer'] == 'Preserved original answer'


@pytest.mark.parametrize('mutation', [
    lambda op, k: op.update(state='failed'),
    lambda op, k: op.update(workspace='other'),
    lambda op, k: op.update(revision=2),
    lambda op, k: op['result'].update(engine='fixed'),
    lambda op, k: op['result'].update(phase='cancelled'),
    lambda op, k: k['current_binding'].update(semantic_sha256='b' * 64),
    lambda op, k: k.update(execution_index=True),
    lambda op, k: k.update(execution_index=-1),
    lambda op, k: op['result']['sql_executions'][0].update(status='failed'),
    lambda op, k: op['result']['sql_executions'][0].update(row_count=3),
    lambda op, k: op['result']['sql_executions'][0].update(result_columns=['code', 'code']),
    lambda op, k: op['result']['sql_executions'][0].update(records_json='[{"code":"a","code":"b","quantity":1}]'),
    lambda op, k: op['result']['sql_executions'][0].update(records_json='[{"code":"a","quantity":NaN}]'),
    lambda op, k: op['result']['sql_executions'][0].update(records_json='[{"code":"a","quantity":2.0},{"code":"b","quantity":null}]'),
    lambda op, k: k['projection_spec']['columns'][0].update(output_name='not_returned'),
    lambda op, k: k['projection_spec']['columns'][0].update(datatype='integer'),
])
def test_invalid_native_projection_does_not_grant_or_rewrite(mutation):
    operation, kwargs = inputs(); mutation(operation, kwargs)
    before = deepcopy(operation)
    with pytest.raises(ValueError):
        build(operation, **kwargs)
    assert operation == before


def test_empty_is_retained_as_zero_targets_not_a_conformance_claim():
    operation, kwargs = inputs()
    operation['result'].update(native_status='executed_empty')
    operation['result']['sql_executions'][0].update(row_count=0, records_json='[]')
    result = build(operation, **kwargs)
    assert result['manifest']['returned_count'] == 0
    assert result['projection_data']['triple_count'] == 0
    assert result['projection_semantics']['triple_count'] == 0
    assert result['status'] == 'pending'
    assert 'conforms' not in result


def test_selected_connector_calls_have_disjoint_stable_observation_subjects():
    operation, kwargs = inputs()
    second = deepcopy(operation['result']['sql_executions'][0])
    second['sql'] += ' ORDER BY code'
    operation['result']['sql_executions'].append(second)
    first = build(operation, **kwargs)
    another = build(operation, **{**kwargs, 'execution_index': 1})
    assert first == build(operation, **kwargs)
    def subjects(result):
        return set(Graph().parse(data=result['projection_semantics']['text'], format='nt').subjects())
    assert subjects(first) and subjects(another) and subjects(first).isdisjoint(subjects(another))
    assert first['manifest']['question_operation_id'] == another['manifest']['question_operation_id']


def test_overflowing_number_in_unselected_column_is_rejected():
    operation, kwargs = inputs()
    kwargs['projection_spec']['columns'] = kwargs['projection_spec']['columns'][:1]
    operation['result']['sql_executions'][0].update(
        row_count=1, records_json='[{"code":"a","quantity":1e400}]')
    with pytest.raises(ValueError, match='Nonfinite'):
        build(operation, **kwargs)
