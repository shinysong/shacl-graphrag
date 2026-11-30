"""Temporary real owner ledgers with injected offline transport only."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from http.client import HTTPConnection
import json
import sqlite3
import threading
import time
from urllib.parse import urlsplit

import pytest

from apps.factory_lab.comparison_campaign import EpisodeCampaign, EpisodeLimit, EpisodePolicy, FixedCampaignGateway
from apps.factory_lab.extension_gateway import Config, Denied, Model, Response, _json
from apps.factory_lab.native_operation_gateway import NativeOperationGateway
from apps.factory_lab.shared_server import NoRetryGateway

CHAT = '/v1/chat/completions'
EMBED = '/v1/embeddings'
OP = 'a'*32
KEY = 'b'*64


def response():
    return Response(200, json.dumps({'model': 'offline/chat', 'provider': 'offline',
        'choices': [{'message': {'role': 'assistant', 'content': 'Authored offline text'},
                     'finish_reason': 'stop'}], 'usage': {'cost': .000000001, 'prompt_tokens': 3,
                                                       'completion_tokens': 2}}).encode())


@pytest.fixture
def owner(tmp_path):
    models = (Model('openai/auto-ontology-chat', 'offline/chat', 'chat', 'offline', 1, 1, 100, 100, 'offline fixture'),
              Model('openai/auto-ontology-embed', 'offline/embed', 'embedding', 'offline', 1, 0, 100, 0, 'offline fixture'))
    config = Config(models, 30, 200, 6000, time.time()+60, 1, 20000, 100000,
                    reservation_accounting='settled', required_temperature=0)
    sent = []
    def transport(route, raw, *args):
        sent.append((route, json.loads(raw)))
        if route == EMBED:
            return Response(200, json.dumps({'data': [{'index': 0, 'embedding': [.1]*2048}],
                                            'usage': {'cost': .000000001}}).encode())
        return response()
    gateway = NoRetryGateway(tmp_path/'owner.sqlite', config, 'offline-private-secret', transport)
    gateway.sent = sent
    yield gateway
    gateway.close()


def campaign(owner, tmp_path, **limits):
    policy = EpisodePolicy(**(dict(chat_calls=3, chat_output_tokens=30,
        embedding_texts=3, request_bytes=10000, wall_seconds=10) | limits))
    return EpisodeCampaign(owner, tmp_path/'episodes', policy, 10)


def chat(**kwargs):
    return dict(model='openai/auto-ontology-chat', messages=[{'role': 'user', 'content': 'offline'}], max_tokens=10, **kwargs)


def state(tmp_path, key=KEY, engine='fixed'):
    return json.loads((tmp_path/'episodes'/key/engine/'state.json').read_text())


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


def test_failed_owner_request_keeps_counters_and_hold(owner, tmp_path):
    owner.transport = lambda *a: Response(503, b'{"error":"offline"}')
    guard = campaign(owner, tmp_path)
    with pytest.raises(Denied):
        with guard.scope(KEY, 'fixed'):
            guard.handle(CHAT, chat(), operation_id=OP)
    result = state(tmp_path)
    assert result['status'] == 'failed' and result['error_class'] == 'Denied'
    assert result['requests'] == 1 and result['chat_output_tokens'] == 10
    assert result['owner_usage']['attempts'] == 1 and result['owner_usage']['held'] == 200
    with guard.scope('c'*64, 'fixed'):
        with pytest.raises(Denied):
            guard.handle(CHAT, chat(), operation_id='d'*32)
    assert state(tmp_path, 'c'*64)['requests'] == 1
    assert state(tmp_path, 'c'*64)['owner_usage']['attempts'] == 0


def test_operation_binding_temperature_and_payload_preservation(owner, tmp_path):
    guard = campaign(owner, tmp_path)
    payload = chat()
    original = json.loads(json.dumps(payload))
    with guard.scope(KEY, 'fixed'):
        for operation in (None, 'bad'):
            with pytest.raises(Denied): guard.handle(CHAT, payload, operation_id=operation)
        guard.handle(CHAT, payload, operation_id=OP)
        with pytest.raises(EpisodeLimit): guard.handle(CHAT, payload, operation_id='c'*32)
        for temperature in (1, True, '0'):
            with pytest.raises(Denied): guard.handle(CHAT, chat(temperature=temperature), operation_id=OP)
    assert payload == original and 'temperature' not in payload
    assert len(owner.sent) == 1 and owner.sent[0][1]['temperature'] == 0
    with sqlite3.connect(owner.ledger) as db:
        assert 'temperature' not in json.loads(db.execute('select original from attempts').fetchone()[0])


def test_embedding_batch_cardinality_precheck_and_cache(owner, tmp_path):
    guard = campaign(owner, tmp_path)
    with guard.scope(KEY, 'fixed'):
        with pytest.raises(EpisodeLimit):
            guard.handle(EMBED, {'model': 'openai/auto-ontology-embed', 'input': ['a']*4}, operation_id=OP)
        assert owner.sent == []
        guard.handle(EMBED, {'model': 'openai/auto-ontology-embed', 'input': ['a', 'b']}, operation_id=OP)
        guard.handle(EMBED, {'model': 'openai/auto-ontology-embed', 'input': 'a'}, operation_id=OP)
        with pytest.raises(EpisodeLimit):
            guard.handle(EMBED, {'model': 'openai/auto-ontology-embed', 'input': 'c'}, operation_id=OP)
    result = state(tmp_path)
    assert result['embedding_texts'] == 3 and result['requests'] == 2
    # Scalar input and single-list payload have distinct cache keys.
    assert result['owner_usage']['attempts'] == 3


def test_byte_wall_token_route_and_model_admission(owner, tmp_path):
    guard = campaign(owner, tmp_path, request_bytes=1)
    with guard.scope(KEY, 'fixed'):
        with pytest.raises(EpisodeLimit): guard.handle(CHAT, chat(), operation_id=OP)
    assert owner.sent == [] and state(tmp_path)['requests'] == 0
    guard = campaign(owner, tmp_path, wall_seconds=.001)
    with guard.scope('c'*64, 'fixed'):
        time.sleep(.005)
        with pytest.raises(EpisodeLimit): guard.handle(CHAT, chat(), operation_id=OP)
    guard = campaign(owner, tmp_path)
    with guard.scope('d'*64, 'fixed'):
        for route, payload in ((CHAT, chat() | {'max_tokens': 11}),
                (CHAT, chat() | {'model': 'openai/auto-ontology-embed'}), ('/other', chat()),
                (EMBED, {'model': 'openai/auto-ontology-chat', 'input': ['x']})):
            with pytest.raises(Denied): guard.handle(route, payload, operation_id=OP)
    assert owner.sent == []


def test_policy_and_owner_validation_no_allowance_changes(owner, tmp_path):
    guard = campaign(owner, tmp_path)
    before = owner.ledger.read_bytes()
    with guard.scope(KEY, 'fixed') as usage:
        with pytest.raises(EpisodeLimit):
            with guard.scope('c'*64, 'fixed'): pass
        assert usage['operation_id'] is None
    assert 'owner_usage' not in state(tmp_path)
    assert owner.ledger.read_bytes() == before
    with pytest.raises(FrozenInstanceError): guard.policy.chat_calls = 99
    for field, value in (('chat_calls', 0), ('embedding_texts', True),
                         ('request_bytes', -1), ('wall_seconds', float('nan'))):
        with pytest.raises(ValueError): replace(guard.policy, **{field: value})
    with pytest.raises(ValueError): EpisodeCampaign(object(), tmp_path, guard.policy, 10)
    with pytest.raises(ValueError): EpisodeCampaign(owner, tmp_path, guard.policy, 101)
    old = owner.config
    owner.config = replace(old, required_temperature=None)
    try:
        with pytest.raises(ValueError): EpisodeCampaign(owner, tmp_path, guard.policy, 10)
    finally: owner.config = old


@pytest.mark.parametrize('body', [b'{"choices":[]}', b'{"choices":[{"message":{"content":null}}]}',
    b'{"choices":[{"finish_reason":"length","message":{"content":"cut"}}]}'])
def test_fixed_retains_malformed_success_without_retry(owner, tmp_path, body):
    parsed = json.loads(body) | {'usage': {'cost': .000000001}}
    raw = json.dumps(parsed).encode()
    owner.transport = lambda *a: Response(200, raw)
    guard = campaign(owner, tmp_path)
    with pytest.raises(RuntimeError):
        with guard.scope(KEY, 'fixed'):
            FixedCampaignGateway(guard).call(OP, chat()['messages'])
    assert state(tmp_path)['owner_usage']['attempts'] == 1
    assert state(tmp_path)['requests'] == 1


def test_close_drains_request_and_denies_late_queued_calls(owner, tmp_path):
    started, release = threading.Event(), threading.Event()
    def transport(*args):
        started.set(); assert release.wait(3)
        return response()
    owner.transport = transport
    guard = campaign(owner, tmp_path)
    scope = guard.scope(KEY, 'fixed')
    scope.__enter__()
    with ThreadPoolExecutor(max_workers=3) as pool:
        try:
            first = pool.submit(guard.handle, CHAT, chat(), operation_id=OP)
            assert started.wait(2)
            queued = pool.submit(guard.handle, CHAT, chat(), operation_id=OP)
            closing = pool.submit(scope.__exit__, None, None, None)
            assert guard._active['closing'].wait(2)
            assert not closing.done()
            release.set(); first.result(3); closing.result(3)
            with pytest.raises(EpisodeLimit): queued.result(3)
        finally: release.set()
    assert state(tmp_path)['requests'] == 1
    assert state(tmp_path)['owner_usage']['unresolved_attempts'] == 0


def test_remaining_transport_allowance_denies_batch_before_owner(owner, tmp_path):
    guard = campaign(owner, tmp_path, wall_seconds=1.5)
    with guard.scope(KEY, 'fixed'):
        with pytest.raises(EpisodeLimit):
            guard.handle(EMBED, {'model': 'openai/auto-ontology-embed', 'input': ['a', 'b']}, operation_id=OP)
    assert owner.sent == [] and state(tmp_path)['embedding_texts'] == 0


@pytest.mark.parametrize('limits', [{'chat_output_tokens': 15},
                                  {'request_bytes': 2*len(_json(chat()).encode())-1}])
def test_cumulative_token_and_byte_envelopes_deny_cached_request(owner, tmp_path, limits):
    guard = campaign(owner, tmp_path, **limits)
    with guard.scope(KEY, 'fixed'):
        guard.handle(CHAT, chat(), operation_id=OP)
        with pytest.raises(EpisodeLimit): guard.handle(CHAT, chat(), operation_id=OP)
    saved = state(tmp_path)
    assert saved['requests'] == 1 and saved['owner_usage']['attempts'] == 1
    assert saved['owner_usage']['cache_uses'] == []


def test_scope_exception_and_snapshot_failure_release_active(owner, tmp_path, monkeypatch):
    guard = campaign(owner, tmp_path)
    with pytest.raises(KeyboardInterrupt):
        with guard.scope(KEY, 'fixed'):
            raise KeyboardInterrupt()
    assert state(tmp_path)['error_class'] == 'KeyboardInterrupt'
    with monkeypatch.context() as patch:
        patch.setattr(owner, 'operation_usage', lambda *a: (_ for _ in ()).throw(OSError('offline')))
        with pytest.raises(OSError):
            with guard.scope('c'*64, 'fixed'):
                guard.handle(CHAT, chat(), operation_id=OP)
    assert state(tmp_path, 'c'*64)['snapshot_error_class'] == 'OSError'
    with guard.scope('d'*64, 'fixed'): pass
