"""Extrait le SPARQL produit, sans corriger la logique de la requête."""
import re


def extract_query(response):
    for candidate in re.split(r"```(?:sparql)?", response, flags=re.IGNORECASE):
        query = candidate.strip()
        if re.match(r"(?:PREFIX|BASE|SELECT|ASK|CONSTRUCT|DESCRIBE)\b", query, re.IGNORECASE):
            return query.removesuffix(";").rstrip()
    return ""
