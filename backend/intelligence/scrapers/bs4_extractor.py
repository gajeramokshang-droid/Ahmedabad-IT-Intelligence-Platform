"""BeautifulSoup HTML intelligence extractor for technologies, people, contacts, and jobs."""
import json
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup


EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_REGEX = re.compile(
    r"(?:\+91[\s\-]?|0?79[\s\-]?|0)[6-9]\d{9}|(?:\+91[\s\-]?)?0?79[\s\-]?\d{4}[\s\-]?\d{4}|\+\d{1,3}[\s\-]?\(?\d{2,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{3,4}"
)
YEAR_FOUNDED_REGEX = re.compile(
    r"(?:founded(?:\s+in)?|established(?:\s+in)?|since|est\.?)\s*[:\-]?\s*(19[89]\d|20[0-2]\d)",
    re.IGNORECASE,
)

ROLE_ORDER = [
    "Founder",
    "Co-Founder",
    "CEO",
    "CTO",
    "Director",
    "HR",
    "Recruiter",
    "Talent Acquisition",
]

ROLE_PATTERNS = [
    ("Co-Founder", [r"\bco[\-\s]?founder\b", r"\bcofounder\b"]),
    ("Founder", [r"\bfounder\b"]),
    ("CEO", [r"\bceo\b", r"\bchief executive officer\b", r"\bmanaging director\b"]),
    ("CTO", [r"\bcto\b", r"\bchief technology officer\b", r"\bvp of engineering\b", r"\bhead of engineering\b"]),
    ("Director", [r"\bdirector\b", r"\bexecutive director\b"]),
    ("Talent Acquisition", [r"\btalent acquisition\b", r"\btalent partner\b", r"\bhead of talent\b"]),
    ("Recruiter", [r"\brecruiter\b", r"\btechnical recruiter\b", r"\bhr recruiter\b"]),
    ("HR", [r"\bhr\b", r"\bhuman resource(?:s)?\b", r"\bpeople operations\b", r"\bhr manager\b", r"\bhr head\b"]),
]

INVALID_NAME_TOKENS = {
    "read", "more", "learn", "about", "contact", "team", "our", "privacy", "policy",
    "terms", "service", "services", "solutions", "home", "blog", "careers", "jobs",
    "apply", "click", "here", "ahmedabad", "gujarat", "india", "company", "view",
    "all", "copyright", "reserved", "rights", "menu", "login", "signup", "explore",
    "founder", "ceo", "cto", "director", "recruiter", "manager", "head", "lead",
    "neighbor", "shopper", "app", "clone", "system", "portal", "grocery", "delivery",
    "booking", "ecommerce", "marketplace", "wallet", "hospital", "restaurant", "salon",
    "taxi", "uber", "fitness", "school", "clinic", "software", "platform", "android",
    "ios", "flutter", "react", "blockchain", "tracker", "food", "ride",
    "usa", "uk", "uae", "canada", "australia", "massachusetts", "california", "texas",
    "florida", "orlando", "london", "dubai", "york", "singapore", "germany",
}

AHMEDABAD_LOCATIONS = [
    "SG Highway", "S.G. Highway", "Prahlad Nagar", "Prahladnagar", "Sindhu Bhavan",
    "Satellite", "Navrangpura", "Bodakdev", "Thaltej", "Makarba", "Vastrapur",
    "GIFT City", "Bopal", "Science City", "CG Road", "C.G. Road", "Ashram Road",
    "Ambawadi", "Ellisbridge", "Naranpura", "Memnagar", "Gota", "Ahmedabad",
]

TECH_SIGNATURES = [
    # Frontend
    ("React", "Frontend", [r"react(?:\.production|\.development|\.min)?\.js", r"__react", r"data-reactroot", r"_next/static", r"unpkg\.com/react"]),
    ("Next.js", "Frontend", [r"_next/static", r"__next_data__", r"content=[\"']next\.js"]),
    ("Angular", "Frontend", [r"ng-version=", r"angular(?:\.min)?\.js", r"<app-root", r"ng-app="]),
    ("Vue", "Frontend", [r"vue(?:\.runtime|\.min)?\.js", r"data-v-[a-f0-9]+", r"__vue__"]),
    ("Nuxt.js", "Frontend", [r"_nuxt/", r"__nuxt"]),
    ("Svelte", "Frontend", [r"svelte-[a-z0-9]+", r"__svelte"]),
    ("Tailwind CSS", "Frontend", [r"tailwindcss", r"--tw-bg-opacity", r"--tw-text-opacity", r"tailwind\.min\.css"]),
    ("Bootstrap", "Frontend", [r"bootstrap(?:\.min)?\.(?:css|js)", r"data-bs-toggle"]),
    ("jQuery", "Frontend", [r"jquery(?:[\.\-0-9]+)?(?:\.min)?\.js"]),
    ("TypeScript", "Frontend", [r"\.tsx?(?:[?#\"']|$)", r"typescript\.js"]),
    # Backend
    ("Node.js", "Backend", [r"x-powered-by:\s*express", r"x-powered-by:\s*node"]),
    ("Express", "Backend", [r"x-powered-by:\s*express"]),
    ("Django", "Backend", [r"csrftoken", r"csrfmiddlewaretoken", r"__admin_media_prefix__"]),
    ("Python", "Backend", [r"x-powered-by:\s*python", r"wsgi", r"gunicorn", r"uvicorn", r"werkzeug", r"csrftoken", r"csrfmiddlewaretoken"]),
    ("Laravel", "Backend", [r"laravel_session", r"xsrf-token"]),
    ("PHP", "Backend", [r"\.php(?:[?#\"']|$)", r"phpsessid", r"x-powered-by:\s*php", r"wp-content/"]),
    ("ASP.NET", "Backend", [r"__viewstate", r"x-aspnet-version", r"x-powered-by:\s*asp\.net", r"\.aspx(?:[?#\"']|$)"]),
    ("Ruby on Rails", "Backend", [r"csrf-param", r"_rails_session", r"x-powered-by:\s*phusion passenger"]),
    ("Java", "Backend", [r"jsessionid", r"\.jsp(?:[?#\"']|$)", r"x-powered-by:\s*servlet"]),
    ("FastAPI", "Backend", [r"swagger-ui-bundle\.js", r"/openapi\.json"]),
    # Database
    ("PostgreSQL", "Database", [r"postgresql://", r"pg_stat"]),
    ("MySQL", "Database", [r"mysql://", r"phpmyadmin"]),
    ("MongoDB", "Database", [r"mongodb://", r"mongodb\+srv://"]),
    ("Redis", "Database", [r"redis://"]),
    ("Firebase", "Database", [r"firebaseapp\.com", r"firebase(?:js)?\.com", r"gstatic\.com/firebasejs"]),
    # Web Server
    ("Nginx", "Web Server", [r"server:\s*nginx"]),
    ("Apache", "Web Server", [r"server:\s*apache"]),
    ("LiteSpeed", "Web Server", [r"server:\s*litespeed"]),
    ("Microsoft IIS", "Web Server", [r"server:\s*microsoft-iis"]),
    # Cloud
    ("Cloudflare", "Cloud", [r"cf-ray:", r"server:\s*cloudflare", r"cdnjs\.cloudflare\.com", r"cloudflareinsights"]),
    ("AWS", "Cloud", [r"\.amazonaws\.com", r"\.cloudfront\.net", r"x-amz-"]),
    ("Google Cloud", "Cloud", [r"storage\.googleapis\.com", r"googleusercontent\.com"]),
    ("Azure", "Cloud", [r"\.azureedge\.net", r"\.azurewebsites\.net", r"\.blob\.core\.windows\.net"]),
    ("Vercel", "Cloud", [r"x-vercel-id:", r"\.vercel\.app", r"server:\s*vercel"]),
    ("Netlify", "Cloud", [r"x-nf-request-id:", r"server:\s*netlify"]),
    # CMS
    ("WordPress", "CMS", [r"wp-content/", r"wp-includes/", r"name=[\"']generator[\"'][^>]*wordpress"]),
    ("Shopify", "CMS", [r"cdn\.shopify\.com", r"shopify\.theme"]),
    ("Webflow", "CMS", [r"website-files\.com", r"data-wf-site"]),
    ("Magento", "CMS", [r"/static/version\d+/frontend/", r"mage/cookies", r"x-magento-"]),
    ("Drupal", "CMS", [r"drupal\.settings", r"/sites/default/files/", r"name=[\"']generator[\"'][^>]*drupal"]),
    ("HubSpot", "CMS", [r"hs-scripts\.com", r"js\.hs-analytics\.net"]),
]

BLACKLISTED_EMAIL_DOMAINS = (
    "example.com", "sentry.io", "wixpress.com", "w3.org", "schema.org", "domain.com", "email.com"
)


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _looks_like_person_name(text: str) -> bool:
    cleaned = _clean_text(text)
    if not cleaned or len(cleaned) < 4 or len(cleaned) > 45:
        return False
    if any(ch.isdigit() for ch in cleaned) or any(ch in cleaned for ch in ("@", ":", "|", "/", "?", "!", "&", ",")):
        return False
    if "http" in cleaned.lower():
        return False
    words = [w.strip(".") for w in cleaned.split()]
    if len(words) < 2 or len(words) > 4:
        return False
    extra_invalid = INVALID_NAME_TOKENS | {"the", "right", "expertise", "talentops", "engineering", "platform", "software"}
    if any(w.lower() in extra_invalid for w in words):
        return False
    # Reject all-caps acronyms like USA, UAE, CEO and ensure Title Case alphabetic words
    return all(w and w[0].isupper() and not w.isupper() and w.isalpha() for w in words)


def detect_technologies(pages: list[dict], response_headers: dict) -> tuple[list[str], dict]:
    """Detect technologies across HTML, scripts, meta tags, and HTTP response headers."""
    header_blob = "\n".join(f"{k.lower()}: {v.lower()}" for k, v in (response_headers or {}).items())
    html_blob = "\n".join((p.get("html", "") or "")[:180000].lower() for p in pages)
    combined = f"{header_blob}\n{html_blob}"

    groups = {
        "Frontend": [],
        "Backend": [],
        "Database": [],
        "Web Server": [],
        "Cloud": [],
        "CMS": [],
    }
    detected = []

    for tech_name, category, patterns in TECH_SIGNATURES:
        for pat in patterns:
            if re.search(pat, combined, re.IGNORECASE):
                if tech_name not in detected:
                    detected.append(tech_name)
                if tech_name not in groups[category]:
                    groups[category].append(tech_name)
                break

    return detected, groups


def extract_contacts(pages: list[dict], domain: str) -> dict:
    """Extract and categorize public emails, phone numbers, and office addresses."""
    emails = []
    phones = []
    addresses = []

    for p in pages:
        html = p.get("html", "") or ""
        soup = BeautifulSoup(html, "lxml")

        # Mailto & tel links first (higher precision)
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.lower().startswith("mailto:"):
                addr = href[7:].split("?")[0].strip().lower()
                if EMAIL_REGEX.fullmatch(addr) and not any(b in addr for b in BLACKLISTED_EMAIL_DOMAINS):
                    if addr not in emails:
                        emails.append(addr)
            elif href.lower().startswith("tel:"):
                num = _clean_text(href[4:])
                if len(re.sub(r"\D", "", num)) >= 8 and num not in phones:
                    phones.append(num)

        text = soup.get_text(" ", strip=True)
        for match in EMAIL_REGEX.findall(text):
            low = match.lower()
            if (
                not any(low.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".css", ".js"))
                and not any(b in low for b in BLACKLISTED_EMAIL_DOMAINS)
                and low not in emails
            ):
                emails.append(low)

        for match in PHONE_REGEX.findall(text):
            num = _clean_text(match)
            digits = re.sub(r"\D", "", num)
            if 8 <= len(digits) <= 14 and num not in phones:
                phones.append(num)

        # Address tags or Ahmedabad postal snippets
        for addr_tag in soup.find_all(["address"]):
            cand = _clean_text(addr_tag.get_text(" ", strip=True))
            if 15 <= len(cand) <= 280 and cand not in addresses:
                addresses.append(cand)

        if not addresses:
            for block in soup.find_all(["p", "div", "li", "span"]):
                txt = _clean_text(block.get_text(" ", strip=True))
                if (
                    25 <= len(txt) <= 260
                    and ("ahmedabad" in txt.lower() or "gujarat" in txt.lower())
                    and any(k in txt.lower() for k in ("road", "highway", "nagar", "floor", "tower", "complex", "3800", "382"))
                ):
                    addresses.append(txt)
                    break

    def pick_email(keywords: tuple[str, ...]) -> str:
        for em in emails:
            local = em.split("@")[0]
            if any(k in local for k in keywords):
                return em
        return "Not publicly available."

    general_email = pick_email(("info", "contact", "hello", "enquiry", "inquiry", "connect", "office", "mail"))
    if general_email == "Not publicly available." and emails:
        # Prefer an email belonging to the company domain if not clearly HR/sales/support
        for em in emails:
            if domain in em and not any(k in em.split("@")[0] for k in ("hr", "career", "job", "recruit", "talent", "support", "sales")):
                general_email = em
                break

    hr_email = pick_email(("hr", "humanresource", "people"))
    recruitment_email = pick_email(("career", "jobs", "recruit", "talent", "hiring", "campus"))
    support_email = pick_email(("support", "help", "customercare", "service", "desk"))
    sales_email = pick_email(("sales", "business", "bd", "marketing", "partner"))

    return {
        "general_email": general_email,
        "hr_email": hr_email,
        "recruitment_email": recruitment_email,
        "support_email": support_email,
        "sales_email": sales_email,
        "phone_numbers": phones[:8] if phones else ["Not publicly available."],
        "office_address": addresses[0] if addresses else "Not publicly available.",
    }


def _match_role_category(text: str) -> str | None:
    low = (text or "").lower()
    for role, patterns in ROLE_PATTERNS:
        for pat in patterns:
            if re.search(pat, low):
                return role
    return None


def extract_key_people(pages: list[dict]) -> list[dict]:
    """Attempt to locate Founder, Co-Founder, CEO, CTO, Director, HR, Recruiter, Talent Acquisition."""
    found_by_role: dict[str, dict] = {}

    for p in pages:
        html = p.get("html", "") or ""
        page_url = p.get("url", "")
        soup = BeautifulSoup(html, "lxml")

        # 1. JSON-LD Schema.org inspection
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string or "{}")
            except Exception:
                continue
            items = data if isinstance(data, list) else [data]
            for item in items:
                if not isinstance(item, dict):
                    continue
                for key in ("founder", "founders", "employee", "employees", "member"):
                    val = item.get(key)
                    if not val:
                        continue
                    persons = val if isinstance(val, list) else [val]
                    for person in persons:
                        if isinstance(person, dict):
                            name = _clean_text(person.get("name", ""))
                            role_title = _clean_text(person.get("jobTitle", "") or key)
                            matched_role = _match_role_category(role_title) or ("Founder" if "founder" in key else None)
                            if matched_role and _looks_like_person_name(name) and matched_role not in found_by_role:
                                found_by_role[matched_role] = {
                                    "role_category": matched_role,
                                    "name": name,
                                    "designation": role_title or matched_role,
                                    "email": person.get("email") or "Not publicly available.",
                                    "phone": person.get("telephone") or "Not publicly available.",
                                    "linkedin_url": person.get("sameAs") if isinstance(person.get("sameAs"), str) and "linkedin.com" in person.get("sameAs", "") else "Not publicly available.",
                                    "source_url": page_url,
                                    "source_provider": "Company Website",
                                    "confidence_score": 92,
                                    "is_published": True,
                                    "status_message": "Verified via structured page schema",
                                }

        # 2. Team / Leadership card scanning
        is_team_page = any(
            k in page_url.lower()
            for k in ("about", "team", "leadership", "management", "people", "founder", "contact", "career", "author")
        )
        for container in soup.find_all(["div", "article", "li", "section"]):
            txt = _clean_text(container.get_text(" | ", strip=True))
            if len(txt) < 10 or len(txt) > 200:
                continue
            cls_id = " ".join(container.get("class", []) or []) + " " + (container.get("id") or "")
            # Avoid portfolio/testimonial cards; on homepage require explicit team/leadership container class
            if any(bad in cls_id.lower() for bad in ("portfolio", "project", "case-study", "work", "product", "testimonial", "review", "client", "service")):
                continue
            if not is_team_page and not any(
                good in cls_id.lower() for good in ("team", "leader", "staff", "member", "bio", "executive", "management", "founder", "author")
            ):
                continue
            matched_role = _match_role_category(txt)
            if not matched_role or matched_role in found_by_role:
                continue

            # Look for heading or strong name element inside card
            name_candidate = ""
            for tag in container.find_all(["h2", "h3", "h4", "h5", "strong", "b", "p", "span"]):
                cand = _clean_text(tag.get_text(" ", strip=True))
                if _looks_like_person_name(cand) and not _match_role_category(cand):
                    name_candidate = cand
                    break

            if not name_candidate:
                continue

            linkedin = "Not publicly available."
            email = "Not publicly available."
            phone = "Not publicly available."
            for a in container.find_all("a", href=True):
                href = a["href"].strip()
                if "linkedin.com/in/" in href.lower():
                    linkedin = href
                elif href.lower().startswith("mailto:"):
                    email = href[7:].split("?")[0].strip()
                elif href.lower().startswith("tel:"):
                    phone = href[4:].strip()

            score = 78 + (10 if linkedin != "Not publicly available." else 0) + (6 if email != "Not publicly available." else 0)
            found_by_role[matched_role] = {
                "role_category": matched_role,
                "name": name_candidate,
                "designation": matched_role,
                "email": email,
                "phone": phone,
                "linkedin_url": linkedin,
                "source_url": page_url,
                "source_provider": "Company Website",
                "confidence_score": min(score, 96),
                "is_published": True,
                "status_message": "Extracted from public company webpage",
            }

    # Build final 8-role structured array (never leave fields blank)
    results = []
    for role in ROLE_ORDER:
        if role in found_by_role:
            results.append(found_by_role[role])
        else:
            results.append(
                {
                    "role_category": role,
                    "name": "This company has not publicly published this information.",
                    "designation": "This company has not publicly published this information.",
                    "email": "Not publicly available.",
                    "phone": "Not publicly available.",
                    "linkedin_url": "Not publicly available.",
                    "source_url": "Not publicly available.",
                    "source_provider": "Not Available",
                    "confidence_score": 0,
                    "is_published": False,
                    "status_message": "This company has not publicly published this information.",
                }
            )
    return results


def extract_jobs(pages: list[dict], base_url: str) -> list[dict]:
    """Extract public job openings, internships, remote, and fresher roles."""
    jobs = []
    seen_titles = set()
    job_keywords = (
        "developer", "engineer", "designer", "intern", "internship", "qa", "tester",
        "analyst", "manager", "architect", "devops", "flutter", "react", "python",
        "django", "node", "php", "laravel", "java", ".net", "angular", "vue",
        "salesforce", "shopify", "wordpress", "data scientist", "fresher", "trainee",
        "business development", "bde", "hr", "recruiter", "scrum", "ui/ux",
    )

    for p in pages:
        page_url = p.get("url", base_url)
        is_career_page = any(k in page_url.lower() for k in ("career", "job", "hiring", "join", "opening", "vacancy"))
        soup = BeautifulSoup(p.get("html", "") or "", "lxml")

        # 1. JSON-LD JobPosting
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string or "{}")
            except Exception:
                continue
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get("@type") == "JobPosting":
                    title = _clean_text(item.get("title", ""))
                    if title and title.lower() not in seen_titles:
                        seen_titles.add(title.lower())
                        low = title.lower()
                        cat = "Internship" if "intern" in low else "Remote" if "remote" in low else "Fresher" if ("fresher" in low or "trainee" in low) else "Open Position"
                        jobs.append({
                            "title": title,
                            "category": cat,
                            "location": "Ahmedabad / Remote" if cat == "Remote" else "Ahmedabad, Gujarat",
                            "experience": _clean_text(str(item.get("experienceRequirements", "Not specified")))[:80],
                            "apply_url": item.get("url") or page_url,
                            "source_url": page_url,
                        })

        if not is_career_page:
            continue

        # 2. Career page headings & links
        for el in soup.find_all(["h2", "h3", "h4", "a", "li"]):
            txt = _clean_text(el.get_text(" ", strip=True))
            if not (6 <= len(txt) <= 95):
                continue
            low = txt.lower()
            if not any(kw in low for kw in job_keywords):
                continue
            if any(skip in low for skip in ("privacy", "cookie", "copyright", "about us", "contact us", "why join", "life at")):
                continue
            if low in seen_titles:
                continue

            seen_titles.add(low)
            href = el.get("href") if el.name == "a" else None
            if not href and el.parent:
                link_inside = el.find("a", href=True) or el.parent.find("a", href=True)
                if link_inside:
                    href = link_inside.get("href")
            apply_url = urljoin(page_url, href) if href and not href.startswith("#") else page_url

            cat = "Open Position"
            if "intern" in low:
                cat = "Internship"
            elif "remote" in low:
                cat = "Remote"
            elif "fresher" in low or "trainee" in low or "graduate" in low:
                cat = "Fresher"

            jobs.append({
                "title": txt,
                "category": cat,
                "location": "Remote" if cat == "Remote" else "Ahmedabad, Gujarat",
                "experience": "0-1 Years" if cat in ("Internship", "Fresher") else "1+ Years",
                "apply_url": apply_url,
                "source_url": page_url,
            })
            if len(jobs) >= 20:
                return jobs

    return jobs[:20]


def extract_company_profile(pages: list[dict], base_url: str, fallback_name: str, directory_hint: dict | None = None) -> dict:
    """Extract company name, description, logo, industry, location, founded year, and key URLs."""
    home_html = pages[0].get("html", "") if pages else ""
    soup = BeautifulSoup(home_html, "lxml")
    domain = urlparse(base_url).netloc.lower().replace("www.", "")

    # Company Name
    og_site = soup.find("meta", property="og:site_name")
    title_tag = soup.title.string if soup.title and soup.title.string else ""
    raw_name = (og_site.get("content") if og_site else "") or ""
    if not raw_name and title_tag:
        raw_name = re.split(r"\s*[\|\-–—:]\s*", title_tag.strip())[0]
    company_name = _clean_text(raw_name) if raw_name and len(raw_name) <= 80 else fallback_name
    if directory_hint and directory_hint.get("name"):
        company_name = directory_hint["name"]

    # Description
    desc_meta = (
        soup.find("meta", attrs={"name": "description"})
        or soup.find("meta", property="og:description")
    )
    description = _clean_text(desc_meta.get("content", "")) if desc_meta else ""
    if not description:
        for p in soup.find_all("p"):
            txt = _clean_text(p.get_text(" ", strip=True))
            if len(txt) >= 60:
                description = txt[:450]
                break
    if not description:
        description = "Not publicly available."

    # Logo URL
    logo_url = f"https://www.google.com/s2/favicons?domain={domain}&sz=128"
    for rel in (["icon"], ["shortcut", "icon"], ["apple-touch-icon"]):
        icon_tag = soup.find("link", rel=lambda v: v and all(r in [x.lower() for x in (v if isinstance(v, list) else [v])] for r in rel))
        if icon_tag and icon_tag.get("href"):
            logo_url = urljoin(base_url, icon_tag["href"].strip())
            break

    # Links: LinkedIn, Career, Contact
    linkedin_url = "Not publicly available."
    career_page_url = "Not publicly available."
    contact_page_url = "Not publicly available."
    founded_year = "Not publicly available."
    location = (directory_hint or {}).get("location") or "Ahmedabad, Gujarat, India"
    industry = (directory_hint or {}).get("industry") or "Information Technology & Services"

    for p in pages:
        p_url = p.get("url", "")
        p_soup = BeautifulSoup(p.get("html", "") or "", "lxml")
        text = p_soup.get_text(" ", strip=True)

        if founded_year == "Not publicly available.":
            m = YEAR_FOUNDED_REGEX.search(text)
            if m:
                founded_year = m.group(1)

        if not directory_hint:
            for loc in AHMEDABAD_LOCATIONS:
                if loc.lower() in text.lower():
                    location = f"{loc}, Ahmedabad, Gujarat" if loc.lower() != "ahmedabad" else "Ahmedabad, Gujarat, India"
                    break

        for a in p_soup.find_all("a", href=True):
            href = a["href"].strip()
            abs_url = urljoin(p_url or base_url, href)
            low = abs_url.lower()
            link_text = _clean_text(a.get_text(" ", strip=True)).lower()
            if "linkedin.com/company/" in low and linkedin_url == "Not publicly available.":
                linkedin_url = abs_url
            if career_page_url == "Not publicly available." and (
                any(k in low for k in ("/career", "/careers", "/jobs", "/join-us", "/hiring"))
                or any(k in link_text for k in ("career", "jobs", "hiring", "join us"))
            ):
                if domain in low or not low.startswith("http"):
                    career_page_url = abs_url
            if contact_page_url == "Not publicly available." and (
                any(k in low for k in ("/contact", "/contact-us", "/get-in-touch"))
                or "contact" in link_text
            ):
                if domain in low or not low.startswith("http"):
                    contact_page_url = abs_url

    return {
        "name": company_name or fallback_name,
        "logo_url": logo_url,
        "description": description,
        "industry": industry,
        "location": location,
        "founded_year": founded_year,
        "linkedin_url": linkedin_url,
        "career_page_url": career_page_url,
        "contact_page_url": contact_page_url,
    }
