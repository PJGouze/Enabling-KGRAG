"""Instrumente les mises à jour LangGraph et les scores FAISS sans modifier les décisions."""
import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from langchain_community.vectorstores import FAISS

original = FAISS.similarity_search_with_score


def trace(kind, payload):
    print(json.dumps({"type": kind, "donnees": payload}, ensure_ascii=False,
                     default=lambda value: value.model_dump(mode="json")), flush=True)


def scored(self, query, *args, **kwargs):
    results = original(self, query, *args, **kwargs)
    trace("similarite", {"texte": query, "classe_distance": [
        [document.page_content, float(score)] for document, score in results
    ]})
    return results


async def main():
    from app.scenarios.scenario_5.scenario_5 import graph, scenario

    FAISS.similarity_search_with_score = scored
    scenario.config.read_configuration(SimpleNamespace(params=Path(sys.argv[1])))
    trace("question", sys.argv[2])
    async for update in graph.astream({"initial_question": sys.argv[2]}, stream_mode="updates"):
        trace("noeud", update)
    trace("fin", None)


if __name__ == "__main__":
    asyncio.run(main())
