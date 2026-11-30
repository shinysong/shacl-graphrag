# Durable paired comparison runner
Review own supplied packet only, write only own output; no source edits, other reviews, gold/secrets or execution. Current full goal needs 3domains x6kinds x2arms actual QA, still36UNEXECUTED. Current change is the callable orchestration module, NOT a paid launcher or measured model experiment. It loads frozen prepared slots, validates packet hashes/cardinality/arm pairing/source-context sameness before services; alternates first arm by sortedquestionID. Kind/IDs stay bookkeeping, service.handle receives only existing ask fields. Operator supplies existing private WorkspaceServices and exact source/workspace bindings, existing contextprovider, and REQUIRED episode_scope callback that must enforce valid common model/temperature/output/call/cost/deadline policy and existing owned gateway. This script creates no gateway/new authorization/services and never opens rubric. Actual budget/owner factory, semantic import/indexing and reference readiness remain future separately reviewed work. Do NOT interpret callable alone as ready for paid execution.
Runtime: source/context/workspace preflight; fresh request key; existing durable ask fixed/native; raw response saved before post-return checks; verify context SHA/reuse rejection; preserve answer unchanged even wrong. Nonresumable output refuses reuse. Service-returned failed/cancelled states retained; exceptions fail slot, proceed without retry. AdmissionDenied stops campaign/later slotsnotstarted; stop callback cooperative betweenepisodes only, existing services own running-operation timeout/cancel. Interrupted run retains running/pending slots and saved operations, NOT automatic resume or cancellation proof. Private source-only fixture descriptions are not expert validation. Same context is not identical tools/interpretation or external truth.
Registered native-comparison-runner-tests (new entry only), auto-ontology-question-tests, research-ops-tests (exact allowlist updated for new check). Existing dependencies omitted from packet remain unverified by this review. Full new script/tests below; tests exercise actual SQLiteSources/WorkspaceService/durable handlers with explicit SCRIPTED fixed model/nativebackend, NOT actual native child/OpenRouter/paid performance. Six tests: all36/pair context/raw accepted_not_run/alternation/nooverwrite; packet tamper before calls; context mismatch preflight/all36notstarted; six native failures preserved/no retry; stopafter2 leaves34unstarted; scope denial no handler/model call and35unstarted. No live/public config/restart/push, no new paid call.


Revision2 fixes original independent implementation blocker, not an override. AdmissionDenied before handler is not_admitted; duringhandler orscopeexit is failed_after_handler, retaining available response operation identity/state and stopping later slots. Saved handler_called flag and handler_calls distinguish admission. Returned cancelled/failed status stays separate from context_delivery verified/unconfirmed; missingcontext oncompleted remains verificationfailure. Originalscript retained privately. Added3controls show scopeexitdenial retainedcompletedrawresponse, handler-raiseddenial countsenteredhandler, precontextcancel preservescancelled/unconfirmed. Existing6tests described above retained; all9 scriptedtests pending current rerun. Native worker/campaign factory remains explicitly future.

## Full runner
```python
"""Run the frozen paired comparison through existing durable workspace handlers.

The operator supplies already configured private WorkspaceServices and metered
campaign ownership. This module creates no gateway, credentials or service, reads
no rubric, and never retries or scores answers. Scripted adapters are tests only.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from apps.factory_lab.question_source_context import normalize, fingerprint, for_workspace
from scripts.prepare_native_comparison import ARMS, KINDS

ENGINES = {'fixed-existing': 'fixed', 'auto-ontology-native': 'auto-ontology'}


class AdmissionDenied(RuntimeError):
    """Campaign scope declines further work; later slots remain unstarted."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    raw = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    temp = path.with_suffix('.tmp')
    temp.write_text(raw)
    temp.replace(path)


def load_schedule(prepared):
    """Validate all frozen slots/packet bytes before any service/model call."""
    prepared = Path(prepared).resolve()
    manifest_raw = (prepared / 'preparation.json').read_bytes()
    manifest = json.loads(manifest_raw)
    slots = manifest['episodes']
    if (manifest['format'] != 'native-comparison-preparation-1' or
            manifest['planned_episodes'] != 36 or len(slots) != 36 or
            manifest['executed_episodes'] != 0 or manifest['rubric_opened'] is not False):
        raise ValueError('Expected original unexecuted 36-slot preparation')
    ids, questions, domains = set(), {}, {}
    for slot in slots:
        if slot['status'] != 'unexecuted' or slot['attempts'] or slot['arm'] not in ARMS:
            raise ValueError('Do not reuse consumed or unsupported slots')
        eid, qid = slot['episode_id'], slot['question_id']
        if not all(isinstance(v, str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,180}', v) for v in (eid, qid, slot['domain'])):
            raise ValueError('Invalid comparison identifier')
        if eid in ids or eid != qid + '--' + slot['arm'] or slot['kind'] not in KINDS:
            raise ValueError('Duplicate or inconsistent slot')
        ids.add(eid)
        if slot['runtime_packet'] != 'packets/' + qid + '.json':
            raise ValueError('Packet path does not match question')
        path = prepared / 'packets' / (qid + '.json')
        if (prepared / 'packets').is_symlink() or path.is_symlink():
            raise ValueError('Indirect runtime packets unsupported')
        raw = path.read_bytes()
        if len(raw) > 30000 or sha(raw) != slot['runtime_packet_sha256']:
            raise ValueError('Runtime packet bytes changed or oversized')
        packet = json.loads(raw)
        if set(packet) != {'question', 'shared_source_context'}:
            raise ValueError('Runtime receives question and source context only')
        question = packet['question']
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
            raise ValueError('Invalid question')
        context = normalize(packet['shared_source_context'])
        if context['domain'] != slot['domain']:
            raise ValueError('Packet domain mismatch')
        old = questions.setdefault(qid, {'packet': packet, 'slots': []})
        if old['packet'] != packet:
            raise ValueError('Arm packet mismatch')
        old['slots'].append(deepcopy(slot))
        group = domains.setdefault(slot['domain'], {'kinds': {}, 'context': context})
        if group['context'] != context:
            raise ValueError('Source context varies by question')
        prior = group['kinds'].setdefault(slot['kind'], qid)
        if prior != qid:
            raise ValueError('Duplicate question kind')
    if len(domains) != 3 or len(questions) != 18 or any(set(g['kinds']) != KINDS for g in domains.values()):
        raise ValueError('Expected three domains and six kinds each')
    ordered = []
    for index, qid in enumerate(sorted(questions)):
        entry = questions[qid]
        by_arm = {s['arm']: s for s in entry['slots']}
        if len(entry['slots']) != 2 or set(by_arm) != set(ARMS):
            raise ValueError('Each question requires both arms exactly once')
        # Alternate first arm by frozen ID order, never by observed outcomes.
        for arm in (ARMS if index % 2 == 0 else tuple(reversed(ARMS))):
            ordered.append({'slot': by_arm[arm], 'packet': deepcopy(entry['packet'])})
    return {'manifest_sha256': sha(manifest_raw), 'schedule': ordered,
            'domains': domains, 'runtime_questions_sha256': manifest['runtime_questions_sha256']}


def run(prepared, workspaces, services, output, *, episode_scope, stop=None):
    """One non-resumable attempt per slot, using actual ``WorkspaceService.handle``.

    ``services`` maps domain to an operator-owned private service. ``workspaces``
    maps domain to exact saved id/revision/draft_digest/source metadata.
    ``episode_scope`` is a trusted operator context manager for campaign budget,
    model/output settings, deadline and usage capture. It receives only a fresh
    request key and selected engine, never question kind, rubric or gold. A real
    campaign scope must be reviewed separately; a scope error admits no call.
    Cancellation/stop is cooperative between episodes; running-handler cancellation
    and subprocess timeouts remain the existing durable service responsibility.
    """
    plan = load_schedule(prepared)
    if set(services) != set(plan['domains']) or set(workspaces) != set(plan['domains']) or not callable(episode_scope):
        raise ValueError('Exact private services/bindings and a metered episode scope required')
    output = Path(output)
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    run_id = uuid.uuid4().hex
    report = {'format': 'native-paired-run-1', 'run_id': run_id, 'status': 'preflight',
        'manifest_sha256': plan['manifest_sha256'], 'runtime_questions_sha256': plan['runtime_questions_sha256'],
        'planned_episodes': 36, 'handler_calls': 0, 'rubric_opened': False,
        'episodes': [dict(deepcopy(e['slot']), status='not_started', attempts=[]) for e in plan['schedule']],
        'limitations': ['Consumed authored development, not held-out evaluation.',
            'Handler completion and shared context matching do not establish correct interpretation or supported claims.',
            'Provider calls/costs are authoritative only in supplied campaign ledgers; scopes are not new authorization.',
            'No automatic resume, retries, fallback, scoring or gold repair.']}
    save(output / 'run.json', report)
    try:
        for domain, group in plan['domains'].items():
            service, expected = services[domain], workspaces[domain]
            row = service.store.get(expected['workspace_id'])
            if (row['archived'] or row['revision'] != expected['revision'] or row['digest'] != expected['draft_digest'] or
                    row['draft']['database']['source_id'] != expected['source']['source_id'] or
                    row['draft']['database']['snapshot_sha256'] != expected['source']['snapshot_sha256'] or
                    row['draft']['database']['snapshot_sha256'] != group['context']['source_sha256'] or
                    for_workspace(service, row) != group['context']):
                raise ValueError('Private workspace/source/context version mismatch')
        report['status'] = 'running'; save(output / 'run.json', report)
        for entry, saved in zip(plan['schedule'], report['episodes']):
            if stop is not None and stop():
                report['status'] = 'stopped'; break
            slot, packet = entry['slot'], entry['packet']
            service, expected = services[slot['domain']], workspaces[slot['domain']]
            key = sha((run_id + ':' + slot['episode_id']).encode())
            request = {'action': 'ask', 'id': expected['workspace_id'], 'revision': expected['revision'],
                'request_key': key, 'question': packet['question'], 'engine': ENGINES[slot['arm']]}
            attempt = {'request_key': key, 'status': 'started', 'context_sha256': fingerprint(packet['shared_source_context'])}
            saved.update(status='running', attempts=[attempt]); save(output / 'run.json', report)
            folder = output / slot['episode_id']; folder.mkdir(mode=0o700)
            save(folder / 'request.json', request)
            response = None
            attempt['handler_called'] = False
            try:
                # Context carries only shared source information; kind remains report-only.
                with episode_scope(key, request['engine']) as usage:
                    attempt['handler_called'] = True
                    report['handler_calls'] += 1
                    response = service.handle(request)
                    save(folder / 'response.json', response)  # preserve even if later invariants fail
                if usage is not None:
                    save(folder / 'usage.json', usage)
                operation = response['operation']
                attempt['operation_id'] = operation['id']
                attempt['operation_state'] = operation['state']
                saved['operation_state'] = operation['state']
                if response.get('reused'):
                    raise ValueError('Unexpected durable request reuse; no new comparison outcome')
                trace = operation.get('result') or {}
                confirmed = trace.get('shared_source_context_sha256') == attempt['context_sha256']
                saved['context_delivery'] = 'verified' if confirmed else 'unconfirmed'
                if not confirmed and operation['state'] == 'completed':
                    raise ValueError('Completed operation does not confirm shared context delivery')
                saved.update(status=operation['state'], operation_id=operation['id'],
                    answer=deepcopy(trace.get('answer')), native_status=trace.get('native_status'))
                attempt['status'] = 'returned'
            except AdmissionDenied as exc:
                state = 'failed_after_handler' if attempt['handler_called'] else 'not_admitted'
                attempt.update(status=state, error_class=type(exc).__name__)
                saved['status'] = state
                if isinstance(response, dict) and isinstance(response.get('operation'), dict):
                    saved['operation_id'] = response['operation'].get('id')
                    saved['operation_state'] = response['operation'].get('state')
                    attempt['operation_id'] = saved['operation_id']
                    attempt['operation_state'] = saved['operation_state']
                report['status'] = 'admission_stopped'
                break
            except Exception as exc:
                attempt.update(status='failed', error_class=type(exc).__name__)
                saved['status'] = 'failed'
            finally:
                save(output / 'run.json', report)
        else:
            report['status'] = 'finished_attempts'
    except BaseException as exc:
        report.update(status='interrupted_or_preflight_failed', error_class=type(exc).__name__)
        raise
    finally:
        save(output / 'run.json', report)
    return report

```

## New failure controls
```python
def test_scope_exit_denial_preserves_returned_operation_and_stops(scenario):
    prepared,bindings,services,out,scope=scenario
    @contextmanager
    def exit_denied(key,engine):
        yield {'fixture':'no provider'}
        raise AdmissionDenied('Stop after handler')
    result=run(prepared,bindings,services,out,episode_scope=exit_denied)
    first=result['episodes'][0]
    assert result['handler_calls']==1 and result['status']=='admission_stopped'
    assert first['status']=='failed_after_handler' and first['operation_state']=='completed'
    assert first['operation_id'] and (out/first['episode_id']/'response.json').exists()
    assert sum(e['status']=='not_started' for e in result['episodes'])==35


def test_handler_denial_is_post_admission_and_stops(scenario):
    prepared,bindings,services,out,scope=scenario
    from unittest.mock import patch
    with patch.object(services['domain-0'],'handle',side_effect=AdmissionDenied('Denied inside handler')):
        result=run(prepared,bindings,services,out,episode_scope=scope)
    assert result['handler_calls']==1 and result['status']=='admission_stopped'
    assert result['episodes'][0]['status']=='failed_after_handler'
    assert sum(e['status']=='not_started' for e in result['episodes'])==35


def test_cancel_before_context_is_retained_with_unconfirmed_delivery(scenario):
    prepared,bindings,services,out,scope=scenario
    from unittest.mock import patch
    original=services['domain-0'].handle
    def cancelled(body):
        if body.get('action')=='ask':
            return {'reused':False,'operation':{'id':'cancelled-fixture','state':'cancelled','result':{}}}
        return original(body)
    with patch.object(services['domain-0'],'handle',side_effect=cancelled):
        result=run(prepared,bindings,services,out,episode_scope=scope)
    cancelled=[e for e in result['episodes'] if e['domain']=='domain-0']
    assert len(cancelled)==12 and all(e['status']=='cancelled' for e in cancelled)
    assert all(e['context_delivery']=='unconfirmed' for e in cancelled)

```

Fixture helper summary: actual tempSQLiteSources andWorkspaceService per3domains, pendingfields, sharedcontextprovider. ScriptedGateway choosesexplore_repository overview then e1citedfixtureanswer. ScriptedNative.prepare currentbindings/native_catalog_only; run accepted_not_run/emptySQL/contextSHA or explicitfakefailure. Prepared36slots haveinvalidJSONrubriccanaryfile neveropened. scopeonlyfixtureusage, no paidmeter/provider; helpersandoriginal6tests omitted, unverifiedbythispacket. Checkrunnerallowlist addsone newkey only; exacttest expectationupdated.
