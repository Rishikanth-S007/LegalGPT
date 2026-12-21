"""LegalGPT engine (slim): keyword router first, ONNX embeddings as the semantic fallback.

Why this shape:
  * Keyword-routed queries are answered from a small JSON knowledge base, so they work
    the instant the server is up (no model needed).
  * Queries with no keyword match fall back to nearest-neighbour search over sentence
    embeddings (fastembed / ONNX, ~90 MB, no torch), which loads in a background thread.

Build the knowledge base once with scripts/build_kb.py and commit data/kb.json and
data/kb_embeddings.npy.
"""
import json
import os
import threading
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.services.legal_router import HYBRID, has_legal_signal, route

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(BASE, "..", "..", "data"))
MODEL_DIR = os.path.normpath(os.path.join(BASE, "..", "..", "models"))
KB_PATH = os.path.join(DATA_DIR, "kb.json")
EMB_PATH = os.path.join(DATA_DIR, "kb_embeddings.npy")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Cosine similarity below which a semantic match is rejected as out of scope.
# Starting value, not calibrated: tune it against a labelled set of queries.
SEMANTIC_MIN = 0.40

DISCLAIMER = "AI-generated guidance only. Consult a licensed advocate for court matters."

_kb: List[dict] = []
_emb: Optional[np.ndarray] = None
_by_category: Dict[str, List[int]] = {}
_model = None
_kb_ready = threading.Event()
_model_ready = threading.Event()


class EngineWarming(Exception):
    """The semantic model is still loading and this query needs it."""


def load_kb() -> None:
    global _kb, _emb, _by_category
    with open(KB_PATH, encoding="utf-8") as f:
        kb = json.load(f)
    emb = np.load(EMB_PATH)
    if len(kb) != len(emb):
        raise ValueError(f"kb.json has {len(kb)} records but embeddings have {len(emb)} rows; rebuild with scripts/build_kb.py")
    by_cat: Dict[str, List[int]] = {}
    for i, rec in enumerate(kb):
        by_cat.setdefault(rec["category"], []).append(i)
    _kb, _emb, _by_category = kb, emb, by_cat
    _kb_ready.set()


def load_model() -> None:
    """Slow (first run downloads the model). Call from a background thread."""
    global _model
    from fastembed import TextEmbedding

    model = TextEmbedding(model_name=MODEL_NAME, cache_dir=MODEL_DIR)
    list(model.embed(["warm up"]))
    _model = model
    _model_ready.set()


def status() -> dict:
    return {"kb_ready": _kb_ready.is_set(), "semantic_ready": _model_ready.is_set(), "records": len(_kb)}


def _embed(text: str) -> np.ndarray:
    vec = np.asarray(next(iter(_model.embed([text]))), dtype="float32")
    norm = float(np.linalg.norm(vec)) or 1.0
    return vec / norm


def _semantic(query: str) -> Optional[Tuple[str, float]]:
    if not _model_ready.is_set():
        raise EngineWarming()
    sims = _emb @ _embed(query)
    top = np.argsort(sims)[::-1][:5]
    if float(sims[top[0]]) < SEMANTIC_MIN:
        return None
    votes: Dict[str, float] = {}
    for i in top:
        cat = _kb[int(i)]["category"]
        votes[cat] = votes.get(cat, 0.0) + float(sims[i])
    return max(votes, key=votes.get), float(sims[top[0]])


def _best_in_category(query: str, category: str) -> Tuple[Optional[dict], Optional[float]]:
    idx = _by_category.get(category, [])
    if not idx:
        return None, None
    if _model_ready.is_set():
        sims = _emb[idx] @ _embed(query)
        j = int(np.argmax(sims))
        return _kb[idx[j]], float(sims[j])
    return _kb[idx[0]], None


def _out_of_scope() -> dict:
    return {
        "structured_data": {
            "applicable_law": "Out of Scope",
            "legal_position": (
                "This does not look like a legal question. LegalGPT covers theft, assault, sexual "
                "offences, murder, drugs, kidnapping, arms, motor vehicles, domestic violence, "
                "cybercrime, fraud, consumer rights, property, labour, education and moneylender "
                "harassment."
            ),
            "predicted_outcome": "Please describe what happened in a sentence or two.",
            "risk_level": "Unknown",
            "next_steps": ["Describe the incident and who was involved", "Call the Legal Aid helpline: 15100"],
            "helpline": "Legal Aid: 15100",
            "disclaimer": DISCLAIMER,
        },
        "category": None,
        "method": "none",
        "match_score": None,
    }


def _hybrid_result(query: str) -> dict:
    dv, score = _best_in_category(query, "Domestic Violence")
    if dv is None:
        return _out_of_scope()
    s = dict(dv["structured"])
    s["applicable_law"] = f'{s["applicable_law"]}; Juvenile Justice Act (cruelty to a child)'
    s["legal_position"] = (
        s["legal_position"]
        + "\n\nIf the abuse of the child was sexual, the POCSO Act applies as well."
    )
    s["helpline"] = (s.get("helpline") or "").rstrip() + " / 1098 (Childline)"
    return {
        "structured_data": s,
        "category": HYBRID,
        "method": "keyword",
        "match_score": round(score, 2) if score is not None else None,
        "relevant_statute": dv["statute"],
        "source_situation": dv["situation"],
    }


def predict(query: str) -> dict:
    q = (query or "").strip()
    if not q:
        return _out_of_scope()

    category = route(q)
    method = "keyword"
    score: Optional[float] = None

    if category is None and has_legal_signal(q):
        found = _semantic(q)  # may raise EngineWarming
        if found:
            category, score = found
            method = "semantic"

    if category is None:
        return _out_of_scope()
    if category == HYBRID:
        return _hybrid_result(q)

    record, in_cat_score = _best_in_category(q, category)
    if record is None:
        return _out_of_scope()
    if score is None:
        score = in_cat_score
    return {
        "structured_data": dict(record["structured"]),
        "category": category,
        "method": method,
        "match_score": round(score, 2) if score is not None else None,
        "relevant_statute": record["statute"],
        "source_situation": record["situation"],
    }
