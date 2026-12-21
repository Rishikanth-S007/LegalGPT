"""Calibrate the thresholds in law_engine.py against labelled queries.

Run from backend/ (needs data/kb.json, data/kb_embeddings.npy and the cached model):
    python scripts/eval_semantic.py

Edit LEGAL and NOT_LEGAL below: use sentences that are NOT copies of the generator templates.
For each query it prints the keyword route, the best similarity overall, and the best similarity
inside the keyword-routed category, then suggests SEMANTIC_MIN and checks KEYWORD_MIN.
"""
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.services import law_engine as eng  # noqa: E402
from app.services.legal_router import HYBRID, route  # noqa: E402

LEGAL = [
    "My roommate took my laptop charger and refuses to give it back",
    "A man followed me home and keeps sending me threatening messages",
    "My landlord changed the locks while I was at work",
    "The shopkeeper sold me an expired medicine",
    "My boss has not given me my relieving letter after I resigned",
    "Someone is using my photos to run a fake Instagram account",
    "A stranger pulled out a knife and took my phone near the bus stand",
    "The bank deducted money from my account for a loan I never took",
    "My neighbour has built a wall two feet inside my plot",
    "My brother forged my signature to sell our land",
    "The college is not returning my original certificates",
    "A speeding car hit my father and the driver ran away",
    "My son was beaten by seniors in the hostel",
    "Police refused to register my complaint",
    "My husband takes my salary and beats me when I refuse",
]
NOT_LEGAL = [
    "how to reset my laptop password",
    "what is the capital of australia",
    "write a poem about the monsoon",
    "average software developer salary in india",
    "what is the plot of inception",
    "best way to learn python quickly",
    "recommend a good biryani place in madurai",
    "how do i lose weight",
    "hello how are you",
    "explain binary search",
    "my laptop is running slow",
    "who won the cricket match yesterday",
]


def scores(query):
    sims = eng._emb @ eng._embed(query)
    top = int(sims.argmax())
    cat = route(query)
    in_cat = None
    if cat and cat != HYBRID:
        _, in_cat = eng._best_in_category(query, cat)
    return float(sims[top]), eng._kb[top]["category"], cat, in_cat


def main():
    eng.load_kb()
    eng.load_model()
    rows = {"LEGAL": [], "NOT_LEGAL": []}
    for label, queries in (("LEGAL", LEGAL), ("NOT_LEGAL", NOT_LEGAL)):
        print(f"\n== {label} ==")
        print(f"{'top':>5}  {'in-cat':>6}  {'keyword route':<28} {'semantic top':<28} query")
        for q in queries:
            top, top_cat, kw, in_cat = scores(q)
            rows[label].append(top)
            ic = f"{in_cat:.2f}" if in_cat is not None else "  -"
            print(f"{top:5.2f}  {ic:>6}  {str(kw):<28} {top_cat:<28} {q[:60]}")
    lo, hi = min(rows["LEGAL"]), max(rows["NOT_LEGAL"])
    print(f"\nlowest legal top-score : {lo:.2f}")
    print(f"highest non-legal score: {hi:.2f}")
    if lo > hi:
        print(f"clean gap. SEMANTIC_MIN anywhere in ({hi:.2f}, {lo:.2f}); midpoint {(lo + hi) / 2:.2f}")
    else:
        print("the classes overlap: no single threshold separates them. Add categories or examples, or keep keyword gating.")
    print(f"current: SEMANTIC_MIN={eng.SEMANTIC_MIN}  KEYWORD_MIN={eng.KEYWORD_MIN}  LOW_CONFIDENCE={eng.LOW_CONFIDENCE}")


if __name__ == "__main__":
    main()
