"""Engine logic tests with a stubbed embedding model (no download needed).

_embed is patched to return a raw vector, so `kb_vectors @ query_vector` gives exactly the
similarities we dictate. That lets us replay the failing cases from the Codespace run.
"""
import numpy as np
import pytest

from app.services import law_engine as eng


def _record(category, situation, law=None):
    structured = {"applicable_law": law or category, "legal_position": "p", "predicted_outcome": "o",
                  "risk_level": "Medium", "next_steps": ["a"], "helpline": "100", "disclaimer": "d"}
    return {"situation": situation, "category": category, "statute": "S", "structured": structured}


@pytest.fixture
def engine(monkeypatch):
    kb = [
        _record("Property Disputes", "neighbour built a wall on my land"),        # 0
        _record("Assault/Physical Harm", "someone hit me with a stick"),          # 1
        _record("Domestic Violence", "my husband beats me"),                      # 2
        _record("Theft/Robbery", "they stole my wallet"),                         # 3
        _record("Theft/Robbery", "my bicycle was stolen"),                        # 4
        _record("Assault/Physical Harm", "acid was thrown on my face", law="Acid attack"),  # 5
        _record("Labour Law", "my employer did not pay my salary"),               # 6
    ]
    monkeypatch.setattr(eng, "_kb", kb)
    monkeypatch.setattr(eng, "_emb", np.eye(len(kb), dtype="float32"))
    by_cat = {}
    for i, r in enumerate(kb):
        by_cat.setdefault(r["category"], []).append(i)
    monkeypatch.setattr(eng, "_by_category", by_cat)
    monkeypatch.setattr(eng, "SEMANTIC_ENABLED", True)
    monkeypatch.setattr(eng, "WARMUP_WAIT_S", 0.01)
    eng._kb_ready.set()
    eng._model_ready.set()
    yield eng
    eng._model_ready.clear()


def _sims(monkeypatch, values):
    """Make the next query produce these similarities against the 7 records."""
    vec = np.zeros(7, dtype="float32")
    for i, v in values.items():
        vec[i] = v
    monkeypatch.setattr(eng, "_embed", lambda text: vec)


def test_below_floor_rows_do_not_outvote_the_best_hit(engine, monkeypatch):
    # The loud-neighbour case from the Codespace run. The old voting gave Theft (0.328 + 0.289 = 0.617).
    _sims(monkeypatch, {0: 0.443, 1: 0.397, 2: 0.384, 3: 0.328, 4: 0.289})
    r = eng.predict("My neighbour plays loud music at 2 am every night")
    assert r["category"] == "Property Disputes"
    assert r["match_score"] == 0.44          # its own best score, not the global top
    assert r["method"] == "semantic"
    assert r["low_confidence"] is True       # 0.44 < 0.55: the UI should hedge


def test_roommate_laptop_charger_is_answered_not_blocked(engine, monkeypatch):
    _sims(monkeypatch, {3: 0.419, 4: 0.30})
    r = eng.predict("My roommate took my laptop charger and refuses to give it back")
    assert r["category"] == "Theft/Robbery"


def test_everything_below_the_floor_is_out_of_scope(engine, monkeypatch):
    _sims(monkeypatch, {0: 0.321, 3: 0.30})
    r = eng.predict("how to reset my laptop password")
    assert r["structured_data"]["applicable_law"] == "Out of Scope"


def test_close_second_category_can_win_on_votes(engine, monkeypatch):
    # Both categories clear the floor and sit within BAND of each other: more supporting rows wins.
    _sims(monkeypatch, {3: 0.60, 4: 0.58, 6: 0.62})
    r = eng.predict("somebody walked off with my belongings")
    assert r["category"] == "Theft/Robbery"


def test_distrusts_keyword_hit_on_unrelated_sentence(engine, monkeypatch):
    # "salary" routes to Labour Law, but nothing in the knowledge base resembles the sentence.
    _sims(monkeypatch, {6: 0.12})
    r = eng.predict("average software developer salary in india")
    assert r["structured_data"]["applicable_law"] == "Out of Scope"


def test_keyword_route_with_good_match_is_kept(engine, monkeypatch):
    _sims(monkeypatch, {6: 0.70})
    r = eng.predict("my employer did not pay salary for 3 months")
    assert r["category"] == "Labour Law" and r["method"] == "keyword"


def test_semantic_disabled_means_keyword_only_not_503(engine, monkeypatch):
    monkeypatch.setattr(eng, "SEMANTIC_ENABLED", False)
    eng._model_ready.clear()
    r = eng.predict("I want to sue my neighbour's cousin")        # no keyword rule
    assert r["structured_data"]["applicable_law"] == "Out of Scope"


def test_model_still_loading_raises_warming_after_wait(engine):
    eng._model_ready.clear()
    with pytest.raises(eng.EngineWarming):
        eng.predict("I want to sue my neighbour's cousin")


def test_keyword_route_works_before_the_model_loads(engine):
    eng._model_ready.clear()
    r = eng.predict("They stole my wallet")
    assert r["category"] == "Theft/Robbery"
    assert r["match_score"] is None


def test_template_choice_without_model_uses_word_overlap(engine):
    # Without the model the old code returned the first Assault row for every assault query.
    eng._model_ready.clear()
    acid = eng.predict("Someone threw acid on my face and attacked me")
    stick = eng.predict("Someone hit me with a stick")
    assert acid["source_situation"] == "acid was thrown on my face"
    assert stick["source_situation"] == "someone hit me with a stick"


def test_hybrid_does_not_duplicate_act_helpline_or_pocso_note(engine, monkeypatch):
    rec = eng._kb[2]["structured"]
    rec["applicable_law"] = "DV Act; Juvenile Justice Act (cruelty to a child)"
    rec["legal_position"] = "The POCSO Act also applies."
    rec["helpline"] = "181 / 1098 (Childline)"
    _sims(monkeypatch, {2: 0.9})
    out = eng.predict("My father-in-law physically abused my children")["structured_data"]
    assert out["applicable_law"].count("Juvenile Justice") == 1
    assert out["legal_position"].count("POCSO") == 1
    assert out["helpline"].count("1098") == 1


def test_hybrid_adds_missing_pieces(engine, monkeypatch):
    _sims(monkeypatch, {2: 0.9})
    out = eng.predict("My father-in-law physically abused my children")["structured_data"]
    assert "Juvenile Justice" in out["applicable_law"]
    assert "POCSO" in out["legal_position"]
    assert "1098" in out["helpline"]


def test_builder_game_query_is_distrusted_by_the_similarity_guard(engine, monkeypatch):
    # router says Consumer Issues ("builder"), but nothing in that category is similar
    monkeypatch.setattr(eng, "route", lambda q: "Labour Law")
    _sims(monkeypatch, {6: 0.10})
    assert eng.predict("best builder game on pc")["category"] != "Labour Law"


def test_hindi_keyword_hit_returns_a_hedged_record_not_out_of_scope(engine, monkeypatch):
    # English-only embeddings: no similarity is consulted for Devanagari, the category default is used
    monkeypatch.setattr(eng, "_embed", lambda text: (_ for _ in ()).throw(AssertionError("embedding must not run")))
    r = eng.predict("मेरा बटुआ चोरी हो गया")
    assert r["category"] == "Theft/Robbery" and r["method"] == "keyword"
    assert r["low_confidence"] is True and r["match_score"] is None


def test_hindi_text_with_no_keyword_is_out_of_scope_without_semantic_search(engine, monkeypatch):
    monkeypatch.setattr(eng, "_embed", lambda text: (_ for _ in ()).throw(AssertionError("embedding must not run")))
    assert eng.predict("आज मौसम कैसा है")["category"] is None


def test_english_translation_of_hindi_goes_through_the_normal_path(engine, monkeypatch):
    _sims(monkeypatch, {3: 0.8})
    r = eng.predict("Someone stole my wallet")
    assert r["category"] == "Theft/Robbery" and r["low_confidence"] is False and r["match_score"] == 0.8
