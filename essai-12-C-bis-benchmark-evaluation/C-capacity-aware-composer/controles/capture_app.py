"""Open the actual Composer controls on a small local demonstration scope."""

from pathlib import Path
import streamlit as st

from enabling_kgrag import Catalogue, load_kg
from enabling_kgrag.explorer.capacity import render

ROOT = Path(__file__).resolve().parents[3]


@st.cache_resource
def inputs():
    return (Catalogue.load(ROOT / "essai-09-pattern-extraction/integration/catalogues/org.json.gz"),
            load_kg(ROOT / "essai-02-queryfy-local/upstream/org.ttl"))


st.set_page_config(page_title="Dataset Composer", layout="wide")
st.title("Dataset Composer")
catalogue, kg = inputs()
st.session_state.update(kg=kg, selection={p["identifiers"]["structural_pattern_id"]
                                          for p in catalogue.document["patterns"]})
render(catalogue, st.session_state, "capture_")
