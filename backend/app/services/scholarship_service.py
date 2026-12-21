import json
import re
from datetime import date, datetime
from typing import Dict, List, Optional, Set

from app.db.session import SessionLocal
from app.models.scholarship import Scholarship

STOP_WORDS = {
    "scholarship", "scholarships", "scheme", "schemes", "for", "the", "and", "under", "graduate",
    "students", "student", "india", "national", "in", "of", "my", "me", "i", "am", "a", "an",
    "to", "is", "are", "want", "need", "find", "get", "any", "with", "who", "on", "from", "aid",
}

SYNONYMS: Dict[str, Set[str]] = {
    "girl": {"girls", "female", "women"},
    "girls": {"girl", "female", "women"},
    "woman": {"girls", "female", "women"},
    "women": {"girls", "female", "woman"},
    "disability": {"disabled", "pwd", "differently"},
    "disabled": {"disability", "pwd", "differently"},
    "engineering": {"technical", "engineer"},
    "engineer": {"engineering", "technical"},
    "technical": {"engineering", "engineer"},
}

STATUS_LABELS = {
    "en": {"open": "Open", "check": "Check portal"},
    "hi": {"open": "खुला", "check": "पोर्टल देखें"},
}
DEADLINE_NOTE = {
    "en": "Dates change every cycle. Confirm on the official portal before applying.",
    "hi": "हर चक्र में तिथियाँ बदलती हैं। आवेदन से पहले आधिकारिक पोर्टल पर पुष्टि करें।",
}
SEARCH_TIPS = {
    "en": [
        "Search by group or field, for example 'SC/ST', 'girls engineering' or 'disability'",
        "Use the official link on each card to confirm eligibility and dates",
    ],
    "hi": [
        "श्रेणी या क्षेत्र से खोजें, जैसे 'SC/ST', 'girls engineering' या 'disability'",
        "पात्रता और तिथियों की पुष्टि के लिए कार्ड का आधिकारिक लिंक देखें",
    ],
}


def _tokens(text: Optional[str]) -> List[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())


class ScholarshipService:
    async def search_scholarships(self, query: str, filters: Optional[Dict] = None, language: str = "en") -> Dict:
        lang = language if language in STATUS_LABELS else "en"
        db = SessionLocal()
        try:
            items = [self._to_dict(row) for row in db.query(Scholarship).all()]
        finally:
            db.close()

        query_tokens = {t for t in _tokens(query) if len(t) >= 2 and t not in STOP_WORDS}
        for t in list(query_tokens):
            query_tokens |= SYNONYMS.get(t, set())

        scored = [(self._score(item, query_tokens), item) for item in items]
        matches = [item for score, item in sorted(scored, key=lambda x: x[0], reverse=True) if score > 0]

        is_fallback = not matches
        shown = matches if matches else items[:3]
        return {
            "query": query,
            "scholarships": [self._format(item, lang) for item in shown],
            "total_found": 0 if is_fallback else len(matches),
            "is_fallback": is_fallback,
            "language": lang,
            "search_tips": SEARCH_TIPS[lang],
        }

    @staticmethod
    def _to_dict(row: Scholarship) -> Dict:
        return {
            "name": row.name,
            "description": row.description,
            "eligibility": json.loads(row.eligibility) if row.eligibility else [],
            "amount": row.amount,
            "deadline": row.deadline,
            "application_link": row.application_link,
            "category": row.category,
        }

    @staticmethod
    def _score(item: Dict, query_tokens: Set[str]) -> int:
        """Whole-token matching. The old substring matching let 'sc' match every 'scholarship'."""
        tags: Set[str] = set()
        for part in item["category"].split(","):
            tags.update(_tokens(part))
        name = set(_tokens(item["name"]))
        elig = set(_tokens(" ".join(item["eligibility"])))
        desc = set(_tokens(item["description"]))
        score = 0
        for t in query_tokens:
            score += 100 if t in tags else 0
            score += 50 if t in name else 0
            score += 20 if t in elig else 0
            score += 10 if t in desc else 0
        return score

    @staticmethod
    def _status(deadline: str) -> str:
        try:
            return "open" if datetime.strptime(deadline, "%Y-%m-%d").date() >= date.today() else "check"
        except (TypeError, ValueError):
            return "check"

    def _format(self, item: Dict, lang: str) -> Dict:
        code = self._status(item["deadline"])
        return {
            "name": item["name"],
            "description": item["description"],
            "eligibility": item["eligibility"],
            "amount": item["amount"],
            "deadline": item["deadline"],
            "application_link": item["application_link"],
            "status": STATUS_LABELS[lang][code],
            "status_code": code,
            "deadline_note": DEADLINE_NOTE[lang] if code == "check" else None,
        }


scholarship_service = ScholarshipService()
