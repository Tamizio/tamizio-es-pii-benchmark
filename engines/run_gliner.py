"""Run NVIDIA GLiNER-PII and write predictions in benchmark format.

pip install gliner torch
python engines/run_gliner.py data/es-v0.1.jsonl preds/gliner-pii.jsonl [--threshold 0.3]

Labels: GLiNER is zero-shot over label strings; LABELS below use the label names from the model card where
they exist. Every prediction keeps its score so the scorer can apply higher thresholds.
"""
import argparse
import json
import sys
import time

from gliner import GLiNER

# label string -> benchmark type
LABELS = {
    "first_name": "PERSON", "last_name": "PERSON", "name": "PERSON",
    "email": "EMAIL", "phone_number": "PHONE",
    "street_address": "ADDRESS", "address": "ADDRESS", "city": "ADDRESS", "postcode": "ADDRESS",
    "national_id": "DNI", "ssn": "NSS", "tax_id": "DNI",
    "bank_routing_number": "IBAN", "account_number": "IBAN", "iban": "IBAN",
    "credit_debit_card": "CREDIT_CARD", "date_of_birth": "DATE_OF_BIRTH", "date": "DATE_OF_BIRTH",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--model", default="nvidia/gliner-PII")
    ap.add_argument("--threshold", type=float, default=0.3)
    a = ap.parse_args()
    model = GLiNER.from_pretrained(a.model)
    try:
        import torch
        if torch.cuda.is_available():
            model = model.to("cuda")
    except Exception:
        pass
    labels = list(LABELS)
    t0, n = time.time(), 0
    with open(a.src, encoding="utf-8") as fi, open(a.dst, "w", encoding="utf-8") as fo:
        for line in fi:
            d = json.loads(line)
            ents = model.predict_entities(d["text"], labels, threshold=a.threshold)
            spans = [{"start": e["start"], "end": e["end"], "type": LABELS.get(e["label"], e["label"]),
                      "score": round(float(e["score"]), 4), "engine_label": e["label"]} for e in ents]
            fo.write(json.dumps({"id": d["id"], "spans": spans}, ensure_ascii=False) + "\n")
            n += 1
    print(f"{n} docs in {time.time() - t0:.1f}s, model={a.model}, threshold={a.threshold}", file=sys.stderr)


if __name__ == "__main__":
    main()
