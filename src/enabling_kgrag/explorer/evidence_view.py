"""Present grounded evidence independently of abstract pattern graphs."""
from enabling_kgrag import pattern_query, proof_view
from enabling_kgrag.catalogue import pattern_from_view
from enabling_kgrag.patterns.model import decode_term


def witness_view(witness):
    return proof_view([tuple(map(decode_term, triple)) for triple in witness["triples"]])


def witness_fields(record, witness):
    pattern = pattern_from_view(record["graph"])
    return {
        "binding": witness["binding"], "triples": witness["triples"],
        "verification": record["validation"]["witness_status"],
        "sparql": pattern_query(pattern),
        "constraints": record["effective_constraints"],
    }
