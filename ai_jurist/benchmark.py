"""Reproducible bounded conformance and mutation experiment."""
import copy
from collections import Counter
from .core import *

def benchmark(s):
    bundle = compile_policy(s)
    proof = verify(s,bundle)
    mutants = {}
    def mutate(name, fn):
        b = copy.deepcopy(bundle)
        fn(b)
        try:
            r = verify(s,b)
            mutants[name] = {"detected":not r["equivalent"],"report":r}
        except ValueError as exc:
            mutants[name] = {"detected":True,"schema_rejection":str(exc)}
    def choose(b,decision):
        return next(r for r in b["policy"]["rules"] if r["decision"] == decision)
    def drop(b):
        r = choose(b,"deny")
        b["policy"]["rules"].remove(r)
        del b["trace"][r["id"]]
    mutate("drop_deny_cell",drop)
    mutate("deny_to_allow",lambda b:choose(b,"deny").update(decision="allow"))
    mutate("allow_to_deny",lambda b:choose(b,"allow").update(decision="deny"))
    mutate("remove_evidence_gate",lambda b:choose(b,"allow").update(required_evidence=[]))
    mutate("weaken_predicate",lambda b:choose(b,"allow")["when"].pop())
    mutate("stale_version",lambda b:b["policy"].update(version="old"))
    mutate("wrong_legal_source",lambda b:next(iter(b["trace"].values())).update(source="wrong"))
    def duplicate(b):
        r = copy.deepcopy(choose(b,"deny"))
        original = r["id"]
        r["id"] += "-duplicate"
        b["policy"]["rules"].append(r)
        b["trace"][r["id"]] = b["trace"][original]
    mutate("duplicate_semantics",duplicate)
    # Enumerated baseline decisions on the same fixed domain; no real LLM claims.
    counts = Counter()
    baselines = {x:Counter() for x in ("always_review","always_allow","ignore_exceptions","ignore_evidence")}
    no_ex = copy.deepcopy(s)
    for r in no_ex["rules"]:
        r["exceptions"] = []
    for facts in states(s):
        for ev in evidence_sets(s):
            expected,_ = reference(s,facts,ev)
            counts[expected] += 1
            decisions = {"always_review":"review","always_allow":"allow",
                         "ignore_exceptions":reference(no_ex,facts,ev)[0],
                         "ignore_evidence":reference(s,facts,set(s["evidence_types"]))[0]}
            for name,d in decisions.items():
                baselines[name]["correct"] += int(d==expected)
                baselines[name]["unsafe_relaxation"] += int(PRIORITY[d]<PRIORITY[expected])
                baselines[name]["overrestriction"] += int(PRIORITY[d]>PRIORITY[expected])
    return {"proof":proof,"label_counts":dict(counts),"baseline_counts":{k:dict(v) for k,v in baselines.items()},
            "mutants":mutants,"mutation_score":sum(x["detected"] for x in mutants.values())/len(mutants),
            "limitations":"Synthetic conformance, constructed mutants, no independent jurist labels or model evaluation."}
