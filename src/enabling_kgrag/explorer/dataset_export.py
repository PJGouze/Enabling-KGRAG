"""Context and dataset export panel backed by the local construction API."""
from io import BytesIO
import json
from zipfile import ZIP_DEFLATED, ZipFile

import streamlit as st

from ..dataset import FORMATS, POLICIES, STRATEGIES, TOPOLOGIES, compose


def render(state, prefix):
    with st.expander("Exploration dataset export"):
        job = st.file_uploader("Verified references and linguistic reports (job JSON)", type="json", key=prefix + "dataset_job")
        sizes = st.text_input("Context sizes (comma-separated, blank for absent Gq)", "32,112", key=prefix + "dataset_sizes")
        weights = st.text_input("Strategy weights (JSON)", json.dumps(dict.fromkeys(STRATEGIES, 1)),
                                key=prefix + "dataset_weights")
        depth = st.number_input("Neighborhood depth", min_value=0, value=1, key=prefix + "dataset_depth")
        fraction = st.number_input("Minimum distractor fraction", min_value=0.0, max_value=0.99,
                                   value=0.0, step=0.05, key=prefix + "dataset_fraction")
        seed = st.number_input("Dataset seed", value=14, step=1, key=prefix + "dataset_seed")
        formats = st.multiselect("Dataset formats", FORMATS, default=["jsonl"], key=prefix + "dataset_formats")
        policy = st.selectbox("Partition policy", ("None", *POLICIES), key=prefix + "dataset_policy")
        split = None
        if policy != "None":
            sizes_json = st.text_input("Partition sizes in records (JSON)", "{}", key=prefix + "dataset_split_sizes")
            topology = st.selectbox("Topology level", TOPOLOGIES, key=prefix + "dataset_topology") if policy == "E" else TOPOLOGIES[0]
            robust = policy == "A" and st.checkbox("Linguistic robustness experiment", key=prefix + "dataset_robust")
            exact = st.checkbox("Require exact partition sizes", value=True, key=prefix + "dataset_exact")
            additional = st.text_input("Additional disjoint dimensions (comma-separated)", key=prefix + "dataset_additional")
        cache_key = prefix + "dataset_bundle"
        if st.button("Build and check dataset", disabled=job is None or state.get("kg") is None,
                     key=prefix + "dataset_build"):
            state.pop(cache_key, None)
            try:
                if policy != "None":
                    split = {"sizes": json.loads(sizes_json), "strategy": policy, "topology": topology,
                             "linguistic_robustness": robust, "exact": exact, "seed": seed,
                             "additional": [x.strip() for x in additional.split(",") if x.strip()]}
                config = {"contexts": {"sizes": [int(v) for v in sizes.split(",") if v.strip()],
                                       "weights": json.loads(weights), "depth": depth,
                                       "min_distractor_fraction": fraction, "seed": seed},
                          "formats": formats, "split": split}
                files, report = compose(state["kg"], json.loads(job.getvalue()), config)
                buffer = BytesIO()
                with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
                    for name, data in files.items():
                        archive.writestr(name, data)
                state[cache_key] = buffer.getvalue(), report, json.loads(files["manifest.json"])
            except (ValueError, KeyError, TypeError, TimeoutError) as error:
                st.error(str(error))
        if cache_key in state:
            data, report, manifest = state[cache_key]
            st.metric("Dataset records", manifest["records"])
            if report:
                st.json({key: report[key] for key in ("status", "distributions", "deficits", "unassigned")})
            st.download_button("Download local dataset bundle", data, "kgqa-dataset.zip", mime="application/zip",
                               key=prefix + "dataset_download")
