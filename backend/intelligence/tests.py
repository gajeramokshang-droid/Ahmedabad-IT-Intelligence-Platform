import io
import json
from unittest.mock import patch
import openpyxl
from django.test import TestCase
from rest_framework.test import APIClient
from .models import Company
from .scrapers.bs4_extractor import (
    detect_technologies,
    extract_company_profile,
    extract_contacts,
    extract_jobs,
    extract_key_people,
)
from .scrapers.playwright_fallback import needs_js_rendering


SAMPLE_HOME_HTML = """
<!doctype html>
<html>
<head>
  <title>Apex Ahmedabad Tech | Custom Software & AI</title>
  <meta name="description" content="Apex Ahmedabad Tech is a leading software engineering company in Prahlad Nagar, Ahmedabad founded in 2016." />
  <link rel="icon" href="/favicon.ico" />
  <script src="/static/react.production.min.js"></script>
</head>
<body>
  <header>
    <a href="/about">About Us</a>
    <a href="/careers">Careers</a>
    <a href="/contact">Contact Us</a>
    <a href="https://www.linkedin.com/company/apex-ahmedabad-tech">LinkedIn</a>
  </header>
  <main data-reactroot>
    <p>Founded in 2016 at Prahlad Nagar, Ahmedabad, Gujarat.</p>
    <div class="team-card">
      <h3>Aarav Patel</h3>
      <p>Founder &amp; CEO</p>
      <a href="https://www.linkedin.com/in/aarav-patel-ahd">LinkedIn</a>
      <a href="mailto:aarav@apexahd.in">Email</a>
    </div>
    <div class="team-card">
      <h3>Meera Shah</h3>
      <p>HR Manager</p>
      <a href="mailto:hr@apexahd.in">HR Email</a>
    </div>
  </main>
  <footer>
    <address>402, Corporate Tower, Prahlad Nagar, Ahmedabad, Gujarat 380015</address>
    <a href="mailto:info@apexahd.in">info@apexahd.in</a>
    <a href="mailto:careers@apexahd.in">careers@apexahd.in</a>
    <a href="mailto:sales@apexahd.in">sales@apexahd.in</a>
    <a href="tel:+91 79 4000 1234">+91 79 4000 1234</a>
  </footer>
</body>
</html>
"""

SAMPLE_CAREERS_HTML = """
<html><body>
  <h1>Open Roles</h1>
  <ul>
    <li><a href="/apply/react-dev">Senior React Developer</a></li>
    <li><a href="/apply/python-intern">Python Django Internship</a></li>
    <li><a href="/apply/remote-qa">Remote QA Automation Engineer</a></li>
    <li><a href="/apply/fresher-node">Fresher Node.js Trainee</a></li>
  </ul>
</body></html>
"""


class ExtractorTests(TestCase):
    def test_bs4_extractors_and_unavailable_people_messages(self):
        pages = [
            {"url": "https://apexahd.in", "status": 200, "html": SAMPLE_HOME_HTML},
            {"url": "https://apexahd.in/careers", "status": 200, "html": SAMPLE_CAREERS_HTML},
        ]
        headers = {"Server": "nginx/1.24", "CF-Ray": "89abc-AMD"}

        techs, groups = detect_technologies(pages, headers)
        self.assertIn("React", techs)
        self.assertIn("Nginx", techs)
        self.assertIn("Cloudflare", techs)
        self.assertIn("React", groups["Frontend"])
        self.assertIn("Nginx", groups["Web Server"])

        profile = extract_company_profile(pages, "https://apexahd.in", "Apex Ahmedabad Tech")
        self.assertEqual(profile["founded_year"], "2016")
        self.assertIn("linkedin.com/company", profile["linkedin_url"])

        contacts = extract_contacts(pages, "apexahd.in")
        self.assertEqual(contacts["general_email"], "info@apexahd.in")
        self.assertEqual(contacts["hr_email"], "hr@apexahd.in")
        self.assertEqual(contacts["recruitment_email"], "careers@apexahd.in")
        self.assertEqual(contacts["sales_email"], "sales@apexahd.in")
        self.assertEqual(contacts["support_email"], "Not publicly available.")

        people = extract_key_people(pages)
        self.assertEqual(len(people), 8)
        by_role = {p["role_category"]: p for p in people}
        self.assertTrue(by_role["Founder"]["is_published"])
        self.assertEqual(by_role["Founder"]["name"], "Aarav Patel")
        self.assertFalse(by_role["Co-Founder"]["is_published"])
        self.assertEqual(
            by_role["Co-Founder"]["name"],
            "This company has not publicly published this information.",
        )
        self.assertFalse(by_role["CTO"]["is_published"])
        self.assertEqual(
            by_role["CTO"]["name"],
            "This company has not publicly published this information.",
        )

        jobs = extract_jobs(pages, "https://apexahd.in")
        categories = {j["category"] for j in jobs}
        self.assertIn("Open Position", categories)
        self.assertIn("Internship", categories)
        self.assertIn("Remote", categories)
        self.assertIn("Fresher", categories)

    def test_playwright_trigger_only_for_js_shell(self):
        spa_pages = [{"url": "https://spa.test", "status": 200, "html": '<html><body><div id="root"></div></body></html>'}]
        self.assertTrue(needs_js_rendering(spa_pages))
        static_pages = [{"url": "https://static.test", "status": 200, "html": SAMPLE_HOME_HTML}]
        self.assertFalse(needs_js_rendering(static_pages))


class ApiAndExportTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @patch("intelligence.scrapers.orchestrator.discover_missing_people_via_web_search")
    @patch("intelligence.scrapers.orchestrator.enrich_missing_people_with_apollo")
    @patch("intelligence.scrapers.orchestrator.gather_network_intelligence")
    @patch("intelligence.scrapers.orchestrator.crawl_with_scrapy")
    def test_full_research_api_and_exports(self, mock_crawl, mock_net, mock_apollo, mock_web_search):
        mock_web_search.return_value = {
            # Even if web search suggests Founder, website data MUST NOT be overwritten
            "Founder": {
                "role_category": "Founder",
                "name": "Web Override Attempt",
                "designation": "Founder",
                "email": "Not publicly available.",
                "phone": "Not publicly available.",
                "linkedin_url": "https://www.linkedin.com/in/web-override",
                "source_url": "https://www.linkedin.com/in/web-override",
                "source_provider": "Public Web Search (LinkedIn)",
                "confidence_score": 88,
                "is_published": True,
                "status_message": "Discovered via public LinkedIn result",
            },
            # Missing on website -> filled from Public Web Search
            "Talent Acquisition": {
                "role_category": "Talent Acquisition",
                "name": "Neha Patel",
                "designation": "Talent Acquisition Lead at Apex Ahmedabad Tech",
                "email": "Not publicly available.",
                "phone": "Not publicly available.",
                "linkedin_url": "https://in.linkedin.com/in/neha-patel-ta",
                "source_url": "https://in.linkedin.com/in/neha-patel-ta",
                "source_provider": "Public Web Search (LinkedIn)",
                "confidence_score": 89,
                "is_published": True,
                "status_message": "Discovered via public LinkedIn result",
            },
        }
        mock_apollo.return_value = {
            # Even if Apollo suggests Founder, website data MUST NOT be overwritten
            "Founder": {
                "role_category": "Founder",
                "name": "Apollo Override Attempt",
                "designation": "Founder",
                "email": "override@apexahd.in",
                "phone": "Not publicly available.",
                "linkedin_url": "https://www.linkedin.com/in/override",
                "source_url": "https://app.apollo.io/#/people/override",
                "source_provider": "Apollo",
                "confidence_score": 85,
                "is_published": True,
                "status_message": "Enriched via Apollo API fallback",
            },
            # Missing on website -> filled from Apollo
            "CTO": {
                "role_category": "CTO",
                "name": "Rohan Mehta",
                "designation": "Chief Technology Officer",
                "email": "rohan@apexahd.in",
                "phone": "Not publicly available.",
                "linkedin_url": "https://www.linkedin.com/in/rohan-mehta-cto",
                "source_url": "https://app.apollo.io/#/people/12345",
                "source_provider": "Apollo",
                "confidence_score": 90,
                "is_published": True,
                "status_message": "Enriched via Apollo API fallback",
            },
        }
        mock_crawl.return_value = {
            "pages": [
                {"url": "https://apexahd.in", "status": 200, "html": SAMPLE_HOME_HTML},
                {"url": "https://apexahd.in/careers", "status": 200, "html": SAMPLE_CAREERS_HTML},
            ],
            "headers": {"Server": "nginx/1.24", "CF-Ray": "89abc-AMD"},
            "final_url": "https://apexahd.in",
        }
        mock_net.return_value = {
            "domain": "apexahd.in",
            "ip_address": "104.21.10.20",
            "dns_info": {"A": ["104.21.10.20"], "AAAA": [], "MX": ["mx.apexahd.in"], "NS": ["ns1.cloudflare.com"], "TXT": [], "CNAME": []},
            "ssl_info": {"enabled": True, "protocol": "TLSv1.3", "cipher": "TLS_AES_256_GCM_SHA384", "issuer": "Let's Encrypt", "subject": "apexahd.in", "valid_from": "2026-01-01", "valid_until": "2027-01-01"},
            "domain_registration_year": "2016",
            "server_header": "nginx/1.24",
            "hosting_info": "Cloudflare Edge / Proxy",
        }

        res = self.client.post(
            "/api/company",
            data=json.dumps({"company_name": "Apex Ahmedabad Tech", "website": "https://apexahd.in"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        payload = res.json()
        cid = payload["id"]
        self.assertEqual(Company.objects.count(), 1)
        self.assertEqual(len(payload["key_people"]), 8)

        by_role = {p["role_category"]: p for p in payload["key_people"]}
        # Website Founder preserved over Web Search & Apollo
        self.assertEqual(by_role["Founder"]["name"], "Aarav Patel")
        self.assertEqual(by_role["Founder"]["source_provider"], "Company Website")
        # Missing Talent Acquisition filled via Public Web Search
        self.assertEqual(by_role["Talent Acquisition"]["name"], "Neha Patel")
        self.assertEqual(by_role["Talent Acquisition"]["source_provider"], "Public Web Search (LinkedIn)")
        # Missing CTO filled via Apollo fallback
        self.assertEqual(by_role["CTO"]["name"], "Rohan Mehta")
        self.assertEqual(by_role["CTO"]["source_provider"], "Apollo")
        # Recruiter card linked with published careers@apexahd.in contact email
        self.assertTrue(by_role["Recruiter"]["is_published"])
        self.assertEqual(by_role["Recruiter"]["email"], "careers@apexahd.in")
        # Missing from Website, Web Search & Apollo -> standard message
        self.assertFalse(by_role["Director"]["is_published"])
        self.assertEqual(
            by_role["Director"]["name"],
            "This company has not publicly published this information.",
        )

        # Verify all specialized API endpoints
        for endpoint in ("/api/technology", "/api/contacts", "/api/people", "/api/jobs", "/api/competitors"):
            r = self.client.get(f"{endpoint}?company_id={cid}")
            self.assertEqual(r.status_code, 200, f"Failed {endpoint}")

        hist = self.client.get("/api/history")
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(len(hist.json()), 1)

        # Verify CSV export
        csv_res = self.client.get(f"/api/export/csv?company_id={cid}")
        self.assertEqual(csv_res.status_code, 200)
        csv_text = csv_res.content.decode("utf-8")
        self.assertIn("Company Information", csv_text)
        self.assertIn("Founder Details", csv_text)
        self.assertIn("CEO Details", csv_text)
        self.assertIn("HR Details", csv_text)
        self.assertIn("Technology Stack", csv_text)

        # Verify Excel (.xlsx) export
        xlsx_res = self.client.get(f"/api/export/excel?company_id={cid}")
        self.assertEqual(xlsx_res.status_code, 200)
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_res.content))
        self.assertIn("Key People", wb.sheetnames)
        self.assertIn("Technology Stack", wb.sheetnames)

        # Verify PDF export
        pdf_res = self.client.get(f"/api/export/pdf?company_id={cid}")
        self.assertEqual(pdf_res.status_code, 200)
        self.assertTrue(pdf_res.content.startswith(b"%PDF"))
