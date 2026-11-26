"""Rejeu local de l’inventaire, de l’extrait et des exemples SPARQL."""
import argparse
from hashlib import sha256
from pathlib import Path

from rdflib.compare import isomorphic

from acquisition import graph_from_bindings, write_nt
from echantillonner import canonicalize, sample
from inventorier import ROOT, inspect, load, ontology, save

PREFIXES = """
PREFIX n: <http://data.nobelprize.org/terms/>
PREFIX dct: <http://purl.org/dc/terms/>
"""
MODEL = """
?prix a n:NobelPrize ; dct:hasPart ?attribution ; n:laureate ?laureat ;
      n:year ?annee ; n:category ?categorie .
?attribution a n:LaureateAward ; n:laureate ?laureat .
?laureat a n:Laureate .
"""
QUERIES = {
    "directe": "SELECT ?laureat WHERE { ?prix n:laureate ?laureat } ORDER BY ?laureat",
    "chaine": "SELECT ?attribution ?laureat WHERE { ?prix dct:hasPart ?attribution . ?attribution n:laureate ?laureat } ORDER BY ?attribution ?laureat",
    "etoile": "SELECT ?annee ?categorie ?attribution WHERE { ?prix n:year ?annee ; n:category ?categorie ; dct:hasPart ?attribution } ORDER BY ?attribution ?annee ?categorie",
    "conjonction": f"SELECT ?attribution ?laureat ?annee ?categorie WHERE {{ {MODEL} }} ORDER BY ?attribution ?laureat ?annee ?categorie",
    "preuves_alternatives": """SELECT ?laureat ?voie ?attribution WHERE {
        { ?prix n:laureate ?laureat . BIND("directe" AS ?voie) }
        UNION
        { ?prix dct:hasPart ?attribution . ?attribution n:laureate ?laureat . BIND("attribution" AS ?voie) }
    } ORDER BY ?laureat ?voie ?attribution""",
    "reponses_multiples": "SELECT DISTINCT ?laureat WHERE { ?prix dct:hasPart ?attribution . ?attribution n:laureate ?laureat } ORDER BY ?laureat",
}


def examples(root, source, extract):
    common = f"""SELECT ?prix WHERE {{ {MODEL} }}
        GROUP BY ?prix HAVING(COUNT(DISTINCT ?laureat) >= 2) ORDER BY STR(?prix) LIMIT 1"""
    row, = extract.query(PREFIXES + common)
    prize = row.prix
    results = {"prix": str(prize), "exemples": {}}
    for name, body in QUERIES.items():
        query = PREFIXES + body.replace("WHERE {", f"WHERE {{ VALUES ?prix {{ {prize.n3()} }}", 1) + "\n"
        path = root / "controles" / f"{name}.rq"
        path.write_text(query)
        runs = {key: [{k: v.n3() for k, v in row.asdict().items()} for row in g.query(query)]
                for key, g in (("source", source), ("extrait", extract))}
        assert runs["source"] and runs["extrait"]
        if name == "reponses_multiples":
            assert len(runs["extrait"]) >= 2
        if name == "preuves_alternatives":
            for laureat in {r["laureat"] for r in runs["extrait"]}:
                voies = {r["voie"] for r in runs["extrait"] if r["laureat"] == laureat}
                if voies == {'"directe"', '"attribution"'}:
                    break
            else:
                raise ValueError("Aucune réponse commune aux deux voies")
        results["exemples"][name] = runs
    save(root / "controles/resultats.json", results)


def compare(full, small):
    comparison = {}
    for field in ("classes", "predicats"):
        all_counts, small_counts = full[field], small[field]
        n, m = sum(all_counts.values()), sum(small_counts.values())
        shifts = {key: small_counts.get(key, 0) / m - value / n for key, value in sorted(all_counts.items())}
        comparison[field] = {
            "source": len(all_counts), "extrait": len(small_counts),
            "non_observes": sorted(all_counts.keys() - small_counts.keys()),
            "distance_variation_totale": sum(abs(v) for v in shifts.values()) / 2,
            "ecarts_de_parts_extrait_moins_source": shifts,
        }
    comparison["effectifs"] = {
        k: {"source": full[k], "extrait": small[k]} for k in ("triplets", "uri", "sujets", "noeuds_anonymes")
    }
    comparison["structure"] = {k: {"source": full["structure"][k], "extrait": small["structure"][k]}
                               for k in ("degre_entrant", "degre_sortant", "composantes", "principales_composantes")}
    return comparison


def main(root):
    for directory in ("extraits", "statistiques", "controles"):
        (root / directory).mkdir(exist_ok=True)
    source, loading = load(root / "sources/nobel.nt", "nt")
    assert set(canonicalize(source)) == set(canonicalize(graph_from_bindings(root / "sources/instances-select.json", loading["triplets"])))
    schema, schema_loading = load(root / "ontologies/nobel.rdf", "xml")
    extract, info = sample(source)
    path = root / "extraits/nobel-small.nt"
    write_nt(extract, path)
    reread, _ = load(path, "nt")
    assert isomorphic(extract, reread)
    info["sha256"] = sha256(path.read_bytes()).hexdigest()
    info["relecture_isomorphe"] = True
    save(root / "extraits/echantillonnage.json", info)
    full_stats, small_stats = inspect(source), inspect(extract)
    save(root / "statistiques/complet.json", full_stats)
    save(root / "statistiques/extrait.json", small_stats)
    save(root / "statistiques/comparaison.json", compare(full_stats, small_stats))
    save(root / "statistiques/ontologie.json", ontology(canonicalize(schema), source))
    save(root / "statistiques/chargement.json", {"instances": loading, "ontologie": schema_loading})
    examples(root, source, extract)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--racine", type=Path, default=ROOT)
    main(parser.parse_args().racine)
