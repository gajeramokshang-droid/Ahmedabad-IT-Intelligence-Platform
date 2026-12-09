"""Scrapy crawler runner executed in an isolated process to avoid Twisted reactor restart issues."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


SPIDER_SCRIPT = r'''
import json
import sys
from urllib.parse import urljoin, urlparse
import scrapy
from scrapy.crawler import CrawlerProcess


class CompanyIntelligenceSpider(scrapy.Spider):
    name = "company_intelligence"
    custom_settings = {
        "LOG_ENABLED": False,
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_TIMEOUT": 12,
        "RETRY_TIMES": 1,
        "CONCURRENT_REQUESTS": 6,
        "DEPTH_LIMIT": 1,
        "USER_AGENT": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
    }

    TARGET_HINTS = (
        "about", "team", "leadership", "founder", "management", "people",
        "contact", "career", "careers", "jobs", "hiring", "join-us", "company"
    )

    def __init__(self, start_url="", output_file="", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.start_urls = [start_url]
        self.output_file = output_file
        parsed = urlparse(start_url)
        self.allowed_domain = parsed.netloc.lower().replace("www.", "")
        self.results = {"pages": [], "headers": {}, "final_url": start_url}
        self.visited = set()

    def parse(self, response):
        url = response.url
        if url in self.visited or len(self.results["pages"]) >= 8:
            return
        self.visited.add(url)

        if not self.results["headers"]:
            self.results["final_url"] = url
            self.results["headers"] = {
                k.decode("utf-8", "ignore"): b",".join(v).decode("utf-8", "ignore")
                for k, v in response.headers.items()
            }

        self.results["pages"].append({
            "url": url,
            "status": response.status,
            "html": response.text[:350000],
        })

        # On homepage, queue priority internal subpages (about, team, contact, careers)
        if len(self.results["pages"]) == 1:
            candidate_urls = []
            for href in response.css("a::attr(href)").getall():
                abs_url = urljoin(url, href.strip())
                p = urlparse(abs_url)
                host = p.netloc.lower().replace("www.", "")
                if self.allowed_domain not in host:
                    continue
                low = abs_url.lower()
                if any(h in low for h in self.TARGET_HINTS) and abs_url not in self.visited:
                    if abs_url not in candidate_urls:
                        candidate_urls.append(abs_url)

            # Also probe standard paths if not linked explicitly
            base = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            for path in ("/about", "/about-us", "/team", "/contact", "/contact-us", "/careers", "/jobs"):
                probe = base + path
                if probe not in candidate_urls and probe not in self.visited:
                    candidate_urls.append(probe)

            for next_url in candidate_urls[:7]:
                yield scrapy.Request(next_url, callback=self.parse, errback=self.handle_err, dont_filter=True)

    def handle_err(self, failure):
        pass

    def closed(self, reason):
        with open(self.output_file, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False)


if __name__ == "__main__":
    start_url = sys.argv[1]
    output_file = sys.argv[2]
    process = CrawlerProcess()
    process.crawl(CompanyIntelligenceSpider, start_url=start_url, output_file=output_file)
    process.start()
'''


def _requests_fallback_crawl(start_url: str) -> dict:
    """Lightweight HTTP fallback if Scrapy subprocess fails or times out."""
    session = requests.Session()
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
    })
    pages = []
    headers = {}
    final_url = start_url

    try:
        resp = session.get(start_url, timeout=10, allow_redirects=True)
        final_url = resp.url
        headers = dict(resp.headers)
        pages.append({"url": resp.url, "status": resp.status_code, "html": resp.text[:350000]})

        soup = BeautifulSoup(resp.text, "lxml")
        domain = urlparse(resp.url).netloc.lower().replace("www.", "")
        targets = []
        for a in soup.find_all("a", href=True):
            abs_url = urljoin(resp.url, a["href"].strip())
            if domain in abs_url.lower() and any(
                k in abs_url.lower() for k in ("about", "team", "leadership", "contact", "career", "jobs")
            ):
                if abs_url not in targets and abs_url != resp.url:
                    targets.append(abs_url)

        for sub_url in targets[:5]:
            try:
                sub_resp = session.get(sub_url, timeout=6, allow_redirects=True)
                if sub_resp.status_code < 400:
                    pages.append({"url": sub_resp.url, "status": sub_resp.status_code, "html": sub_resp.text[:250000]})
            except Exception:
                continue
    except Exception:
        pass

    return {"pages": pages, "headers": headers, "final_url": final_url}


def crawl_with_scrapy(start_url: str) -> dict:
    """Crawl company site using Scrapy in a clean subprocess, falling back to requests if needed."""
    with tempfile.TemporaryDirectory() as tmpdir:
        script_path = Path(tmpdir) / "run_spider.py"
        out_path = Path(tmpdir) / "output.json"
        script_path.write_text(SPIDER_SCRIPT, encoding="utf-8")

        try:
            proc = subprocess.run(
                [sys.executable, str(script_path), start_url, str(out_path)],
                capture_output=True,
                text=True,
                timeout=35,
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
            if proc.returncode == 0 and out_path.exists():
                data = json.loads(out_path.read_text(encoding="utf-8"))
                if data.get("pages"):
                    return data
        except Exception:
            pass

    return _requests_fallback_crawl(start_url)
