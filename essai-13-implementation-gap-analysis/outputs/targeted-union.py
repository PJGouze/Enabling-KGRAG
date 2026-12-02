from pathlib import Path
from rdflib import RDF, Graph, Namespace, Variable
from rdflib.plugins.sparql.evaluate import evalBGP
from rdflib.plugins.sparql.sparql import QueryContext
from enabling_kgrag import load_kg
from enabling_kgrag.patterns.model import decode_term
import sys
sys.path.insert(0,str(Path('essai-12-C-bis-benchmark-evaluation/C-capacity-aware-composer/controles').resolve()))
from verifier import HERE, KG, read, contract

def check_union(graph, triples, fixed, projection, archived=None):
    if archived is None:
        archived = set()
        for binding in evalBGP(QueryContext(graph, initBindings=fixed), triples):
            witness = frozenset(tuple(binding[t] if isinstance(t, Variable) else t for t in triple) for triple in triples)
            archived.add(witness)
    union = Graph()
    for proof in archived:
        for triple in proof:
            union.add(triple)
    def project(g):
        return {tuple(binding[v] for v in projection) for binding in evalBGP(QueryContext(g, initBindings=fixed), triples)}
    assert project(graph) == project(union)
    assert all(t in graph for t in union)
    return len(project(graph)), len(union)

kg=load_kg(KG)
seen=set()
for artifact in sorted((HERE/'populations').glob('*-*-*.json.gz')):
    if artifact.name == 'nobel-template-scope.json.gz':
        continue
    for row in read(artifact)['pool']:
        if row['instance_id'] in seen:
            continue
        seen.add(row['instance_id'])
        triples, tables, projection=contract(row['answer_query'])
        fixed={Variable(v):decode_term(t) for v,t in row['parameters'].items()}
        triples.sort(key=lambda triple: -sum(not isinstance(t, Variable) or t in fixed for t in triple))
        archived={frozenset(tuple(map(decode_term,t)) for t in proof)
                  for group in row['evidence_by_answer'] for proof in group['proofs']}
        answers,size=check_union(kg.graph,triples,fixed,projection,archived)
        assert answers == row['answer_cardinality']
        assert size == row['proof_union_triple_count']
assert len(seen)==275
print('Nobel-full: 275 source/derived-union answer-preservation checks; historical completeness independently checked by bis-c-rdf.')
del kg

org=Namespace('http://www.w3.org/ns/org#')
m,p,r,d=map(Variable,('m','p','r','d'))
triples=[(m,org.member,p),(m,org.role,r),(m,org.organization,d),(m,RDF.type,org.Membership)]
for path in ('essai-02-queryfy-local/upstream/org.ttl','essai-08-macos-nobel/rejeu/sorties/org-jointure-negative.ttl'):
    graph=load_kg(path).graph
    a,t=check_union(graph,triples,{},[p,r,d])
    assert a>0
    print(f'{path}: typed RDFLib BGP with correlated columns, {a} answer tuples, {t} distinct union triples.')
