# Research protocol (prospective, not preregistered)

## Hypotheses

H1: Bounded semantic verification detects policy mutations that syntax-only validation misses.
H2: A source-linked intermediate representation and counterexamples reduce jurist–engineer review errors versus direct policy drafting.
H3: Verified policies preserve intended authorization decisions in the actual VeriWeave runtime on the declared input abstraction.

Only synthetic H1/H3 engineering experiments are implemented. H2 requires a human study. The legal interpretation remains a separate empirical question.

## Evaluation layers

- TranslationBench: compile typed legal interpretations with explicit applicability, exceptions, precedence and evidence requirements.
- SemanticBench: exhaustive finite-domain conformance, unsafe relaxation and overrestriction counts, source trace mismatches, counterexamples.
- MutationBench: constructed faults; distinguish schema/provenance rejection from semantic detection. Do not generalize mutation score to real legal errors.
- RuntimeBench: compare reference interpreter to real pinned upstream engine using isolated fixtures and audit hash validation.
- JuristBench (planned): two independent qualified legal reviewers annotate source passages and legal applicability, adjudicate disagreements, then separately judge blind action decisions. Collect rationale, uncertainty, time and disagreement. Do not reuse the synthetic oracle as independent legal truth.
- LegalBench, ConflictBench, TemporalBench, MultiAgentBench, TraceabilityBench extensions: multi-law applicability, explicit priority/exception justifications, effective-date evolution, shared resource obligations/delegation, and audit evidence completeness. Current traceability is rule-level, not a complete legal proof.

## Study design

Freeze the primary-law snapshot, case corpus, policy version, model versions and scoring criteria before final evaluation. Hold out entire legal provisions/use cases rather than random paraphrases. Compare direct LLM policy generation, manual engineer drafting, manual joint drafting, and AI-Jurist assisted drafting. Use identical input materials and enforcement target. Randomize/counterbalance human tasks; avoid leakage from authors' labels. Report accuracy and macro-F1 against adjudicated labels, unsafe relaxation conditional on prohibited/review cases, overrestriction, unknown rate, reviewer agreement, review time and confidence intervals clustered by provision. Report failures and disagreements rather than forcing a single legal answer.

## Threats to validity

Finite domains omit continuous, temporal and distributed behavior. Admitted evidence is abstracted; the runtime test uses demo evidence, not cryptographic proof. Shared interpretation semantics can encode the same misconception in both oracle and compiler. Review records are not digital signatures. An engine match is not end-to-end containment. Legal applicability, legal hierarchy, jurisdiction, obligations outside the action gate, source freshness and independent legal adjudication remain open. No human-study result is claimed.

## arXiv working title

AI-Jurist: Verifiable Legal-to-Code Translation for Runtime Governance of Autonomous AI Agents

Proposed contribution: bidirectional review between legal experts and technical implementers, with source-linked executable artifacts, bounded semantic comparison, and counterexamples. Novelty requires further literature review.
