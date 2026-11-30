# Scripted fixtures, no realmodel
Nativefixture actualprivateSQLite stock+fakebackend echooptionalctxSHA; fixedfixture actualprivateSQLiteapprovedcountquery+scriptedplanner/answer. Existingfixture/bindings/providerbodyvalidation omitted; markunverifieduntilchecks.
## tests/test_workspace_native_question_service.py newtests
```python
def test_native_operator_context_bound_saved_and_replayed_without_provider(setup):
    from apps.factory_lab.question_source_context import fingerprint
    service, row, request, backend, registry, path = setup
    context = {'domain': 'test', 'source_sha256': row['draft']['database']['snapshot_sha256'],
        'source_file': 'source.sqlite', 'origin': 'authored source', 'tables': [],
        'documents': [{'text': 'Owner review required.'}], 'scope': 'source observations only'}
    calls = []
    def provider(saved):
        calls.append(saved)
        assert saved['id'] == row['id'] and saved['digest'] == row['digest']
        return deepcopy(context)
    service.question_source_context = provider
    with pytest.raises(ValueError):
        service.handle({**request, 'shared_source_context': context})
    assert backend.calls == []
    out = service.handle(request)['operation']
    assert out['state'] == 'completed'
    assert out['result']['shared_source_context_sha256'] == fingerprint(context)
    assert backend.calls[0]['shared_context'] == context
    assert 'Owner review required' not in json.dumps(out)
    assert len(calls) >= 2
    restarted = WorkspaceService(path, database_registry=registry)
    assert restarted.handle(request)['operation'] == out
    assert len(backend.calls) == 1


def test_native_context_source_mismatch_and_context_drift_fail_without_answer(setup):
    service, row, request, backend, _, _ = setup
    context = {'domain': 'test', 'source_sha256': 'f'*64, 'source_file': 'source.sqlite',
        'origin': 'authored source', 'tables': [], 'documents': [], 'scope': 'source observations only'}
    service.question_source_context = lambda saved: deepcopy(context)
    mismatch = service.handle(request)['operation']
    assert mismatch['state'] == 'failed' and backend.calls == []
    context['source_sha256'] = row['draft']['database']['snapshot_sha256']
    backend.before_return = lambda kwargs: context.update(scope='Changed policy scope')
    stale = service.handle({**request, 'request_key': 'changed-context'})['operation']
    assert stale['state'] == 'failed' and stale['result']['answer'] is None
    assert len(backend.calls) == 1
    assert stale['result']['native_attempt']['invocation_id'] == 'test-attempt'



```
## tests/test_workspace_database_question_service.py newtests
```python
def test_durable_operator_context_sent_all_calls_and_replay_without_provider(ready):
    from apps.factory_lab.question_source_context import fingerprint
    svc, row, gateway, _, path, registry = ready
    context = {'domain': 'test', 'source_sha256': row['draft']['database']['snapshot_sha256'],
        'source_file': 'source.sqlite', 'origin': 'authored source', 'tables': [],
        'documents': [{'text': 'Owner review required.'}], 'scope': 'source observations only'}
    svc.question_source_context = lambda saved: deepcopy(context)
    op = svc.handle(request(row))['operation']
    assert op['state'] == 'completed'
    assert op['result']['shared_source_context_sha256'] == fingerprint(context)
    assert op['result']['evidence'][0]['result']['artifact']['rows'] == [{'records': 2}]
    for _, messages in gateway.calls:
        assert json.loads(messages[1]['content'])['shared_source_context'] == context
    assert len(gateway.calls) == 2
    restarted = WorkspaceService(path, database_registry=registry)
    assert restarted.handle(request(row))['operation'] == op
    assert len(gateway.calls) == 2


def test_fixed_context_source_mismatch_and_mid_response_change_preserve_failure(ready):
    svc, row, gateway, _, _, _ = ready
    context = {'domain': 'test', 'source_sha256': 'f'*64, 'source_file': 'source.sqlite',
        'origin': 'authored source', 'tables': [], 'documents': [], 'scope': 'source observations only'}
    svc.question_source_context = lambda saved: deepcopy(context)
    mismatch = svc.handle(request(row))['operation']
    assert mismatch['state'] == 'failed' and gateway.calls == []
    context['source_sha256'] = row['draft']['database']['snapshot_sha256']
    gateway.before_call = lambda count: context.update(scope='changed context')
    stale = svc.handle(request(row, 'changed-context'))['operation']
    assert stale['state'] == 'failed'
    assert stale['result']['evidence'] == []
    assert stale['result']['response_after_context_change']['content']
    assert len(gateway.calls) == 1



```