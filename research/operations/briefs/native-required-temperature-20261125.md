# Frozen temperature at actual provider-request boundary
Independent ownpacket/output only; no source/otherreviews/secrets/gold/edits/provider calls. ActualpublicshopnativeQA SDKomittedtemperature, so NOTverified0; fixedhistoricaltemp0. Goalpaired36QA requirescontrolledsampling. NewOPTIONAL Config.required_temperature defaultsNone unchangedbehavior. Validatefinite numeric0..2 (no bool). Forchatonly, afterclientsettingvalidation, injectfrozenvalueifmissing; rejectconflictingexplicitvalue BEFOREreservation/transport, neveroverride/discard. OriginalSDKpayload andactualforwardedwire alreadyseparatelystored inimmutableattempt ledger. WithNone doNOTinject orrestrictoldvalidtemperature. Embeddingsunchanged. Setting0 doesNOTguaranteedeterminism/providerimplementation/equalothermodelsettings, andthisofflinecode doesNOTproveactualpaidrequest0.
Immutablecompatibility: oldconfigurationvalue lacksfield; normalizeprevious.setdefault(required_temperature,None) INMEMORYonly forcomparisonwithasdict(newConfig), neverDBupdate/refund/reset. OldNone→new0 rejected sameledger; explicit0storednewledger andcannotchange. Existingcarryover validation/budget/ownerlimits unchanged(omitted oldinternals unverifieduntilchecks). Testlegacy serializer omitsnewfieldusingmocked asdict duringinitialfixturecreation (noimmutabilitytriggerdrop); thenreopen assertsrawconfiguration ANDwholefileSHA unchanged,attemptcount/reservation unchanged; new0configrejected. Inheritedseparatecampaign semantics unchanged/no newauthorization.
Operatorbudget parser: newversion3strictlyrequiresrequired_temperature plussamev2carryfields; v1/v2schemas/defaultsunchanged,rejectunexpectedfield asbefore; v3None rejected. No budget/deadline/callcapschanged/noledgeropened/liveconfigupdated/no restart. Existingpublicformat2staysNone. Paid/privatecampaignnotlaunched;32?planned36episodesstillunexecuted.
Registered workspace-extension-pytest (includesgateway+operator tests),shared-workspace-tests,research-ops-tests. Injectiontransport tests notrealOpenRouter; actualmodel/providerreadiness andsameactualmodel botharms stillfuturegates.

## apps/factory_lab/extension_gateway.py exactchangedexcerpts
```python
    reservation_accounting: str = 'fixed'
    required_temperature: float | None = None

    def validate(self):
        if self.required_temperature is not None and (
                type(self.required_temperature) not in (int, float) or
                not math.isfinite(self.required_temperature) or
                not 0 <= self.required_temperature <= 2):
            raise Denied('invalid required temperature')

```

## apps/factory_lab/extension_gateway.py exactchangedexcerpts
```python
            frozen = _json(asdict(config))
            existing = db.execute("SELECT value FROM configuration WHERE id=1").fetchone()
            previous = json.loads(existing[0]) if existing else None
            if previous is not None:
                previous.setdefault('reservation_accounting', 'fixed')
                # Compare old records in memory only. Historical configuration
                # bytes, reservations and attempts remain immutable.
                previous.setdefault('required_temperature', None)
            if existing and _json(previous) != frozen:
                raise Denied("ledger configuration is frozen")
            db.execute("INSERT OR IGNORE INTO configuration VALUES (1, ?)", (frozen,))

```

## apps/factory_lab/extension_gateway.py exactchangedexcerpts
```python
            for key, low, high in (("temperature", 0, 2), ("top_p", 0, 1)):
                if key in body and (type(body[key]) not in (int, float) or not low <= body[key] <= high):
                    raise Denied("sampling setting denied")
            if self.config.required_temperature is not None:
                if 'temperature' in body and body['temperature'] != self.config.required_temperature:
                    raise Denied('temperature differs from frozen campaign setting')
                body['temperature'] = self.config.required_temperature
        if set(payload) - allowed:
            raise Denied("unsupported request settings")

```

## apps/factory_lab/auto_ontology_semantic_cli.py exactchangedexcerpts
```python
def budget_config(value):
    require(type(value) is dict and set(value) == {'format', 'config', 'wall_timeout_seconds', 'bridge_limits'},
            'Explicit budget envelope required; continuation is unsupported')
    require(value['format'] in ('auto-ontology-semantic-budget-1', 'auto-ontology-semantic-budget-2',
                              'auto-ontology-semantic-budget-3'), 'Unsupported budget format')
    data = value['config']
    extra = ({'reservation_accounting', 'inherited_attempts', 'inherited_reserved_nanodollars',
              'prior_ledger_path', 'prior_ledger_sha256', 'campaign_lock_path'}
             if value['format'] in ('auto-ontology-semantic-budget-2', 'auto-ontology-semantic-budget-3') else set())
    if value['format'] == 'auto-ontology-semantic-budget-3':
        extra = extra | {'required_temperature'}
    require(type(data) is dict and set(data) == CONFIG_KEYS | extra, 'All budget fields required')
    require(type(data['models']) is list and len(data['models']) == 2, 'Exactly two model aliases required')
    require(all(type(m) is dict and set(m) == MODEL_KEYS for m in data['models']), 'Explicit model fields required')
    models = tuple(Model(**m) for m in data['models'])
    require({m.alias: m.kind for m in models} == {CHAT: 'chat', EMBED: 'embedding'}, 'Unsupported alias or role')
    require(all(isinstance(m.verification, str) and len(m.verification.strip()) >= 8 and
                'REPLACE' not in m.verification for m in models), 'Supply reviewed pricing/ceiling evidence reference')
    cfg = Config(**{**data, 'models': models})
    cfg.validate()
    if value['format'] == 'auto-ontology-semantic-budget-3':
        require(cfg.required_temperature is not None, 'Explicit frozen temperature required')

```

## tests/test_extension_gateway.py exactchangedexcerpts
```python
    def test_required_temperature_forwarded_and_recorded_when_sdk_omits_it(self):
        g = self.gateway(config(required_temperature=0))
        g.handle(CHAT, chat())
        self.assertEqual(self.sent[0][1]['temperature'], 0)
        with sqlite3.connect(self.path) as db:
            original, request = db.execute('SELECT original,request FROM attempts').fetchone()
            self.assertNotIn('temperature', json.loads(original))
            self.assertEqual(json.loads(request)['temperature'], 0)
            frozen = json.loads(db.execute('SELECT value FROM configuration').fetchone()[0])
            self.assertEqual(frozen['required_temperature'], 0)
        before = self.counts()
        with self.assertRaises(Denied):
            g.handle(CHAT, chat(temperature=1))
        self.assertEqual(self.counts(), before)
        self.assertEqual(len(self.sent), 1)
        g.handle(CHAT, chat(temperature=0))
        self.assertEqual(self.sent[-1][1]['temperature'], 0)
        with self.assertRaises(Denied):
            self.gateway(config(required_temperature=1))

    def test_optional_temperature_preserves_old_configuration_and_attempt_bytes(self):
        def historical_asdict(value):
            result = asdict(value)
            result.pop('required_temperature', None)
            return result
        # Simulate the historical serializer, never modify an immutable ledger.
        with patch('apps.factory_lab.extension_gateway.asdict', historical_asdict):
            old = self.gateway()
            old.handle(CHAT, chat())
        before = hashlib.sha256(self.path.read_bytes()).hexdigest()
        with sqlite3.connect(self.path) as db:
            original = db.execute('SELECT value FROM configuration').fetchone()[0]
        reopened = self.gateway()
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), before)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT value FROM configuration').fetchone()[0], original)
            self.assertNotIn('required_temperature', json.loads(original))
        self.assertEqual(self.counts(), (1, 1_000_000))
        with self.assertRaises(Denied):
            self.gateway(config(required_temperature=0))
        reopened.handle(CHAT, chat(temperature=1))
        self.assertEqual(self.sent[-1][1]['temperature'], 1)

    def test_required_temperature_validation_and_embedding_independence(self):
        for value in (True, '0', -1, 3, float('nan'), float('inf')):
            with self.subTest(value=value), self.assertRaises(Denied):
                config(required_temperature=value).validate()
        sent = []
        def transport(route, wire, *args):
            sent.append(json.loads(wire))
            return Response(200, json.dumps({'data': [{'index': 0, 'embedding': [0.1]*2048}]}).encode())
        self.gateway(config(required_temperature=0), transport).handle(EMBED,
            {'model': 'openai/auto-ontology-embedding', 'input': 'source text'})
        self.assertNotIn('temperature', sent[0])


```

## tests/test_workspace_semantic_operator.py exactchangedexcerpts
```python
    def test_explicit_v3_temperature_and_old_envelope_compatibility(self):
        budget = offline_budget()
        cfg, _ = operator.budget_config(budget)
        self.assertIsNone(cfg.required_temperature)
        budget['config']['required_temperature'] = 0
        with self.assertRaises(operator.OperatorError):
            operator.budget_config(budget)
        budget['format'] = 'auto-ontology-semantic-budget-3'
        budget['config'].update(reservation_accounting='fixed', inherited_attempts=0,
            inherited_reserved_nanodollars=0, prior_ledger_path='', prior_ledger_sha256='', campaign_lock_path='')
        cfg, _ = operator.budget_config(budget)
        self.assertEqual(cfg.required_temperature, 0)
        budget['config']['required_temperature'] = None
        with self.assertRaises(operator.OperatorError):
            operator.budget_config(budget)


```

Fixturehelpersomitted: config makes2offlineModel aliases/chat+2048embed, cap20/$0.01/1e6nano-percall,deadline2000 clock1000; Gatewaytests creates tempSQLite, secretliteraloperator-secret, injectedtransportrecordsdecodedwire andreturnsboundedJSON; countsSELECT attempts/reserved. offline_budget buildsstrictv1envelope2offlinealiases4calls/400nanodollars/wall1s. Tests useactualGateway/Config/budgetparser, no externalservice. Fulltokenbilling/budget/HTTPtransport oldcode omitted/unverifiedbythispacket; tests coverregressions.
