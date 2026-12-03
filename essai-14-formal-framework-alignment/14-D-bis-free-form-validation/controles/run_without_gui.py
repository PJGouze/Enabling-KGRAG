"""Run unchanged non-GUI test bodies when the optional Streamlit import is absent."""
import inspect
from pathlib import Path
import sys
import types
import unittest

path = Path(sys.argv[1])
sys.path.insert(0, str(path.parent))
source = path.read_text()
statement = "from streamlit.testing.v1 import AppTest"
if source.count(statement) != 1:
    raise ValueError(f"Unexpected GUI dependency in {path}")
module = types.ModuleType("optional_gui_suite")
module.__file__ = str(path)
sys.modules[module.__name__] = module
exec(compile(source.replace(statement, "# Streamlit unavailable", 1), str(path), "exec"), module.__dict__)
suite = unittest.defaultTestLoader.loadTestsFromModule(module)
for group in suite:
    for case in group:
        method = getattr(type(case), case._testMethodName)
        if "AppTest" in inspect.getsource(method):
            name = case._testMethodName

            def skip_gui(self):
                self.skipTest("Streamlit unavailable")

            setattr(type(case), name, skip_gui)
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
