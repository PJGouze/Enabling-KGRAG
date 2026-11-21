"""Produit une copie instrumentée du pipeline, avec des instantanés atomiques."""
import sys
from pathlib import Path

source, destination = map(Path, sys.argv[1:])
code = source.read_text()
insertions = {
    '    def update_meta(self):': '''    def checkpoint(self, directory, data):
        temporary = Path(directory) / "partial.json.tmp"
        with temporary.open("w") as fp:
            json.dump({"meta": self._result_dict["meta"], "data": data}, fp, indent=2)
        temporary.replace(Path(directory) / "partial.json")

''',
    '                missing_questions = self.n_questions - len(questions)': '''                pending = self._result_dict["data"] + questions
                indexed = [dict(item, index=i) for i, item in enumerate(pending, 1)]
                self.checkpoint(self.QUESTIONS_ONLY_PATH, indexed)
''',
}
for anchor, addition in insertions.items():
    if code.count(anchor) != 1:
        raise ValueError(anchor)
    code = code.replace(anchor, addition + anchor)
for anchor, directory in (
    ('q["generated_answers"][cp] = response', "QUESIONS_WITH_ANSWERS_PATH"),
    ('q["generated_queries"][cp] = response', "QUESIONS_WITH_QUERIES_PATH"),
    ('"error": str(e)\n                    }', "EXECUTED_QUERIES_PATH"),
):
    if code.count(anchor) != 1:
        raise ValueError(anchor)
    code = code.replace(
        anchor, anchor + f'\n                self.checkpoint(self.{directory}, self._result_dict["data"])'
    )
query = '                    item["sparql_result_sets"][k] = {\n                        "cleaned_query": query,    \n                        "result": list(g.query(query))'
if code.count(query) != 1:
    raise ValueError("Point d’insertion RDF introuvable")
code = code.replace(
    query,
    '                    rows = list(g.query(query))\n'
    '                    item["sparql_result_sets"][k] = {\n'
    '                        "cleaned_query": query,\n'
    '                        "rdf_terms": [[term.n3() if term is not None else None for term in row] for row in rows],\n'
    '                        "result": rows',
)
compile(code, str(destination), "exec")
destination.write_text(code)
