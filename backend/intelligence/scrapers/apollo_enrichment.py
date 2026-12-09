"""Secondary fallback enrichment via Apollo.io API for missing Key People roles."""
import json
import logging
import os
import re
import requests

logger = logging.getLogger("intelligence.apollo")

ROLE_TITLE_MAP = {
    "Founder": ["Founder"],
    "Co-Founder": ["Co-Founder", "Cofounder"],
    "CEO": ["CEO", "Chief Executive Officer", "Managing Director"],
    "CTO": ["CTO", "Chief Technology Officer", "VP of Engineering", "Head of Engineering"],
    "Director": ["Director", "Managing Director", "Executive Director"],
    "HR": ["HR", "HR Manager", "Human Resources", "Head of HR", "People Operations"],
    "Recruiter": ["Recruiter", "Technical Recruiter", "IT Recruiter", "HR Recruiter"],
    "Talent Acquisition": ["Talent Acquisition", "Talent Acquisition Specialist", "Talent Acquisition Lead"],
}

ROLE_MATCH_PATTERNS = [
    ("Co-Founder", [r"\bco[\-\s]?founder\b", r"\bcofounder\b"]),
    ("Founder", [r"\bfounder\b"]),
    ("CEO", [r"\bceo\b", r"\bchief executive officer\b", r"\bmanaging director\b"]),
    ("CTO", [r"\bcto\b", r"\bchief technology officer\b", r"\bvp of engineering\b", r"\bhead of engineering\b"]),
    ("Director", [r"\bdirector\b"]),
    ("Talent Acquisition", [r"\btalent acquisition\b", r"\btalent partner\b", r"\bhead of talent\b"]),
    ("Recruiter", [r"\brecruiter\b"]),
    ("HR", [r"\bhr\b", r"\bhuman resource(?:s)?\b", r"\bpeople operations\b"]),
]


def _classify_apollo_title(title: str) -> str | None:
    low = (title or "").lower()
    for role, patterns in ROLE_MATCH_PATTERNS:
        if any(re.search(pat, low) for pat in patterns):
            return role
    return None


def _is_valid_email(email: str | None) -> bool:
    if not email or not isinstance(email, str):
        return False
    low = email.strip().lower()
    if "not_unlocked" in low or "locked" in low or "@" not in low:
        return False
    return True


def _search_apollo_people(api_key: str, payload: dict) -> list[dict]:
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": api_key,
    }
    endpoints = [
        "https://api.apollo.io/api/v1/mixed_people/api_search",
        "https://api.apollo.io/v1/mixed_people/search",
    ]
    for url in endpoints:
        try:
            logger.debug("[Apollo People Search] Request sent -> POST %s | payload=%s", url, json.dumps(payload))
            resp = requests.post(url, json=payload, headers=headers, timeout=12)
            raw_preview = resp.text[:1200]
            logger.debug(
                "[Apollo People Search] Response received <- status=%s | url=%s | raw=%s",
                resp.status_code,
                url,
                raw_preview,
            )
            if resp.status_code == 200:
                data = resp.json()
                people = data.get("people") or data.get("contacts") or []
                logger.debug("[Apollo People Search] Number of people returned: %d", len(people) if isinstance(people, list) else 0)
                if isinstance(people, list):
                    return people
            if resp.status_code in (401, 403, 429):
                logger.warning(
                    "[Apollo People Search] Access/rate restriction (status=%s) on %s: %s",
                    resp.status_code,
                    url,
                    raw_preview,
                )
                return []
        except Exception as exc:
            logger.exception("[Apollo People Search] Request error on %s: %s", url, exc)
            continue
    return []


def _enrich_apollo_person(api_key: str, person: dict) -> dict:
    """Optionally resolve full name / work email via Apollo people/match if unlocked."""
    person_id = person.get("id")
    if not person_id:
        return person
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "X-Api-Key": api_key,
    }
    try:
        resp = requests.post(
            "https://api.apollo.io/api/v1/people/match",
            json={"id": person_id, "reveal_personal_emails": False},
            headers=headers,
            timeout=10,
        )
        if resp.status_code == 200:
            matched = resp.json().get("person")
            if isinstance(matched, dict):
                return {**person, **matched}
    except Exception:
        pass
    return person


def enrich_company_with_apollo_org(domain: str) -> dict:
    """
    Secondary fallback using Apollo Organization Enrich (available on Free & Paid plans)
    to fill missing company metadata such as founded_year, linkedin_url, or description.
    """
    api_key = os.environ.get("APOLLO_API_KEY", "").strip()
    logger.debug("[Apollo Org Enrich] APOLLO_API_KEY loaded=%s | domain=%s", bool(api_key), domain)
    if not api_key or not domain:
        return {}
    url = "https://api.apollo.io/api/v1/organizations/enrich"
    try:
        logger.debug("[Apollo Org Enrich] Request sent -> GET %s?domain=%s", url, domain)
        resp = requests.get(
            url,
            params={"domain": domain},
            headers={"X-Api-Key": api_key, "Cache-Control": "no-cache"},
            timeout=10,
        )
        logger.debug(
            "[Apollo Org Enrich] Response received <- status=%s | raw=%s",
            resp.status_code,
            resp.text[:1200],
        )
        if resp.status_code == 200:
            org = resp.json().get("organization") or {}
            if isinstance(org, dict):
                return {
                    "founded_year": str(org["founded_year"]) if org.get("founded_year") else "",
                    "linkedin_url": org.get("linkedin_url") or "",
                    "description": org.get("short_description") or "",
                    "industry": org.get("industry", "").title() if org.get("industry") else "",
                    "logo_url": org.get("logo_url") or "",
                    "phone": org.get("sanitized_phone") or org.get("phone") or "",
                }
    except Exception as exc:
        logger.exception("[Apollo Org Enrich] Request error: %s", exc)
    return {}


def enrich_missing_people_with_apollo(
    company_name: str,
    domain: str,
    missing_roles: list[str],
) -> dict[str, dict]:
    """
    Search Apollo API strictly for roles missing from website extraction.
    Returns mapping {role_category: person_dict}.
    """
    api_key = os.environ.get("APOLLO_API_KEY", "").strip()
    logger.debug(
        "[Apollo Enrich] Company searched=%r | domain=%r | APOLLO_API_KEY_loaded=%s | missing_roles=%s",
        company_name,
        domain,
        bool(api_key),
        missing_roles,
    )
    if not api_key or not missing_roles:
        return {}

    titles = []
    for role in missing_roles:
        for t in ROLE_TITLE_MAP.get(role, [role]):
            if t not in titles:
                titles.append(t)

    people = []
    if domain:
        people = _search_apollo_people(
            api_key,
            {
                "q_organization_domains_list": [domain],
                "person_titles": titles,
                "page": 1,
                "per_page": 25,
            },
        )

    if not people and company_name:
        people = _search_apollo_people(
            api_key,
            {
                "q_organization_name": company_name,
                "person_titles": titles,
                "page": 1,
                "per_page": 25,
            },
        )

    if not people:
        logger.debug("[Apollo Enrich] Number of people returned: 0 | Matching roles found: []")
        return {}

    missing_set = set(missing_roles)
    enriched: dict[str, dict] = {}

    for raw_person in people:
        if not missing_set:
            break
        title = raw_person.get("title") or ""
        matched_role = _classify_apollo_title(title)
        if not matched_role or matched_role not in missing_set:
            continue

        # Attempt enrichment if email or full last name isn't present yet
        person = raw_person
        if not _is_valid_email(person.get("email")) or not person.get("linkedin_url"):
            person = _enrich_apollo_person(api_key, raw_person)

        full_name = (person.get("name") or "").strip()
        if not full_name:
            first = (person.get("first_name") or "").strip()
            last = (person.get("last_name") or person.get("last_name_obfuscated") or "").strip()
            full_name = f"{first} {last}".strip()

        if not full_name:
            continue

        email = person.get("email") if _is_valid_email(person.get("email")) else "Not publicly available."
        linkedin_url = person.get("linkedin_url") or "Not publicly available."
        phone_list = person.get("phone_numbers") or []
        phone = "Not publicly available."
        if isinstance(phone_list, list) and phone_list:
            first_phone = phone_list[0]
            if isinstance(first_phone, dict):
                phone = first_phone.get("sanitized_number") or first_phone.get("raw_number") or phone
            elif isinstance(first_phone, str):
                phone = first_phone

        person_id = person.get("id")
        source_url = (
            f"https://app.apollo.io/#/people/{person_id}"
            if person_id
            else (linkedin_url if linkedin_url != "Not publicly available." else "https://app.apollo.io")
        )

        score = 78 + (6 if linkedin_url != "Not publicly available." else 0) + (8 if email != "Not publicly available." else 0)

        enriched[matched_role] = {
            "role_category": matched_role,
            "name": full_name,
            "designation": person.get("title") or matched_role,
            "email": email,
            "phone": phone,
            "linkedin_url": linkedin_url,
            "source_url": source_url,
            "source_provider": "Apollo",
            "confidence_score": min(score, 95),
            "is_published": True,
            "status_message": "Enriched via Apollo API fallback",
        }
        missing_set.remove(matched_role)

    logger.debug(
        "[Apollo Enrich] Number of people returned=%d | Matching roles found=%s",
        len(people),
        list(enriched.keys()),
    )
    return enriched
