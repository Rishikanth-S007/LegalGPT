"""Devanagari keyword rules for the router.

Why a separate table: the knowledge-base embedding model (all-MiniLM-L6-v2) is English-only, so a
Hindi sentence has no meaningful similarity to any record, and Python's \\b is wrong for Devanagari
(a vowel sign such as the one ending "चोरी" is not a word character, so "चोरी\\b" never matches before
a space). These rules therefore match term *starts* with an explicit "not preceded by a Devanagari
letter" check, after normalising the query and the terms the same way.

Order mirrors RULES in legal_router.py: the first category whose terms match wins.
"""
import re
import unicodedata
from typing import List, Optional, Tuple

DEVANAGARI = re.compile(r"[\u0900-\u097F]")


def has_devanagari(text: str) -> bool:
    return DEVANAGARI.search(text or "") is not None


def norm(text: str) -> str:
    """Lowercase, drop nukta (ख़ -> ख, फ़ -> फ), fold chandrabindu into anusvara, NFC."""
    s = unicodedata.normalize("NFD", text.lower())
    s = s.replace("\u093c", "").replace("\u0901", "\u0902")
    return unicodedata.normalize("NFC", s)


_FIR = ["एफआईआर दर्ज नहीं", "एफआईआर नहीं", "fir दर्ज नहीं", "fir नहीं", "रिपोर्ट दर्ज नहीं", "रिपोर्ट नहीं लिख",
        "दर्ज करने से मना", "दर्ज करने से इनकार", "शिकायत लेने से मना", "शिकायत दर्ज नहीं", "शिकायत नहीं ले",
        "मामला दर्ज नहीं", "जीरो एफआईआर", "जीरो fir", "पुलिस ने मना", "पुलिस मना", "थाने ने मना",
        "पुलिस नहीं सुन", "पुलिस सुन नहीं", "पुलिस टाल"]
_ATTEMPT = ["मारने की कोशिश", "हत्या की कोशिश", "जान से मारने की", "गोली चला", "गोली मार", "जानलेवा हमला",
            "मॉब लिंचिंग", "भीड़ ने मार"]
_ARMS = ["अवैध हथियार", "हथियार", "तमंचा", "कट्टा", "पिस्तौल", "बंदूक", "कारतूस", "गोला बारूद", "आर्म्स एक्ट",
         "हवाई फायरिंग", "फायरिंग"]
_MOTOR = ["दुर्घटना", "एक्सीडेंट", "टक्कर", "चालान", "ओवरस्पीड", "तेज रफ्तार", "बिना लाइसेंस", "शराब पीकर गाड़ी",
          "हिट एंड रन", "ड्राइविंग", "गाड़ी ने", "ट्रैफिक"]
_KIDNAP = ["अपहरण", "अगवा", "किडनैप", "फिरौती", "लापता", "गुमशुदा", "घर नहीं लौट", "घर वापस नहीं", "गायब हो",
           "बच्चा गायब", "बेटी गायब", "बेटा गायब"]
_RAPE = ["बलात्कार", "रेप", "छेड़", "यौन उत्पीड़न", "यौन शोषण", "यौन हिंसा", "यौन", "पीछा कर", "अश्लील",
         "चोरी छिपे रिकॉर्ड", "छिपकर रिकॉर्ड", "पॉक्सो", "पोक्सो", "गलत तरीके से छू", "गलत जगह छू"]
_DRUG = ["ड्रग", "नशीले पदार्थ", "नशीला पदार्थ", "मादक पदार्थ", "गांजा", "चरस", "अफीम", "हेरोइन", "कोकीन", "स्मैक",
         "ब्राउन शुगर", "एनडीपीएस", "नशे की तस्करी"]
_MONEYLENDER = ["सूदखोर", "साहूकार", "महाजन", "ब्याज पर", "ब्याज वसूल", "कर्ज वसूली", "कर्ज के लिए धमकी",
                "लोन ऐप", "रिकवरी एजेंट", "उधार वसूल"]
_CYBER = ["साइबर", "हैक", "ऑनलाइन ठगी", "ओटीपी", "फिशिंग", "सोशल मीडिया", "इंस्टाग्राम", "फेसबुक", "व्हाट्सएप",
          "ब्लैकमेल", "फर्जी प्रोफाइल", "डीपफेक", "यूपीआई", "रैनसमवेयर", "खाते से पैसे"]
_THEFT = ["चोरी", "चोर", "लूट", "छीन", "झपट", "जेबकतर", "बटुआ", "चेन खींच", "स्नैचिंग", "डकैती", "सेंधमारी"]
_LANDLORD = ["मकान मालिक", "मकानमालिक", "किरायेदार", "किराएदार", "किराया", "सिक्योरिटी डिपॉजिट", "डिपॉजिट",
             "बेदखल", "घर खाली"]
_DV = ["घरेलू हिंसा", "दहेज", "ससुराल", "ससुर", "सास", "ननद", "देवर", "पति ने मार", "पति मारता", "पति पीट",
       "पति प्रताड़", "पत्नी को मार", "पत्नी को पीट", "मायके", "जबरन शादी", "जबरदस्ती शादी", "बाल विवाह",
       "शादी के लिए मजबूर"]
_SPOUSE = ["पति", "पत्नी", "शौहर", "बीवी", "ससुराल", "सास", "ससुर", "ननद", "देवर"]
_VIOLENCE = ["मार", "पीट", "प्रताड़", "जुल्म", "हिंसा", "थप्पड़", "गाली", "टॉर्चर", "सता"]
_EDU = ["रैगिंग", "सीनियर", "स्कूल", "कॉलेज", "विद्यालय", "प्रिंसिपल", "टीचर", "शिक्षक", "अध्यापक", "एडमिशन",
        "दाखिला", "परीक्षा", "रिजल्ट"]
_ASSAULT = ["मारपीट", "पीटा", "पीट", "थप्पड़", "हमला", "चाकू", "लात", "घूंसा", "डंडे", "तेजाब", "एसिड", "चोट पहुंच",
            "मारा"]
_MURDER = ["हत्या", "कत्ल", "मर्डर", "जान ले", "खून"]
_LABOUR = ["तनख्वाह", "वेतन", "मजदूरी", "सैलरी", "बकाया वेतन", "नौकरी से निकाल", "काम से निकाल", "निकाल दिया",
           "बिना नोटिस", "पीएफ", "ईएसआई", "ग्रेच्युटी", "ओवरटाइम", "मालिक ने", "नियोक्ता", "कर्मचारी", "मजदूर",
           "बोनस", "नियुक्ति पत्र", "इस्तीफ", "कंपनी ने"]
_FRAUD = ["धोखाधड़ी", "धोखा", "ठगी", "ठग", "जालसाजी", "फर्जी", "नकली", "फ्रॉड", "पैसे लेकर भाग", "पैसे लेकर गायब",
          "पोंजी", "स्कैम", "झूठा वादा", "झांसा"]
_CONSUMER = ["उपभोक्ता", "दोषपूर्ण", "खराब सामान", "एक्सपायर", "मिलावट", "रिफंड", "वारंटी", "बिल्डर", "फ्लैट",
             "कब्जा देने", "कब्जे में देरी", "रेरा", "बीमा", "ऑनलाइन ऑर्डर", "एमआरपी", "गलत सामान", "डिलीवरी"]
_PROPERTY = ["जमीन", "प्लॉट", "कब्जा", "अतिक्रमण", "संपत्ति", "सम्पत्ति", "पुश्तैनी", "बंटवारा", "रजिस्ट्री", "पड़ोसी",
             "दीवार", "मकान", "जायदाद", "वसीयत", "पट्टा"]
_ARREST = ["गिरफ्तार", "जमानत", "हिरासत", "रिमांड", "लॉकअप", "वारंट"]

_ORDER: List[Tuple[str, List[str]]] = [
    ("Police & FIR Procedure", _FIR),
    ("Murder/Homicide", _ATTEMPT),
    ("Arms Act Offenses", _ARMS),
    ("Motor Vehicles Act Violations", _MOTOR),
    ("Kidnapping/Abduction", _KIDNAP),
    ("Rape/Sexual Assault", _RAPE),
    ("Drug Trafficking", _DRUG),
    ("Moneylender Harassment", _MONEYLENDER),
    ("Cybercrime", _CYBER),
    ("Theft/Robbery", _THEFT),
    ("Property Disputes", _LANDLORD),
    ("Domestic Violence", _DV),
    ("Education & Student Rights", _EDU),
    ("Assault/Physical Harm", _ASSAULT),
    ("Murder/Homicide", _MURDER),
    ("Labour Law", _LABOUR),
    ("Fraud/Cheating", _FRAUD),
    ("Consumer Issues", _CONSUMER),
    ("Property Disputes", _PROPERTY),
    ("Police & FIR Procedure", _ARREST),
]


_START = r"(?<![\u0900-\u097Fa-z0-9])"


def _compile(terms: List[str]) -> "re.Pattern[str]":
    return re.compile("|".join(_START + re.escape(norm(t)) for t in terms))


def _compile_pair(a: List[str], b: List[str]) -> "re.Pattern[str]":
    """Both a-term and b-term present, in either order."""
    ra = "|".join(_START + re.escape(norm(t)) for t in a)
    rb = "|".join(_START + re.escape(norm(t)) for t in b)
    return re.compile(rf"(?s)(?=.*(?:{ra}))(?=.*(?:{rb}))")


_RULES = [(cat, _compile(terms)) for cat, terms in _ORDER]
# Husband/in-laws plus a violence word, in either order ("मेरे पति मुझे रोज़ मारते हैं").
_RULES.insert([c for c, _ in _ORDER].index("Domestic Violence") + 1, ("Domestic Violence", _compile_pair(_SPOUSE, _VIOLENCE)))


def route_hindi(query: str) -> Optional[str]:
    """Category for a query containing Devanagari, or None."""
    q = norm(query)
    for category, rx in _RULES:
        if rx.search(q):
            return category
    return None
