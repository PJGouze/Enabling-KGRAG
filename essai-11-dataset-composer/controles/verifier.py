"""Validate archived generation plans with JSON Schema and semantic replay."""
from importlib.resources import files
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from enabling_kgrag import Catalogue
from enabling_kgrag.sampling import validate_plan

RUN = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((RUN / "manifest.json").read_text())
    schema = json.loads(files("enabling_kgrag.sampling").joinpath("schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    catalogues = {info["graph_sha256"]: Catalogue.load(RUN.parent / info["catalogue_file"])
                  for info in manifest["inputs"].values()}
    for path in sorted((RUN / "plans").glob("*.json")):
        raw = path.read_text()
        assert "/Users/" not in raw and "/home/" not in raw and "file:///" not in raw
        plan = json.loads(raw)
        validator.validate(plan)
        validate_plan(catalogues[plan["selection"]["graph_sha256"]], plan)
        print(path.name, "OK")


if __name__ == "__main__":
    main()
