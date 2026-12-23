"""Keyword router for LegalGPT.

Maps a plain-language situation to one of the 17 knowledge-base categories.

Matching is on word starts (\\b), so "kill" no longer fires on "skill" and "rape"
no longer fires on "scraped". Short, ambiguous tokens live in EXACT and must match
as whole words. Rule order matters: the first category that matches wins.
"""
import re
from typing import Callable, List, Optional, Tuple

from app.services.hindi_terms import has_devanagari, route_hindi  # noqa: E402

HYBRID = "DV Act + POCSO Act"

# Must match as whole words (no suffix), because as prefixes they hit unrelated words.
EXACT = {"gun", "kill", "rape", "fir", "hit", "drug", "emi", "fee", "pf", "esi",
         "law", "kid", "son", "minor", "ransom", "acid"}


def _rx(phrases: List[str]) -> "re.Pattern[str]":
    parts = []
    for p in phrases:
        e = re.escape(p)
        parts.append(rf"\b{e}\b" if p in EXACT else rf"\b{e}")
    return re.compile("|".join(parts))


def _any(phrases: List[str]) -> Callable[[str], bool]:
    rx = _rx(phrases)
    return lambda q: rx.search(q) is not None


def _both(a: List[str], b: List[str]) -> Callable[[str], bool]:
    ra, rb = _rx(a), _rx(b)
    return lambda q: ra.search(q) is not None and rb.search(q) is not None


FIR_REFUSAL = ["refused to register", "refuses to register", "refusing to register",
               "not registering", "won't register", "wont register", "will not register",
               "not accepting my complaint", "refused my complaint", "refuse to file",
               "refused to file", "won't file my", "zero fir", "e-fir", "efir",
               "fir not registered", "police not filing", "police refuse", "police refused",
               "refused to take", "civil matter", "another city", "jurisdiction", "police are not", "police won't", "police wont", "police did not register",
               "police didn't register", "complaint not registered", "send me away"]

ARREST = ["arrested", "arrest me", "arrest warrant", "anticipatory bail", "bail", "remand",
          "police custody", "detained", "detention", "lock-up", "lockup", "picked me up",
          "police station overnight", "arrest memo", "holding him", "holding my brother",
          "to the station"]

WEAPON_TAKE = ["knife", "blade", "pistol", "gun", "weapon", "revolver", "threatened me with"]
TAKE = ["snatch", "robbed", "robbery", "stole", "stolen", "took my", "loot", "grabbed my",
        "took away", "wallet", "chain", "phone", "purse", "bag", "mobile"]

ATTEMPT = ["tried to kill", "tried to murder", "tried to shoot", "tried to stab", "shot at me",
           "fired at me", "fired a gun at me", "attempted murder", "attempt to murder", "lynch", "mob killed", "mob killing"]

PROP_DOCS = ["sale deed", "title deed", "property papers", "property documents",
             "property transfer", "ownership of my house", "sold my land", "sold our family house",
             "forged my property"]

ARMS = ["gun", "guns", "gunshot", "pistol", "rifle", "firearm", "revolver", "weapon",
        "prohibited arms", "ammunition", "arms licence", "arms license", "country made", "country-made"]

MOTOR = ["illegal parking", "wrong parking", "parking fine", "no parking", "no-parking", "parking zone", "impound", "towed", "traffic police", "hit pedestrian", "hit a pedestrian",
         "ran over", "knocked down", "road accident", "vehicle accident", "car accident",
         "rash driving", "drunk driving", "driving drunk", "drunk and driving", "driving fast",
         "vehicle seized", "hit with bike", "hit with car", "challan", "overloading",
         "dangerous driving", "with my bike", "with my car", "speeding car", "speeding bike",
         "car hit", "bike hit", "was in an accident", "in an accident", "cyclist", "hit and run",
         "hit-and-run", "another vehicle"]

KIDNAP = ["kidnap", "abduct", "ransom", "stole my wife", "stole my husband", "took my wife",
          "took my child", "wife missing", "child missing", "missing since", "forcefully taken",
          "forcibly taken", "taken away forcefully", "taken by strangers", "taken away by",
          "dragged", "drove away with", "phone is switched off", "phone switched off",
          "did not come home", "didn't come home", "unknown persons"]

RAPE = ["rape", "raped", "raping", "rapist", "sexual assault", "sexual harass", "sexually",
        "molest", "pocso", "outraged modesty", "outrage modesty", "inappropriate touching",
        "child sexual", "explicit messages", "outrage my modesty", "outraged my modesty", "forced themselves",
        "forced himself", "inappropriately", "inappropriate messages", "stalk", "followed me", "following me", "follows me",
        "filmed me", "recorded me secretly", "secretly recorded", "hidden camera", "voyeur",
        "peeping"]

DRUG = ["drug", "drugs", "cocaine", "heroin", "marijuana", "ganja", "narcotic", "ndps",
        "charas", "opium", "mdma", "poppy husk", "smuggl"]

MONEYLENDER = ["moneylender", "money lender", "loan app", "loan shark", "recovery agent",
               "interest per month", "usurious", "emi", "recover a debt", "debt recovery",
               "private lender", "lender"]

CYBER = ["hack", "cyber", "phishing", "fake profile", "fake website", "identity theft",
         "online scam", "online fraud", "online theft", "digital theft", "lost money online",
         "upi", "otp", "fraud call", "scam call", "phone fraud", "digital fraud",
         "payment fraud", "pretending to be from my bank", "install an app", "remote access app",
         "cloned my", "instagram account", "account was emptied", "bank alert", "ransomware", "private photos", "intimate videos"]

THEFT = ["stole", "stolen", "steal", "theft", "thief", "thieves", "snatch", "robbery",
         "robbed", "robber", "looted", "taken from my", "pickpocket", "burglar", "broke into", "house break"]

SPOUSE = ["husband", "wife", "spouse", "in-laws", "in laws", "father-in-law", "mother-in-law",
          "brother-in-law", "sister-in-law"]
VIOLENCE = ["beat", "beaten", "hit", "hits", "hitting", "slap", "abus", "tortur", "torment",
            "harass", "hurt", "cruel", "threat", "assault", "locked", "dowry"]
DV_DIRECT = ["dowry", "498a", "domestic violence", "domestic abuse", "marital abuse",
             "cruelty by husband", "protection order", "violence at home", "violence every day",
             "child marriage", "early marriage", "forced marriage", "forcing me into",
             "force me to marry", "forced to marry", "against my will", "sister's wedding", "arranging my"]

EDU_PLACE = ["school", "college", "university", "teacher", "principal", "professor",
             "classroom", "student", "classmate", "hostel", "ragging"]
EDU_ISSUE = ["hit", "slap", "beat", "punish", "expel", "rusticat", "ragging", "fee", "fees",
             "certificate", "harass", "humiliat", "abus", "discriminat", "suspend"]

ASSAULT = ["beat", "beaten", "slap", "punch", "kick", "attacked me", "attacked by", "hurt me",
           "assault", "hit me", "physical harm", "physically hurt", "physically assaulted",
           "acid attack", "acid thrown", "acid was", "with acid", "threw acid", "burned with acid"]

MURDER = ["murder", "killed", "kill", "killing", "shot dead", "stabbed", "stabbing", "poisoned",
          "attempted murder", "tried to shoot", "tried to kill", "tried to stab", "shot at me",
          "fired at me", "homicide", "lynch"]

LABOUR = ["deducted salary", "deducted my salary", "reduced salary", "not paying wages",
          "paying wages", "without paying workers", "workers", "earned leave", "casual leave",
          "national holiday", "designation", "promotion", "removed from service",
          "suspended without", "safety equipment", "sexual remarks", "my manager",
          "unit overnight",
          "my salary", "our salary", "unpaid salary", "salary not", "salary pending", "salary delay",
          "salary deduct", "withheld salary", "no salary", "unpaid wages", "my wages", "wages not",
          "wages pending", "terminated", "termination", "fired from", "got fired",
          "was fired", "fired me", "laid off", "layoff", "retrench", "employer", "employee",
          "workplace", "provident fund", "pf", "gratuity", "overtime", "appointment letter",
          "relieving letter", "experience certificate", "forced to resign", "forced me to resign",
          "refuses to accept my resignation", "accept my resignation", "resignation letter", "maternity leave",
          "minimum wage", "trade union", "workers' union", "payslip", "esi"]

FRAUD = ["cheated", "cheating", "cheat", "fake seller", "forged", "forgery", "breach of trust",
         "scam", "deceived", "false promise", "took money and ran", "took money and disappeared",
         "took advance", "took payment", "took deposit", "ran away with", "disappeared with",
         "misrepresent", "ponzi", "fake gold", "fake jewellery", "fake jewelry", "contractor took",
         "contractor disappeared", "contractor ran"]

CONSUMER = ["defect", "refund", "insurance", "claim rejected", "claim denied", "builder",
            "real estate developer", "property developer", "rera", "delay in possession", "delayed possession", "flat possession", "warranty", "consumer", "online store", "instead of a", "wrong item", "supposed to be delivered",
            "service center",
            "service centre", "overcharged", "stopped working", "not working",
            "deficiency in service", "flight was cancelled", "flight cancelled", "airline",
            "property delay", "housing complaint", "apartment delay", "expired", "adulterat",
            "mrp", "counterfeit", "fake product"]

PROPERTY = ["encroach", "occupied my land", "illegal occupation", "trespass",
            "entered my property", "landlord", "tenant", "sale deed", "property",
            "boundary wall", "my plot", "vacant plot", "plot of land", "security deposit", "evict",
            "vacate", "lease", "rent agreement", "unpaid rent", "rent increase", "not paying rent",
            "refuses to pay rent", "rent control",
            "ancestral", "partition", "title deed", "tenancy", "my land", "pathway", "pipeline",
            "ownership", "family house", "occupied my"]

FAMILY = ["father-in-law", "mother-in-law", "in-laws", "in laws", "relative", "family member",
          "uncle", "aunt"]
CHILD = ["child", "children", "kid", "kids", "minor", "daughter", "son"]
ABUSE = ["abus", "beat", "beaten", "hit", "hurt", "harass", "molest", "torture", "assault",
         "slap", "touch"]

_dv_direct = _any(DV_DIRECT)
_dv_pair = _both(SPOUSE, VIOLENCE)


def _dv(q: str) -> bool:
    return _dv_direct(q) or _dv_pair(q)


_hybrid = _both(FAMILY, CHILD)
_abuse = _any(ABUSE)


def _hybrid_rule(q: str) -> bool:
    return _hybrid(q) and _abuse(q)


RULES: List[Tuple[str, Callable[[str], bool]]] = [
    ("Police & FIR Procedure", _any(FIR_REFUSAL)),
    ("Murder/Homicide", _any(ATTEMPT)),
    ("Property Disputes", _any(PROP_DOCS)),
    ("Theft/Robbery", _both(WEAPON_TAKE, TAKE)),
    ("Arms Act Offenses", _any(ARMS)),
    ("Motor Vehicles Act Violations", _any(MOTOR)),
    ("Kidnapping/Abduction", _any(KIDNAP)),
    ("Rape/Sexual Assault", _any(RAPE)),
    (HYBRID, _hybrid_rule),
    ("Drug Trafficking", _any(DRUG)),
    ("Moneylender Harassment", _any(MONEYLENDER)),
    ("Cybercrime", _any(CYBER)),
    ("Theft/Robbery", _any(THEFT)),
    ("Domestic Violence", _dv),
    ("Education & Student Rights", _any(["ragging", "ragged", "ragg", "seniors"])),
    ("Education & Student Rights", _both(EDU_PLACE, EDU_ISSUE)),
    ("Assault/Physical Harm", _any(ASSAULT)),
    ("Murder/Homicide", _any(MURDER)),
    ("Labour Law", _any(LABOUR)),
    ("Fraud/Cheating", _any(FRAUD)),
    ("Consumer Issues", _any(CONSUMER)),
    ("Property Disputes", _any(PROPERTY)),
    ("Police & FIR Procedure", _any(ARREST)),
]

# Words that make a query worth a semantic search even when no rule above matched.
LEGAL_SIGNAL = ["stole", "stolen", "theft", "robbed", "robbery", "hack", "fraud", "cheat",
                "scam", "beat", "attack", "assault", "hit", "kidnap", "abduct", "missing",
                "ransom", "murder", "kill", "shot", "stab", "poison", "rape", "molest", "abus",
                "arrest", "police", "fir", "complaint", "legal", "court", "judge", "lawyer",
                "advocate", "drug", "gun", "weapon", "firearm", "pistol", "accident", "injur",
                "hurt", "harm", "harass", "threat", "blackmail", "fired", "my salary", "unpaid salary", "employer",
                "employee", "insurance", "refund", "defect", "encroach", "property", "landlord",
                "tenant", "divorce", "alimony", "custody", "dowry", "consumer", "contract",
                "agreement", "law", "laws", "sue", "notice", "bail", "evict", "rights"]
_legal_signal = _rx(LEGAL_SIGNAL)


def route(query: str) -> Optional[str]:
    """Return the category name, or None when no rule matches."""
    if has_devanagari(query):
        hit = route_hindi(query)
        if hit is not None:
            return hit
    q = query.lower()
    for category, matches in RULES:
        if matches(q):
            return category
    return None


def has_legal_signal(query: str) -> bool:
    return _legal_signal.search(query.lower()) is not None
