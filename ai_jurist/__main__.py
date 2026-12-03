import argparse
from .core import *
from .benchmark import benchmark

def main():
    parser = argparse.ArgumentParser(description="AI-Jurist bounded research verification")
    parser.add_argument("--spec",default="examples/interpretation.json")
    parser.add_argument("--out",default="results")
    parser.add_argument("--candidate",help="Verify an externally edited JSON bundle")
    args = parser.parse_args()
    s = load(args.spec)
    b = load(args.candidate) if args.candidate else compile_policy(s)
    out = Path(args.out)
    p = verify(s,b)
    write(out/"proof.json",p)
    if not p["equivalent"]:
        raise SystemExit("Verification failed; see proof.json")
    write(out/"bundle.json",b)
    write(out/"review-packet.json",review_packet(s,b))
    write(out/"benchmark.json",benchmark(s))
    # No automatic deployment or active YAML export; use integration test in temporary directory.
    print(json.dumps({"equivalent":p["equivalent"],"states":p["states_checked"],"results":str(out)},indent=2))

if __name__ == "__main__":
    main()
