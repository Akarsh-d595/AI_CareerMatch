from dataclasses import dataclass
import re

from sqlalchemy.orm import Session

from app.db.models import SkillDictionary


@dataclass
class MatchedSkill:
    canonical_name: str
    matched_term: str
    category: str
    confidence: float


def _compile_skill_pattern(term: str) -> re.Pattern:
    """Compile boundary-aware pattern supporting symbols like C++, C#, Node.js, .NET."""
    escaped = re.escape(term.strip())
    return re.compile(rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])", re.IGNORECASE)


def build_skill_lookup(db: Session) -> tuple[list[SkillDictionary], dict[str, SkillDictionary]]:
    """Return active SkillDictionary entries and a lowercase synonym/canonical lookup map."""
    entries = db.query(SkillDictionary).filter(SkillDictionary.is_active == True).all()  # noqa: E712
    lookup: dict[str, SkillDictionary] = {}
    for entry in entries:
        lookup[entry.canonical_name.lower()] = entry
        for syn in entry.synonyms_json or []:
            if isinstance(syn, str) and syn.strip():
                lookup[syn.strip().lower()] = entry
    return entries, lookup


def normalize_skill_name(db: Session, raw_skill: str) -> tuple[str, str]:
    """Normalize a single skill string via the dynamic SkillDictionary."""
    _, lookup = build_skill_lookup(db)
    cleaned = raw_skill.strip()
    entry = lookup.get(cleaned.lower())
    if entry:
        return entry.canonical_name, entry.category
    return cleaned, "Tools and Frameworks"


def normalize_skill_list(db: Session, skills: list[str]) -> list[str]:
    """Normalize a list of skill strings to canonical names while preserving order and uniqueness."""
    _, lookup = build_skill_lookup(db)
    seen: set[str] = set()
    result: list[str] = []
    for raw in skills:
        s = raw.strip()
        if not s:
            continue
        entry = lookup.get(s.lower())
        canonical = entry.canonical_name if entry else s
        key = canonical.lower()
        if key not in seen:
            seen.add(key)
            result.append(canonical)
    return result


def extract_skills_from_text(db: Session, text: str) -> list[MatchedSkill]:
    """Extract canonical skills from text using DB-backed SkillDictionary and synonyms."""
    if not text or not text.strip():
        return []

    entries, _ = build_skill_lookup(db)
    found: dict[str, MatchedSkill] = {}

    for entry in entries:
        # Match canonical name first for higher confidence
        canon_pat = _compile_skill_pattern(entry.canonical_name)
        if canon_pat.search(text):
            found[entry.canonical_name] = MatchedSkill(
                canonical_name=entry.canonical_name,
                matched_term=entry.canonical_name,
                category=entry.category,
                confidence=1.0,
            )
            continue

        # Match any configured synonym
        for syn in entry.synonyms_json or []:
            if not isinstance(syn, str) or not syn.strip():
                continue
            # Avoid single-letter false positives except explicit 'R' or 'C' if surrounded by clear tech context
            if len(syn.strip()) == 1 and syn.strip().upper() not in {"R", "C"}:
                continue
            syn_pat = _compile_skill_pattern(syn)
            if syn_pat.search(text):
                found[entry.canonical_name] = MatchedSkill(
                    canonical_name=entry.canonical_name,
                    matched_term=syn,
                    category=entry.category,
                    confidence=0.92,
                )
                break

    return list(found.values())
