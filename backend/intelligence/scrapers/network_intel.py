"""Live DNS, SSL, IP, Hosting, Server Header, and WHOIS/RDAP domain intelligence."""
import socket
import ssl
from urllib.parse import urlparse
import dns.resolver
import requests

try:
    import whois
except Exception:
    whois = None


HOSTING_SIGNATURES = [
    ("cloudflare", "Cloudflare, Inc."),
    ("amazonaws", "Amazon Web Services (AWS)"),
    ("aws", "Amazon Web Services (AWS)"),
    ("cloudfront", "Amazon CloudFront / AWS"),
    ("googleusercontent", "Google Cloud Platform (GCP)"),
    ("google", "Google Cloud Platform (GCP)"),
    ("azure", "Microsoft Azure"),
    ("vercel", "Vercel Edge Network"),
    ("netlify", "Netlify Edge"),
    ("digitalocean", "DigitalOcean"),
    ("hostinger", "Hostinger International"),
    ("godaddy", "GoDaddy / Secureserver"),
    ("secureserver", "GoDaddy Hosting"),
    ("domaincontrol", "GoDaddy DNS"),
    ("bluehost", "Bluehost"),
    ("siteground", "SiteGround"),
    ("wpengine", "WP Engine"),
    ("akamai", "Akamai Technologies"),
    ("fastly", "Fastly CDN"),
    ("linode", "Akamai / Linode"),
    ("hetzner", "Hetzner Online"),
    ("ovh", "OVHcloud"),
]


def extract_domain(url: str) -> str:
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = (parsed.netloc or parsed.path).split(":")[0].lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def gather_dns_records(domain: str) -> dict:
    resolver = dns.resolver.Resolver()
    resolver.timeout = 4.0
    resolver.lifetime = 6.0

    records = {"A": [], "AAAA": [], "MX": [], "NS": [], "TXT": [], "CNAME": []}
    for rtype in records:
        try:
            answers = resolver.resolve(domain, rtype)
            values = []
            for rdata in answers:
                val = str(rdata).strip().strip('"')
                if rtype == "MX":
                    val = str(rdata.exchange).rstrip(".")
                elif rtype in ("NS", "CNAME"):
                    val = str(rdata.target).rstrip(".")
                values.append(val)
            records[rtype] = values[:8]
        except Exception:
            records[rtype] = []
    return records


def gather_ssl_info(domain: str) -> dict:
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((domain, 443), timeout=6) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                cipher = ssock.cipher()
                issuer_parts = dict(x[0] for x in cert.get("issuer", []))
                subject_parts = dict(x[0] for x in cert.get("subject", []))
                return {
                    "enabled": True,
                    "protocol": ssock.version() or "TLS",
                    "cipher": cipher[0] if cipher else "Unknown",
                    "issuer": issuer_parts.get("organizationName")
                    or issuer_parts.get("commonName")
                    or "Verified CA",
                    "subject": subject_parts.get("commonName") or domain,
                    "valid_from": cert.get("notBefore", "Not publicly available."),
                    "valid_until": cert.get("notAfter", "Not publicly available."),
                }
    except Exception as exc:
        return {
            "enabled": False,
            "protocol": "Unavailable",
            "cipher": "Not publicly available.",
            "issuer": "Not publicly available.",
            "subject": domain,
            "valid_from": "Not publicly available.",
            "valid_until": "Not publicly available.",
            "note": str(exc)[:140],
        }


def gather_registration_year(domain: str) -> str:
    # Attempt python-whois first
    if whois is not None:
        try:
            data = whois.whois(domain)
            creation = data.creation_date
            if isinstance(creation, list) and creation:
                creation = creation[0]
            if hasattr(creation, "year"):
                return str(creation.year)
            if isinstance(creation, str) and len(creation) >= 4:
                for token in creation.replace("-", " ").split():
                    if token.isdigit() and len(token) == 4 and 1985 <= int(token) <= 2030:
                        return token
        except Exception:
            pass

    # RDAP public HTTP fallback
    try:
        resp = requests.get(f"https://rdap.org/domain/{domain}", timeout=6)
        if resp.status_code == 200:
            payload = resp.json()
            for ev in payload.get("events", []):
                if ev.get("eventAction") in ("registration", "created"):
                    date_str = ev.get("eventDate", "")
                    if len(date_str) >= 4 and date_str[:4].isdigit():
                        return date_str[:4]
    except Exception:
        pass

    return "Not publicly available."


def infer_hosting_provider(ip_address: str, dns_info: dict, headers: dict) -> str:
    blobs = [
        headers.get("Server", ""),
        headers.get("Via", ""),
        headers.get("X-Powered-By", ""),
        headers.get("CF-Ray", ""),
        headers.get("X-Vercel-Id", ""),
        headers.get("X-NF-Request-Id", ""),
        " ".join(dns_info.get("NS", [])),
        " ".join(dns_info.get("CNAME", [])),
        " ".join(dns_info.get("MX", [])),
        " ".join(dns_info.get("TXT", [])),
    ]
    if ip_address and ip_address != "Not publicly available.":
        try:
            rdns = socket.gethostbyaddr(ip_address)[0]
            blobs.append(rdns)
        except Exception:
            pass

    joined = " ".join(blobs).lower()
    if headers.get("CF-Ray") or "cloudflare" in joined:
        return "Cloudflare Edge / Proxy"
    if headers.get("X-Vercel-Id"):
        return "Vercel Cloud"
    if headers.get("X-NF-Request-Id"):
        return "Netlify Cloud"

    for sig, label in HOSTING_SIGNATURES:
        if sig in joined:
            return label

    ns_list = dns_info.get("NS", [])
    if ns_list:
        return f"DNS Managed ({ns_list[0]})"
    return "Not publicly available."


def gather_network_intelligence(url: str, response_headers: dict | None = None) -> dict:
    """Collect IP, DNS, SSL, Hosting, Server Header, and Domain Registration Year."""
    headers = {k: str(v) for k, v in (response_headers or {}).items()}
    domain = extract_domain(url)

    ip_address = "Not publicly available."
    try:
        ip_address = socket.gethostbyname(domain)
    except Exception:
        try:
            ip_address = socket.gethostbyname(f"www.{domain}")
        except Exception:
            pass

    dns_info = gather_dns_records(domain)
    if not dns_info["A"] and ip_address != "Not publicly available.":
        dns_info["A"] = [ip_address]

    ssl_info = gather_ssl_info(domain)
    reg_year = gather_registration_year(domain)
    server_header = headers.get("Server") or headers.get("server") or "Not publicly available."
    hosting_info = infer_hosting_provider(ip_address, dns_info, headers)

    return {
        "domain": domain,
        "ip_address": ip_address,
        "dns_info": dns_info,
        "ssl_info": ssl_info,
        "domain_registration_year": reg_year,
        "server_header": server_header,
        "hosting_info": hosting_info,
    }
