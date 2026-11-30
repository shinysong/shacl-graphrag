# Private factory runtime gate
Software integration review, no paid execution/approval/cloud/public changes. Exact original factory SHA dd18e8b881f88f798810c1bb45f53142bb4984e0bcdb2af76880fa7edaec4328. Supplied runtime class executable logic only; comments/docstrings omitted. Prior full-module methods/implementation bothready but synthesisContextLimit, nooverride. Offline prepare separatelygated 20261125T071737Z-native-comparison-factory-offline-20261125-00cf80: actual3source740rows10docs/50originalfilesunchanged/36unexecuted, processpeakRSS46688KiB, no provider/gateway. Source/context/catalog helper bodies omitted here explicitlyunverifiedbythispacket; exactsource bytes unchanged and softwarechecks coverhelpers.
Prepare contract: clone workspace SQLite, read-only registry registerdenied, validate normalized sourceSHA and frozencontextbytes/schema/counts/FK/3samples/allpolicybytes. Registered doc subset of shared fullcontext, no private extra. Catalogreceipt officialpinnedcommit/id/stages/exportSHA/tablecolumnscope checked. reviewmodelbuilder existing typed source-column descriptions only, not expert semantics. No questiongold/rubricread, sourceonly supplied authoreddevelopment. Failure outputsretainall36slots.
Runtime below borrows ONEexistingNoRetryowner actualmodel/temp0; EpisodeCampaign guard requiredtemp0 and exact1chat/1embed, sharedFixedCampaignGateway and NativeOperationGateway callback sameowner; separate explicitindexing gateway unguarded per-episode but SAMEglobalownerbudget. Existingglobalownerfailurestop, noautomaticretry, no new authority/config/ledger. Caller must validate actual authorization/modelprices/duration/cachedPGrestore+cleanup; module DOESNOTownthislifecycle. ExistingpublicownerNone cannot be silentlyupgraded. NativeBackend.prepare MUSTvalidate actualreviewed import/embeddingflush/attributevisibility/canonicalexport; catalog-onlyreceipt denied. Tests include actualbackend denial, injectedpositiveupstream/validator seamsnotactualevidence. Fixed andnative receive samecontext via trusted sourceprovider; sameepisodeenvelope caps requests/ceilings, notsameactualwork/cost. Walladmissionnotprocesskill.
Review exact constructor/import/run; runregisteredfactory+nativequestion+guard+opschecks. All36actualQAunexecuted and private59descriptionimportnotdone. Actualpaidlauncher/experimentgate remainsseparate. Need concreteblockers only; dependencies omitted cannot be assumedtrue.
```python
class ComparisonFactory:

    def __init__(self, prepared_output, owner, *, operator_config, upstream_root, python_executable, episode_policy, chat_max_tokens, question_limits, importer=invoke_reviewed):
        self.root = tree(prepared_output)
        self.report = read(self.root / 'preflight.json')
        if self.report['status'] != 'prepared' or (self.root / 'setup.json').exists():
            raise ValueError('Fresh prepared output required; no restart')
        if not isinstance(question_limits, QuestionLimits):
            raise ValueError('Explicit QuestionLimits required')
        question_limits.validate()
        self.owner, self.importer = (owner, importer)
        self.config = deepcopy(operator_config)
        if any((k in self.config for k in ('gateway', 'request_id', 'reservation_id'))):
            raise ValueError('Operation gateway and identifiers are factory-owned')
        child_environment(self.config, 'catalog')
        self.upstream, self.python, self.limits = (upstream_root, python_executable, question_limits)
        self.campaign = EpisodeCampaign(owner, self.root / 'episodes', episode_policy, chat_max_tokens)
        self.fixed = FixedCampaignGateway(self.campaign)
        self.questions = NativeOperationGateway(owner, self.root / 'question-gateway', request_handler=self.campaign.handle)
        self.indexing = NativeOperationGateway(owner, self.root / 'indexing-gateway')
        self.registry = ReadOnlySources(tree(Path(self.report['workspace_root']) / 'registry'))
        self.services, self.bindings, self.references = ({}, {}, {})
        for entry in self.report['domains']:
            domain, expected = (entry['domain'], entry['binding'])
            folder = self.root / domain
            documents = DocumentSources(tree(folder / 'documents'), self.registry)
            service = WorkspaceService(folder / 'workspace.sqlite', question_gateway=self.fixed, database_registry=self.registry, source_documents=documents)
            context = read(folder / 'shared-context.json')
            if fingerprint(context) != entry['context_sha256']:
                raise ValueError('Saved context drift')

            def provider(row, service=service, expected=expected, context=context):
                saved = current(service, expected, context)
                if row != saved:
                    raise ValueError('Context workspace version differs')
                context_check(self.registry, service.source_documents, expected, context)
                return deepcopy(context)
            service.question_source_context = provider
            provider(current(service, expected, context))
            self.services[domain], self.bindings[domain] = (service, expected)
        self.setup = {'status': 'not_started', 'planned_episodes': 36, 'executed_episodes': 0, 'domains': [{'domain': d, 'status': 'not_started'} for d in self.services]}

    def import_reviewed(self):
        if self.setup['status'] != 'not_started' or (self.root / 'setup.json').exists():
            raise ValueError('Indexing already attempted; no restart')
        self.setup['status'] = 'running'
        try:
            for item in self.setup['domains']:
                domain = item['domain']
                service = self.services[domain]
                item.update(status='started', operation_id=uuid.uuid4().hex)
                paired.save(self.root / 'setup.json', self.setup)
                oid = item['operation_id']
                folder = self.root / domain
                context = service.question_source_context(service.store.get(self.bindings[domain]['workspace_id']))
                row = current(service, self.bindings[domain], context)
                raw = checked(folder / 'base-native-export.yaml').read_bytes()
                entry = next((e for e in self.report['domains'] if e['domain'] == domain))
                if paired.sha(raw) != entry['base_sha256']:
                    raise ValueError('Base catalog changed')

                def review():
                    now = current(service, self.bindings[domain], context)
                    if service.question_source_context(now) != context:
                        raise ValueError('Context drift during indexing')
                    return {'workspace_id': now['id'], 'revision': now['revision'], 'draft_digest': now['digest'], 'source_sha256': context['source_sha256']}
                with self.indexing.open(oid) as gateway:
                    receipt = self.importer(self.registry, deepcopy(row), raw, output_root=folder / 'reviewed', upstream_root=self.upstream, python_executable=self.python, operator_config={**self.config, 'gateway': gateway, 'request_id': oid, 'reservation_id': oid}, current_review=review)
                    paired.save(folder / 'import-return.json', receipt)
                paired.save(folder / 'indexing-accounting.json', self.indexing.receipt(oid))
                review()
                ident = receipt.get('invocation_id')
                if not isinstance(ident, str) or not re.fullmatch('[a-f0-9]{32}', ident):
                    raise ValueError('Invalid reviewed invocation')
                reference = checked(folder / 'reviewed' / ident)
                semantic = checked(reference / 'native-export.yaml').read_bytes()
                binding = {**review(), 'source_id': row['draft']['database']['source_id'], 'semantic_sha256': paired.sha(semantic), 'reference': str(reference.relative_to(self.root))}
                binding['access_grant'] = {'scope': 'complete_registered_snapshot', 'source_id': binding['source_id'], 'source_sha256': binding['source_sha256']}

                def resolve(requested, binding=deepcopy(binding), service=service):
                    service.question_source_context(requested)
                    return deepcopy(binding)
                backend = NativeQuestionBackend(self.registry, resolve=resolve, reference_root=self.root, output_root=folder / 'questions', upstream_root=self.upstream, python_executable=self.python, operator_config=self.config, limits=self.limits, operation_gateway=self.questions)
                validated = backend.prepare(row)
                if validated['meaning_application'] != 'reviewed_overlay':
                    raise ValueError('Catalog-only reference is not reviewed ready QA')
                paired.save(folder / 'question-binding.json', binding)
                service.native_questions = backend
                self.references[domain] = binding
                item.update(status='validated', reference=binding['reference'])
                paired.save(self.root / 'setup.json', self.setup)
            self.setup['status'] = 'ready'
        except BaseException as exc:
            item.update(status='failed', error_class=type(exc).__name__)
            self.setup.update(status='failed', error_class=type(exc).__name__)
            raise
        finally:
            paired.save(self.root / 'setup.json', self.setup)
        return deepcopy(self.setup)
    index = import_reviewed

    @contextmanager
    def episode_scope(self, key, engine):
        if not self.owner.readiness()['ready']:
            raise paired.AdmissionDenied('Existing campaign declines admission')
        with self.campaign.scope(key, engine) as usage:
            yield usage

    def run(self, *, stop=None):
        if self.setup['status'] != 'ready' or len(self.references) != 3:
            raise ValueError('All three reviewed references must validate before questions')
        plan = paired.load_schedule(checked(self.report['prepared_dir']))
        if plan['manifest_sha256'] != self.report['manifest_sha256']:
            raise ValueError('Frozen schedule drift')
        for domain, service in self.services.items():
            row = service.store.get(self.bindings[domain]['workspace_id'])
            service.question_source_context(row)
            service.native_questions.prepare(row)
        return paired.run(self.report['prepared_dir'], self.bindings, self.services, self.root / 'paired-run', episode_scope=self.episode_scope, stop=stop)
```
