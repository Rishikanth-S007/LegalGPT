import pytest

from app.services.legal_router import HYBRID, has_legal_signal, route

CASES = [
    # Queries the old substring blocklist rejected as "Out of Scope"
    ("Hit pedestrian while driving fast", "Motor Vehicles Act Violations"),
    ("My child was kidnapped from school", "Kidnapping/Abduction"),
    ("Someone hit me with a stick", "Assault/Physical Harm"),
    ("They stole my wallet", "Theft/Robbery"),
    ("I was driving drunk and hit a person", "Motor Vehicles Act Violations"),
    ("I need an education fee refund", "Consumer Issues"),
    # Old keyword-order bugs
    ("My husband beats me every night", "Domestic Violence"),
    ("My husband and in-laws beat me for more dowry", "Domestic Violence"),
    ("A girl was drugged and raped during a trip", "Rape/Sexual Assault"),
    # Previously unrouted categories
    ("My employer didn't pay salary for 3 months", "Labour Law"),
    ("A local moneylender is threatening to take my house", "Moneylender Harassment"),
    ("My teacher hit me with a ruler in class", "Education & Student Rights"),
    ("Property dispute with neighbor", "Property Disputes"),
    # The original regression cases
    ("Threatened with a country made gun", "Arms Act Offenses"),
    ("Wife kidnapped for ransom", "Kidnapping/Abduction"),
    ("Builder delayed flat by 3 years", "Consumer Issues"),
    ("Someone stole my gold chain", "Theft/Robbery"),
    ("Drug smuggling at airport", "Drug Trafficking"),
    ("My boss slapped me in front of colleagues", "Assault/Physical Harm"),
    ("My father-in-law physically abused my children", HYBRID),
    ("I lost money through a UPI fraud call", "Cybercrime"),
    ("Someone hacked my bank account", "Cybercrime"),
    ("Insurance company rejected my claim", "Consumer Issues"),
    ("Contractor took advance and disappeared", "Fraud/Cheating"),
    # Police & FIR procedure (new category)
    ("Police refused to register my FIR", "Police & FIR Procedure"),
    ("Station is not registering my complaint, can I file a zero FIR", "Police & FIR Procedure"),
    ("My brother was arrested last night, how do I get bail", "Police & FIR Procedure"),
    # Armed robbery, attempt to murder, stalking, ragging, consumer
    ("A man with a knife snatched my phone", "Theft/Robbery"),
    ("He tried to kill me with a knife", "Murder/Homicide"),
    ("A man keeps following me home every day", "Rape/Sexual Assault"),
    ("Seniors in my hostel are ragging me", "Education & Student Rights"),
    ("I bought expired medicine from a shop", "Consumer Issues"),
    ("My company's data was locked by ransomware", "Cybercrime"),
    ("My car was stolen from the parking lot", "Theft/Robbery"),
    ("Someone forged my property documents and sold my land", "Property Disputes"),
    ("The landlord refuses to return my security deposit", "Property Disputes"),
]

NOT_LEGAL = [
    "What is the capital of India",
    "I am feeling sad today",
    "hello",
    "I scraped my car on a wall",       # contains 'rape' only as a substring
    "I am learning a new skill",        # contains 'kill' only as a substring
    "Things have begun to change",      # contains 'gun' only as a substring
    "What is the average software developer salary",
    "Explain the plot of Inception",
    "How do I pay rent online",
    "How to resign gracefully",
]


@pytest.mark.parametrize("query,expected", CASES)
def test_routes_to_expected_category(query, expected):
    assert route(query) == expected


@pytest.mark.parametrize("query", NOT_LEGAL)
def test_non_legal_queries_are_not_routed(query):
    assert route(query) is None
    assert not has_legal_signal(query)


# ---- Devanagari routing -------------------------------------------------------------------------
@pytest.mark.parametrize("query, category", [
    ("मेरा बटुआ चोरी हो गया", "Theft/Robbery"),
    ("मालिक ने तीन महीने से मेरी तनख़्वाह नहीं दी", "Labour Law"),      # nukta form
    ("मालिक ने तीन महीने से मेरी तनख्वाह नहीं दी", "Labour Law"),      # same word without nukta
    ("बिल्डर ने मेरे फ़्लैट में तीन साल की देरी कर दी", "Consumer Issues"),
    ("पुलिस ने मेरी FIR दर्ज करने से मना कर दिया", "Police & FIR Procedure"),
    ("मकान मालिक सिक्योरिटी डिपॉज़िट वापस नहीं कर रहा", "Property Disputes"),   # landlord beats "मालिक ने"
    ("मेरे पति मुझे रोज़ मारते हैं", "Domestic Violence"),
    ("किसी ने मेरे फ़ोन से ओटीपी लेकर पैसे निकाल लिए", "Cybercrime"),
    ("मेरी बेटी कल से घर नहीं लौटी", "Kidnapping/Abduction"),
    ("मेरी गाड़ी को टक्कर मार दी", "Motor Vehicles Act Violations"),
    ("सीनियर्स मुझे रैगिंग कर रहे हैं", "Education & Student Rights"),
    ("उसने मुझे चाकू से जान से मारने की कोशिश की", "Murder/Homicide"),
    ("पुलिस ने मेरे भाई को गिरफ्तार कर लिया", "Police & FIR Procedure"),
])
def test_hindi_queries_route(query, category):
    assert route(query) == category


@pytest.mark.parametrize("query", [
    "आज मौसम कैसा है",
    "मुझे चाय पसंद है",
    "पति के साथ बाज़ार गई थी",
    "मेरे पति ऑफिस गए",
    "बच्चों के लिए कहानी सुनाओ",
])
def test_hindi_small_talk_does_not_route(query):
    assert route(query) is None


def test_devanagari_boundaries_are_vowel_sign_safe():
    from app.services.hindi_terms import norm
    import re
    # Python's \b misses the end of "चोरी" (the final ी is not a word character) ...
    assert re.search(r"चोरी\b", "चोरी हो") is None
    # ... so the router uses an explicit start check, which still blocks mid-word hits.
    assert route("चोरी हो गई") == "Theft/Robbery"
    assert route("अचोरीक शब्द") is None
    assert norm("तनख़्वाह") == norm("तनख्वाह")


def test_english_routing_is_unchanged_when_a_query_mixes_scripts():
    assert route("They stole my wallet, मदद चाहिए") == "Theft/Robbery"
