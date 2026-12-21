"""Build the slim knowledge base used at runtime.

Run from backend/:
    python scripts/generate_legal_data.py     # only if data/legal_dataset.jsonl is missing
    python scripts/build_kb.py

Writes data/kb.json and data/kb_embeddings.npy. Commit both files.

Changes from the old parser: the old _parse_output only kept the first line after
"**Legal Position:**", so every multi-line template (theft, sexual offences, ...) was
truncated. This version splits on the labels instead, so the full text is kept.
Duplicate situations (the generator sampled the same ~200 situations ~500 times) are
removed, which shrinks the index from ~500 rows to ~200.
"""
import json
import os
import re
import sys

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DATASET = os.path.join(ROOT, "data", "legal_dataset.jsonl")
KB_OUT = os.path.join(ROOT, "data", "kb.json")
EMB_OUT = os.path.join(ROOT, "data", "kb_embeddings.npy")
MODEL_DIR = os.path.join(ROOT, "models")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

PREFIXES = ("Hello, ", "Please guide me: ", "I need help, ", "What to do if ")
LABELS = {
    "Applicable Law + Section": "applicable_law",
    "Legal Position": "legal_position",
    "Predicted Outcome": "predicted_outcome",
    "Risk Level": "risk_level",
    "Next Steps": "next_steps",
    "Helpline Numbers": "helpline",
    "Disclaimer": "disclaimer",
}
_LABEL_RX = re.compile(r"\*\*(" + "|".join(re.escape(k) for k in LABELS) + r"):\*\*")


def strip_prefix(text: str) -> str:
    for p in PREFIXES:
        if text.startswith(p):
            return text[len(p):].strip()
    return text.strip()


def parse_output(raw: str) -> dict:
    text = raw.split("assistant<|end_header_id|>")[-1]
    text = re.sub(r"<\|[^|]*\|>", "", text).strip()
    pieces = _LABEL_RX.split(text)  # [pre, label, body, label, body, ...]
    data = {"applicable_law": "", "legal_position": "", "predicted_outcome": "",
            "risk_level": "Medium", "next_steps": [], "helpline": "", "disclaimer": ""}
    for label, body in zip(pieces[1::2], pieces[2::2]):
        key, body = LABELS[label], body.strip()
        if key == "risk_level":
            data[key] = "High" if "High" in body else "Low" if "Low" in body else "Medium"
        elif key == "next_steps":
            data[key] = [s.strip() for s in re.split(r"\s*\d+\.\s+", body) if s.strip()]
        else:
            data[key] = body
    return data


def main() -> None:
    if not os.path.exists(DATASET):
        sys.exit(f"{DATASET} not found. Run: python scripts/generate_legal_data.py")

    seen, kb = set(), []
    with open(DATASET, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            situation = strip_prefix(row["instruction"])
            key = (row["category"], situation.lower())
            if key in seen:
                continue
            seen.add(key)
            kb.append({
                "situation": situation,
                "category": row["category"],
                "statute": row["statute"],
                "structured": parse_output(row["output"]),
            })

    from fastembed import TextEmbedding

    model = TextEmbedding(model_name=MODEL_NAME, cache_dir=MODEL_DIR)
    vecs = np.array(list(model.embed([r["situation"] for r in kb])), dtype="float32")
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)

    with open(KB_OUT, "w", encoding="utf-8") as f:
        json.dump(kb, f, ensure_ascii=False, indent=1)
    np.save(EMB_OUT, vecs)

    cats = {}
    for r in kb:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
    print(f"Wrote {len(kb)} records across {len(cats)} categories")
    for c, n in sorted(cats.items()):
        print(f"  {c}: {n}")


if __name__ == "__main__":
    main()
