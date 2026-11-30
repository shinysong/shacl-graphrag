# Correct source-only test fixture construction
Independent ownpacket/output only, no source/otherreviews/secrets/gold/calls/edits. Mainprivateworkspace script unchangedSHA a1ec5b5229fa5b809a868a034676e7e1188e5cebc6f247f71159db0261b4a36b. V3methods/implementationREADY, data-preparation-tests actually FAILED3errors because fixture incorrectlyassumed source.seed.sqlite inmanufacturing/organization examples; onlycommerce seed exists. Originalfailedlogs retained, otherchecks notrun. ThischangeONLY testsfixture: importexistingcanonicalsourcegenerator (no main/network/model), copycommerce seedunchanged, call existing BUILDERS[domain] inside localSQLitecontext for2smallDBs. NO newcohort/source/QA/goldqueries. Mainworkspace source unchanged, oldunitmethods unchanged. Priorcodeaudit limited smallauthoredordinaryJSONtables, scriptedapproval+12oldquerysanitynotQA, fullsource+initialfailurelineage. Thoseunchangedinternals omitted/unverifiedinthispacket, notnewlyreviewed. Freshchecks data-preparation-tests,source-query-tests,research-ops-tests; afterpass onceactual740rowprivateprepare withunchangedmain script. No paid/public/nativecatalog/services.

## Exact current fixture imports/setup
```python
"""Real private service/SQLite setup checks, no models or frozen QA scoring."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepare_native_workspaces', ROOT / 'scripts/prepare_native_comparison_workspaces.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PrivateComparatorSetup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.freeze = self.root / 'freeze'
        generator_spec = importlib.util.spec_from_file_location('authored_source_generator',
            ROOT / 'examples/factory_lab/extensions/domain-packs/generate.py')
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)
        sources = []
        for domain in ('commerce-small', 'manufacturing-small', 'organization-small'):
            pack = ROOT / 'examples/factory_lab/extensions/domain-packs' / domain
            target = self.freeze / 'sources' / domain
            target.mkdir(parents=True)
            if domain == 'commerce-small':
                shutil.copyfile(pack / 'source.seed.sqlite', target / 'source.sqlite')
            else:
                with sqlite3.connect(target / 'source.sqlite') as con:
                    generator.BUILDERS[domain](con)
            documents = []
            for p in sorted((pack / 'documents').glob('*.txt')):
                shutil.copyfile(p, target / p.name)
                documents.append({'name': p.name, 'bytes': p.stat().st_size,
                    'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
            sources.append({'domain': domain, 'source_sha256': hashlib.sha256((target / 'source.sqlite').read_bytes()).hexdigest(),
                'documents': documents})
        (self.freeze / 'sources/manifest.json').write_text(json.dumps({'datasets': sources}))


```
