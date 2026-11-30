# Borrowed common campaign/episode envelopes
Ownpacket/output only. No other source/reviews/secrets/gold/edits/services/provider calls. Scoped coding nativeagent /root/comparison_campaign_impl wrote3files, main registerscheck; fresh independent reviews required. No current realGateway constructed, ledgeropened forwrite, orconfig/publicrestart/cap changed. Existingpublicownerrequired_temperatureNone; newguardREFUSES it. Newpaid scope/owner config0/authorization stillfuture. This code DOES NOT authorize or launch36actualQAepisodes. Source-only pairedschedule verified18/36 lastturn.
One operator-owned NoRetryGateway must serve botharms. EpisodeCampaign and FixedCampaignGateway create NO owner/ledger/credentials or allowance andneverclose/refundowner. Optional native request_handler defaultNone unchanged; trustedservercallback only, strictownerisinstance stillrequired. Intendedfactory wires SAMEcampaign.handle andSAMEowner; arbitrarytrustedcallback correctness notprovedbyconstructor. Frozen0owner ensuresnativeSDKomission andfixedexplicit0 sameforwardedsetting; no claimproviderdeterminism. Per-episodeceilings equal, actualtools/input/usage neednot equal. Counters countadmittedSDKrequests/requestedoutputceilings/incomingpayloadbytes (beforeowneraddsprovider/language), includingfailure/cache. Embeddingbudgetcountstexts inbatch once; ownerlater splitsforactualattempts. Actualcharges/cache/holds separateowner.operation_usage. Lockserializesadmit+ownerhandle, countspersistbeforecall; norefund. BindFIRSTactual32hexdurableoperationID, not64hexrequestkeyderivation. Scopeclose signalsclosingbeforelockdrain/snapshot so late queued denied. Lifecycle released evenerrors. Private folder nooverwrite, mutableyieldedview cannotreplenish internalcounters. Walladmission conservativelyrequires remaining >=ownertimeout*texts; not hardprocesskill orOSsandbox. No nativeSDK/sourcecodecopied.
Full newmodule and exactnativechangedclasses below. ExistingNoRetry/core/serverclosing implementations omitted/unverifiedbyreview; registeredtests coverregressions. comparison-campaign-tests includes new15cases plus existinggateway/sharednative/HTTP; native-comparison-runner-tests and research-ops-tests also registered. Tests use genuineTEMPNoRetryGateway/injectedtransport, notactualprovider/liveledger. Helpersomitted; tempmodels offlinechat+2048embed,configrequired0/settled/$0.000006/30attempts,1s timeout;fixture closesowner. Casescoverbatch cardinality/cache/failurehold/tempconflict/operationchange/constructorlegacydenial/malformedresponse/threaddrain/limits/counterview/scopeerrors. Currentpaidcampaign still56chat53embed remaining, unchanged. Newprivatepairedmeteredfactory+nativeindexing+real36/scorer remainfuture.
Aftergates, optional bounded offline realpinnedSDKboundaryprobe: fixedadapter and actualget_non_reasoning_llm_client viaownedephemeralHTTP NativeOperationGateway ->sameTEMPNoRetryowner->INJECTEDreply. Cleanchildenv/dotenvdisabled/Python socketauditonlyownedloopback,2fixturetransportcalls max64outputs/temp0, noquestions/gold/realcredentials/paidcalls; finallyendpoint+childterminal+ownerclosed. Probe sourceomitted/unverifiedbyreview; coordinatorinspects/runseparately andmustnotclaimfullnativeQA. ProbeSHA256: 7a8a3fa6b896e829902feab92cf6dd560df4589c50da4874dcefa8d0f828f544

## Full module
```python
"""Shared episode envelopes borrowing an existing owner; no new paid allowance.

Counters describe admitted requests and requested output ceilings, including cache
replays and failures. They are neither provider-call counts nor billed tokens.
Wall time is an admission cutoff with a conservative transport-timeout allowance,
not process cancellation or a hard bound on storage and scheduling overhead.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
import threading
import time

from .auto_ontology_bridge import _save
from .extension_gateway import Denied, Response, _json, validate_operation_id
from .shared_server import NoRetryGateway


class EpisodeLimit(Denied):
    """Local terminal refusal without another owner request."""


@dataclass(frozen=True)
class EpisodePolicy:
    chat_calls: int
    chat_output_tokens: int
    embedding_texts: int
    request_bytes: int
    wall_seconds: float

    def __post_init__(self):
        for name in ('chat_calls', 'chat_output_tokens', 'embedding_texts', 'request_bytes'):
            if type(getattr(self, name)) is not int or getattr(self, name) <= 0:
                raise ValueError('Positive integer episode ceilings required')
        if (type(self.wall_seconds) not in (int, float)
                or not math.isfinite(self.wall_seconds) or self.wall_seconds <= 0):
            raise ValueError('Positive finite wall ceiling required')


class EpisodeCampaign:
    def __init__(self, owner, output_root, policy, chat_max_tokens):
        if not isinstance(owner, NoRetryGateway):
            raise ValueError('Existing owned NoRetryGateway required')
        if owner.config.required_temperature != 0:
            raise ValueError('Frozen temperature zero required')
        chat = [m for m in owner.config.models if m.kind == 'chat']
        embed = [m for m in owner.config.models if m.kind == 'embedding']
        if len(chat) != 1 or len(embed) != 1 or len(owner.config.models) != 2:
            raise ValueError('Exactly one chat and embedding model required')
        if (type(chat_max_tokens) is not int or not 0 < chat_max_tokens <= chat[0].max_output_tokens
                or not isinstance(policy, EpisodePolicy)):
            raise ValueError('Explicit bounded chat maximum and episode policy required')
        self.owner, self.policy = owner, policy
        self.chat, self.embedding, self.chat_max_tokens = chat[0], embed[0], chat_max_tokens
        self.output_root = Path(output_root).resolve()
        self._lifecycle = threading.Lock()
        self._lock = threading.Lock()
        self._active = None

    @contextmanager
    def scope(self, request_key, engine):
        if not isinstance(request_key, str) or not re.fullmatch('[a-f0-9]{64}', request_key):
            raise ValueError('64 lowercase hexadecimal request key required')
        if engine not in ('fixed', 'auto-ontology'):
            raise ValueError('Unsupported engine')
        with self._lifecycle:
            if self._active is not None:
                raise EpisodeLimit('Episode already active')
            folder = self.output_root / request_key / engine
            folder.mkdir(parents=True, mode=0o700, exist_ok=False)
            folder.parent.chmod(0o700)
            state = {'format': 'comparison-episode-1', 'request_key': request_key,
                     'engine': engine, 'status': 'started', 'operation_id': None,
                     'policy': asdict(self.policy), 'chat_max_tokens': self.chat_max_tokens,
                     'counter_scope': 'admitted_requests_not_provider_calls_or_billed_tokens',
                     'request_bytes_scope': 'serialized_incoming_payload_before_owner_routing_or_language_additions',
                     'chat_output_tokens_scope': 'sum_of_requested_output_token_ceilings_not_billed_tokens',
                     'wall_scope': 'admission_cutoff_with_per_text_transport_timeout_allowance_not_process_kill',
                     'requests': 0, 'chat_calls': 0, 'chat_output_tokens': 0,
                     'embedding_texts': 0, 'request_bytes': 0, 'error_classes': []}
            _save(folder / 'started.json', state)
            public = json.loads(_json(state))
            active = {'state': state, 'public': public, 'folder': folder,
                      'started': time.monotonic(), 'closing': threading.Event()}
            self._active = active
        try:
            yield public
        except BaseException as exc:
            state.update(status='failed', error_class=type(exc).__name__)
            raise
        finally:
            active['closing'].set()  # deny queued traffic before draining
            with self._lock:
                if state['status'] == 'started':
                    state['status'] = 'closed'
                state['elapsed_seconds'] = time.monotonic() - active['started']
                try:
                    if state['operation_id'] is not None:
                        state['owner_usage'] = self.owner.operation_usage(state['operation_id'])
                    state['usage_snapshot'] = 'after_episode_closed_and_inflight_drained'
                except BaseException as exc:
                    state.update(status='failed', snapshot_error_class=type(exc).__name__)
                    raise
                finally:
                    try:
                        public.clear()
                        public.update(json.loads(_json(state)))
                        _save(folder / 'state.json', state)
                    finally:
                        with self._lifecycle:
                            self._active = None

    def _publish(self, active):
        # External edits of the yielded view never replenish internal counters.
        active['public'].clear()
        active['public'].update(json.loads(_json(active['state'])))
        _save(active['folder'] / 'state.json', active['state'])

    def handle(self, route, payload, *, operation_id):
        active = self._active
        if active is None:
            raise EpisodeLimit('No active episode')
        with self._lock:
            if self._active is not active or active['closing'].is_set():
                raise EpisodeLimit('Episode closing')
            state = active['state']
            try:
                validate_operation_id(operation_id)
                if operation_id is None:
                    raise EpisodeLimit('Durable operation identifier required')
                if state['operation_id'] not in (None, operation_id):
                    raise EpisodeLimit('Episode operation differs')
                # Bind even a denied first request to its durable workspace operation.
                state['operation_id'] = operation_id
                if time.monotonic() - active['started'] >= self.policy.wall_seconds:
                    raise EpisodeLimit('Episode wall ceiling reached')
                if type(payload) is not dict:
                    raise EpisodeLimit('JSON object required')
                raw = _json(payload).encode()
                if len(raw) > self.owner.config.max_request_bytes:
                    raise EpisodeLimit('Serialized request exceeds owner boundary')
                texts = output = chats = 0
                if route == '/v1/chat/completions':
                    self.owner._prepare(route, payload)
                    output = payload.get('max_completion_tokens', payload.get('max_tokens'))
                    if output > self.chat_max_tokens:
                        raise EpisodeLimit('Chat output ceiling exceeded')
                    chats = 1
                elif route == '/v1/embeddings':
                    inputs = payload.get('input')
                    inputs = [inputs] if isinstance(inputs, str) else inputs
                    if (not isinstance(inputs, list) or not 1 <= len(inputs) <= 32
                            or any(not isinstance(s, str) or not s for s in inputs)):
                        raise EpisodeLimit('Bounded embedding texts required')
                    texts = len(inputs)
                    for text in inputs:
                        self.owner._prepare(route, payload | {'input': [text]})
                else:
                    raise EpisodeLimit('Unsupported route')
                allowance = self.owner.config.timeout_seconds * max(1, texts)
                if time.monotonic() - active['started'] + allowance > self.policy.wall_seconds:
                    raise EpisodeLimit('Insufficient episode transport-time allowance')
                increments = {'chat_calls': chats, 'chat_output_tokens': output,
                              'embedding_texts': texts, 'request_bytes': len(raw)}
                if any(state[k] + n > getattr(self.policy, k) for k, n in increments.items()):
                    raise EpisodeLimit('Episode request ceiling reached')
                for key, increment in increments.items():
                    state[key] += increment
                state['requests'] += 1
                self._publish(active)  # counters retained before failures or cache uses
                return self.owner.handle(route, payload, operation_id=operation_id)
            except BaseException as exc:
                state['error_classes'].append(type(exc).__name__)
                raise
            finally:
                self._publish(active)


class FixedCampaignGateway:
    """Fixed workflow adapter using the same guard and owner as the native arm."""
    def __init__(self, campaign):
        if not isinstance(campaign, EpisodeCampaign):
            raise ValueError('Shared EpisodeCampaign required')
        self.campaign = campaign
        self.config = {'model': campaign.chat.actual_id, 'provider': campaign.chat.provider,
                       'max_tokens': campaign.chat_max_tokens}

    def call_with_receipt(self, rid, messages):
        return self.call(rid, messages, include_receipt=True)

    def call(self, rid, messages, *, include_receipt=False):
        if (not isinstance(messages, list) or not messages or any(
                not isinstance(m, dict) or not isinstance(m.get('content'), str)
                for m in messages)):
            raise ValueError('Text-only messages required')
        payload = {'model': self.campaign.chat.alias, 'messages': messages,
                   'temperature': 0, 'max_tokens': self.campaign.chat_max_tokens, 'stream': False}
        response = self.campaign.handle('/v1/chat/completions', payload, operation_id=rid)
        if not isinstance(response, Response) or response.status != 200:
            raise RuntimeError('Chat response failed; no retry')
        try:
            body = json.loads(response.body)
            choice = body['choices'][0]
            message = choice['message']
            if choice.get('finish_reason') == 'length' or not isinstance(message.get('content'), str):
                raise ValueError('Truncated or nontext chat response')
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            raise RuntimeError('Malformed or truncated chat response; no retry') from None
        result = dict(message)
        if include_receipt:
            def reported(name):
                value = body.get(name)
                return value if isinstance(value, str) and len(value) <= 200 else None
            result['receipt'] = {'requested_model': self.config['model'],
                'requested_provider': self.config['provider'], 'returned_model': reported('model'),
                'returned_provider': reported('provider'), 'generation_id': reported('id'),
                'owner_usage': self.campaign.owner.operation_usage(rid)}
        return result

```

## Exact changed native classes (open/close unchanged except _Borrowed(self.gateway,self.request_handler))
```python
class _Borrowed:
    def __init__(self, gateway, request_handler=None):
        self.gateway = gateway
        self.config = gateway.config
        self._secret = gateway._secret  # inspected only by dummy-token validation
        self.lock = threading.Lock()
        self.closed = threading.Event()
        self.request_handler = request_handler

    def handle(self, route, payload, *, operation_id):
        with self.lock:
            if self.closed.is_set():
                raise Denied('operation endpoint closed')
            handler = self.request_handler or self.gateway.handle
            return handler(route, payload, operation_id=operation_id)

    def close(self):
        # Signal before waiting: queued handlers cannot become admitted work
        # while the already-admitted request drains under the lock.
        self.closed.set()
        with self.lock:
            pass


class NativeOperationGateway:
    def __init__(self, gateway, output_root, *, request_handler=None):
        from .shared_server import NoRetryGateway
        if not isinstance(gateway, NoRetryGateway):
            raise ValueError('Existing owned no-retry native gateway required')
        self.gateway = gateway
        self.output_root = Path(output_root).resolve()
        # Trusted operator injection only; never selected by HTTP payloads.
        if request_handler is not None and not callable(request_handler):
            raise ValueError('Trusted request handler must be callable')
        self.request_handler = request_handler


```

## Supplied core tests (other cases/helpers omitted)
```python
def test_both_adapters_share_owner_and_frozen_model(owner, tmp_path):
    guard = campaign(owner, tmp_path)
    fixed = FixedCampaignGateway(guard)
    native = NativeOperationGateway(owner, tmp_path/'native', request_handler=guard.handle)
    assert native.gateway is guard.owner is owner
    assert fixed.config == {'model': 'offline/chat', 'provider': 'offline', 'max_tokens': 10}
    with guard.scope(KEY, 'fixed') as usage:
        result = fixed.call_with_receipt(OP, chat()['messages'])
        assert result['receipt']['owner_usage']['attempts'] == 1
        assert result['receipt']['returned_model'] == 'offline/chat'
        assert usage['requests'] == 1
    with guard.scope(KEY, 'auto-ontology'):
        with native.open('c'*32) as config:
            url = urlsplit(config['endpoint'])
            conn = HTTPConnection(url.hostname, url.port, timeout=3)
            conn.request('POST', CHAT, json.dumps(chat()),
                {'Content-Type': 'application/json', 'Authorization': 'Bearer '+config['token']})
            reply = conn.getresponse()
            assert reply.status == 200
            reply.read(); conn.close()
    assert len(owner.sent) == 2  # native original omits temperature, wire remains frozen0
    assert all(p['temperature'] == 0 and p['model'] == 'offline/chat' for _, p in owner.sent)
    assert state(tmp_path, engine='auto-ontology')['owner_usage']['attempts'] == 1
    assert owner.readiness()['ready']


def test_limits_include_cache_and_mutable_view_cannot_reset(owner, tmp_path):
    guard = campaign(owner, tmp_path, chat_calls=2, chat_output_tokens=20)
    with pytest.raises(EpisodeLimit):
        guard.handle(CHAT, chat(), operation_id=OP)
    with guard.scope(KEY, 'fixed') as usage:
        usage['policy']['chat_calls'] = -100
        usage['error_classes'].append('external edit')
        guard.handle(CHAT, chat(), operation_id=OP)
        usage['chat_calls'] = -100
        guard.handle(CHAT, chat(), operation_id=OP)
        with pytest.raises(EpisodeLimit):
            guard.handle(CHAT, chat(), operation_id=OP)
    result = state(tmp_path)
    assert (result['requests'], result['chat_calls'], result['chat_output_tokens']) == (2, 2, 20)
    assert len(owner.sent) == result['owner_usage']['attempts'] == 1
    assert len(result['owner_usage']['cache_uses']) == 1
    assert result['error_classes'] == ['EpisodeLimit']
    assert result['request_bytes'] == 2*len(_json(chat()).encode())
    with pytest.raises(EpisodeLimit):
        guard.handle(CHAT, chat(), operation_id=OP)
    with pytest.raises(FileExistsError):
        with guard.scope(KEY, 'fixed'): pass



```
