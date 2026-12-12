from datetime import datetime
import re
from typing import Optional

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"
)
LINKEDIN_RE = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_.-]+/?", re.IGNORECASE
)
GITHUB_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_.-]+/?", re.IGNORECASE
)
URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:/[^\s,;|)]*)?",
    re.IGNORECASE,
)

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

DATE_RANGE_RE = re.compile(
    r"(?P<start>(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"[\s,.-]*\d{4}|\d{1,2}/\d{4}|\b(?:19|20)\d{2}\b)"
    r"\s*(?:-|–|—|to)\s*"
    r"(?P<end>(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"[\s,.-]*\d{4}|\d{1,2}/\d{4}|\b(?:19|20)\d{2}\b|Present|Current|Now)",
    re.IGNORECASE,
)

EXPLICIT_YEARS_RE = re.compile(
    r"\b(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:professional\s+|industry\s+|software\s+|relevant\s+)?experience\b",
    re.IGNORECASE,
)


def _normalize_url(url: str) -> str:
    cleaned = url.strip().rstrip(".,;)")
    if not cleaned.lower().startswith(("http://", "https://")):
        return f"https://{cleaned}"
    return cleaned


def _parse_month_year(token: str) -> Optional[tuple[int, int]]:
    t = token.strip().lower()
    if t in {"present", "current", "now"}:
        now = datetime.now()
        return (now.year, now.month)

    slash_match = re.match(r"^(\d{1,2})/(\d{4})$", t)
    if slash_match:
        m, y = int(slash_match.group(1)), int(slash_match.group(2))
        if 1 <= m <= 12 and 1950 <= y <= datetime.now().year + 1:
            return (y, m)

    year_only = re.match(r"^(19\d{2}|20\d{2})$", t)
    if year_only:
        return (int(year_only.group(1)), 1)

    for m_name, m_num in MONTH_MAP.items():
        m = re.match(rf"^{m_name}[\s,.-]*(\d{{4}})$", t)
        if m:
            return (int(m.group(1)), m_num)

    return None


def _merge_intervals(intervals: list[tuple[int, int]]) -> int:
    """Merge overlapping month intervals [start_idx, end_idx] and return total unique months."""
    if not intervals:
        return 0
    sorted_iv = sorted(intervals)
    merged: list[list[int]] = [[sorted_iv[0][0], sorted_iv[0][1]]]
    for start, end in sorted_iv[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return sum(max(1, end - start + 1) for start, end in merged)


def extract_regex_entities(text: str, experience_section_text: Optional[str] = None) -> dict:
    """Extract deterministic contact, link, date, and evidence-backed experience entities."""
    emails = list(dict.fromkeys(EMAIL_RE.findall(text)))
    phones = list(dict.fromkeys(p.strip() for p in PHONE_RE.findall(text)))

    linkedin_matches = [_normalize_url(m) for m in LINKEDIN_RE.findall(text)]
    github_matches = [_normalize_url(m) for m in GITHUB_RE.findall(text)]

    linkedin_url = linkedin_matches[0] if linkedin_matches else None
    github_url = github_matches[0] if github_matches else None

    portfolio_urls: list[str] = []
    for raw_url in URL_RE.findall(text):
        lower = raw_url.lower()
        if "@" in lower or "linkedin.com" in lower or "github.com" in lower:
            continue
        if any(skip in lower for skip in ("gmail.com", "yahoo.com", "outlook.com", "example.com")):
            continue
        # Require scheme or common portfolio/web TLD to avoid matching filenames like React.js / Node.js
        if not lower.startswith(("http://", "https://")) and lower.endswith((".js", ".py", ".ts", ".io.js")):
            continue
        if lower.startswith(("http://", "https://", "www.")) or any(
            lower.endswith(tld) or f"{tld}/" in lower
            for tld in (".dev", ".io", ".me", ".com", ".org", ".net", ".ai", ".app")
        ):
            norm = _normalize_url(raw_url)
            if norm not in portfolio_urls:
                portfolio_urls.append(norm)

    all_date_ranges: list[dict] = []
    for match in DATE_RANGE_RE.finditer(text):
        all_date_ranges.append(
            {
                "raw": match.group(0).strip(),
                "start": match.group("start").strip(),
                "end": match.group("end").strip(),
            }
        )

    # Compute years of experience only when supported by explicit statement or work date ranges
    years_of_experience: Optional[float] = None
    evidence_parts: list[str] = []

    explicit_matches = EXPLICIT_YEARS_RE.findall(text)
    if explicit_matches:
        vals = [float(v) for v in explicit_matches if 0 < float(v) <= 50]
        if vals:
            years_of_experience = max(vals)
            evidence_parts.append(f"Explicitly stated in resume: {years_of_experience:g} years")

    exp_source = experience_section_text if experience_section_text else ""
    intervals: list[tuple[int, int]] = []
    for match in DATE_RANGE_RE.finditer(exp_source):
        s = _parse_month_year(match.group("start"))
        e = _parse_month_year(match.group("end"))
        if s and e:
            s_idx = s[0] * 12 + s[1]
            e_idx = e[0] * 12 + e[1]
            if 1970 * 12 <= s_idx <= e_idx <= (datetime.now().year + 1) * 12:
                intervals.append((s_idx, e_idx))

    if intervals:
        total_months = _merge_intervals(intervals)
        calc_years = round(total_months / 12.0, 1)
        evidence_parts.append(
            f"Computed from {len(intervals)} non-overlapping work date range(s): {calc_years} years ({total_months} months)"
        )
        if years_of_experience is None or calc_years > years_of_experience:
            years_of_experience = calc_years

    return {
        "emails": emails,
        "phones": phones,
        "linkedin_url": linkedin_url,
        "github_url": github_url,
        "portfolio_url": portfolio_urls[0] if portfolio_urls else None,
        "portfolio_urls": portfolio_urls,
        "dates": [d["raw"] for d in all_date_ranges],
        "date_ranges": all_date_ranges,
        "years_of_experience": years_of_experience,
        "experience_evidence": "; ".join(evidence_parts) if evidence_parts else None,
    }
