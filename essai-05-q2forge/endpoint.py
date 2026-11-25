"""Endpoint SPARQL en lecture seule, lié à la boucle locale."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parserutils import CompValue

from rejouer import SOURCE, charger


def distant(node):
    if isinstance(node, CompValue):
        return (
            node.name == "ServiceGraphPattern"
            or bool(node["datasetClause"] if "datasetClause" in node else None)
            or any(distant(value) for value in node.values())
        )
    if isinstance(node, (list, tuple)):
        return any(distant(item) for item in node)
    return False


class Sparql(BaseHTTPRequestHandler):
    def do_GET(self):
        self.answer(parse_qs(urlsplit(self.path).query).get("query", [""])[0])

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8")
        if self.headers.get_content_type() == "application/sparql-query":
            self.answer(body)
        else:
            self.answer(parse_qs(body).get("query", [""])[0])

    def answer(self, text):
        if urlsplit(self.path).path != "/sparql":
            self.send_error(404)
            return
        try:
            query = prepareQuery(text)
            if distant(query.algebra):
                raise ValueError("Le jeu de données est exclusivement local")
            result = self.server.graph.query(query)
            if result.type in {"SELECT", "ASK"}:
                formats = (
                    ("text/csv", "csv"), ("application/sparql-results+xml", "xml"),
                    ("application/sparql-results+json", "json"),
                )
                mime, format_ = next(
                    (pair for pair in formats if pair[0] in self.headers.get("Accept", "")), formats[-1]
                )
            else:
                mime, format_ = "text/turtle", "turtle"
            payload = result.serialize(format=format_)
        except Exception as exc:
            self.send_error(400, str(exc))
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 8055), Sparql) as server:
        server.graph = charger(SOURCE)
        print(f"{len(server.graph)} triplets sur http://127.0.0.1:8055/sparql", flush=True)
        server.serve_forever()
