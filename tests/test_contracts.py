import json
from pathlib import Path
import sys
import tempfile
import unittest

from contracts import discover, plan, select
from engines import execute, validate


class ExternalContract(unittest.TestCase):
    """An unrelated rule uses only the public file and subprocess interfaces."""
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.home = self.root / ".conformance" / "toggle"
        self.home.mkdir(parents=True)
        self.flag = self.home / "ran"
        (self.home / "input.csv").write_text("id,rule,input,out\nx,invert,1,0\n")
        (self.home / "switch.py").write_text("""
import json,sys
from pathlib import Path
Path('ran').touch()
req=json.load(sys.stdin)
if 'cases' in req:
    x=int(req['cases'][0]['input'])
    out=1-x if sys.argv[1]=='a' else x^1
    print(json.dumps(dict(run=req['run'],rows=[dict(id='x',actual=[str(out)])])))
else:
    print(json.dumps(dict(run=req['run'],status='pass',checks=['two-values'],details={})))
""")
        matrix = dict(cases='input.csv', sequence=['x'], outputs=['out'],
                      rules={'invert': {'a': 'subtract', 'b': 'xor'}},
                      adapters={n: [sys.executable, 'switch.py', n] for n in 'ab'})
        (self.home / "matrix.json").write_text(json.dumps(matrix))
        self.spec = dict(version=1, id="logic.flip", matrix="matrix.json", inputs=["switch.py"],
                         rules=["invert"], adapters=["a", "b"], assumptions=["binary input"])
        self.original = self.spec.copy()
        self.path = self.home / 'contract.json'

    def pick(self):
        self.path.write_text(json.dumps(self.spec))
        return select(self.root, "logic.flip")[0]

    def test_external_rule_without_plugins(self):
        c = self.pick()
        self.assertEqual(plan(c)['cases'], 1)
        self.assertFalse(self.flag.exists())
        data = execute(c)
        self.assertTrue(self.flag.exists())
        self.assertEqual(data['scenarios'], {'cases': 1, 'adapters': 2})
        self.assertEqual(data["engines"], {})
        validate(c, data)
        with self.assertRaisesRegex(ValueError, "proof"):
            execute(c, "prove")
        (self.home / 'switch.py').write_text('pass')
        with self.assertRaisesRegex(ValueError, "stale"):
            validate(c, data)

    def test_receipt_bound_to_run_and_checks(self):
        hook = dict(command=[sys.executable, "switch.py"], checks=["two-values"], scope="truth table")
        self.spec["engines"] = {"truth": hook}
        self.assertIn("truth", execute(self.pick())["engines"])
        hook["checks"] = ["not-checked"]
        with self.assertRaisesRegex(ValueError, "checks"):
            execute(self.pick())
        hook["command"] = [sys.executable, "-c", "print('{\"run\":\"old\"}')"]
        with self.assertRaisesRegex(ValueError, "stale"):
            execute(self.pick())

    def test_reject_unsafe_and_unknown_fields(self):
        for edit in [dict(version=2), dict(version=True), dict(inputs=['../x']), dict(matrix='/tmp/x'),
                     dict(engnes={}), dict(engines={"proof": {}}), dict(adapters=['a','c']),
                     dict(rules=['other']), dict(id='')]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                self.spec = self.spec | edit
                try:
                    self.pick()
                finally:
                    self.spec = self.original.copy()
        self.assertFalse(self.flag.exists())

    def test_duplicate_contract_ids(self):
        self.pick()
        (self.home / "duplicate.contract.json").write_bytes(self.path.read_bytes())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            discover(self.root)
