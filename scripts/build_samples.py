"""Writes the ten synthetic application forms to api/samples/*.json.

Run from the repo root:  python scripts/build_samples.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sample_data import exceptional, good, poor  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "api", "samples")


def main():
    os.makedirs(OUT, exist_ok=True)
    allsamples = exceptional.SAMPLES + good.SAMPLES + poor.SAMPLES
    assert len(allsamples) == 10
    for s in allsamples:
        path = os.path.join(OUT, f"{s['sample_id']}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(s, fh, indent=1, ensure_ascii=False)
        words = sum(len(a["answer"].split()) for a in s["answers"]) + sum(len(a["text"].split()) for a in s["attachments"])
        print(f"{s['sample_id']}  {s['sample_quality']:<11} {s['organisation']['name']:<40} {words:>5} words, {len(s['attachments'])} attachments")


if __name__ == "__main__":
    main()
