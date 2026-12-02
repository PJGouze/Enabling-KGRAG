# Migration

| Surface | Historical | 14-A |
|---|---|---|
| Motif catalogue | `topology_id`, structural and semantic IDs | Existing archive stays readable. Use `Pattern.topology_ids()` or the Explorer for the version 1 identities. |
| Template catalogue | `templates` default or legacy role configurations | Use `--multivariable` and optional `--witness-types-kg`. Catalogue 0.2.0 can contain both template versions. |
| Template | 0.1.0, single `answer_variables` entry, `tpl-` | Templates with two or more columns use 0.2.0 and `tpl-v2-`. Column order follows the role-aware canonicalizer. |
| Instance | 0.1.0, `answer_variable`, RDF terms | 0.2.0, `answer_variables`, RDF tuples both in answers and as witness keys. Instance ID includes the template ID and snapshot, and preserves answer-column positions during input canonicalization. |
| SPARQL | Scalar bag query checked against full binding multiplicity and deduplicated internally | Multicolumn DISTINCT projection, with a separate full-binding BGP/VALUES query for evidence. |
| Consumers | Scalar contracts continue through the existing pipeline | Use `answer_columns` and `answer_terms` for version-neutral reading. Verbalisation emits `unsupported` for multiple columns. Intrinsic tuple counts use `answer_tuple_profile_v1`. |

There is no bulk rewrite. Keep historical catalogues and records at their
original schema versions. Prefer the ordered answer variable list, including
when columns that belong to an automorphism orbit can be interchanged. Always
compare graph-scoped blank nodes within their snapshot.
