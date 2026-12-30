"""Run CalibProof v0.2 synthetic measurement experiments."""
import argparse
import csv
import json
from pathlib import Path
from .measurement import Setup, audit

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--adc-bits",type=int,nargs="+",default=[8,12,16])
    p.add_argument("--fraction-bits",type=int,nargs="+",default=[2,3,4,6,8])
    p.add_argument("--noise-uv",type=int,nargs="+",default=[0,1000])
    p.add_argument("--out",type=Path,default=Path("results_v02"))
    a=p.parse_args()
    rows=[audit(Setup(bits,fraction,noise)) for bits in a.adc_bits
          for fraction in a.fraction_bits for noise in a.noise_uv]
    a.out.mkdir(parents=True,exist_ok=True)
    fields=("adc_bits","fraction_bits","output_width","noise_uv","pairs","joint",
            "marginal","nominal","nominal_false_certainty","marginal_missed_separation",
            "minimum_test_count","min_suite_uv")
    (a.out/"analysis.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")
    with (a.out/"summary.csv").open("w",newline="",encoding="utf-8") as fp:
        writer=csv.DictWriter(fp,fieldnames=fields)
        writer.writeheader()
        for result in rows:
            row={k:result[k] for k in fields}
            row["min_suite_uv"]=" ".join(map(str,row["min_suite_uv"]))
            writer.writerow(row)
    print("CalibProof v0.2 - ideal ADC and fixed-point experiment")
    print("ADC | frac | noise uV | exact | marginal | nominal | min tests")
    for r in rows:
        print(f"{r['adc_bits']:3} | {r['fraction_bits']:4} | {r['noise_uv']:8} | "
              f"{r['joint']:2}/{r['pairs']} | {r['marginal']:2}/{r['pairs']}    | "
              f"{r['nominal']:2}/{r['pairs']}   | {r['minimum_test_count']:2}")
    print(f"Saved {a.out/'summary.csv'} and {a.out/'analysis.json'}")
if __name__=="__main__":
    main()
