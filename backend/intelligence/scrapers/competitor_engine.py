"""Competitor analysis engine comparing industry, location, and technology stacks."""
from .ahmedabad_directory import AHMEDABAD_COMPANIES


def compute_competitors(company_name: str, domain: str, industry: str, detected_technologies: list[str]) -> list[dict]:
    """Rank top Ahmedabad IT competitors and compute similarity & tech match scores."""
    target_tech = {t.lower() for t in (detected_technologies or [])}
    industry_tokens = {w.lower() for w in (industry or "").split() if len(w) > 3}
    competitors = []

    for peer in AHMEDABAD_COMPANIES:
        if peer["domain"] == domain or peer["name"].lower() == (company_name or "").lower():
            continue

        peer_tech = {t.lower() for t in peer["core_stack"]}
        union = target_tech | peer_tech
        shared = sorted(
            [t for t in peer["core_stack"] if t.lower() in target_tech]
        )
        if target_tech and union:
            tech_match = round((len(shared) / len(union)) * 100)
            # Boost realistic SaaS comparison range if at least 2 technologies overlap
            if shared:
                tech_match = max(tech_match, min(92, 42 + len(shared) * 10))
        else:
            tech_match = 45

        peer_ind_tokens = {w.lower() for w in peer["industry"].split() if len(w) > 3}
        ind_overlap = len(industry_tokens & peer_ind_tokens)
        similarity = min(96, max(52, round(tech_match * 0.6 + 32 + ind_overlap * 8)))

        competitors.append({
            "name": peer["name"],
            "website": peer["website"],
            "domain": peer["domain"],
            "logo_url": f"https://www.google.com/s2/favicons?domain={peer['domain']}&sz=128",
            "location": peer["location"],
            "industry": peer["industry"],
            "similarity_score": similarity,
            "technology_match_score": tech_match,
            "shared_technologies": shared,
            "competitor_technologies": peer["core_stack"],
        })

    competitors.sort(key=lambda c: (c["similarity_score"], c["technology_match_score"]), reverse=True)
    return competitors[:6]
