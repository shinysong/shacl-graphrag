# Native operation gateway accounting and borrowed endpoint
Read own packet/write own output only; no source edits, otherreviews,gold,secrets,paidcalls. Fullgoal incomplete; no runtimechange/nativeQA. Upstream unchanged ee42eff638ebd136c1c4fe4ab290785f912bb4bc Apache2.
Existing Gateway owns lifetime exclusive campaign flock for carryforward; immutable config+attempts+completions and nonrefunded/settled accounting (successful cost-known settle, failed/unknown retain holds). NoRetryGateway caches successful requests before HTTP replies; persistentstop after any failed paid request; embeddings batch splits up to32 singletext core calls. Gateway transport operator-injected exactlyone bounded request, no retries/redirects, mayhaveDNSbounding caveat. Shared live server owns this campaign; no second Gateway or resets permitted. This change borrows existingownedNoRetryGateway, adds operation-bound ephemeral IPv4loopback endpoints with freshdummybearer. Never realcredentialtochild. No newallowance.
New tables appendonly attempt_operations(attempt PK/FK,operation) recorded SAME reservation transaction BEFOREtransport, operation_cache_uses(id,operation,digest,responsehash,observed). Existing history unmodified/unattributed; gateway initialization createsnewtables/triggers withoutrewritingoldconfig. Explicit operation_id optionalserver argument32hex; browserpayload cannot addproperty throughallowedsettings. HTTP create_server operator-injects fixedoperation_id; unchanged default uses oldsignature forcompatibility. Peroperationusage sums only linkedattempts usingexactexistingaccounting, cacheuses separatezero-new-providercharge, unresolvedcostholds retained. Cache reused provider tokenusage notcountedasnewtokens. Usage snapshot is mutable ledger observation not immutableproof/offlineefficacy. Costs in nanodollars, notaccountbalance.
Borrowed endpoint facade serializes peroperationcalls and drains oneinflighttransport onclose; queuedhandlers rejectafterclosed. Owner NoRetryGateway globalreplaylock stillserializesallprovidercalls. Owner gateway notclosed bylease. OS DNS/transportbounding assumed fromexistingtransport not proved; leaseclose maywaitconfiguredtimeout, doesnotpretendkillproviderrequests. Newoperationfolder exist=False preventssilentdirectreopen; durableWorkspaceService replayexistingoperation beforebackend. Trustedbackend optionaloperation_gateway; absent keepspriorunreconciled path. Context injectsdummyendpoint; afterclose savesprivatequestion-accounting.json, returns numericgateway_costsummary andseparatecost_status toworkspace. Existingworker canonicalexport/version/sourcegrant/currentcallback checks unchanged andomitted. No actualpublicservernativeinjection/engineUI/fullnativeQA yet.
Plannedregisteredchecks auto-ontology-question-tests/shared-workspace-tests/workspace-extension-pytest/research-ops-tests. Directtargetedsmoke checks observed before frozenreview but registeredchecks not yetrunforjob. Newtests bodiesomitted/unverified: atomicattemptoperationlinkvisibleinsidetransport, crossopcachedresponse has0newcalls, failedhold persistentstop acrossop, invalidoprejectbeforecache/provider, actualHTTPscope/noownerclose/noopreuse, batchembedpartialfailure, inflightunresolvedhold, backendfakeworkerzero-attemptcostpropagation. Tests usefakeprovider/synthetic2048zero vectors, not realdenseembedding/nativeQA. Existingfixtures omitted; inspectonlywhatprovided.

## apps/factory_lab/extension_gateway.py differential code (unchanged body omitted/unverified)
```diff
diff --git a/apps/factory_lab/extension_gateway.py b/apps/factory_lab/extension_gateway.py
index 94a347c..d259ca8 100644
--- a/apps/factory_lab/extension_gateway.py
+++ b/apps/factory_lab/extension_gateway.py
@@ -22,2 +22,3 @@ import json
 import math
+import re
 import sqlite3
@@ -33,2 +34,7 @@ class Denied(ValueError):

+def validate_operation_id(value):
+    if value is not None and (not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{32}', value)):
+        raise Denied('invalid operation identifier')
+
+
 def _json(value):
@@ -44,2 +50,6 @@ def ledger_totals(db, mode='fixed'):
     rows = db.execute('SELECT a.reserved,c.status,c.usage,c.error FROM attempts a LEFT JOIN completions c ON c.attempt=a.id').fetchall()
+    return _account_rows(rows, mode)
+
+
+def _account_rows(rows, mode):
     raw = used = reported = held = 0
@@ -192,4 +202,9 @@ class Gateway:
                   status INTEGER, response BLOB, usage TEXT, error TEXT);
+                CREATE TABLE IF NOT EXISTS attempt_operations (
+                  attempt INTEGER PRIMARY KEY REFERENCES attempts(id), operation TEXT NOT NULL);
+                CREATE TABLE IF NOT EXISTS operation_cache_uses (
+                  id INTEGER PRIMARY KEY, operation TEXT NOT NULL, digest TEXT NOT NULL,
+                  response_sha256 TEXT NOT NULL, observed REAL NOT NULL);
             ''')
-            for table in ("configuration", "attempts", "completions"):
+            for table in ("configuration", "attempts", "completions", "attempt_operations", "operation_cache_uses"):
                 for action in ("UPDATE", "DELETE"):
@@ -327,3 +342,4 @@ class Gateway:

-    def handle(self, route: str, payload: dict) -> Response:
+    def handle(self, route: str, payload: dict, *, operation_id=None) -> Response:
+        validate_operation_id(operation_id)
         m, original, wire = self._prepare(route, payload)
@@ -348,2 +364,4 @@ class Gateway:
             attempt = cursor.lastrowid
+            if operation_id is not None:
+                db.execute('INSERT INTO attempt_operations VALUES(?,?)', (attempt, operation_id))
         # Reservation committed with FULL synchronous before any transport invocation.
@@ -399 +417,38 @@ class Gateway:
         return response
+
+    def record_cache_use(self, operation_id, request_digest, response):
+        """A reused response is observed usage, never a new provider charge."""
+        validate_operation_id(operation_id)
+        if operation_id is None:
+            return
+        with self._db() as db:
+            db.execute('INSERT INTO operation_cache_uses(operation,digest,response_sha256,observed) VALUES(?,?,?,?)',
+                (operation_id, request_digest, hashlib.sha256(response.body).hexdigest(), self.clock()))
+
+    def operation_usage(self, operation_id):
+        """Current attributed attempts, including unfinished/failed holds.
+
+        Existing unattributed history remains campaign-wide. Cached response token
+        usage is not added to provider totals. Amounts are nanodollars.
+        """
+        validate_operation_id(operation_id)
+        if operation_id is None:
+            raise Denied('explicit operation identifier required')
+        with self._db() as db:
+            rows = db.execute('''SELECT a.id,a.reserved,a.route,a.model,c.status,c.usage,c.error,c.attempt
+                FROM attempts a JOIN attempt_operations o ON o.attempt=a.id
+                LEFT JOIN completions c ON c.attempt=a.id WHERE o.operation=? ORDER BY a.id''',
+                (operation_id,)).fetchall()
+            cached = db.execute('SELECT digest,response_sha256 FROM operation_cache_uses WHERE operation=? ORDER BY id',
+                                (operation_id,)).fetchall()
+        totals = _account_rows([(r[1], r[4], r[5], r[6]) for r in rows],
+                               self.config.reservation_accounting)
+        return {'format': 'native-operation-usage-1', 'operation_id': operation_id,
+            'scope': 'new_attributed_provider_attempts_and_separate_cache_uses',
+            'accounting': self.config.reservation_accounting, 'units': 'nanodollars',
+            **totals, 'unresolved_attempts': sum(r[7] is None for r in rows),
+            'attempt_ids': [r[0] for r in rows],
+            'provider_attempts': [{'id': r[0], 'route': r[2], 'model': r[3],
+                'status': r[4], 'usage': json.loads(r[5]) if r[5] else None,
+                'error': r[6]} for r in rows],
+            'cache_uses': [{'request_digest': r[0], 'response_sha256': r[1]} for r in cached]}

```

## apps/factory_lab/shared_server.py differential code (unchanged body omitted/unverified)
```diff
diff --git a/apps/factory_lab/shared_server.py b/apps/factory_lab/shared_server.py
index f75a59c..9eaadbf 100644
--- a/apps/factory_lab/shared_server.py
+++ b/apps/factory_lab/shared_server.py
@@ -26,3 +26,3 @@ from .public_runtime import Demo, PublicGateway
 from .shared_access import AccessStore, AccessConfig, AccessError, QuotaExceeded
-from .extension_gateway import Gateway, Denied, ledger_totals
+from .extension_gateway import Gateway, Denied, ledger_totals, validate_operation_id

@@ -87,3 +87,4 @@ class NoRetryGateway(Gateway):

-    def handle(self, route, payload):
+    def handle(self, route, payload, *, operation_id=None):
+        validate_operation_id(operation_id)
         if route == '/v1/chat/completions' and self.description_language == 'ko':
@@ -108,3 +109,3 @@ class NoRetryGateway(Gateway):
             for index, text in enumerate(inputs):
-                response = self.handle(route, payload | {'input': [text]})
+                response = self.handle(route, payload | {'input': [text]}, operation_id=operation_id)
                 body = json.loads(response.body)
@@ -126,2 +127,3 @@ class NoRetryGateway(Gateway):
                     db.execute('UPDATE requests SET hits=hits+1 WHERE digest=?', (digest,))
+                    self.record_cache_use(operation_id, digest, Response(row[1], row[2]))
                     return Response(row[1], row[2])
@@ -133,3 +135,3 @@ class NoRetryGateway(Gateway):
             try:
-                response = super().handle(route, payload)
+                response = super().handle(route, payload, operation_id=operation_id)
                 raw = response.body.replace(self._secret.encode(), b'[REDACTED]')

```

## apps/factory_lab/extension_gateway_http.py differential code (unchanged body omitted/unverified)
```diff
diff --git a/apps/factory_lab/extension_gateway_http.py b/apps/factory_lab/extension_gateway_http.py
index 8a99f28..df189de 100644
--- a/apps/factory_lab/extension_gateway_http.py
+++ b/apps/factory_lab/extension_gateway_http.py
@@ -20,3 +20,3 @@ from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_ope

-from .extension_gateway import Denied, Gateway, Response
+from .extension_gateway import Denied, Gateway, Response, validate_operation_id

@@ -177,3 +177,6 @@ class _Handler(BaseHTTPRequestHandler):
         try:
-            result = self.server.gateway.handle(self.path, payload)
+            if self.server.operation_id is None:
+                result = self.server.gateway.handle(self.path, payload)
+            else:
+                result = self.server.gateway.handle(self.path, payload, operation_id=self.server.operation_id)
         except Denied as exc:
@@ -192,4 +195,5 @@ class _Handler(BaseHTTPRequestHandler):
 def create_server(gateway: Gateway, dummy_token: str, *, concurrency: int = 1,
-                  client_timeout: float = 15) -> ThreadingHTTPServer:
+                  client_timeout: float = 15, operation_id=None) -> ThreadingHTTPServer:
     """Bind an ephemeral IPv4 loopback port; caller owns serve/shutdown lifecycle."""
+    validate_operation_id(operation_id)
     if (not isinstance(dummy_token, str) or len(dummy_token) < 16
@@ -204,2 +208,3 @@ def create_server(gateway: Gateway, dummy_token: str, *, concurrency: int = 1,
     server.gateway = gateway
+    server.operation_id = operation_id
     server.dummy_token = dummy_token

```

## apps/factory_lab/native_operation_gateway.py complete
```python
"""A local operation endpoint borrowing an already-owned native campaign.

No provider credential, ledger, campaign lock or budget is created. The owner
must supply an authorized NoRetryGateway. No service starts at module import.
"""
from contextlib import contextmanager
from pathlib import Path
import secrets
import threading

from .auto_ontology_bridge import _save
from .extension_gateway import Denied, validate_operation_id
from .extension_gateway_http import create_server


class _Borrowed:
    def __init__(self, gateway):
        self.gateway = gateway
        self.config = gateway.config
        self._secret = gateway._secret  # inspected only by dummy-token validation
        self.lock = threading.Lock()
        self.closed = threading.Event()

    def handle(self, route, payload, *, operation_id):
        with self.lock:
            if self.closed.is_set():
                raise Denied('operation endpoint closed')
            return self.gateway.handle(route, payload, operation_id=operation_id)

    def close(self):
        # Signal before waiting: queued handlers cannot become admitted work
        # while the already-admitted request drains under the lock.
        self.closed.set()
        with self.lock:
            pass


class NativeOperationGateway:
    def __init__(self, gateway, output_root):
        from .shared_server import NoRetryGateway
        if not isinstance(gateway, NoRetryGateway):
            raise ValueError('Existing owned no-retry native gateway required')
        self.gateway = gateway
        self.output_root = Path(output_root).resolve()

    @contextmanager
    def open(self, operation_id):
        validate_operation_id(operation_id)
        if operation_id is None:
            raise ValueError('Durable operation identifier required')
        self.output_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        folder = self.output_root / operation_id
        folder.mkdir(mode=0o700, exist_ok=False)
        path = folder / 'gateway-state.json'
        state = {'format': 'native-operation-gateway-1', 'operation_id': operation_id,
                 'status': 'starting', 'retry': 'none',
                 'scope': 'borrow_existing_campaign_no_new_allowance'}
        _save(path, state)
        borrowed = _Borrowed(self.gateway)
        server = thread = None
        try:
            chat = [m.alias for m in self.gateway.config.models if m.kind == 'chat']
            embeddings = [m.alias for m in self.gateway.config.models if m.kind == 'embedding']
            if len(chat) != 1 or len(embeddings) != 1:
                raise ValueError('Exactly one configured native chat and embedding alias required')
            token = secrets.token_hex(32)
            server = create_server(borrowed, token, operation_id=operation_id)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            state['status'] = 'running'
            _save(path, state)
            yield {'endpoint': f'http://127.0.0.1:{server.server_port}/v1', 'token': token,
                   'chat_model': chat[0], 'embedding_model': embeddings[0]}
            state['status'] = 'closed'
        except BaseException as exc:
            state.update(status='failed', error_class=type(exc).__name__)
            raise
        finally:
            borrowed.close()
            if server is not None:
                if thread is not None and thread.is_alive():
                    server.shutdown()
                    thread.join(timeout=5)
                server.server_close()
            state['usage'] = self.gateway.operation_usage(operation_id)
            state['usage_snapshot'] = 'after_endpoint_closed_and_inflight_drained'
            _save(path, state)

    def receipt(self, operation_id):
        import json
        validate_operation_id(operation_id)
        if operation_id is None:
            raise ValueError('Durable operation identifier required')
        return json.loads((self.output_root / operation_id / 'gateway-state.json').read_text())
```

## NativeQuestionBackend.run complete (prepare unchanged/omitted)
Constructor additionally acceptsoperation_gateway=None, stores self.operation_gateway.
```python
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
                operator_config=config, limits=self.limits, cancel=cancel)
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

```

## Workspace resultprojection changed segment
```python
        trace['native_attempt'] = {key: deepcopy(receipt.get(key)) for key in (
            'invocation_id', 'status', 'returncode', 'outputs', 'cost_status', 'gateway_cost')}
        trace['cost_status'] = receipt.get('cost_status', 'unreconciled_gateway_ledger_required')
        if store.cancel_requested(operation['id']):
            raise ExecutionCancelled('Native question cancelled')
        check_cancel(cancel)
        if current_binding() != frozen:
            raise ValueError('Native question binding changed during execution')

```
Remaininghandler unchanged: exactbinding/currentversion validation, durablefinish/public trace, rawcontext/credentials excluded, executionfailurepreserved. Not independently reviewed here.

Prior6adf28 methodsREVISE: closureflag was set afterwaitinglock; queuedhandlers could spendbeforeclose. Freshrevision sets threading.Event BEFOREwaitinglock, handlerchecks itinsideadmissionlock; alreadyadmittedrequestdrains. New deterministicconcurrencyfixture blocksfirsttransport, queuessecond, callsclose, waitsclosedEvent before releasingfirst; queuedsecondmustDenied and1attempttotal. Bodiesomitted/unverified. ImplementationpriorREADY warned failurecostvisibility/privatepaths/distinctartifactroots andtransportassumptions; retainwarnings, nooverride.
TestSHA tests/test_shared_native_gateway.py d471162f32075b20c5cf22e2d9f1f59dcbe1a67d56b45b482966a4eac815e76e
TestSHA tests/test_auto_ontology_question_backend.py 404eddc66409b3f97342530e2afaa7ef14f3a2a2296def942550ca4be26ac3cf
