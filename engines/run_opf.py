"""Run OpenAI Privacy Filter (open weights, Apache 2.0) and write predictions in benchmark format.

pip install transformers torch huggingface_hub
python engines/run_opf.py data/es-v0.1.jsonl preds/openai-privacy-filter.jsonl --revision 7ffa9a043d54d1be65afb281eddf0ffbe629385b

The model emits 33 BIOES token classes (B-/I-/E-/S- for 8 labels, plus O) decoded with a constrained Viterbi
pass whose transition biases come from viterbi_calibration.json ("default" operating point). The HF pipeline's
aggregation only understands B-/I- prefixes, so this script decodes like the reference implementation
(github.com/openai/privacy-filter, opf/_core/decoding.py, commit f7f00ca7). Span score = mean token probability.
Labels are mapped to benchmark types by keyword; OPF has no DNI/NIE/NSS/card labels and tags them account_number.
"""
import argparse
import json
import sys
import time

import torch
from huggingface_hub import hf_hub_download
from transformers import AutoModelForTokenClassification, AutoTokenizer

KEYWORDS = [("person", "PERSON"), ("name", "PERSON"), ("email", "EMAIL"), ("phone", "PHONE"),
            ("address", "ADDRESS"), ("date", "DATE_OF_BIRTH"), ("account", "IBAN"), ("card", "CREDIT_CARD")]
NEG_INF = -1e9
BIAS_KEYS = ("transition_bias_background_stay", "transition_bias_background_to_start",
             "transition_bias_inside_to_continue", "transition_bias_inside_to_end",
             "transition_bias_end_to_background", "transition_bias_end_to_start")


def map_label(lbl):
    low = lbl.lower()
    for k, v in KEYWORDS:
        if k in low:
            return v
    return lbl


def split_tag(lbl):
    return ("O", None) if lbl == "O" else (lbl[0], lbl[2:])


def build_tables(id2label, biases):
    n = len(id2label)
    tags = [split_tag(id2label[i]) for i in range(n)]
    start = torch.full((n,), NEG_INF)
    end = torch.full((n,), NEG_INF)
    trans = torch.full((n, n), NEG_INF)
    for i, (t, s) in enumerate(tags):
        if t in ("B", "S", "O"):
            start[i] = 0.0
        if t in ("E", "S", "O"):
            end[i] = 0.0
        for j, (t2, s2) in enumerate(tags):
            if t in ("O", "E", "S"):
                if t2 == "O":
                    trans[i, j] = biases["transition_bias_background_stay"] if t == "O" else biases["transition_bias_end_to_background"]
                elif t2 in ("B", "S"):
                    trans[i, j] = biases["transition_bias_background_to_start"] if t == "O" else biases["transition_bias_end_to_start"]
            elif t in ("B", "I") and s2 == s and t2 in ("I", "E"):
                trans[i, j] = biases["transition_bias_inside_to_continue"] if t2 == "I" else biases["transition_bias_inside_to_end"]
    return start, end, trans


def viterbi(logprobs, start, end, trans):
    seq_len = logprobs.shape[0]
    scores = logprobs[0] + start
    back = []
    for i in range(1, seq_len):
        best, idx = (scores.unsqueeze(1) + trans).max(dim=0)
        scores = best + logprobs[i]
        back.append(idx)
    if not torch.isfinite(scores).any():
        return logprobs.argmax(dim=1).tolist()
    last = int((scores + end).argmax())
    path = [last]
    for idx in reversed(back):
        last = int(idx[last])
        path.append(last)
    return path[::-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--model", default="openai/privacy-filter")
    ap.add_argument("--revision", default=None)
    a = ap.parse_args()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(a.model, revision=a.revision)
    # fp32: Turing GPUs (RTX 20xx) have no native bf16.
    model = AutoModelForTokenClassification.from_pretrained(a.model, revision=a.revision, dtype=torch.float32).to(device).eval()
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    with open(hf_hub_download(a.model, "viterbi_calibration.json", revision=a.revision), encoding="utf-8") as fh:
        biases = json.load(fh)["operating_points"]["default"]["biases"]
    biases = {k: float(biases[k]) for k in BIAS_KEYS}
    start, end, trans = (x.to(device) for x in build_tables(id2label, biases))
    t0, n = time.time(), 0
    with open(a.src, encoding="utf-8") as fi, open(a.dst, "w", encoding="utf-8") as fo, torch.no_grad():
        for line in fi:
            d = json.loads(line)
            text = d["text"]
            enc = tok(text, return_offsets_mapping=True, return_tensors="pt")
            offsets = enc.pop("offset_mapping")[0].tolist()
            logits = model(**{k: v.to(device) for k, v in enc.items()}).logits[0].float()
            logprobs = torch.log_softmax(logits, dim=-1)
            path = viterbi(logprobs, start, end, trans)
            probs = logprobs.exp()
            spans, cur = [], None
            for i, lab in enumerate(path):
                t, s = split_tag(id2label[lab])
                if t in ("B", "S"):
                    cur = [i, i, s]
                elif t in ("I", "E") and cur is not None:
                    cur[1] = i
                if t in ("E", "S") and cur is not None:
                    toks = range(cur[0], cur[1] + 1)
                    cs, ce = offsets[cur[0]][0], offsets[cur[1]][1]
                    while cs < ce and text[cs].isspace():
                        cs += 1
                    while ce > cs and text[ce - 1].isspace():
                        ce -= 1
                    if ce > cs:
                        sc = sum(float(probs[j, path[j]]) for j in toks) / len(toks)
                        spans.append({"start": cs, "end": ce, "type": map_label(cur[2]),
                                      "score": round(sc, 4), "engine_label": cur[2]})
                    cur = None
            fo.write(json.dumps({"id": d["id"], "spans": spans}, ensure_ascii=False) + "\n")
            n += 1
    print(f"{n} docs in {time.time() - t0:.1f}s, model={a.model}, revision={a.revision}, decode=viterbi(default)", file=sys.stderr)


if __name__ == "__main__":
    main()
