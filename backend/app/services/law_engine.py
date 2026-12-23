"""LegalGPT engine (slim): keyword router first, ONNX embeddings for fallback and sanity checks.

Changes in this revision (all found while reviewing the Codespace test run):
  * _semantic(): rows below SEMANTIC_MIN no longer vote; only categories within BAND of the
    best hit compete; the winner returns its own best score (not the global top).
  * has_legal_signal() gate removed. Unmatched queries always go to the semantic search. While the
    model is still loading, the call waits up to WARMUP_WAIT_S instead of guessing "Out of Scope".
  * SEMANTIC=0 now really means keyword-only. Before, every unmatched legal query returned 503 forever.
  * Without the model (warm-up or SEMANTIC=0) the template inside a category is chosen by word
    overlap. Before it took the first row, which could be the acid-attack template for any assault.
  * A keyword hit is sanity-checked against the knowledge base ("software developer salary" used
    to get a confident Labour Law answer).
  * Embedding calls are serialised with a lock (HF tokenizers raise "Already borrowed" when two
    request threads call them at once).
"""
import json
import os
import re
import threading
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.services.hindi_terms import has_devanagari
from app.services.legal_router import HYBRID, route

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.normpath(os.path.join(BASE, "..", "..", "data"))
MODEL_DIR = os.path.normpath(os.path.join(BASE, "..", "..", "models"))
KB_PATH = os.path.join(DATA_DIR, "kb.json")
EMB_PATH = os.path.join(DATA_DIR, "kb_embeddings.npy")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

SEMANTIC_ENABLED = os.getenv("SEMANTIC", "1") != "0"

# Starting values, not calibrated: run scripts/eval_semantic.py and tune them on your data.
SEMANTIC_MIN = 0.40      # floor for an embedding-only match
BAND = 0.05              # categories within this of the best hit may compete
TOP_K = 5
LOW_CONFIDENCE = 0.55    # below this the UI should say "closest match"
KEYWORD_MIN = 0.25       # a keyword route whose best in-category similarity is below this is distrusted
WARMUP_WAIT_S = 8.0

DISCLAIMER = "AI-generated guidance only. Consult a licensed advocate for court matters."

_kb: List[dict] = []
_emb: Optional[np.ndarray] = None
_by_category: Dict[str, List[int]] = {}
_model = None
_kb_ready = threading.Event()
_model_ready = threading.Event()
_embed_lock = threading.Lock()

_STOP = {"my", "i", "me", "the", "a", "an", "to", "and", "of", "was", "is", "in", "for", "on",
         "by", "with", "it", "he", "she", "they", "that", "this", "has", "have", "had", "at"}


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
    """Slow on first run (downloads the model). Call from a background thread."""
    global _model
    from fastembed import TextEmbedding

    model = TextEmbedding(model_name=MODEL_NAME, cache_dir=MODEL_DIR, threads=1)
    list(model.embed(["warm up"]))
    _model = model
    _model_ready.set()


def status() -> dict:
    return {"kb_ready": _kb_ready.is_set(), "semantic_ready": _model_ready.is_set(),
            "semantic_enabled": SEMANTIC_ENABLED, "records": len(_kb)}


def _embed(text: str) -> np.ndarray:
    with _embed_lock:
        vec = np.asarray(next(iter(_model.embed([text]))), dtype="float32")
    norm = float(np.linalg.norm(vec)) or 1.0
    return vec / norm


def _tokens(text: str) -> set:
    return {t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP}


def _semantic(query: str) -> Optional[Tuple[str, float]]:
    """Return (category, that category's best similarity), None if nothing clears the floor."""
    if not SEMANTIC_ENABLED:
        return None
    if not _model_ready.wait(timeout=WARMUP_WAIT_S):
        raise EngineWarming()
    sims = _emb @ _embed(query)
    best: Dict[str, float] = {}
    votes: Dict[str, float] = {}
    for i in np.argsort(sims)[::-1][:TOP_K]:
        s = float(sims[i])
        if s < SEMANTIC_MIN:
            break  # sorted, so the rest are lower
        cat = _kb[int(i)]["category"]
        best[cat] = max(best.get(cat, 0.0), s)
        votes[cat] = votes.get(cat, 0.0) + s
    if not best:
        return None
    top = max(best.values())
    eligible = [c for c in best if best[c] >= top - BAND]
    winner = max(eligible, key=lambda c: votes[c])
    return winner, best[winner]


def _best_in_category(query: str, category: str) -> Tuple[Optional[dict], Optional[float]]:
    idx = _by_category.get(category, [])
    if not idx:
        return None, None
    if _model_ready.is_set():
        sims = _emb[idx] @ _embed(query)
        j = int(np.argmax(sims))
        return _kb[idx[j]], float(sims[j])
    # No model (still loading, or SEMANTIC=0): pick the template by word overlap with the question.
    q = _tokens(query)
    best_i, best_score = idx[0], -1.0
    for i in idx:
        s = _tokens(_kb[i]["situation"])
        score = len(q & s) / (len(q | s) or 1)
        if score > best_score:
            best_i, best_score = i, score
    return _kb[best_i], None


def related(query: str, categories: List[str], exclude_situation: Optional[str] = None, k: int = 2) -> List[dict]:
    """Up to k other knowledge-base records from these categories, most similar to the query first.

    Used as extra grounding context for the LLM layer. Never blocks on the model: without it the
    ranking falls back to word overlap.
    """
    idx = [i for c in categories for i in _by_category.get(c, []) if _kb[i]["situation"] != exclude_situation]
    if not idx:
        return []
    if _model_ready.is_set():
        sims = _emb[idx] @ _embed(query)
        order = [idx[int(j)] for j in np.argsort(sims)[::-1]]
    else:
        q = _tokens(query)
        order = sorted(idx, key=lambda i: -len(q & _tokens(_kb[i]["situation"])))
    return [_kb[i] for i in order[:k]]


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
        "low_confidence": False,
    }


def _hindi_keyword_result(category: str) -> Optional[dict]:
    """Devanagari query routed by keyword, with no usable embedding signal.

    The embedding model is English-only, so there is nothing to choose between the records of the
    category. Return the first one and say so (low_confidence); the UI shows it as the closest match
    and the LLM layer skips it.
    """
    idx = _by_category.get(category, [])
    if not idx:
        return None
    rec = _kb[idx[0]]
    return {
        "structured_data": dict(rec["structured"]),
        "category": category,
        "method": "keyword",
        "match_score": None,
        "low_confidence": True,
        "relevant_statute": rec["statute"],
        "source_situation": rec["situation"],
    }


def _hybrid_result(query: str) -> dict:
    dv, score = _best_in_category(query, "Domestic Violence")
    if dv is None:
        return _out_of_scope()
    s = dict(dv["structured"])
    if "Juvenile Justice" not in s["applicable_law"]:
        s["applicable_law"] = f'{s["applicable_law"]}; Juvenile Justice Act (cruelty to a child)'
    if "POCSO" not in s["legal_position"]:
        s["legal_position"] = (
            s["legal_position"]
            + "\n\nIf the abuse of the child was sexual, the POCSO Act applies as well."
        )
    helpline = (s.get("helpline") or "").rstrip()
    if "1098" not in helpline:
        helpline = f"{helpline} / 1098 (Childline)" if helpline else "1098 (Childline)"
    s["helpline"] = helpline
    return {
        "structured_data": s,
        "category": HYBRID,
        "method": "keyword",
        "match_score": round(score, 2) if score is not None else None,
        "low_confidence": False,
        "relevant_statute": dv["statute"],
        "source_situation": dv["situation"],
    }


def predict(query: str) -> dict:
    q = (query or "").strip()
    if not q:
        return _out_of_scope()

    category = route(q)
    dev = has_devanagari(q)
    if dev:  # English-only embeddings: similarity scores say nothing about Hindi text
        return (_hindi_keyword_result(category) if category and category != HYBRID else None) or _out_of_scope()
    if category == HYBRID:
        return _hybrid_result(q)

    method = "keyword"
    record: Optional[dict] = None
    score: Optional[float] = None

    if category is not None:
        record, score = _best_in_category(q, category)
        if score is not None and score < KEYWORD_MIN:
            category, record, score = None, None, None  # keyword fired on an unrelated sentence

    if category is None:
        found = _semantic(q)  # may raise EngineWarming
        if found is None:
            return _out_of_scope()
        category, score = found
        method = "semantic"
        record, _ = _best_in_category(q, category)

    if record is None:
        return _out_of_scope()
    return {
        "structured_data": dict(record["structured"]),
        "category": category,
        "method": method,
        "match_score": round(score, 2) if score is not None else None,
        "low_confidence": method == "semantic" and score is not None and score < LOW_CONFIDENCE,
        "relevant_statute": record["statute"],
        "source_situation": record["situation"],
    }
