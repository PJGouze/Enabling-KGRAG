# Local model comparison

The workspace Python lacks Torch, Transformers, MLX and llama.cpp bindings. The machine already has the Ollama executable and local caches. Without downloads, loopback smoke tests successfully generated short outputs with gemma3:1b, gemma3:4b and llama3.2:latest. The manifest and smoke artifact identify the exact cached revisions. The sandbox denied a loopback bind on the first attempt. The model study ran after authorization with a temporary local server, cloud features disabled and no external endpoint.

The paired sample contains 11 references from the 109-instance population, selected deterministically by snapshot, answerability and arity. It has eight positives, three verified negatives, nine star and two cycle instances. Direct motifs appear in the full deterministic population. Arms use the same instances.

| Arm | Generated instances | Distinct formulations | Automatically accepted |
|---|---:|---:|---:|
| Canonical 12-D baseline | 1 | 1 | 0 under the new grammar |
| gemma3:1b, first attempt | 11 | 11 | 0 |
| gemma3:1b, one possible correction | 11 | 21 | 0 |

Gemma used temperature 0, seed 14 for the first attempt, seed 15 for the retry and at most 192 generated tokens. Ten of eleven paired first texts were byte-identical across the two arms. The one-pass arm took about 74 seconds and the retry arm about 104 seconds of summed client wall time in this run. The Python process peaked at about 190 MiB RSS, excluding the separate Ollama process. Retry recovery was zero. In the revised prompt run, all generated attempts were out of the supported independent parsing grammar. One attempt per arm also triggered a reference check. The model produced nonempty text without independently validated wording.

An exploratory prompt was copied nearly verbatim. Its lexical audit detected six loopback calls containing a reference-answer alias inside an authorized compound Nobel label. These earlier prompts and raw responses remain in the local diagnostic archive. The revised prompt removes the literal example and uses the opaque award-label policy and a preflight screen. The audit found zero such lexical disclosures in 33 revised calls. This measurement is limited to the lexical audit, and does not establish absence of implicit disclosure through a source anchor or model knowledge.

The controlled English arm provides a reproducible structural baseline for validation. The nine intentionally invalid controls include a different contract with the same snapshot answers. This fixture is not a calibrated estimate of natural-language validator accuracy.
