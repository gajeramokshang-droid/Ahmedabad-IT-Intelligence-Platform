"""Secondary public web research (Search Engines + optional Gemini Google Search grounding)."""
import json
import logging
import os
import re
from urllib.parse import quote_plus, urlparse
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

logger = logging.getLogger("intelligence.web_research")

ALLOWED_SOURCE_DOMAINS = (
    "linkedin.com",
    "crunchbase.com",
    "tracxn.com",
    "ambitionbox.com",
    "zaubacorp.com",
    "tofler.in",
    "pitchbook.com",
    "wellfound.com",
    "zoominfo.com",
    "rocketreach.co",
    "yourstory.com",
    "inc42.com",
    "economictimes.indiatimes.com",
    "business-standard.com",
    "livemint.com",
    "forbes.com",
    "techcrunch.com",
    "entrepreneur.com",
    "timesofindia.indiatimes.com",
    "financialexpress.com",
    "prnewswire.com",
    "globenewswire.com",
    "medium.com",
    "wikipedia.org",
)

ROLE_MATCH_PATTERNS = [
    ("Co-Founder", [r"\bco[\-\s]?founder\b", r"\bcofounder\b"]),
    ("Founder", [r"\bfounder\b", r"\bfounded\b"]),
    ("CEO", [r"\bceo\b", r"\bchief executive officer\b", r"\bmanaging director\b"]),
    ("CTO", [r"\bcto\b", r"\bchief technology officer\b", r"\btechnical head\b", r"\bvp of engineering\b", r"\bhead of engineering\b"]),
    ("Director", [r"\bdirector\b"]),
    ("Talent Acquisition", [r"\btalent acquisition\b", r"\btalent partner\b", r"\bhead of talent\b"]),
    ("Recruiter", [r"\brecruiter\b", r"\brecruitment\b"]),
    ("HR", [r"\bh\.?\s*r\.?\b", r"\bhuman resource(?:s)?\b", r"\bpeople operations\b"]),
]

BAD_NAME_WORDS = {
    "read", "more", "about", "careers", "jobs", "contact", "team", "home", "life",
    "salary", "reviews", "interviews", "company", "profile", "overview", "tech",
    "digital", "engineering", "solutions", "services", "software", "technologies",
    "technology", "infotech", "infosystem", "system", "systems", "labs", "group",
    "pvt", "ltd", "inc", "corp", "linkedin", "crunchbase", "tracxn", "zoominfo",
    "rocketreach", "india", "orlando", "ahmedabad", "gujarat", "gandhinagar",
    "view", "join", "meet", "chief", "executive", "officer", "founder", "director",
    "manager", "assistant", "senior", "lead", "head", "talent", "acquisition",
    "recruiter", "human", "resource", "resources", "the", "this", "info", "email",
    "phone", "address", "call", "our", "meet", "behind", "management",
}


def _is_allowed_source(url: str, company_domain: str = "") -> bool:
    if not url or not url.startswith("http"):
        return False
    host = urlparse(url).netloc.lower()
    if company_domain and company_domain.lower() in host:
        return True
    if "linkedin.com" in host:
        return "/in/" in url.lower()
    return any(allowed in host for allowed in ALLOWED_SOURCE_DOMAINS)


def _source_category_label(url: str, company_domain: str = "") -> str:
    low = (url or "").lower()
    if "linkedin.com/in/" in low:
        return "LinkedIn"
    if "crunchbase.com" in low:
        return "Crunchbase"
    if company_domain and company_domain.lower() in low:
        return "Company Leadership Page"
    if any(d in low for d in ("tracxn.com", "zoominfo.com", "rocketreach.co", "ambitionbox.com", "zaubacorp.com", "tofler.in", "pitchbook.com", "wellfound.com")):
        return "Business Directory"
    return "News / Public Article"


def _looks_like_person_name(text: str, allow_initial: bool = False) -> bool:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned or len(cleaned) < 4 or len(cleaned) > 45:
        return False
    if any(ch.isdigit() for ch in cleaned) or any(ch in cleaned for ch in ("@", ":", "|", "/", "?", "!", "&")):
        return False
    words = cleaned.split()
    if len(words) < 2 or len(words) > 4:
        return False
    for idx, word in enumerate(words):
        bare = word.rstrip(".")
        if not bare or not bare.isalpha() or not bare[0].isupper():
            return False
        if bare.lower() in BAD_NAME_WORDS:
            return False
        if len(bare) == 1 and not (allow_initial and idx == len(words) - 1):
            return False
    return True


def _match_roles_all(text: str) -> list[str]:
    """Return all matching role categories in priority order (e.g. 'CEO and Founder' -> ['Founder', 'CEO'])."""
    low = (text or "").lower()
    matched = []
    for role, patterns in ROLE_MATCH_PATTERNS:
        if any(re.search(p, low) for p in patterns):
            if role == "Founder" and "Co-Founder" in matched and not re.search(r"(?<!co[\-\s])\bfounder\b", low):
                continue
            matched.append(role)
    return matched


def _mentions_company(text: str, company_name: str, company_domain: str) -> bool:
    low = (text or "").lower()
    tokens = [
        t for t in re.split(r"[^a-z0-9]+", (company_name or "").lower())
        if len(t) >= 3 and t not in ("technologies", "infotech", "infosystem", "solutions", "software", "private", "limited", "india")
    ]
    if tokens and all(t in low for t in tokens[:2]):
        return True
    dom_stem = (company_domain or "").split(".")[0].lower()
    if len(dom_stem) >= 4 and dom_stem in low:
        return True
    return False


def _strip_search_breadcrumb(title: str) -> str:
    """Strip Yahoo/search engine URL breadcrumbs prepended before the real page title."""
    cleaned = re.sub(
        r"^[A-Za-z0-9\.\-\s]{2,35}\s+https?://\S+(?:\s+›\s+\S+)*\s+",
        "",
        (title or "").strip(),
    )
    return cleaned.strip() or (title or "").strip()


def _extract_from_result(
    title: str,
    url: str,
    snippet: str,
    company_name: str,
    company_domain: str,
    missing_roles: set[str],
) -> list[tuple[str, dict]]:
    clean_title = _strip_search_breadcrumb(title)
    combined = f"{clean_title} | {snippet}"
    if not _mentions_company(f"{title} {snippet} {url}", company_name, company_domain):
        return []

    source_kind = _source_category_label(url, company_domain)
    found: list[tuple[str, dict]] = []

    def add_hit(role: str, cand_name: str, designation: str, confidence: int):
        if role not in missing_roles:
            return
        if any(r == role for r, _ in found):
            return
        found.append((
            role,
            {
                "role_category": role,
                "name": cand_name,
                "designation": designation[:120],
                "email": "Not publicly available.",
                "phone": "Not publicly available.",
                "linkedin_url": url if "linkedin.com/in/" in url.lower() else "Not publicly available.",
                "source_url": url,
                "source_provider": f"Public Web Search ({source_kind})",
                "confidence_score": confidence,
                "is_published": True,
                "status_message": f"Discovered via public {source_kind} result",
            },
        ))

    # 1. LinkedIn personal profile: "Name - Designation at Company | LinkedIn"
    if "linkedin.com/in/" in url.lower():
        no_suffix = re.sub(r"\s*[\|\-–—]\s*LinkedIn.*$", "", clean_title, flags=re.IGNORECASE).strip()
        parts = re.split(r"\s+[\-–—]\s+", no_suffix, maxsplit=1)
        if len(parts) == 2:
            cand_name = parts[0].strip()
            designation = parts[1].strip()
            if _looks_like_person_name(cand_name, allow_initial=True):
                for role in _match_roles_all(f"{designation} {snippet}"):
                    add_hit(role, cand_name, designation, 89 if not cand_name.endswith(".") else 82)
                if found:
                    return found

    # 2. Parenthetical roles: "Harnil Oza (CEO and Founder)", "Avani Mashru (HR Manager)"
    for m in re.finditer(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\s*\(([^)]{2,70})\)", combined):
        cand_name = m.group(1).strip()
        role_text = m.group(2).strip()
        if _looks_like_person_name(cand_name):
            for role in _match_roles_all(role_text):
                add_hit(role, cand_name, role_text, 86)

    # 3. Contextual sentence patterns: "founded by ...", "X is the Founder and CEO at ...", "X, HR Manager"
    patterns = [
        (r"(?:founded(?:\s+in\s+\d{4})?\s+by|co[\-\s]?founded(?:\s+in\s+\d{4})?\s+by)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b", "Founder"),
        (r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\s+(?:is|serves as|currently serving as)\s+(?:the\s+|a\s+)?([^.;\n]{3,75})", None),
        (r"\bled by\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\s*\(([^)]{2,60})\)", None),
        (r"\b(Co[\-\s]?Founder|Founder|CEO|Chief Executive Officer|CTO|Chief Technology Officer|Director|HR Manager|Talent Acquisition)\s*[:\-–]\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b", "REV"),
    ]

    for regex, hint in patterns:
        for m in re.finditer(regex, combined):
            if hint == "Founder":
                cand_name = m.group(1).strip()
                role_text = "Founder"
            elif hint == "REV":
                role_text = m.group(1).strip()
                cand_name = m.group(2).strip()
            else:
                cand_name = m.group(1).strip()
                role_text = m.group(2).strip()

            if _looks_like_person_name(cand_name):
                for role in _match_roles_all(role_text):
                    add_hit(
                        role,
                        cand_name,
                        role_text,
                        86 if source_kind in ("Crunchbase", "Company Leadership Page") else 82,
                    )

    return found


def _run_yahoo_search(browser, query: str) -> list[dict]:
    """Run Yahoo Search in a fresh context per query so consecutive queries aren't throttled."""
    url = f"https://search.yahoo.com/search?p={quote_plus(query)}"
    results = []
    ctx = None
    try:
        ctx = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            )
        )
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=14000)
        try:
            page.wait_for_selector("div.algo", timeout=4000)
        except Exception:
            pass
        soup = BeautifulSoup(page.content(), "lxml")
        for algo in soup.select("div.algo")[:8]:
            a_el = algo.select_one("h3 a") or algo.select_one("a[href^='http']")
            d_el = algo.select_one(".compText")
            if a_el:
                results.append({
                    "title": a_el.get_text(" ", strip=True),
                    "url": a_el.get("href", "").strip(),
                    "snippet": d_el.get_text(" ", strip=True) if d_el else "",
                })
    except Exception as exc:
        logger.debug("[Web Research] Yahoo error for %r: %s", query, exc)
    finally:
        if ctx:
            ctx.close()
    return results


def _run_startpage_search(browser, query: str) -> list[dict]:
    """Run Startpage (Google index proxy) in a fresh context, skipping cleanly if challenged."""
    url = f"https://www.startpage.com/do/dsearch?query={quote_plus(query)}"
    results = []
    ctx = None
    try:
        ctx = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            )
        )
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=14000)
        try:
            page.wait_for_selector(".w-gl__result, .result", timeout=4500)
        except Exception:
            pass
        html = page.content()
        if "captcha" in html.lower() and "w-gl__result" not in html.lower():
            logger.warning("[Web Research] Anti-bot challenge encountered on Startpage for query=%r; skipping.", query)
            return []
        soup = BeautifulSoup(html, "lxml")
        for res in soup.select(".w-gl__result, .result")[:10]:
            t_el = res.select_one("h2, .w-gl__result-title")
            a_el = res.select_one("a[href^='http']")
            d_el = res.select_one(".w-gl__description, p")
            if a_el:
                results.append({
                    "title": t_el.get_text(" ", strip=True) if t_el else "",
                    "url": a_el.get("href", "").strip(),
                    "snippet": d_el.get_text(" ", strip=True) if d_el else "",
                })
    except Exception as exc:
        logger.debug("[Web Research] Startpage error for %r: %s", query, exc)
    finally:
        if ctx:
            ctx.close()
    return results


def _discover_via_gemini_google_search(company_name: str, company_domain: str, missing_roles: list[str]) -> dict[str, dict]:
    """If GEMINI_API_KEY/GOOGLE_API_KEY is configured, use Gemini + Google Search grounding."""
    api_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if not api_key or not missing_roles:
        return {}
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        prompt = (
            f"Using Google Search, find publicly verified people for {company_name} ({company_domain}) "
            f"for ONLY these missing roles: {', '.join(missing_roles)}. "
            "Never guess or invent names. Return strict JSON array of objects with keys: "
            "role_category, name, designation, email, phone, linkedin_url, source_url. "
            "Omit any role not publicly verified."
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                temperature=0.0,
            ),
        )
        raw = (resp.text or "").strip()
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return {}
        items = json.loads(match.group(0))
        out = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            role = item.get("role_category")
            name = (item.get("name") or "").strip()
            src = (item.get("source_url") or "").strip()
            if role in missing_roles and _looks_like_person_name(name, allow_initial=True) and src.startswith("http"):
                out[role] = {
                    "role_category": role,
                    "name": name,
                    "designation": (item.get("designation") or role)[:120],
                    "email": item.get("email") or "Not publicly available.",
                    "phone": item.get("phone") or "Not publicly available.",
                    "linkedin_url": item.get("linkedin_url") or "Not publicly available.",
                    "source_url": src,
                    "source_provider": "Google Search (Gemini Grounded)",
                    "confidence_score": 88,
                    "is_published": True,
                    "status_message": "Verified via Google Search grounding",
                }
        return out
    except Exception as exc:
        logger.debug("[Web Research] Gemini Google Search skipped/failed: %s", exc)
        return {}


def _build_queries(company_name: str, missing_roles: list[str]) -> list[str]:
    queries = []
    missing_set = set(missing_roles)

    if missing_set & {"Founder", "Co-Founder", "CEO"}:
        queries.append(f"{company_name} founder CEO")
    if missing_set & {"CTO", "Director"}:
        queries.append(f"{company_name} CTO")
        queries.append(f"{company_name} Director leadership team")
    if missing_set & {"HR", "Recruiter"}:
        queries.append(f"{company_name} HR Manager")
        queries.append(f"{company_name} Recruiter linkedin")
    if "Talent Acquisition" in missing_set:
        queries.append(f"{company_name} Talent Acquisition linkedin")

    return queries[:5]


def discover_missing_people_via_web_search(
    company_name: str,
    company_domain: str,
    missing_roles: list[str],
) -> dict[str, dict]:
    """
    Perform secondary public web research for roles not found on the company website.
    Uses Gemini Google Search grounding (if configured) and live Search Engines (Yahoo + Startpage).
    """
    if not company_name or not missing_roles:
        return {}

    discovered: dict[str, dict] = {}
    missing_set = set(missing_roles)

    # Optional Gemini + Google Search Grounding if API key is provided
    gemini_hits = _discover_via_gemini_google_search(company_name, company_domain, list(missing_set))
    for role, data in gemini_hits.items():
        if role in missing_set:
            discovered[role] = data
            missing_set.remove(role)

    if not missing_set:
        return discovered

    queries = _build_queries(company_name, list(missing_set))
    logger.debug(
        "[Web Research] Starting public web search | company=%r | missing_roles=%s | queries=%s",
        company_name,
        list(missing_set),
        queries,
    )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for query in queries:
                if not missing_set:
                    break

                # Yahoo Search with fresh context per query reliably returns LinkedIn/Crunchbase/RocketReach snippets
                results = _run_yahoo_search(browser, query)
                if not results:
                    results = _run_startpage_search(browser, query)

                logger.debug("[Web Research] Query=%r | raw_results=%d", query, len(results))

                for item in results:
                    if not missing_set:
                        break
                    url = item.get("url", "")
                    if not _is_allowed_source(url, company_domain):
                        continue
                    hits = _extract_from_result(
                        title=item.get("title", ""),
                        url=url,
                        snippet=item.get("snippet", ""),
                        company_name=company_name,
                        company_domain=company_domain,
                        missing_roles=missing_set,
                    )
                    for role, person_data in hits:
                        if role in missing_set:
                            discovered[role] = person_data
                            missing_set.remove(role)
                            logger.debug(
                                "[Web Research] Matched %s -> %s (%s)",
                                role,
                                person_data["name"],
                                person_data["source_url"],
                            )

            browser.close()
    except Exception as exc:
        logger.exception("[Web Research] Public search runner failed: %s", exc)

    logger.debug("[Web Research] Completed | discovered_roles=%s", list(discovered.keys()))
    return discovered
