# Operator source context in durable question execution
Independent ownpacket/output only,no source/otherreviews/secrets/gold/edits/calls. Previously actualshopnativeQA/UI and3privatefixedworkspaces ready;36pairedQAunexecuted. Optionalcorecontextalreadyimplemented/offlineinputtested. ThispatchconnectsOPERATORprovider toactualdurablefixed/nativehandlers, notpublicbody/config/grants. WorkspaceService newoptional question_source_context callable defaultNone. Receivesdeepcopy(savedrow) ONLY, notquestion/expectedanswer, cannotgrantaccess/approvefields. for_workspace restoresregisteredDB andnormalizesmatchingSHA; providererrorssanitized. Contextfingerprintfrozen/checkpointed andcheckedbefore/afterfixedmodelcalls/final; native current_binding closurecheckscontextthroughchildsupervision andafterreceipt. No mandatoryveto/truthclaim. Nativebackend passesoptionalcontext toactualinvoke; privatecontextartifact, workerchecksreturnedSHA. Nativepublicsavedtrace onlyfingerprint/norawcontext; fixedmodelinputs alreadyretainedcontaincontext (privatecomparisononly); nosecretinput allowed. Defaults omitnewkwarg for oldnativebackends, oldbehavior/serviceAPI unchanged. No restart/liveapply/paidcalls.
Replayed requestreturnsoriginalsavedoperation BEFOREprovideraccess; unavailable/changedcontextdoesnotrerunoldanswer. DifferentnewoperationwrongSHAfailsbeforerun; contextdriftfailswithpartialreceipt/modelresponse retained, no answerrepair/retry/fallback. Thisisasourcecontextversioncheck, notexecutionapproval. Fixedtools/currentrow/sourceauthoritiesunchanged; contextmaychangewhiletoolruns, toolartifactretained andparentfinalizationfails, noautomaticrefresh. Fullsource/bindings/readonlySQL implementationomitted/previouslytested, notnewlyverifiedbythispacket. ActualLLMcontextuse/temperature/pairedcontrols/catalog/privategateway/scoringstillpending.
Registered auto-ontology-question-tests,source-query-tests,workspace-tests,research-ops-tests afterreviews. Newtests actualSQLite+scriptedgateway/fakenativebackend inspectsharedfingerprints/modelmessages/replay/no publicinjection/wrongsource/drift andpreservedpartialmodel/attempt. NotrealLLM/semanticaccuracy.

## New resolver portion (normalization/fingerprint previouslyimplemented)
```python
def for_workspace(service, row):
    """Resolve operator context independently of the user's question or gold.

    A provider receives the saved workspace version only. It grants no source
    access, field approval or execution permission. Disabled remains the default.
    """
    provider = getattr(service, 'question_source_context', None)
    if provider is None:
        return None
    draft = service._database().restore(row['draft'])
    try:
        value = provider(deepcopy(row))
    except Exception:
        raise ValueError('Question source context provider unavailable') from None
    return normalize(value, source_sha256=draft['database']['snapshot_sha256'])


def unchanged(service, row, frozen):
    if fingerprint(for_workspace(service, row)) != fingerprint(frozen):
        raise ValueError('Question source context changed during execution')

```

## apps/factory_lab/workspace_service.py selectedexactcode
```python
    def __init__(self, path, proposal_gateway=None, question_gateway=None, local_reasoner=None,
                 database_registry=None, source_documents=None, native_questions=None,
                 question_source_context=None):
        if question_source_context is not None and not callable(question_source_context):
            raise ValueError('Question source context requires a trusted operator provider')
        self.store = WorkspaceStore(path)
        self.proposal_gateway=proposal_gateway
        self.question_gateway=question_gateway
        self.local_reasoner=local_reasoner
        self.source_documents=source_documents
        self.native_questions=native_questions
        self.question_source_context=question_source_context
        from .workspace_database_adapter import DatabaseWorkspaceAdapter
        self.database_adapter=(DatabaseWorkspaceAdapter(database_registry)
                               if database_registry is not None else None)


```

## apps/factory_lab/workspace_native_question_service.py selectedexactcode
```python
def handle(service, body, row):
    from .question_source_context import for_workspace, unchanged, fingerprint
    question = body['question']
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
        raise ValueError('Question must contain 1..6000 characters')
    store = service.store
    operation, created = store.begin(row['id'], row['revision'], body['request_key'],
        'question', {'question': question, 'engine': ENGINE})
    if not created:
        return {'operation': store.operation(row['id'], operation['id']), 'reused': True}
    trace = {'mode': 'native_database_question', 'engine': ENGINE, 'question': question,
             'phase': 'preflight', 'workspace': {'id': row['id'], 'revision': row['revision'],
             'draft_digest': row['digest']}, 'answer': None, 'evidence': [],
             'retry': 'none', 'fallback': 'none', 'cost_status': 'unreconciled_gateway_ledger_required'}
    cancel = cancellation_callback(store, operation['id'])

    def checkpoint():
        store.checkpoint(operation['id'], deepcopy(trace))

    try:
        checkpoint()
        check_cancel(cancel)
        context = _prepare(service, row)
        frozen = deepcopy(context['binding'])
        shared_context = for_workspace(service, row)
        if shared_context is not None:
            trace['shared_source_context_sha256'] = fingerprint(shared_context)

        def current_binding():
            unchanged(service, row, shared_context)
            return _prepare(service, row)['binding']

        trace.update(phase='native_pipeline', binding=frozen,
                     meaning_application=context['meaning_application'],
                     limitations=deepcopy(context['limitations']))
        checkpoint()
        # Private paths, credentials, raw native messages and retrieval contexts
        # remain in the supervised worker's artifacts; never persist them here.
        options = {'shared_context': deepcopy(shared_context)} if shared_context is not None else {}
        receipt = service.native_questions.run(context=deepcopy(context), question=question,
            operation_id=operation['id'], current_binding=current_binding, cancel=cancel, **options)
        trace['native_attempt'] = {key: deepcopy(receipt.get(key)) for key in (
            'invocation_id', 'status', 'returncode', 'outputs', 'cost_status', 'gateway_cost')}
        trace['cost_status'] = receipt.get('cost_status', 'unreconciled_gateway_ledger_required')
        if store.cancel_requested(operation['id']):
            raise ExecutionCancelled('Native question cancelled')
        check_cancel(cancel)
        if current_binding() != frozen:
            raise ValueError('Native question binding changed during execution')
        result = receipt.get('result')
        if receipt.get('status') != 'returned':
            raise ValueError('Native worker did not return; inspect saved attempt before retry')
        if (not isinstance(result, dict) or result.get('binding') != frozen or
                result.get('upstream_commit') != UPSTREAM_COMMIT or
                result.get('format') != 'auto-ontology-native-question-1' or
                result.get('status') not in STATES):
            raise ValueError('Native result binding or format mismatch')
        if shared_context is not None and result.get('shared_source_context_sha256') != fingerprint(shared_context):
            raise ValueError('Native result source context mismatch')
        # Keep the upstream answer unchanged, including wrong/unfinished answers.
        # SQL validation/conformance does not certify interpretation or truth.
        trace.update(phase='returned', native_status=result['status'],
                     answer=deepcopy(result.get('answer')),
                     upstream_commit=UPSTREAM_COMMIT,
                     sql_executions=deepcopy(result.get('sql_executions', [])),
                     review={'status': 'not_run', 'notice': 'No additional Python/SHACL/OWL review executed.'})
        store.finish(operation['id'], 'completed', result=trace)
    except ExecutionCancelled:
        trace.update(phase='cancelled', answer=None)
        try:
            store.finish(operation['id'], 'cancelled', result=trace,
                         error='Native question cancelled; no automatic retry')
        except ValueError:
            store.fail_preserving_checkpoint(operation['id'], 'Native cancellation result exceeded storage capacity; private artifacts retained')
    except Exception:
        # Backend exceptions may contain secrets. Preserve private artifacts and
        # the public phase/bindings, without reflecting arbitrary error strings.
        trace.update(failed_phase=trace['phase'], phase='failed', answer=None)
        try:
            store.finish(operation['id'], 'failed', result=trace,
                         error='Native question failed; private artifacts retained. No automatic fallback or retry.')
        except ValueError:
            store.fail_preserving_checkpoint(operation['id'], 'Native result exceeded storage capacity; private artifacts retained')
    return {'operation': store.operation(row['id'], operation['id']), 'reused': False}

```

## apps/factory_lab/workspace_database_question_service.py selectedexactcode
```python
def handle(service, body, row):
    from .question_source_context import for_workspace, unchanged, fingerprint
    question = body['question']
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
        raise ValueError('Question must contain 1..6000 characters')
    store = service.store
    op, created = store.begin(row['id'], row['revision'], body['request_key'],
                             'question', {'question': question})
    if not created:
        return {'operation': store.operation(row['id'], op['id']), 'reused': True}
    trace = {'mode': 'database_question', 'version': coordinator.VERSION, 'question': question,
             'workspace': _binding(row), 'phase': 'catalog', 'evidence': [],
             'answer': None, 'catalog_preflight': {}, 'child_operations': []}
    cancel = cancellation_callback(store, op['id'])
    shared_context = None

    def checkpoint(value):
        trace.update(deepcopy(value))
        store.checkpoint(op['id'], trace)

    def model_call(messages):
        check_cancel(cancel)
        _current(service, row)
        unchanged(service, row, shared_context)
        gateway = service.question_gateway
        receipt_call = getattr(gateway, 'call_with_receipt', None)
        response = (receipt_call(op['id'], messages) if callable(receipt_call) else
                    gateway.call(op['id'], messages))
        try:
            _current(service, row)
        except ValueError:
            trace['response_after_revision_change'] = deepcopy(response)
            checkpoint({})
            raise
        try:
            unchanged(service, row, shared_context)
        except ValueError:
            trace['response_after_context_change'] = deepcopy(response)
            checkpoint({})
            raise
        return response

    # Existing exploration/source/query tool execution callbacks omitted, unchanged.
    try:
        checkpoint({})
        check_cancel(cancel)
        _current(service, row)
        shared_context = for_workspace(service, row)
        if shared_context is not None:
            trace['shared_source_context_sha256'] = fingerprint(shared_context)
            checkpoint({})
        if service.question_gateway is None:
            raise ValueError('Question model is not enabled on this server')
        config = service.question_gateway.config
        trace['model'] = config.get('model')
        trace['provider_requested'] = config.get('provider')
        trace['provider_returned'] = None  # Per-call receipts, when available, are authoritative.
        trace['gateway_config_sha256'] = sha256(json.dumps(config, sort_keys=True,
            ensure_ascii=False, allow_nan=False).encode()).hexdigest()
        catalog = build_catalog(service, row, trace['catalog_preflight'], cancel)
        checkpoint({})
        from . import workspace_source_query
        source_catalog=workspace_source_query.catalog(service._database(),row['draft'])
        trace['source_query_catalog']=source_catalog
        coordinator.ask(question, catalog=catalog, call=model_call, execute=execute,
                        checkpoint=checkpoint, check_cancel=lambda: check_cancel(cancel),
                        exploration_catalog=exploration.catalog(row['draft']), explore=explore,
                        source_catalog=source_catalog,source_execute=source_execute,
                        shared_context=shared_context)
        check_cancel(cancel)
        _current(service, row)
        unchanged(service, row, shared_context)
        store.finish(op['id'], 'completed', result=trace)
    except (ExecutionCancelled, ChildCancelled) as exc:
        store.finish(op['id'], 'cancelled', result=trace, error=str(exc)[:1000])
    except Exception as exc:
        error = (str(exc)[:1000] if isinstance(exc, (ValueError, KeyError, TypeError)) else
                 'Database question failed; original partial evidence retained; no automatic retry')
        try:
            store.finish(op['id'], 'failed', result=trace, error=error)
        except ValueError:
            store.fail_preserving_checkpoint(op['id'], 'Latest trace could not be persisted. ' + error[:850])
    return {'operation': store.operation(row['id'], op['id']), 'reused': False}

```

## apps/factory_lab/auto_ontology_question_backend.py selectedexactcode
```python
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

```
