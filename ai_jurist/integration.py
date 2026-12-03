"""Execute emitted policy in the actual pinned VeriWeave engine, in isolation.
Run in Python 3.13 after installing upstream; uses its explicitly demo evidence adapter.
"""
import tempfile
from pathlib import Path
from ai_jurist.core import *

def main():
    from app.audit import AuditLedger
    from app.engine import GovernanceEngine
    from app.evidence import EvidenceVerifier
    from app.models import EvaluationRequest, EvidenceItem
    from app.policy import PolicyStore
    s = load("examples/interpretation.json")
    b = compile_policy(s)
    require(verify(s,b)["equivalent"],"unverified bundle")
    checked = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        policies = root/"policies"
        policies.mkdir()
        (policies/"jurist.yaml").write_bytes(policy_bytes(b))
        engine = GovernanceEngine(PolicyStore(policies),EvidenceVerifier(),AuditLedger(root/"audit.jsonl","lab-test-key"))
        for facts in states(s):
            for ev in evidence_sets(s):
                items = [EvidenceItem(evidence_id=e,source_id="lab-fixture",source_version="1",
                    evidence_type=e,content="Policy section 4 requires documented approval and accountable human oversight.",
                    authority=90,current=True,signed=True) for e in sorted(ev)]
                req = EvaluationRequest(agent_id="lab-agent",action=facts["action"],context={k.split(".")[1]:v for k,v in facts.items() if k.startswith("context.")},evidence=items)
                res = engine.evaluate(req)
                expected,_ = reference(s,facts,ev)
                require(str(res.decision)==expected, f"runtime divergence: {facts}, {ev}, {res.decision}, {expected}")
                require(res.policy_set_hash==policy_set_hash(b),"policy hash divergence")
                checked += 1
        require(engine.audit_ledger.verify()["valid"],"audit chain invalid")
    print(f"Actual VeriWeave runtime: {checked} isolated cases checked")

if __name__ == "__main__":
    main()
