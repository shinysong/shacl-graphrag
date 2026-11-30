# Canonical module startup identity fix
Independent methods/implementation review, own packet/output only. No other reviews, source edits, secrets/gold or paid calls. User explicitly authorized publicservice restart/config and new URL. Previous approved service startup failed before any model calls: python -m apps.factory_lab.shared_server created __main__.NoRetryGateway; NativeOperationGateway imports apps.factory_lab.shared_server.NoRetryGateway for strict isinstance, hence samecode distinctclass and ownerrefusal. Failed launch retained _workspace/cloudflare-live-20261123/launch-20261125T045128Z/app.log/state.json. Publicservice now inactive after failedlaunch; no duplicate gatewayowner. Data/catalogcontainer persist stopped, campaign unchanged. Routinefixneededbefore retry, no other configchange.
Fix canonicalentry imports package module main only under __main__ and callsit. Package imports do notrunentry. All gateway constructions then belong to canonicalclass, strict trustedownercheck retained. No ducktyping, isinstance relaxation, budget/model/permission change. This is oneextraPythonmoduleload under-m, definitions no externalwork untilmain. Existing CLI args/runtime resources untouched. Test uses actual runpy entry dispatch but replaces canonicalmain with zero-service probe; creates uninitializedcanonicalowner and verifies existingNativeOperationGateway isinstance. No liveledger/server/provider. Omittedsurroundingmodule andhelper bodies independentlyunverified; existingsharedregressions run. Actualfullstartup willbecheckedaftergate, notprovenbyprobe. Appdeadline/budget unchanged.
## Exact entry
```python
if __name__ == '__main__':
    # Keep gateway class identity canonical when launched with ``python -m``.
    # NativeOperationGateway imports this package module for its owner check;
    # constructing an owner from the separate __main__ class would fail it.
    from apps.factory_lab.shared_server import main as canonical_main
    canonical_main()
```
## Exact new unittest method
```python
    def test_module_entrypoint_uses_canonical_gateway_owner_identity(self):
        """Execute actual -m dispatch; intercept startup before any real service."""
        with tempfile.TemporaryDirectory() as temporary:
            probe = '''
import sys,runpy
sys.path.insert(0,sys.argv[1])
from pathlib import Path
import apps.factory_lab.shared_server as canonical
from apps.factory_lab.native_operation_gateway import NativeOperationGateway
def startup_probe():
    owner=object.__new__(canonical.NoRetryGateway)
    scope=NativeOperationGateway(owner,Path(sys.argv[2]))
    assert scope.gateway is owner
    print('canonical owner accepted')
canonical.main=startup_probe
runpy.run_module('apps.factory_lab.shared_server',run_name='__main__')
'''
            import sys
            root=Path(__file__).resolve().parents[1]
            process=subprocess.run([sys.executable,'-I','-c',probe,str(root),temporary],
                cwd=temporary,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8',
                    'PYTHON_DOTENV_DISABLED':'1'},capture_output=True,text=True,timeout=10)
            self.assertEqual(process.returncode,0,process.stderr)
            self.assertIn('canonical owner accepted',process.stdout)

```
