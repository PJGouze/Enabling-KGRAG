"""Replay the two Explorer methods gated by the optional GUI marker only."""
import inspect
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "tests"))
from test_explorer import Explorer


class ExplorerWithoutGUI(Explorer):
    test_schema_load_and_dangling_reference = inspect.unwrap(Explorer.test_schema_load_and_dangling_reference)
    test_graph_assets_local_and_payload_escaped = inspect.unwrap(Explorer.test_graph_assets_local_and_payload_escaped)


if __name__ == "__main__":
    names = ("test_schema_load_and_dangling_reference", "test_graph_assets_local_and_payload_escaped")
    suite = unittest.TestSuite(ExplorerWithoutGUI(name) for name in names)
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
