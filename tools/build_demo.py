"""Build offline browser evidence from a verified final-validation folder."""
import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calibproof.final_verify import verify_folder


def build(folder, out):
    folder = Path(folder)
    counts = verify_folder(folder)
    meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    proofs = json.loads((folder / "proofs.json").read_text(encoding="utf-8"))
    with (folder / "summary.csv").open(newline="", encoding="utf-8") as f:
        summaries = {r["case"]: r for r in csv.DictReader(f)}
    timings = {}
    if (folder / "matched_timings.csv").is_file():
        with (folder / "matched_timings.csv").open(newline="", encoding="utf-8") as f:
            timings = {r["case"]: r for r in csv.DictReader(f)}
    cases = []
    for row in proofs:
        c = row["case"]
        lazy = row["lazy"]
        s = summaries[c["case"]]
        cases.append({
            "case": c, "inputs_uv": row["inputs_uv"], "code_intervals": row["code_intervals"],
            "summary": s, "timing": timings.get(c["case"]),
            "selected": lazy["selected_indices"], "full": lazy["full"],
            "clauses": lazy["clauses"], "iterations": lazy["iterations"],
            "verification": row["lazy_verification"],
            "explicit_selected": row["explicit"]["selected_indices"],
            "greedy_selected": row["greedy"]["selected_indices"],
        })
    # No audit count inferred from the unit tests or logs; optional audit is a separate file.
    data = {"machine": meta["machine"], "python": meta["python"], "repeats": meta["repeats"],
            "verified": list(counts), "source": folder.name, "cases": cases}
    encoded = json.dumps(data, separators=(",", ":"), ensure_ascii=True).replace("<", "\\u003c")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("window.CALIBPROOF_DATA = " + encoded + ";\n", encoding="utf-8")
    return len(cases)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", type=Path, default=ROOT / "results_final_validation")
    p.add_argument("--out", type=Path, default=ROOT / "docs" / "data.js")
    a = p.parse_args()
    print(f"Exported {build(a.folder, a.out)} verified cases to {a.out}")
