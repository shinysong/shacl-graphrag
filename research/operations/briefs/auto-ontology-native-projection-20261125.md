# Native selected-result RDF review boundary
Independent methods/implementation review. Read only own packet; write own JSON output. No source edits, other reviews, secrets/gold or paid calls. Fullgoal incomplete. This is pure native selected-result projection and shared rendering refactor, NOT durable service/UI/reasoner integration or actual model QA. No native SQL masquerades as an approved fixed query. Existing fixed execution validator remains unchanged; native validates separate currentbinding/workspace/operation/result. Caller MUST load immutable operation from own store, restore source and verify current semantic/access binding; pure function cannot authenticate caller data. No source lookup/query/model starts in pure module. No automatic final-answer change/veto. Source column lineage deliberately unknown for generated SQL output; selected connector call may be metadata/intermediate, not finalanswer.
Existing renderer/helper validation supports localIRIs,text/exactinteger,NULLomissions andboundedRDFS,noimports. Helperbodies andremainingfixedmanifest omitted/unverified. Native passesexecution_artifact={} withoutproductmetadata. Fixedwrapperoutputintendedunchanged;50regressionspassed.
Known limits: parsed native JSON already normalized by pandas; trueSQLite integer withNULL may become float2.0, rejected underinteger declaration. JSONduplicates rejected; SQLduplicateoriginal names normalizedresultnames retained in originaloperation. No complete source or truthfulanswer claim, zero targets is pending notconforming. Native parameter and SQL origin metadata copied, not parsed intoontology. RDFS-only input subset; passing it toOWL-RL runs that profile but doesn'texercise OWL-specificfeatures. SamepolicyPython/SHACL businessreview notyetconnected; do notpass arbitrarySQLrows to old domain-specificchecker.
Direct software tests: original50projection andnew20native passed; registered checks pending. Native testlist added newtestfile to EXISTINGauto-ontology-question-tests; no shellcommands/newcheckIDs. workspace-extension-pytest includes originalprojection/reasoning regression; research-ops-tests checksregistry.
Actualoffline diagnostic usedinstallednativeSQLiteconnector andexistingOpenOntologiesbinary: nullableintegerJSON2.0 rejected; explicittext-onlyprojection withquantityunselected thenRDFS/OWL-RL completed2derivedObservationtypes. No model/providers. Rawreceipts omitted/unverified, certificateverificationnot_run, noOWL-specificruleclaim.
Prior reviewjob0e8267 methodsREADYwarning/implementationREVISEblocker retained, nooverride. FIX: native observation identity now hash(questionoperation,index), originalquestionID/index retainedmanifest; fixedwrapperunchanged. Added2executionsdisjoint/stable test. FIX: parse_float finitecheck rejects JSON1e400 evenunselectedfield, alongside NaN/Infinity andduplicateJSONkeys. Newoverflowtest. Needfreshreview.
## Exact shared renderer
```python
def project_observations(rows, outputs, *, workspace_id, execution_operation_id,
                         projection_spec, ontology_bytes, execution_artifact):
    """Shared bounded renderer; caller validates execution authority/provenance.

    This grants no query approval. Native and reviewed fixed executions have
    separate validators and manifests, and must not impersonate each other.
    """
    spec = projection_spec
    _keys(spec, 'row_class_iri columns null_policy subject_policy interpretation limitations')
    row_class = _iri(spec['row_class_iri'], local=True)
    _require(spec['null_policy'] == 'omit_with_manifest' and spec['subject_policy'] == 'execution_row_ordinal', 'Unsupported projection policy')
    _text(spec['interpretation'])
    _require(isinstance(spec['limitations'], list) and 1 <= len(spec['limitations']) <= 20, 'Projection limitations required')
    for limitation in spec['limitations']:
        _text(limitation)
    columns = spec['columns']
    _require(isinstance(columns, list) and 1 <= len(columns) <= MAX_COLUMNS, 'Projection column limit exceeded')
    seen_names, seen_predicates = set(), set()
    for column in columns:
        _keys(column, 'output_name predicate_iri datatype')
        name = column['output_name']
        _require(isinstance(name, str) and name in outputs and name not in seen_names, 'Unknown or duplicate output column')
        predicate = _iri(column['predicate_iri'], local=True)
        _require(predicate not in seen_predicates, 'Duplicate projection predicate')
        _require(column['datatype'] in ('text', 'integer'), 'Unsupported projection datatype')
        seen_names.add(name)
        seen_predicates.add(predicate)
    ontology = normalize_ontology(ontology_bytes)
    data, semantics, mapping, nulls = [], [], [], []
    for ordinal, row in enumerate(rows):
        subject = URIRef(f'urn:factory-lab:query-result:{workspace_id}:{execution_operation_id}:row:{ordinal}')
        typed = (subject, RDF.type, row_class)
        semantics.append(typed)
        mapping.append({'partition': 'projection_semantics', 'triple': _nt([typed]).decode(),
                        'row_ordinal': ordinal, 'origin': 'reviewed_row_class_declaration'})
        for column in columns:
            name = column['output_name']
            value = row[name]
            origin = {'row_ordinal': ordinal, 'output_name': name, 'value': value,
                      'output_expression': outputs[name]}
            if value is None:
                nulls.append(origin)
                continue
            term = _literal(value, column['datatype'], name, outputs[name]['expression'], execution_artifact)
            triple = (subject, URIRef(column['predicate_iri']), term)
            data.append(triple)
            mapping.append({'partition': 'projection_data', 'triple': _nt([triple]).decode(), **origin})
    data_raw, semantic_raw = _nt(data), _nt(semantics)
    ontology_raw = ontology['normalized']['text'].encode('utf-8')
    triple_count = len(data) + len(semantics) + ontology['normalized']['triple_count']
    _require(triple_count <= MAX_TRIPLES, 'Combined projection exceeds triple limit')
    combined = data_raw + semantic_raw + ontology_raw
    _require(len(combined) <= MAX_COMBINED_BYTES, 'Combined RDF exceeds byte limit')
    return {'spec': spec, 'data': data, 'semantics': semantics, 'mapping': mapping,
            'nulls': nulls, 'columns': columns, 'seen_names': seen_names,
            'ontology': ontology, 'data_raw': data_raw, 'semantic_raw': semantic_raw,
            'combined': combined, 'triple_count': triple_count}


```
## Fixed wrapper callsite (unchanged helpers and remaining manifest omitted/unverified)
```python
    outputs = _validate_artifacts(execution_artifact, approved_query_artifact)
    rows = execution_artifact['rows']
    rendered = project_observations(rows, outputs, workspace_id=workspace_id,
        execution_operation_id=execution_operation_id, projection_spec=projection_spec,
        ontology_bytes=ontology_bytes, execution_artifact=execution_artifact)
    spec, data, semantics = rendered['spec'], rendered['data'], rendered['semantics']
    mapping, nulls, columns = rendered['mapping'], rendered['nulls'], rendered['columns']
    seen_names, ontology = rendered['seen_names'], rendered['ontology']
    data_raw, semantic_raw = rendered['data_raw'], rendered['semantic_raw']
    combined, triple_count = rendered['combined'], rendered['triple_count']
```
## Exact native module
```python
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
```
## Exact native tests
```python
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
```
