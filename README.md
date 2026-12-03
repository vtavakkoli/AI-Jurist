# AI-Jurist

**Verifiable legal-to-code translation for runtime governance of autonomous AI agents.**

[![CI](https://github.com/vtavakkoli/AI-Jurist/actions/workflows/ci.yml/badge.svg)](https://github.com/vtavakkoli/AI-Jurist/actions/workflows/ci.yml)

Companion research to [VeriWeave Govern](https://github.com/vtavakkoli/veriweave-govern), pinned for integration at `b3eee8d563d67ae9c29d14694cf2edc3ba427e8b`. The upstream repository is unchanged.

## Research question

Can a legal expert and an engineer inspect the same explicit interpretation, detect semantic drift in its executable policy, and trace runtime decisions back to the interpretation? Formal equivalence does **not** establish that the interpretation is legally correct.

```mermaid
flowchart TD
 L[Primary legal source] --> J[Jurist interpretation and applicability]
 J --> I[Finite typed obligation IR]
 I --> C[Deterministic policy compiler]
 I --> V[Independent bounded interpreter]
 C --> V
 V -->|counterexample| J
 V -->|equivalent| R[Hash-bound review packet]
 R --> H[Separate legal and engineering review]
 H --> W[Isolated VeriWeave runtime experiment]
 W --> A[Audit and traceability]
```

## Run

Python 3.10+ for the standard-library core; Python 3.13 for actual upstream integration.

```bash
git clone https://github.com/vtavakkoli/AI-Jurist.git
cd AI-Jurist
python -m unittest discover -s tests -v
python -m ai_jurist --spec examples/interpretation.json --out results
```

Outputs: bundle.json, proof.json, review-packet.json, benchmark.json. The proof checks every combination of declared facts and admitted evidence types. The reference interpreter and compiler are separate implementations of the same interpretation. Eight constructed policy mutations probe semantic drift and schema/provenance rejection. Results are synthetic engineering conformance only.

Actual upstream integration (Python 3.13, isolated demo evidence only):

```bash
git clone https://github.com/vtavakkoli/veriweave-govern.git ../veriweave-govern
git -C ../veriweave-govern checkout b3eee8d563d67ae9c29d14694cf2edc3ba427e8b
python -m pip install -e ../veriweave-govern
python -m ai_jurist.integration
```

The example is a hypothetical local policy inspired by EU AI Act Article 14, with a residual Article 12 logging obligation that cannot be discharged by per-action authorization. Its effective date is a laboratory parameter, not a statement of statutory applicability. Exceptions in the local policy are illustrative, not legal exceptions. Unknown/missing facts route to review; an upstream allow requires admitted evidence. The demo adapter is not trustworthy for production.

The compiler emits VeriWeave-compatible policy documents inside a research bundle, not into a live policy directory. Review packets bind the policy and interpretation hashes; `release_lab` checks two distinct role records and matching hashes, but does not authenticate identities. The integration harness uses only a temporary isolated policy store and no tool execution.

## Research roadmap

See [research protocol](docs/RESEARCH.md). Planned: independent legal annotations and adjudication, formal applicability dates/temporal policies, richer deontic and temporal logic, SMT certificates, real LLM/manual policy baselines, multi-agent delegation and shared-state constraints, signed approvals and trusted enforcement adapter. No claim of production readiness or regulatory certification.

## References

- Regulation (EU) 2024/1689, [consolidated text 27 July 2026](https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27), Arts. 12 and 14.
- Code-ifying the Law: How Disciplinary Divides Afflict the Development of Legal Software, [ACM DOI](https://doi.org/10.1145/3686937).
- Catala: A Programming Language for the Law, [ACM DOI](https://doi.org/10.1145/3473582).
- OECD, Cracking the Code: Rulemaking for Humans and Machines, [DOI](https://doi.org/10.1787/3afe6ba5-en).
