# Reviewed import → question reference validation
Independent review supplied packet only; do not inspect other review folders, secrets, evaluation gold or source code. Write own output only. Full goal incomplete; no paid/native import/model/embedding execution. Existing independent reviewed import gate b98933 passed software checks (63 tests), but not actual native import.
Change: a shared validator used by trusted backend.prepare and again supervised invoke_question before child launch. Legacy generation refs retain native_catalog_only; new reviewed refs require exact workspace/revision/draft/source binding, built input and base hashes, successful official import+reported flush, scoped canonical export, targeted exact-attribute visibility receipt+raw hash. No grant from certification; whole-source access separately checked. Pending fields remain physically accessible, approved meanings only; no reviewed relationships/calculations. Mark reviewed_overlay only with matching receipt evidence; it is not natural-question recall, truth or authenticated proof. Native worker reexports actual catalog before/after query separately (unchanged omitted). Existing runtime current-binding/cancel callback, process isolation and durable operation storage omitted/unverified. Local internal references operator-owned, not browser imports. No server wiring/UI/live QA yet.
Native API facts verified in pinned ee42eff638ebd136c1c4fe4ab290785f912bb4bc Apache2: import_model returns database_ids list[str], pending_embed and embeddings counts; worker canonical export returns sha256/bytes/catalog_ids. Official importer may commit before embedding failure: status failed remains unsuccessful even if later export present. Review plan built status stays built_not_imported_or_embedded; invocation semantic_status records flush. Visibility stage and raw report scope targeted_attribute_id_visibility_not_natural_question_recall with checks{entry_id,attribute_id,status,hits}, canonical_export_sha256; builder IDs can differ from live IDs. Exact visibility is not natural ranking. Existing native generation receipts have no reviewed metadata.
Tests below authored receipt fixtures + real supervisor/fake worker, no native import/embedding/model; source/basic backend fixture omitted/unverified. Existing backend fixtures SQLite inventory 1 row/2cols, raw export intentionally fake, known source SHA, temporary operator-only references. Test patched WORKER/_verify_upstream, no real upstream model. Wrong artifacts fail before child. Planned registered checks auto-ontology-question-tests/source-query-tests/research-ops-tests, not yet run for current frozen packet. Previous direct targeted tests pass but do not substitute new registered checks.

## apps/factory_lab/auto_ontology_question_reference.py
```python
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
```

## apps/factory_lab/auto_ontology_question_backend.py
```python
"""Operator-bound workspace adapter to the supervised native question process.

Bindings are injected by the server, never learned from browser fields or an
upstream certification flag. Generation and reviewed-import references have
separate evidence requirements; provenance is not a semantic truth certificate.
"""
from copy import deepcopy
from pathlib import Path
import re

from .auto_ontology_question_process import (
    QuestionLimits, access_digest, digest, invoke_question, _file)
from .auto_ontology_bridge import _save


class NativeQuestionBackend:
    def __init__(self, registry, *, resolve, reference_root, output_root,
                 upstream_root, python_executable, operator_config, limits=None):
        if not callable(resolve):
            raise ValueError('Trusted native binding resolver required')
        self.registry = registry
        self.resolve = resolve
        self.reference_root = Path(reference_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.upstream_root = Path(upstream_root).resolve()
        self.python_executable = Path(python_executable).absolute()
        self.operator_config = deepcopy(operator_config)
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

    def run(self, *, context, question, operation_id, current_binding, cancel):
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
        return invoke_question(self.registry, context['source_id'],
            reference_invocation=context['reference_invocation'], question=question,
            binding=context['binding'], access_grant=context['access_grant'],
            current_binding=current_binding, output_root=output,
            upstream_root=self.upstream_root, python_executable=self.python_executable,
            operator_config=config, limits=self.limits, cancel=cancel)

```

## Question process changed segment (rest omitted/unverified)
Immediately after reference path resolve, replacing old inline generation validation:
```python
export = _file(reference / 'native-export.yaml', 8 * 1024 * 1024)
from .auto_ontology_question_reference import validate
provenance = validate(reference, source_id, expected, export, _file)
catalog_ids, name = provenance['catalog_ids'], provenance['database_name']
```
Expected is the existing validated six-field binding: workspace_id/revision/draft_digest/source_sha256/semantic_sha256/access_scope_sha256. Existing process checks trusted callbacks/access grant/current binding, registeredsourceSHA/size; snapshots named database_name.sqlite; creates worker request catalog IDs/name and checkedbinding; no automatic retry; revalidates current binding on return. All surrounding process body omitted from independent review.

## Revision and tests (bodies omitted/unverified)
Prior job005337 both reviewers revise: raw visibility must validate actual attribute IDs/hits and canonical exported descriptions, not merely entry IDs/hash; negative flush counts reject. This revision adds canonical export DB/name/scope and exact table/column description→single column-linked semantic attribute→check attribute ID→onehit metadata ID/dbname/text comparison. Data rows positive, semantic rows nonnegative integer; no natural recall claim. New canonical schema fixture is authored YAML not a native executed model.
Tests now 20 new authored receipt cases: success to fakeworker;18mutations reviewrevision/model/base/plan/pendingflush/skipped/catalog/visibility/count/export/failedstage/duplicatestage/negativecount/attributeID/emptyhits/wronghit/wrongtext/physicaldescription. Some mutate report and recompute all affected hashes to test semantic contents, not just digest failure. Prepare→launch mutation rechecked. All native retrieval/LLM execution unverified.
Test SHA256 4573096efb40b1a5eb6655ac2a2cbdf753c02734d3b482dc07a519fd558c583a
