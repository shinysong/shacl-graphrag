# Reviewed native import path
Independent methods/implementation review: supplied packet only, own output, no source edits/otherreviews/secrets/gold, no paidcalls. Full goal incomplete. Prior pure reviewedprojection was progress. This step adds operator-only reviewedmode to EXISTING bridge/supervisor and nativevisibility helper, no public/server activation. No native catalog/model/embedding/search executed yet.

Omitted unchanged bridge contract: clean explicit loopbackPG+meteredgateway env, no inheritedkeys/proxy/dotenv/HOME/PYTHONPATH. _verify_upstream trackedclean ee42eff638ebd136c1c4fe4ab290785f912bb4bc Apache2; moduleimportpathchecked. Registry immutable sourcebytes verified, max16MiB/table12/column40, cooperative30s metadata preflight; semanticmode additionally profiles1000rows/cell8192. Owned0400snapshot; nativeget_connectors1/no savedconnections; Python socketaudit notOSsandbox. Stagewrapper persistsresult/errorclass/elapsed/private logs, childfails ifanystagefailed; nativeexport scopedtoexactdbname. Perfileoutputbound, noaggregate diskquota. Old catalog/semantic path unaffected except newmode whitelist; regressionchecksrequired. Newreviewedmode3GiB AS cap. Source diff added/removed executable lines below, unchangedcontext omitted and unverified (fullcurrentfile SHA included).

New invoke_reviewed restores trusted savedrow viaexisting DatabaseWorkspaceAdapter thenpriorpurebuilder; prebuildfailures propagate, caller mustretain durablefailure. _invoke reviewed verifies model/base/sourcehashes+dbname+currentreviewcallback; preservesbase/model/plan, versionedfilename; nocompilestage. Newsupervisorcommunicate .2s pollsinputonce/cancel/currentreview/deadline; killownedgroup, finalrecheck, noretry. Caller owns sourcegrant/budget/callback, never browserrow or nativecertification. Importmaycommitbefore embedding/cancel failure: preservepartialorphanversion, norollbackclaim.

Pinned native API contract: import_model(yaml_text,replace=True,embed=True) -> database_ids,pending_embed,embeddings. OfficialDAL matchesimported_id/liveid; new projectionIDs disjoint. NativeModelDatabase=id,dialect,schemas; ModelSchema=id,name,database_name,tables; importer derivesDBnamefromfirstschema.database_name. Newworkerrefusesexistingversionname, calls import_model(replace=False,embed=True), requires flush skippedFalse/equalpendingcount/data_rows>0/exactly1DB. Then officialscopedcanonicalexport and newverify. Retriever.query(text,top_k,vdb_kwargs={'where':dict}) returns text/metadata.id/liveID/database_name/_distance; PostgresVDB filterformatdict. Exact ID+dbnamequery testsvisibility andtext, NOT naturalquestionrecall. Native transient localretries exist; caller mustuseexistingNoRetryGateway to prevent paidretries. No gatewaystarted ornewpaidpermission, peroperationusage attributionpending.

Tests bodies omitted/unverified, SHAincluded:6newcases actualregistry/parent/Popen fakeworker/stubpin; success,3cancel/version/timeout,prelaunchstale, optionalactualinstalledschema+fakeRetriever/socketdeny verifying success and empty/wrongID/wrongtext. No real nativeDB/embedding/model. Existing actualnativeSQL/schema probes separate. Checks auto-ontology-question-tests(appendedfile),source-query-tests,research-ops-tests. Originalcode/results/ledgers retained. Only reviewedphysicalfieldmeanings supported; semantic relations/calculations excluded explicitly, not autoapproved. No resource/quality claims.

Bridge current SHA256 a3e6a6e208352a5ae47306269f6eebd42804ab113878a20173f9199470f1b1dc
```diff
@@ -61,8 +61,8 @@ def _endpoint(value):
-    if mode not in ('catalog', 'semantic'):
-        raise AutoOntologyError('Choose catalog or semantic mode')
+    if mode not in ('catalog', 'semantic', 'reviewed'):
+        raise AutoOntologyError('Choose catalog, semantic or reviewed mode')
@@ -81,7 +81,7 @@ def child_environment(config, mode):
-    if mode == 'semantic':
+    if mode in ('semantic', 'reviewed'):
@@ -107,7 +107,8 @@ def _verify_upstream(root):
-           operator_config, mode='catalog', limits=None):
+           operator_config, mode='catalog', limits=None, reviewed_model=None,
+           current_review=None, cancel=None):
@@ -132,6 +133,29 @@ def _invoke(registry, source_id, *, output_root, upstream_root, python_executabl
+    review_binding = None
+    if mode == 'reviewed':
+        if not isinstance(reviewed_model, dict) or set(reviewed_model) != {'model_yaml', 'receipt', 'base_export'}:
+            raise AutoOntologyError('A built reviewed model is required')
+        plan = reviewed_model['receipt']
+        model = reviewed_model['model_yaml']
+        if (plan.get('format') != 'native-reviewed-model-plan-1' or
+                plan.get('status') != 'built_not_imported_or_embedded' or
+                not isinstance(model, bytes) or _hash(model) != plan.get('model_sha256') or
+                not isinstance(reviewed_model['base_export'], bytes) or
+                _hash(reviewed_model['base_export']) != plan.get('base_semantic_sha256') or
+                _hash(data) != plan.get('source_sha256') or
+                not isinstance(plan.get('database_name'), str) or
+                len(plan['database_name']) != 32 or
+                any(c not in '0123456789abcdef' for c in plan['database_name'])):
+            raise AutoOntologyError('Reviewed model source or version mismatch')
+        review_binding = {k: plan[k] for k in ('workspace_id', 'revision', 'draft_digest', 'source_sha256')}
+        if not callable(current_review) or cancel is not None and not callable(cancel):
+            raise AutoOntologyError('Trusted current review and optional cancellation callbacks required')
+        if current_review() != review_binding or cancel is not None and cancel():
+            raise AutoOntologyError('Reviewed model is stale or cancelled before launch')
+    elif reviewed_model is not None or current_review is not None or cancel is not None:
+        raise AutoOntologyError('Review lifecycle inputs require reviewed mode')
@@ -181,7 +205,9 @@ def _invoke(registry, source_id, *, output_root, upstream_root, python_executabl
-               'input_scope': 'complete_source_metadata_only' if mode == 'catalog' else 'complete_small_source_semantic',
+               'input_scope': {'catalog': 'complete_source_metadata_only',
+                               'semantic': 'complete_small_source_semantic',
+                               'reviewed': 'complete_source_reviewed_fields_only'}[mode],
@@ -208,8 +234,20 @@ def _invoke(registry, source_id, *, output_root, upstream_root, python_executabl
+    if mode == 'reviewed':
+        receipt.update(format='auto-ontology-reviewed-invocation-1', review_binding=review_binding,
+            model_sha256=plan['model_sha256'], semantic_status='not_imported',
+            upstream_profiling={'status': 'not_requested', 'actual_rows_observed': None},
+            limitations=receipt['limitations'] + [
+                'Only reviewed field descriptions and source-declared supported keys are imported.',
+                'No semantic compilation or new business approval occurs.',
+                'Targeted attribute retrieval verifies index visibility, not natural question recall.'])
+        (folder / 'reviewed-model.yaml').write_bytes(model)
+        (folder / 'base-native-export.yaml').write_bytes(reviewed_model['base_export'])
+        _save(folder / 'reviewed-plan.json', plan)
-    snapshot = folder / (invocation_id + '.sqlite')
+    snapshot_name = plan['database_name'] if mode == 'reviewed' else invocation_id
+    snapshot = folder / (snapshot_name + '.sqlite')
@@ -223,8 +261,33 @@ def _invoke(registry, source_id, *, output_root, upstream_root, python_executabl
-                process.communicate(json.dumps(request).encode(), timeout=limits.timeout_seconds)
-                terminal = 'returned_requires_review' if process.returncode == 0 else 'failed'
+                if mode == 'reviewed':
+                    started = time.monotonic()
+                    payload = json.dumps(request).encode()
+                    while True:
+                        try:
+                            process.communicate(payload, timeout=min(0.2, limits.timeout_seconds))
+                            terminal = 'returned_requires_review' if process.returncode == 0 else 'failed'
+                            break
+                        except subprocess.TimeoutExpired:
+                            payload = None
+                            if cancel is not None and cancel():
+                                terminal = 'cancelled'
+                            elif current_review() != review_binding:
+                                terminal = 'review_changed'
+                            elif time.monotonic() - started >= limits.timeout_seconds:
+                                terminal = 'timed_out'
+                            else:
+                                continue
+                            os.killpg(process.pid, signal.SIGKILL)
+                            process.communicate()
+                            break
+                    if terminal == 'returned_requires_review':
+                        if cancel is not None and cancel(): terminal = 'cancelled'
+                        elif current_review() != review_binding: terminal = 'review_changed'
+                else:
+                    process.communicate(json.dumps(request).encode(), timeout=limits.timeout_seconds)
+                    terminal = 'returned_requires_review' if process.returncode == 0 else 'failed'
@@ -262,7 +325,8 @@ def invoke(registry, source_id, **kwargs):
-                                   'semantic': 'complete_small_source_semantic'}.get(kwargs.get('mode', 'catalog')),
+                                   'semantic': 'complete_small_source_semantic',
+                                   'reviewed': 'complete_source_reviewed_fields_only'}.get(kwargs.get('mode', 'catalog')),
@@ -270,6 +334,21 @@ def invoke(registry, source_id, **kwargs):
+def invoke_reviewed(registry, row, native_export, **kwargs):
+    """Restore a trusted saved row and build before the shared supervised bridge.
+    Caller owns source access, current-review callback and metered gateway budget.
+    Never accept the row or operator configuration directly from an HTTP request.
+    """
+    from .workspace_database_adapter import DatabaseWorkspaceAdapter
+    from .auto_ontology_reviewed_model import build
+    restored = DatabaseWorkspaceAdapter(registry).restore(row['draft'])
+    built = build({**row, 'draft': restored}, native_export,
+                  reference_source_sha256=restored['database']['snapshot_sha256'])
+    return invoke(registry, restored['database']['source_id'],
+                  mode='reviewed', reviewed_model={**built, 'base_export': native_export}, **kwargs)
@@ -303,8 +382,11 @@ def _worker(request):
+    if request['mode'] == 'reviewed':
+        resource.setrlimit(resource.RLIMIT_AS, (3 * 1024 ** 3,) * 2)
+        _verify_upstream(Path(request['upstream_root']))
-    if request['mode'] == 'semantic':
+    if request['mode'] in ('semantic', 'reviewed'):
@@ -349,7 +431,7 @@ def _worker(request):
-        else:
+        elif request['mode'] == 'semantic':
@@ -357,6 +439,29 @@ def _worker(request):
+        else:
+            from auto_ontology.server.model_interchange.service import import_model
+            def import_reviewed():
+                from sqlalchemy import select
+                from auto_ontology.dal import model_interchange as dal
+                plan = json.loads((folder / 'reviewed-plan.json').read_text())
+                raw = (folder / 'reviewed-model.yaml').read_bytes()
+                if _hash(raw) != plan['model_sha256'] or connector.database_name != plan['database_name']:
+                    raise AutoOntologyError('Reviewed input changed before native import')
+                catalog = dal.s.catalog_database
+                if dal.store().query_read(select(catalog.c.id).where(catalog.c.name == connector.database_name)):
+                    raise AutoOntologyError('Reviewed native version already exists; inspect before another attempt')
+                result = import_model(raw.decode(), replace=False, embed=True)
+                flushed = result.get('embeddings', {})
+                pending = result.get('pending_embed', {})
+                if (flushed.get('skipped') is not False or
+                        any(type(flushed.get(k)) is not int or flushed[k] != pending.get(k)
+                            for k in ('data_rows', 'semantic_rows')) or
+                        not flushed.get('data_rows') or len(result.get('database_ids', [])) != 1):
+                    raise AutoOntologyError('Native reviewed import embedding flush was not confirmed')
+                receipt['semantic_status'] = 'imported_embedding_flush_reported'
+                return result
+            stage('official_reviewed_model_import', import_reviewed)
@@ -377,6 +482,10 @@ def _worker(request):
+        if request['mode'] == 'reviewed' and all(s['status'] == 'returned' for s in receipt['stages']):
+            sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
+            from apps.factory_lab.auto_ontology_reviewed_visibility import verify
+            stage('official_reviewed_attribute_visibility', lambda: verify(folder))
```

Visibility SHA256 5a4e7d7ad4451c310ff49b7374bd1cdfac2192527955f549371534eb76566181
```python
"""Worker-only official native retrieval visibility check, not recall scoring."""
import json
from pathlib import Path


def verify(folder):
    import yaml
    from auto_ontology.server.model_interchange.schemas import AutoOntologyModelDocument
    from auto_ontology.utils.retriever import get_semantic_objects_retriever, close_retrievers
    from .auto_ontology_bridge import _save, _hash

    folder = Path(folder)
    plan = json.loads((folder / 'reviewed-plan.json').read_text())
    exported = (folder / 'native-export.yaml').read_bytes()
    document = AutoOntologyModelDocument.model_validate(yaml.safe_load(exported))
    if (len(document.data_layer.databases) != 1 or
            len(document.data_layer.databases[0].schemas) != 1 or
            document.data_layer.databases[0].schemas[0].database_name != plan['database_name']):
        raise ValueError('Native reviewed export scope differs')
    schema = document.data_layer.databases[0].schemas[0]
    columns = {(t.name, c.name): c for t in schema.tables for c in t.columns}
    attributes = {}
    for term in document.semantic_layer.terms:
        for attribute in term.columns_attributes:
            attributes.setdefault(attribute.column_id, []).append(attribute)
    checks = []
    receipt = {'scope': 'targeted_attribute_id_visibility_not_natural_question_recall',
               'status': 'running', 'canonical_export_sha256': _hash(exported),
               'checks': checks}
    path = folder / 'reviewed-visibility.json'
    _save(path, receipt)
    try:
        retriever = get_semantic_objects_retriever()
        if retriever.vdb.metadata_filter_format != 'dict':
            raise ValueError('Reviewed visibility requires the native pgvector dict filter')
        for field in plan['projected_field_descriptions']:
            column = columns.get((field['table'], field['column']))
            text = field['interpretation']
            if column is None or column.description != text:
                raise ValueError('Reviewed physical description was not retained in native export')
            matches = [a for a in attributes.get(column.id, []) if a.description == text]
            if len(matches) != 1:
                raise ValueError('Reviewed semantic description was not retained unambiguously')
            attribute = matches[0]
            check = {'entry_id': field['entry_id'], 'attribute_id': attribute.id, 'status': 'started'}
            checks.append(check)
            _save(path, receipt)
            # Native API and genuine embeddings are used. Restrict to the exact
            # new attribute to test index visibility rather than ranking quality.
            hits = retriever.query(text, top_k=1, vdb_kwargs={'where': {
                'database_name': plan['database_name'], 'id': attribute.id}})
            check['hits'] = hits
            _save(path, receipt)
            if (len(hits) != 1 or str(hits[0]['metadata'].get('id')) != attribute.id or
                    hits[0]['metadata'].get('database_name') != plan['database_name'] or
                    ' '.join(text.split()) not in ' '.join(hits[0]['text'].split())):
                raise ValueError('Reviewed attribute is not visible with its expected text')
            check['status'] = 'verified'
        receipt['status'] = 'verified'
        _save(path, receipt)
        return {'status': 'verified', 'checked_fields': len(checks), 'scope': receipt['scope'],
                'sha256': _hash(path.read_bytes()), 'canonical_export_sha256': _hash(exported)}
    except Exception as exc:
        receipt.update(status='failed', error_class=type(exc).__name__)
        _save(path, receipt)
        raise
    finally:
        close_retrievers()

```

Test file SHA256 cea9b0d8d94e60036c0f3b500529c38fb9a13198a215f3f5bf40c45e26ecc465 (test body omitted).
