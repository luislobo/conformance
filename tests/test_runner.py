import json
from pathlib import Path
import sys
import tempfile
import unittest

import conformance as runner


class RunnerTest(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        directory = Path(sandbox.name)
        self.matrix = directory / 'matrix.json'
        self.rows = directory / 'cases.csv'
        self.rows.write_text("id,rule,input,value\na,double,1,2\nb,double,3,6\n")
        program = """
import json, sys
request = json.load(sys.stdin)
assert all("value" not in c for c in request["cases"])
rows = [dict(id=c["id"], actual=[str(int(c["input"])*2)]) for c in request["cases"]]
reply = dict(run=request["run"], rows=rows)
exec(sys.argv[1])
print(json.dumps(reply))
"""
        self.config = dict(cases="cases.csv", sequence=["a", "b"], outputs=["value"],
                           rules={"double": {"first": "model", "second": "impl"}},
                           adapters={k: [sys.executable, "-c", program, "pass"]
                                     for k in ("first", "second")})

    def run_manifest(self):
        self.matrix.write_text(json.dumps(self.config))
        return runner.check(self.matrix)

    def test_existing_protocol(self):
        self.assertEqual(self.run_manifest(), (2, 2))

    def test_faults(self):
        for fault in ["rows.pop()", "rows.reverse()", "rows.append(rows[0])",
                      "rows[1] = rows[0]", "reply['run']='old'", "rows[0]['actual']=['3']",
                      "sys.exit(4)", "print('garbage')"]:
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, "second"):
                self.config['adapters']['second'][-1] = fault
                self.run_manifest()

    def test_missing_case(self):
        self.rows.write_text("id,rule,input,value\na,double,1,2\n")
        with self.assertRaisesRegex(ValueError, "sequence"):
            self.run_manifest()

    def test_duplicate_key(self):
        self.matrix.write_text('{"cases":"a","cases":"b"}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            runner.check(self.matrix)

    def test_no_blank_reference(self):
        self.config['rules']['double']['first'] = ' '
        with self.assertRaisesRegex(ValueError, 'reference'):
            self.run_manifest()
