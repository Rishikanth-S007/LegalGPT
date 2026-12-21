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
]

NOT_LEGAL = [
    "What is the capital of India",
    "I am feeling sad today",
    "hello",
    "I scraped my car on a wall",       # contains 'rape' only as a substring
    "I am learning a new skill",        # contains 'kill' only as a substring
    "Things have begun to change",      # contains 'gun' only as a substring
]


@pytest.mark.parametrize("query,expected", CASES)
def test_routes_to_expected_category(query, expected):
    assert route(query) == expected


@pytest.mark.parametrize("query", NOT_LEGAL)
def test_non_legal_queries_are_not_routed(query):
    assert route(query) is None
    assert not has_legal_signal(query)
