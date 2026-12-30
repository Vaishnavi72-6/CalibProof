"""Generate deterministic research artifacts from the finite toy model."""
import argparse
import csv
import json
from pathlib import Path
from .core import analyze, DEFAULT_STEPS

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--noise", type=int, nargs="+", default=[0, 1],
                        help="integer pre-quantization noise bounds")
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if any(n < 0 for n in args.noise):
        parser.error("noise bounds must be nonnegative")
    args.out.mkdir(parents=True, exist_ok=True)
    results = [analyze(step, n) for n in args.noise for step in DEFAULT_STEPS]
    (args.out / "analysis.json").write_text(json.dumps(results, indent=2)+"\n")
    fields = ["noise_bound", "step", "pairs", "joint", "marginal", "nominal",
              "nominal_false_certainty", "marginal_missed_separation",
              "minimum_test_count", "min_suite"]
    with (args.out / "summary.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        for result in results:
            row = {k: result[k] for k in fields if k in result}
            row["minimum_test_count"] = len(result["min_suite"])
            row["min_suite"] = " ".join(map(str, result["min_suite"]))
            writer.writerow(row)
    print("CalibProof v0.1 — synthetic finite-model analysis")
    print("noise | step | exact | marginal | nominal | minimum suite")
    for r in results:
        print(f"{r['noise_bound']:5} | {r['step']:4} | {r['joint']}/{r['pairs']}  "
              f" | {r['marginal']}/{r['pairs']}      | {r['nominal']}/{r['pairs']}     "
              f" | {r['min_suite']}")
    print(f"Saved {args.out / 'summary.csv'} and {args.out / 'analysis.json'}")

if __name__ == "__main__":
    main()
