# Validation and review protocol

The deterministic entailment check compares both directions of the declared controlled-English obligation inventory. It tests dropped and extra clauses, answer ordering, polarity-neutral phrasing indirectly through the reference check, relation direction and reused item identities. The independent grammar parser reconstructs RDF atoms and role bindings from the text and the public label index. A candidate is automatically accepted only if both components confirm the contract and the reference-aware lexical checks detect neither disclosure nor an unjustified existence claim. Free-form questions outside the parser's grammar remain indeterminate unless a check can reject them. This is a conservative grammar-based validator without a calibrated free-text NLI model.

Each attempted candidate and its two validations are retained. The next backend invocation receives only allowlisted frame/grammar repair codes. It never receives reference-assisted warnings or their contents. The deterministic retry control repairs an omitted clause. The local model pilot measures recovery separately.

## Review sequence

1. Annotator A and annotator B work independently on the same pending question. First rate naturalness from 1 to 5 using the wording alone. The GUI records this rating before showing the contract.
2. Reveal the semantic frame and score fidelity from 1 to 5. Check ordered answer roles, inputs, relations and directions, class clauses, shared referents, ambiguity, and added assumptions.
3. Record accept, reject or indeterminate, with active review person-time. Neither annotator sees the other initial decision. Use distinct reviewer IDs. Agreement can resolve the item directly. A third reviewer adjudicates disagreement after the two initial ratings.
4. The adjudicator may correct the wording, with correction time recorded separately. A corrected question receives a new ID, runs both automatic validators again and returns to a pending review state. Confirmed contract mismatches or reference safety findings cannot be accepted by review.
5. Report review, correction and adjudication person-time independently, agreement and Cohen's kappa where defined, correction rate and person-time per human-accepted question. Real annotation and timings are pending.

Automatic mode needs no human input. Semi-automatic mode queues generated text with an unresolved or negative automatic decision. Systematic mode queues every generated formulation. An instance with no candidate is represented by its generation disposition and contributes to formal attrition.
