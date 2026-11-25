"""Lance le graphe du scénario 5 et journalise les mises à jour des nœuds."""
import argparse
import asyncio
import json
import sys
import traceback
from pathlib import Path
from types import SimpleNamespace

QUESTION = "Qui occupe le rôle chief research officer dans le département Research Department ?"


async def run(config):
    from app.scenarios.scenario_5.scenario_5 import graph, scenario

    scenario.config.read_configuration(SimpleNamespace(params=config))
    async for update in graph.astream({"initial_question": QUESTION}, stream_mode="updates"):
        print(json.dumps({"evenement": "mise_a_jour", "donnees": update},
                         ensure_ascii=False, default=lambda item: item.model_dump(mode="json")),
              flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    print(json.dumps({"evenement": "depart", "question": QUESTION, "scenario": 5},
                     ensure_ascii=False), flush=True)
    try:
        asyncio.run(run(args.config))
    except Exception as exc:
        print(json.dumps({"evenement": "erreur", "type": type(exc).__name__, "message": str(exc)},
                         ensure_ascii=False), flush=True)
        traceback.print_exc()
        return 1
    print('{"evenement": "fin"}', flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
