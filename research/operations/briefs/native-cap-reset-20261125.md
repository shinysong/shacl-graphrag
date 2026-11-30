One-time human-requested cap reset. Review operational safety and inherited accounting. No API test authorized; manual generation only after reset. Production native ledger settled208 attempts,39chat169embedding,$0.074380835 reported,0held, inherited39/$0.013671710. No active workspace operations. Whole native monetary cap remains $10, otherfixed $10 unchanged; Dec3 expiry unchanged. New window300calls92chat208embedding. Review script below; upstream concurrency failure not solved by this reset and not claimed solved.
```python
"""Human-requested cap reset; preserve history and money; zero provider calls."""
from pathlib import Path
import json,sqlite3,hashlib,subprocess
from apps.factory_lab.extension_gateway import ledger_totals
from apps.factory_lab.auto_ontology_semantic_cli import budget_config
R=Path('_workspace/native-cap-reset-20261125').resolve()
S=Path('_workspace/cloudflare-live-20261123/service').resolve();D=S/'data';B=S/'native-budget.json';UNIT='factory-lab-live-20261203.service'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def active():
 with sqlite3.connect((D/'runtime/workspaces.sqlite').as_uri()+'?mode=ro',uri=True) as db:
  return db.execute("select count(*) from operations where state in ('running','queued')").fetchone()[0]
def main():
 assert not (R/'archive').exists(),'One-time operation; inspect previous receipt'
 assert active()==0,'Active operation; do not interrupt'
 budget=json.loads(B.read_text());old=budget['config'];service=json.loads((S/'config.json').read_text())
 assert old['total_nanodollars']==10_000_000_000 and old['reservation_accounting']=='settled'
 assert service['expires']=='2026-12-03T14:59:59+00:00' and old['deadline_epoch']==1796309999.0
 subprocess.run(['systemctl','--user','stop',UNIT],check=True,timeout=45)
 assert subprocess.run(['systemctl','--user','is-active',UNIT],capture_output=True).returncode!=0
 assert active()==0
 with sqlite3.connect((D/'native-campaign.sqlite').as_uri()+'?mode=ro',uri=True) as db:
  totals=ledger_totals(db,'settled')
  original=json.loads(db.execute('select value from configuration where id=1').fetchone()[0])
  assert db.execute('select count(*) from completions where error is not null or status != 200').fetchone()[0]==0,'Provider failures must remain stopped; this reset only permits local cap denials'
  assert totals['held']==0 and not db.execute('select count(*) from attempts a left join completions c on a.id=c.attempt where c.attempt is null').fetchone()[0]
  assert original['deadline_epoch']==old['deadline_epoch'] and original['total_nanodollars']==old['total_nanodollars']
  inherited=totals['attempts']+original.get('inherited_attempts',0)
  debit=totals['used']+original.get('inherited_reserved_nanodollars',0)
 archive=R/'archive';archive.mkdir(mode=0o700)
 files={}
 for name in ('native-campaign.sqlite','native-campaign.request-cache.sqlite','native-campaign.paid-stop.json'):
  p=D/name
  if p.exists():
   files[name]=sha(p);p.rename(archive/name)
 (archive/'native-budget.json').write_bytes(B.read_bytes());(archive/'native-budget.json').chmod(0o600)
 old.update(inherited_attempts=inherited,inherited_reserved_nanodollars=debit,
  prior_ledger_path=str(archive/'native-campaign.sqlite'),prior_ledger_sha256=sha(archive/'native-campaign.sqlite'),
  campaign_lock_path=original['campaign_lock_path'],call_cap=inherited+300,chat_attempt_cap=92,embedding_attempt_cap=208)
 budget_config(budget)
 cached=[]
 cache=archive/'native-campaign.request-cache.sqlite'
 if cache.exists():
  with sqlite3.connect(cache.as_uri()+'?mode=ro',uri=True) as db:
   cached=db.execute("select digest,state,status,body,0 from requests where state='completed'").fetchall()
 with sqlite3.connect(D/'native-campaign.request-cache.sqlite') as db:
  db.execute('CREATE TABLE requests (digest TEXT PRIMARY KEY,state TEXT NOT NULL,status INTEGER,body BLOB,hits INTEGER NOT NULL DEFAULT 0)')
  db.executemany('INSERT INTO requests VALUES(?,?,?,?,?)',cached)
 (D/'native-campaign.request-cache.sqlite').chmod(0o600)
 tmp=B.with_suffix('.reset.tmp');tmp.write_text(json.dumps(budget,indent=2));tmp.chmod(0o600);tmp.replace(B)
 assert all(sha(archive/n)==v for n,v in files.items())
 receipt={'authorization':'Human: 상한 초기화해주라','new_attempt_allowance':300,'chat_cap':92,'embedding_cap':208,
 'inherited_attempts':inherited,'historical_debit_nanodollars':debit,'total_nanodollars':old['total_nanodollars'],
 'deadline_epoch':old['deadline_epoch'],'cached_successes':len(cached),'archived_hashes':files,'operator_paid_calls':0,'automatic_retry':False,'locally_denied_digest_reset_authorized':True,'all_predecessor_provider_attempts_successful':True}
 (R/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
 subprocess.run(['systemctl','--user','start',UNIT],check=True,timeout=30)
if __name__=='__main__':main()

```
Gateway _verify_prior verifies archivedhash, predecessor attempts+inherited, settledcost+inherited, no unresolved, identical deadline. New frozenledger refuses configuration mutations. NoRetryGateway checks cachecompleted before stop, failed entries block within a window. This human explicitly authorizes resetting local cap denial. Migrator now ABORTS if ANY predecessor provider completion failed or unresolved; therefore no actual failed provider request can become retryable. Sole failed cache entry is local denial before attempt insertion. All208 provider attempts success, none failed. This is deliberate manual cap-denial recovery, not cross-window failure deduplication. Migrator archives all cache and copies only successful entries; failed entries stay in archive. Original campaign_lock_path reused. Service supervisor same owned app/tunnel/catalog restarts, URL may change.
