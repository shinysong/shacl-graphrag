"""Operator-bound workspace adapter to the supervised native question process.

Bindings are injected by the server, never learned from browser fields or an
upstream certification flag. Generation and reviewed-import references have
separate evidence requirements; provenance is not a semantic truth certificate.
"""
from copy import deepcopy
from contextlib import nullcontext
from pathlib import Path
import re

from .auto_ontology_question_process import (
    QuestionLimits, access_digest, digest, invoke_question, _file)
from .auto_ontology_bridge import _save


class NativeQuestionBackend:
    def __init__(self, registry, *, resolve, reference_root, output_root,
                 upstream_root, python_executable, operator_config, limits=None, operation_gateway=None):
        if not callable(resolve):
            raise ValueError('Trusted native binding resolver required')
        self.registry = registry
        self.resolve = resolve
        self.reference_root = Path(reference_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.upstream_root = Path(upstream_root).resolve()
        self.python_executable = Path(python_executable).absolute()
        self.operator_config = deepcopy(operator_config)
        self.operation_gateway = operation_gateway
        self.limits = limits or QuestionLimits()
        self.limits.validate()

    def prepare(self, row):
        """No network or mutation. Re-read the trusted current binding each time.

        Resolver schema explicitly binds the reviewed revision to an existing
        catalog export AND separately grants whole-source read access. It cannot
        enable partial access using a prompt, or grant it from field approvals.
        """
        spec = deepcopy(self.resolve(deepcopy(row)))
        required = {'workspace_id', 'revision', 'draft_digest', 'source_id',
                    'source_sha256', 'semantic_sha256', 'reference', 'access_grant'}
        if not isinstance(spec, dict) or set(spec) != required:
            raise ValueError('Exact operator native binding required')
        draft = row['draft']
        database = draft['database']
        if (draft.get('adapter') != 'registered-database-1' or
                spec['workspace_id'] != row['id'] or type(spec['revision']) is not int or
                spec['revision'] != row['revision'] or spec['draft_digest'] != row['digest'] or
                spec['source_id'] != database['source_id'] or
                spec['source_sha256'] != database['snapshot_sha256']):
            raise ValueError('Operator binding does not match the reviewed workspace version')
        grant = spec['access_grant']
        if grant != {'scope': 'complete_registered_snapshot', 'source_id': spec['source_id'],
                     'source_sha256': spec['source_sha256']}:
            raise ValueError('Native access requires an explicit complete source grant')
        relative = spec['reference']
        if (not isinstance(relative, str) or not relative or Path(relative).is_absolute() or
                any(part in ('..', '.') for part in Path(relative).parts)):
            raise ValueError('Native reference must be an owned relative path')
        reference = self.reference_root / relative
        # Refuse indirect paths even when a symlink resolves back inside root.
        cursor = self.reference_root
        for part in Path(relative).parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ValueError('Indirect native references are unsupported')
        if not reference.resolve().is_relative_to(self.reference_root):
            raise ValueError('Native reference escaped its owned root')
        semantic = _file(reference / 'native-export.yaml', 8 * 1024 * 1024)
        if digest(semantic) != spec['semantic_sha256']:
            raise ValueError('Native semantic export changed')
        data = self.registry._data(self.registry._record(spec['source_id']))
        if len(data) > self.limits.max_source_bytes or digest(data) != spec['source_sha256']:
            raise ValueError('Native source is oversized or changed')
        binding = {'workspace_id': row['id'], 'revision': row['revision'],
                    'draft_digest': row['digest'], 'source_sha256': spec['source_sha256'],
                    'semantic_sha256': spec['semantic_sha256'],
                    'access_scope_sha256': access_digest(grant)}
        from .auto_ontology_question_reference import validate
        provenance = validate(reference, spec['source_id'], binding, semantic, _file)
        applied = provenance['meaning_application'] == 'reviewed_overlay'
        return {'binding': binding,
                'source_id': spec['source_id'], 'access_grant': grant,
                'reference_invocation': str(reference),
                'meaning_application': provenance['meaning_application'],
                'reviewed_meanings': [{'entry_id': e['id'], 'status': e['status'],
                    'source': deepcopy(e['source']), 'interpretation': e['interpretation']}
                    for e in draft['entries']],
                'limitations': [
                    ('Reviewed physical field descriptions were imported with targeted index visibility; relationship/calculation proposals remain unapplied and natural-question recall is unmeasured.' if applied else
                     'Uses the pinned native catalog export. Local reviewed meaning edits are retained but not yet applied to native retrieval.'),
                    'Whole registered source grant is separate from field/query approvals; partial grants are unsupported.',
                    'No additional Python/SHACL/OWL review is executed by this backend.']}

    def run(self, *, context, question, operation_id, current_binding, cancel, shared_context=None):
        if not isinstance(operation_id, str) or not re.fullmatch(r'[a-f0-9]{32}', operation_id):
            raise ValueError('Durable operation identifier required')
        # A new operation ID scopes artifacts and labels the operator request;
        # gateway usage reconciliation remains explicit, not assumed from labels.
        config = deepcopy(self.operator_config)
        config.update(request_id=operation_id, reservation_id=operation_id)
        self.output_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.output_root.chmod(0o700)
        output = self.output_root / operation_id
        output.mkdir(mode=0o700, exist_ok=False)
        _save(output / 'review-snapshot.json', {'binding': context['binding'],
            'meaning_application': context['meaning_application'],
            'reviewed_meanings': context['reviewed_meanings'],
            'limitations': context['limitations']})
        options = {}
        if shared_context is not None:
            from .question_source_context import normalize
            shared_context = normalize(shared_context, source_sha256=context['binding']['source_sha256'])
            _save(output / 'shared-source-context.json', shared_context)
            options['shared_context'] = shared_context
        scope = (self.operation_gateway.open(operation_id) if self.operation_gateway is not None
                 else nullcontext(config.get('gateway')))
        with scope as gateway_config:
            if gateway_config is not None:
                config['gateway'] = gateway_config
            result = invoke_question(self.registry, context['source_id'],
                reference_invocation=context['reference_invocation'], question=question,
                binding=context['binding'], access_grant=context['access_grant'],
                current_binding=current_binding, output_root=output,
                upstream_root=self.upstream_root, python_executable=self.python_executable,
                operator_config=config, limits=self.limits, cancel=cancel, **options)
        if self.operation_gateway is not None:
            accounting = self.operation_gateway.receipt(operation_id)
            _save(output / 'question-accounting.json', accounting)
            usage = accounting['usage']
            result['cost_status'] = ('attributed_unresolved' if usage['unresolved_attempts']
                                     else 'attributed_gateway_snapshot')
            result['gateway_cost'] = {k: usage[k] for k in (
                'accounting', 'units', 'attempts', 'raw_reserved', 'used', 'reported', 'held',
                'unresolved_attempts')}
            result['gateway_cost']['cache_uses'] = len(usage['cache_uses'])
        return result
