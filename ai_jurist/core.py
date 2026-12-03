"""Bounded legal interpretation -> VeriWeave policy, with independent checks.
No LLM output, legal sign-off or runtime authorization is implied by a proof.
"""
import copy
import hashlib
import itertools
import json
import re
from datetime import date
from pathlib import Path

PRIORITY = {"allow": 0, "review": 1, "deny": 2}
MAX_STATES = 100_000

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def load(path):
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            require(k not in obj, "duplicate JSON key: " + k)
            obj[k] = v
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)

def write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")

def validate(s):
    require(s["schema"] == "ai-jurist/v1", "unknown schema")
    require(bool(s["scope"].strip()), "scope required")
    require(bool(re.fullmatch(r"[a-zA-Z0-9_-]+", s["id"])), "invalid policy id")
    require(bool(s["version"].strip()), "version required")
    date.fromisoformat(s["effective_from"])
    domains = s["domains"]
    require("action" in domains and len(domains) <= 16, "action domain required")
    size = 1
    for field, values in domains.items():
        require(field == "action" or bool(re.fullmatch(r"context\.[a-zA-Z_][a-zA-Z0-9_]*", field)), "unsupported field")
        require(isinstance(values, list) and values and all(type(v) is str and v for v in values), "nonempty string domain required")
        require(len(set(values)) == len(values), "duplicate domain value")
        size *= len(values)
    ev = s["evidence_types"]
    require(isinstance(ev, list) and all(type(v) is str and v for v in ev) and len(ev) == len(set(ev)), "invalid evidence types")
    require(len(ev) <= 12 and size * 2**len(ev) <= MAX_STATES, "bounded state space too large")
    def clause(c):
        require(isinstance(c, dict), "predicate must be object")
        for field, values in c.items():
            require(field in domains and isinstance(values, list) and values and all(v in domains[field] for v in values), "invalid predicate")
    sources = s["sources"]
    require(bool(sources), "sources required")
    for src in sources.values():
        require(all(type(src[k]) is str and src[k].strip() for k in ("url","provision","snapshot","interpretation")), "missing source provenance")
        date.fromisoformat(src["snapshot"])
    ids = set()
    for r in s["rules"]:
        require(bool(re.fullmatch(r"[a-zA-Z0-9_-]+", r["id"])) and r["id"] not in ids, "invalid or duplicate rule id")
        ids.add(r["id"])
        require(r["source"] in sources and r["decision"] in PRIORITY, "unknown source or decision")
        clause(r["when"])
        require(isinstance(r["exceptions"], list), "exceptions must be list")
        for c in r["exceptions"]:
            clause(c)
        require(isinstance(r["evidence"], list) and len(set(r["evidence"])) == len(r["evidence"]) and all(e in ev for e in r["evidence"]), "unknown/duplicate evidence")
        require(r["decision"] == "allow" or not r["evidence"], "only allow has evidence gates in v1")
    require(bool(ids), "no rules")
    for item in s["non_executable"]:
        require(item["source"] in sources and bool(item["reason"].strip()), "invalid residual obligation")
    return s

def states(s):
    fields = sorted(s["domains"])
    for vals in itertools.product(*(s["domains"][f] for f in fields)):
        yield dict(zip(fields, vals))

def evidence_sets(s):
    e = s["evidence_types"]
    for flags in itertools.product((False, True), repeat=len(e)):
        yield frozenset(x for x, flag in zip(e, flags) if flag)

def reference(s, facts, admitted):
    # Independently specified interpreter of the legal interpretation IR.
    if set(facts) != set(s["domains"]) or any(type(v) is not str or v not in s["domains"][k] for k,v in facts.items()):
        return "review", []
    outcomes, trace = [], []
    for r in s["rules"]:
        applies = all(facts[k] in allowed for k, allowed in r["when"].items())
        exempt = any(all(facts[k] in allowed for k, allowed in ex.items()) for ex in r["exceptions"])
        if applies and not exempt:
            trace.append(r["id"])
            decision = r["decision"]
            outcomes.append("review" if decision == "allow" and not set(r["evidence"]) <= admitted else decision)
    return max(outcomes, key=PRIORITY.get, default="review"), sorted(trace)

def compile_policy(s):
    validate(s)
    # Construct the complement of exception cells using set operations, not the oracle.
    universe = list(states(s))
    keys = sorted(s["domains"])
    index = {tuple(f[k] for k in keys): i for i,f in enumerate(universe)}
    def cells(clause):
        return {index[vals] for vals in itertools.product(*(clause.get(k, s["domains"][k]) for k in keys))}
    rules, trace = [], {}
    for r in s["rules"]:
        active = cells(r["when"])
        for ex in r["exceptions"]:
            active -= cells(ex)
        for i in sorted(active):
            rid = r["id"] + "--" + str(i)
            rules.append({"id":rid,"description":"Research interpretation: "+r["id"],
                          "when":[{"field":k,"operator":"eq","value":universe[i][k]} for k in keys],
                          "decision":r["decision"],"required_evidence":r["evidence"],
                          "min_evidence_score":0.55,"review_queue":"jurist-review",
                          "reason":"Interpretation "+r["id"]+"; source "+r["source"]})
            trace[rid] = {"interpretation":r["id"],"source":r["source"]}
    # Empty compilation must be represented explicitly, not an invalid VeriWeave document.
    require(bool(rules), "all rules unreachable")
    policy = {"id":s["id"],"name":"AI-Jurist research policy","version":s["version"],
              "status":"active","owner":"research-only","effective_from":s["effective_from"],
              "tags":["ai-jurist","research-only"],"rules":rules}
    return {"policy":policy,"trace":trace,"spec_sha256":digest(s)}

def validate_candidate(s, bundle):
    p, trace = bundle["policy"], bundle["trace"]
    require(bundle["spec_sha256"] == digest(s), "interpretation hash mismatch")
    require(set(p) == {"id","name","version","status","owner","effective_from","tags","rules"}, "unexpected policy fields")
    require((p["id"],p["version"],p["effective_from"],p["status"],p["owner"]) ==
            (s["id"],s["version"],s["effective_from"],"active","research-only"), "policy metadata mismatch")
    require(p["name"] == "AI-Jurist research policy" and p["tags"] == ["ai-jurist","research-only"], "policy provenance metadata mismatch")
    ids = set()
    rule_index = {r["id"]:r for r in s["rules"]}
    require(isinstance(p["rules"],list) and p["rules"], "empty policy")
    for r in p["rules"]:
        require(set(r) == {"id","description","when","decision","required_evidence","min_evidence_score","review_queue","reason"}, "unexpected rule fields")
        rid = r["id"]
        require(type(rid) is str and rid not in ids and rid in trace, "invalid trace or duplicate rule")
        ids.add(rid)
        t = trace[rid]
        require(set(t) == {"interpretation","source"} and t["interpretation"] in rule_index, "invalid trace")
        src = rule_index[t["interpretation"]]["source"]
        require(t["source"] == src and r["reason"] == "Interpretation "+t["interpretation"]+"; source "+src, "invalid source provenance")
        require(r["decision"] in PRIORITY and r["min_evidence_score"] == 0.55 and r["review_queue"] == "jurist-review", "unsupported decision semantics")
        require(isinstance(r["required_evidence"],list) and all(e in s["evidence_types"] for e in r["required_evidence"]), "unsupported evidence type")
        seen = set()
        for pred in r["when"]:
            require(set(pred) == {"field","operator","value"} and pred["operator"] == "eq", "unsupported operator")
            f = pred["field"]
            require(f in s["domains"] and f not in seen and pred["value"] in s["domains"][f], "invalid predicate")
            seen.add(f)
        # Exact cells prevent an unverified allow for missing or out-of-domain fields.
        require(seen == set(s["domains"]), "policy cell must cover every domain field")
    require(set(trace) == ids, "orphan trace entries")

def candidate(bundle, facts, admitted):
    outcomes, trace = [], []
    for r in bundle["policy"]["rules"]:
        if all(facts.get(p["field"]) == p["value"] for p in r["when"]):
            d = r["decision"]
            outcomes.append("review" if d == "allow" and not set(r["required_evidence"]) <= admitted else d)
            trace.append(bundle["trace"][r["id"]]["interpretation"])
    return max(outcomes, key=PRIORITY.get, default="review"), sorted(trace)

def verify(s, bundle):
    validate(s)
    validate_candidate(s,bundle)
    mismatches, checked, unsafe, overrestrictive, trace_errors = [], 0, 0, 0, 0
    for facts in states(s):
        for admitted in evidence_sets(s):
            expected, src = reference(s,facts,admitted)
            actual, got = candidate(bundle,facts,admitted)
            checked += 1
            unsafe += int(PRIORITY[actual] < PRIORITY[expected])
            overrestrictive += int(PRIORITY[actual] > PRIORITY[expected])
            trace_errors += int(src != got)
            if (expected,src) != (actual,got):
                if len(mismatches) < 20:
                    mismatches.append({"facts":facts,"admitted":sorted(admitted),"expected":expected,"actual":actual,"expected_trace":src,"actual_trace":got})
    # Explicit invalid-domain and missing-field checks complement the exact-cell invariant.
    first = next(states(s))
    for k in first:
        for facts in ({a:b for a,b in first.items() if a!=k}, {**first,k:"__outside_domain__"}):
            if k in facts and facts[k] in s["domains"][k]:
                continue
            require(candidate(bundle,facts,frozenset())[0] == "review", "unknown state is not fail-closed")
    return {"schema":"ai-jurist-proof/v1","interpretation_sha256":digest(s),
            "bundle_sha256":digest(bundle),"policy_sha256":digest(bundle["policy"]),
            "states_checked":checked,"unsafe_relaxations":unsafe,"overrestrictions":overrestrictive,
            "trace_mismatches":trace_errors,"counterexamples":mismatches,
            "equivalent":not (unsafe or overrestrictive or trace_errors),
            "scope":"Complete finite declared domain, admitted evidence abstraction; not proof of legal correctness.",
            "non_executable":s["non_executable"]}

def review_packet(s,bundle):
    proof = verify(s,bundle)
    require(proof["equivalent"], "candidate failed verification")
    return {"interpretation_sha256":digest(s),"bundle_sha256":digest(bundle),
            "sources":s["sources"],"interpretations":s["rules"],"non_executable":s["non_executable"],
            "review_status":"pending independent jurist and engineer review","proof":proof}

def release_lab(s,bundle,approvals):
    # Approvals are recorded attestations, not authenticated legal signatures.
    proof = verify(s,bundle)
    require(proof["equivalent"], "candidate failed verification")
    require(len(approvals) == 2 and {a["role"] for a in approvals} == {"jurist","engineer"}, "two roles required")
    require(len({a["reviewer"] for a in approvals}) == 2, "independent reviewer identities required")
    for a in approvals:
        require(bool(a["reviewer"].strip()) and a["decision"] == "approve" and
                a["interpretation_sha256"] == digest(s) and a["bundle_sha256"] == digest(bundle),
                "approval absent or stale")
    return {"mode":"isolated-research-only","bundle":bundle,"proof":proof,"approvals":approvals,
            "warning":"Recorded approvals are not authenticated; never deploy as production authorization."}

def policy_bytes(bundle):
    # JSON is a YAML subset and is accepted by the upstream YAML PolicyStore.
    return (json.dumps(bundle["policy"],sort_keys=True,indent=2)+"\n").encode()

def policy_set_hash(bundle):
    # Upstream PolicyStore uses SHA256 of the sorted raw-file content hashes joined by '|'.
    return hashlib.sha256(hashlib.sha256(policy_bytes(bundle)).hexdigest().encode()).hexdigest()
