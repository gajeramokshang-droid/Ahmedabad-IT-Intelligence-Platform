"""Orchestrates live scraping, network intelligence, analytics scoring, and DB persistence."""
from urllib.parse import urlparse
from django.db import transaction
from intelligence.models import Company, ContactInfo, JobOpening, KeyPerson, ResearchHistory
from .ahmedabad_directory import resolve_company_from_directory
from .apollo_enrichment import (
    enrich_company_with_apollo_org,
    enrich_missing_people_with_apollo,
)
from .bs4_extractor import (
    detect_technologies,
    extract_company_profile,
    extract_contacts,
    extract_jobs,
    extract_key_people,
)
from .competitor_engine import compute_competitors
from .network_intel import extract_domain, gather_network_intelligence
from .playwright_fallback import needs_js_rendering, render_with_playwright
from .public_web_research import discover_missing_people_via_web_search
from .scrapy_spider import crawl_with_scrapy


def _compute_analytics(
    detected_tech: list[str],
    jobs: list[dict],
    people: list[dict],
    pages_crawled: int,
    ssl_enabled: bool,
    contacts: dict,
) -> dict:
    """Compute dashboard analytics scores (0-100) and breakdown series."""
    tech_adoption = min(100, max(15, len(detected_tech) * 11)) if detected_tech else 12
    hiring_activity = min(100, 20 + len(jobs) * 8) if jobs else 10
    published_people = sum(1 for p in people if p.get("is_published"))
    people_discovery = round((published_people / 8) * 100) if people else 0

    contact_signals = sum(
        1
        for k in ("general_email", "hr_email", "recruitment_email", "support_email", "sales_email", "office_address")
        if contacts.get(k) and contacts[k] != "Not publicly available."
    )
    confidence_raw = (
        (25 if pages_crawled > 0 else 0)
        + (15 if ssl_enabled else 0)
        + min(25, len(detected_tech) * 3)
        + min(20, contact_signals * 4)
        + min(15, published_people * 3)
    )
    research_confidence = min(98, max(20, confidence_raw))

    return {
        "technology_adoption": tech_adoption,
        "hiring_activity": hiring_activity,
        "people_discovery_score": people_discovery,
        "research_confidence_score": research_confidence,
        "metrics": [
            {"label": "Technology Adoption", "score": tech_adoption},
            {"label": "Hiring Activity", "score": hiring_activity},
            {"label": "People Discovery Score", "score": people_discovery},
            {"label": "Research Confidence Score", "score": research_confidence},
        ],
        "published_people_count": published_people,
        "open_jobs_count": len(jobs),
        "technologies_count": len(detected_tech),
    }


def research_company(company_name: str, website_url: str = "") -> Company:
    """Run full public intelligence pipeline for a company and persist results."""
    resolved_name, target_url, dir_hint = resolve_company_from_directory(company_name, website_url)
    if not target_url:
        raise ValueError("Please provide a valid company name or website URL.")

    # 1. Crawl with Scrapy
    crawl_result = crawl_with_scrapy(target_url)
    pages = crawl_result.get("pages", [])
    headers = crawl_result.get("headers", {})
    final_url = crawl_result.get("final_url") or target_url
    scrape_engine = "Scrapy + BeautifulSoup"

    # 2. Conditional Playwright rendering ONLY if JS rendering is required
    if needs_js_rendering(pages):
        js_urls = [final_url]
        parsed = urlparse(final_url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        for suffix in ("/about", "/contact", "/careers"):
            js_urls.append(base + suffix)
        rendered = render_with_playwright(js_urls)
        if rendered:
            pages = rendered + [p for p in pages if p.get("url") not in {r["url"] for r in rendered}]
            scrape_engine = "Scrapy + Playwright + BeautifulSoup"

    # 3. Network, DNS, SSL, Hosting, WHOIS/RDAP
    net_intel = gather_network_intelligence(final_url, headers)
    domain = net_intel["domain"] or extract_domain(final_url)

    # 4. BeautifulSoup extraction (Website Data = Highest Priority)
    profile = extract_company_profile(pages, final_url, resolved_name, dir_hint)
    detected_tech, tech_groups = detect_technologies(pages, headers)
    contacts = extract_contacts(pages, domain)
    people = extract_key_people(pages)

    # 4a. Apollo Organization Enrich fallback ONLY for missing profile fields
    if (
        profile["founded_year"] == "Not publicly available."
        or profile["linkedin_url"] == "Not publicly available."
        or profile["description"] == "Not publicly available."
    ):
        apollo_org = enrich_company_with_apollo_org(domain)
        if apollo_org:
            if profile["founded_year"] == "Not publicly available." and apollo_org.get("founded_year"):
                profile["founded_year"] = apollo_org["founded_year"]
            if profile["linkedin_url"] == "Not publicly available." and apollo_org.get("linkedin_url"):
                profile["linkedin_url"] = apollo_org["linkedin_url"]
            if profile["description"] == "Not publicly available." and apollo_org.get("description"):
                profile["description"] = apollo_org["description"]

    # 4b. Secondary discovery: Public Web Research for roles missing from company website
    missing_roles = [p["role_category"] for p in people if not p.get("is_published")]
    if missing_roles:
        web_hits = discover_missing_people_via_web_search(
            company_name=profile["name"],
            company_domain=domain,
            missing_roles=missing_roles,
        )
        if web_hits:
            people = [
                web_hits[p["role_category"]]
                if (not p.get("is_published") and p["role_category"] in web_hits)
                else p
                for p in people
            ]

    # 4c. Optional Apollo API fallback for any roles still missing
    still_missing = [p["role_category"] for p in people if not p.get("is_published")]
    if still_missing:
        apollo_hits = enrich_missing_people_with_apollo(
            company_name=profile["name"],
            domain=domain,
            missing_roles=still_missing,
        )
        if apollo_hits:
            people = [
                apollo_hits[p["role_category"]]
                if (not p.get("is_published") and p["role_category"] in apollo_hits)
                else p
                for p in people
            ]

    # 4d. Link publicly published company HR / Recruitment emails & phones into Key People
    hr_email = contacts.get("hr_email", "Not publicly available.")
    rec_email = contacts.get("recruitment_email", "Not publicly available.")
    primary_phone = (
        contacts["phone_numbers"][0]
        if contacts.get("phone_numbers") and contacts["phone_numbers"][0] != "Not publicly available."
        else "Not publicly available."
    )
    contact_source = (
        profile["contact_page_url"]
        if profile.get("contact_page_url") and profile["contact_page_url"] != "Not publicly available."
        else final_url
    )

    for person in people:
        role = person["role_category"]
        if role == "HR":
            if person.get("is_published"):
                if person.get("email") == "Not publicly available." and hr_email != "Not publicly available.":
                    person["email"] = hr_email
                if person.get("phone") == "Not publicly available." and primary_phone != "Not publicly available.":
                    person["phone"] = primary_phone
            elif hr_email != "Not publicly available.":
                person.update({
                    "name": "HR Department (Published Contact)",
                    "designation": "Human Resources",
                    "email": hr_email,
                    "phone": primary_phone,
                    "source_url": contact_source,
                    "source_provider": "Company Website",
                    "confidence_score": 85,
                    "is_published": True,
                    "status_message": "Published HR contact from company website",
                })
        elif role in ("Recruiter", "Talent Acquisition"):
            fallback_email = rec_email if rec_email != "Not publicly available." else hr_email
            if person.get("is_published"):
                if person.get("email") == "Not publicly available." and fallback_email != "Not publicly available.":
                    person["email"] = fallback_email
                if person.get("phone") == "Not publicly available." and primary_phone != "Not publicly available.":
                    person["phone"] = primary_phone
            elif role == "Recruiter" and rec_email != "Not publicly available.":
                person.update({
                    "name": "Recruitment Team (Published Contact)",
                    "designation": "Talent & Recruitment",
                    "email": rec_email,
                    "phone": primary_phone,
                    "source_url": profile.get("career_page_url") if profile.get("career_page_url") != "Not publicly available." else contact_source,
                    "source_provider": "Company Website",
                    "confidence_score": 82,
                    "is_published": True,
                    "status_message": "Published recruitment contact from company website",
                })

    jobs = extract_jobs(pages, final_url)

    # 5. Competitor analysis & analytics
    competitors = compute_competitors(profile["name"], domain, profile["industry"], detected_tech)
    analytics = _compute_analytics(
        detected_tech=detected_tech,
        jobs=jobs,
        people=people,
        pages_crawled=len(pages),
        ssl_enabled=bool(net_intel["ssl_info"].get("enabled")),
        contacts=contacts,
    )

    research_status = "Live Verified" if pages else "Partial (DNS/WHOIS Only)"

    # 6. Persist to PostgreSQL / Django ORM
    with transaction.atomic():
        company, _ = Company.objects.update_or_create(
            domain=domain,
            defaults={
                "name": profile["name"],
                "website": final_url,
                "logo_url": profile["logo_url"],
                "description": profile["description"],
                "industry": profile["industry"],
                "location": profile["location"],
                "founded_year": profile["founded_year"],
                "domain_registration_year": net_intel["domain_registration_year"],
                "linkedin_url": profile["linkedin_url"],
                "career_page_url": profile["career_page_url"],
                "contact_page_url": profile["contact_page_url"],
                "server_header": net_intel["server_header"],
                "hosting_info": net_intel["hosting_info"],
                "ip_address": net_intel["ip_address"],
                "dns_info": net_intel["dns_info"],
                "ssl_info": net_intel["ssl_info"],
                "detected_technologies": detected_tech,
                "technology_groups": tech_groups,
                "competitors": competitors,
                "analytics": analytics,
                "research_status": research_status,
                "scrape_engine": scrape_engine,
                "pages_crawled": len(pages),
            },
        )

        ContactInfo.objects.update_or_create(
            company=company,
            defaults={
                "general_email": contacts["general_email"],
                "hr_email": contacts["hr_email"],
                "recruitment_email": contacts["recruitment_email"],
                "support_email": contacts["support_email"],
                "sales_email": contacts["sales_email"],
                "phone_numbers": contacts["phone_numbers"],
                "office_address": contacts["office_address"],
            },
        )

        company.key_people.all().delete()
        KeyPerson.objects.bulk_create([
            KeyPerson(
                company=company,
                role_category=p["role_category"],
                name=p["name"],
                designation=p["designation"],
                email=p["email"],
                phone=p["phone"],
                linkedin_url=p["linkedin_url"],
                source_url=p["source_url"],
                source_provider=p.get("source_provider", "Company Website" if p["is_published"] else "Not Available"),
                confidence_score=p["confidence_score"],
                is_published=p["is_published"],
                status_message=p["status_message"],
            )
            for p in people
        ])

        company.jobs.all().delete()
        JobOpening.objects.bulk_create([
            JobOpening(
                company=company,
                title=j["title"],
                category=j["category"],
                location=j["location"],
                experience=j["experience"],
                apply_url=j["apply_url"],
                source_url=j["source_url"],
            )
            for j in jobs
        ])

        ResearchHistory.objects.create(
            company=company,
            query_name=company_name or profile["name"],
            query_website=website_url or "",
            resolved_website=final_url,
            status=research_status,
        )

    return company
