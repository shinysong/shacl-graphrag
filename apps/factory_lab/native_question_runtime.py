"""Trusted runtime wiring for native questions and reviewed-description indexing.

Operator grants source snapshots separately from field meanings. No browser may
provide a reference path, gateway credential or grant. No service starts here.
"""
from copy import deepcopy
import json
from pathlib import Path
import re

from .auto_ontology_bridge import invoke_reviewed, _save, BridgeLimits
from .auto_ontology_question_backend import NativeQuestionBackend
from .auto_ontology_question_process import _file, digest
from .auto_ontology_question_reference import validate
from .workspace_store import cancellation_callback, check_cancel, ExecutionCancelled


class NativeQuestionRuntime:
    def __init__(self, service, registry, *, configuration, reference_root, output_root,
                 upstream_root, python_executable, operator_config, operation_gateway,
                 importer=invoke_reviewed):
        if (not isinstance(configuration, dict) or
                set(configuration) != {'source_grants', 'base_references'} or
                not isinstance(configuration['source_grants'], dict) or
                not isinstance(configuration['base_references'], dict) or
                set(configuration['source_grants']) != set(configuration['base_references']) or
                not 1 <= len(configuration['source_grants']) <= 50):
            raise ValueError('Explicit native snapshot grants and base references required')
        for key, value in configuration['source_grants'].items():
            if (not isinstance(key, str) or not re.fullmatch(r'[a-f0-9]{32}', key) or
                    not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{64}', value)):
                raise ValueError('Native snapshot grant identifiers invalid')
        self.service, self.registry = service, registry
        self.configuration = deepcopy(configuration)
        self.reference_root = Path(reference_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.operator_config = deepcopy(operator_config)
        self.upstream_root, self.python_executable = upstream_root, python_executable
        self.operation_gateway, self.importer = operation_gateway, importer
        self.backend = NativeQuestionBackend(registry, resolve=self._resolve,
            reference_root=self.reference_root, output_root=self.output_root/'questions',
            upstream_root=upstream_root, python_executable=python_executable,
            operator_config=operator_config, operation_gateway=operation_gateway)

    def _binding_path(self, row):
        if (not isinstance(row['id'], str) or not re.fullmatch(r'[a-f0-9]{32}', row['id']) or
                type(row['revision']) is not int or row['revision'] < 1 or
                not re.fullmatch(r'[a-f0-9]{64}', row['digest'])):
            raise ValueError('Native workspace version invalid')
        return self.output_root/'bindings'/row['id']/f"{row['revision']}-{row['digest']}.json"

    def _current(self, row):
        current = self.service.store.get(row['id'])
        if (current.get('archived') or current['revision'] != row['revision'] or
                current['digest'] != row['digest']):
            raise ValueError('Native operation requires the current workspace version')
        self.service._database().restore(current['draft'])
        return current

    def _resolve(self, row):
        self._current(row)
        database = row['draft']['database']
        source_id, sha = database['source_id'], database['snapshot_sha256']
        if self.configuration['source_grants'].get(source_id) != sha:
            raise ValueError('No operator read grant for this source snapshot')
        path = self._binding_path(row)
        if path.exists() or path.is_symlink():
            # A broken/applied reference must not silently fall back to base.
            publication = json.loads(_file(path, 1024 * 1024))
            if set(publication) != {'operation_id', 'binding'}:
                raise ValueError('Invalid native publication')
            operation = self.service.store.operation(row['id'], publication['operation_id'])
            if (operation['kind'] != 'native_meaning_application' or operation['state'] != 'completed' or
                    operation['revision'] != row['revision'] or
                    operation['result'].get('phase') != 'applied' or
                    operation['result'].get('draft_digest') != row['digest'] or
                    operation['result'].get('semantic_sha256') != publication['binding'].get('semantic_sha256')):
                raise ValueError('Native publication has no completed application operation')
            return publication['binding']
        relative = self.configuration['base_references'][source_id]
        if (not isinstance(relative, str) or not relative or Path(relative).is_absolute() or
                any(part in ('.', '..') for part in Path(relative).parts)):
            raise ValueError('Native base reference must be owned and relative')
        cursor = self.reference_root
        for part in Path(relative).parts:
            cursor = cursor/part
            if cursor.is_symlink():
                raise ValueError('Indirect native base reference unsupported')
        raw = _file(cursor/'native-export.yaml', 8 * 1024 * 1024)
        return {'workspace_id': row['id'], 'revision': row['revision'], 'draft_digest': row['digest'],
            'source_id': source_id, 'source_sha256': sha, 'semantic_sha256': digest(raw),
            'reference': relative, 'access_grant': {'scope': 'complete_registered_snapshot',
                'source_id': source_id, 'source_sha256': sha}}

    def prepare(self, row):
        return self.backend.prepare(row)

    def run(self, **kwargs):
        return self.backend.run(**kwargs)

    def capability(self, row):
        try:
            context = self.prepare(row)
            applied = context['meaning_application'] == 'reviewed_overlay'
            return {'enabled': True, 'meaning_application': context['meaning_application'],
                'apply_enabled': not applied, 'source_access': 'complete_registered_snapshot',
                'notice': ('승인한 필드 설명을 검색에 반영한 버전입니다. 관계·계산식 제안은 별도 검토 대상입니다.' if applied
                    else '원래 NVIDIA 의미 모델을 사용합니다. 이후 수정·승인한 필드 설명은 아직 검색에 반영되지 않았습니다.')}
        except Exception:
            return {'enabled': False, 'apply_enabled': False,
                'notice': '현재 자료 버전의 접근 범위 또는 NVIDIA 의미 모델 연결을 확인해야 합니다.'}

    def apply(self, body, row):
        store = self.service.store
        operation, created = store.begin(row['id'], row['revision'], body['request_key'],
            'native_meaning_application', {'draft_digest': row['digest']})
        if not created:
            return {'operation': store.operation(row['id'], operation['id']), 'reused': True}
        oid = operation['id']
        cancel = cancellation_callback(store, oid)
        trace = {'phase': 'preflight', 'workspace_id': row['id'], 'revision': row['revision'],
            'draft_digest': row['digest'], 'retry': 'none', 'scope': 'reviewed_physical_field_descriptions_only'}
        store.checkpoint(oid, trace)
        try:
            check_cancel(cancel)
            context = self.prepare(row)
            if context['meaning_application'] == 'reviewed_overlay':
                trace.update(phase='already_applied', semantic_sha256=context['binding']['semantic_sha256'])
                store.finish(oid, 'completed', result=trace)
                return {'operation': store.operation(row['id'], oid), 'reused': False}
            base = _file(Path(context['reference_invocation'])/'native-export.yaml', 8 * 1024 * 1024)
            def current_review():
                self._current(row)
                now = self.prepare(row)['binding']
                if now != context['binding']:
                    raise ValueError('Native source/reference grant changed')
                return {k: now[k] for k in ('workspace_id', 'revision', 'draft_digest', 'source_sha256')}
            parent = self.reference_root/'reviewed-versions'/oid
            parent.mkdir(parents=True, mode=0o700, exist_ok=False)
            (parent/'base-native-export.yaml').write_bytes(base)
            _save(parent/'review-snapshot.json', {'binding': context['binding'], 'draft': row['draft']})
            trace['binding'] = context['binding']
            trace['phase'] = 'indexing_reviewed_meanings'
            store.checkpoint(oid, trace)
            with self.operation_gateway.open(oid) as gateway:
                configured = {**self.operator_config, 'gateway': gateway,
                    'request_id': oid, 'reservation_id': oid}
                receipt = self.importer(self.registry, deepcopy(row), base,
                    output_root=parent/'invocations', upstream_root=self.upstream_root,
                    python_executable=self.python_executable, operator_config=configured,
                    current_review=current_review, cancel=cancel, limits=BridgeLimits(timeout_seconds=600))
            accounting = self.operation_gateway.receipt(oid)
            _save(parent/'accounting.json', accounting)
            trace['gateway_usage'] = {k: accounting['usage'][k] for k in (
                'units', 'attempts', 'used', 'reported', 'held', 'unresolved_attempts')}
            trace['invocation_status'] = receipt['status']
            store.checkpoint(oid, trace)
            check_cancel(cancel)
            current_review()
            native_id = receipt.get('invocation_id')
            if not isinstance(native_id, str) or not re.fullmatch(r'[a-f0-9]{32}', native_id):
                raise ValueError('Invalid reviewed invocation identity')
            reference = parent/'invocations'/native_id
            export = _file(reference/'native-export.yaml', 8 * 1024 * 1024)
            binding = {**context['binding'], 'semantic_sha256': digest(export)}
            provenance = validate(reference, context['source_id'], binding, export, _file)
            if provenance['meaning_application'] != 'reviewed_overlay':
                raise ValueError('Reviewed native application was not verified')
            spec = {**binding, 'source_id': context['source_id'],
                'reference': str(reference.relative_to(self.reference_root)),
                'access_grant': context['access_grant']}
            spec.pop('access_scope_sha256')
            path = self._binding_path(row)
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            # Last current-version check precedes publishing the private pointer.
            current_review()
            _save(path, {'operation_id': oid, 'binding': spec})
            check_cancel(cancel)
            self._current(row)
            trace.update(phase='applied', semantic_sha256=binding['semantic_sha256'],
                meaning_application='reviewed_overlay',
                notice='반영은 필드 설명과 해당 속성의 인덱스 확인에 한정됩니다. 질문 검색 품질이나 답변 정확도를 보증하지 않습니다.')
            store.finish(oid, 'completed', result=trace)
        except ExecutionCancelled:
            trace['phase'] = 'cancelled'
            try:
                store.finish(oid, 'cancelled', result=trace, error='Native indexing cancelled; partial artifacts retained')
            except ValueError:
                store.fail_preserving_checkpoint(oid, 'Native cancellation trace exceeded storage; private artifacts retained')
        except Exception as exc:
            trace['phase'] = 'failed'
            trace['error_class'] = type(exc).__name__
            try:
                store.finish(oid, 'failed', result=trace,
                    error='Native indexing failed; private artifacts retained. No automatic retry.')
            except ValueError:
                store.fail_preserving_checkpoint(oid, 'Native indexing failed; private artifacts retained. No automatic retry.')
        return {'operation': store.operation(row['id'], oid), 'reused': False}
