# Operator source context in durable question execution
Independent ownpacket/output only,no source/otherreviews/secrets/gold/edits/calls. Previously actualshopnativeQA/UI and3privatefixedworkspaces ready;36pairedQAunexecuted. Optionalcorecontextalreadyimplemented/offlineinputtested. ThispatchconnectsOPERATORprovider toactualdurablefixed/nativehandlers, notpublicbody/config/grants. WorkspaceService newoptional question_source_context callable defaultNone. Receivesdeepcopy(savedrow) ONLY, notquestion/expectedanswer, cannotgrantaccess/approvefields. for_workspace restoresregisteredDB andnormalizesmatchingSHA; providererrorssanitized. Contextfingerprintfrozen/checkpointed andcheckedbefore/afterfixedmodelcalls/final; native current_binding closurecheckscontextthroughchildsupervision andafterreceipt. No mandatoryveto/truthclaim. Nativebackend passesoptionalcontext toactualinvoke; privatecontextartifact, workerchecksreturnedSHA. Nativepublicsavedtrace onlyfingerprint/norawcontext; fixedmodelinputs alreadyretainedcontaincontext (privatecomparisononly); nosecretinput allowed. Defaults omitnewkwarg for oldnativebackends, oldbehavior/serviceAPI unchanged. No restart/liveapply/paidcalls.
Replayed requestreturnsoriginalsavedoperation BEFOREprovideraccess; unavailable/changedcontextdoesnotrerunoldanswer. DifferentnewoperationwrongSHAfailsbeforerun; contextdriftfailswithpartialreceipt/modelresponse retained, no answerrepair/retry/fallback. Thisisasourcecontextversioncheck, notexecutionapproval. Fixedtools/currentrow/sourceauthoritiesunchanged; contextmaychangewhiletoolruns, toolartifactretained andparentfinalizationfails, noautomaticrefresh. Fullsource/bindings/readonlySQL implementationomitted/previouslytested, notnewlyverifiedbythispacket. ActualLLMcontextuse/temperature/pairedcontrols/catalog/privategateway/scoringstillpending.
Registered auto-ontology-question-tests,source-query-tests,workspace-tests,research-ops-tests afterreviews. Newtests actualSQLite+scriptedgateway/fakenativebackend inspectsharedfingerprints/modelmessages/replay/no publicinjection/wrongsource/drift andpreservedpartialmodel/attempt. NotrealLLM/semanticaccuracy.

Thiscompactpacket supersedes a7d5b0 BEFOREreviewdispatch toretain28ksynthesisheadroom; identicalsource, originalreservedrequests retained/unlaunched. Existingunchangedhandler/worker/registry internals omitted, markunverified.

## Exact resolver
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

## apps/factory_lab/workspace_service.py exactexcerpts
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

## apps/factory_lab/workspace_native_question_service.py exactexcerpts
```python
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

```

## apps/factory_lab/workspace_native_question_service.py exactexcerpts
```python
        if shared_context is not None and result.get('shared_source_context_sha256') != fingerprint(shared_context):
            raise ValueError('Native result source context mismatch')

```

## apps/factory_lab/workspace_database_question_service.py exactexcerpts
```python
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


```

## apps/factory_lab/workspace_database_question_service.py exactexcerpts
```python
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

```

## apps/factory_lab/auto_ontology_question_backend.py exactexcerpts
```python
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

```

Additional exactinterfacechanges: WorkspaceService(...,question_source_context=None); fixedhandle imports for_workspace/unchanged/fingerprint, initializes shared_context=None before callbacks; NativeQuestionBackend.run(...,shared_context=None). Public body schema unchanged. NativeRuntime.run(**kwargs) alreadyforwards; no native kwarg addedifcontextNone.
