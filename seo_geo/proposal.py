"""Markdown proposal generator with three pricing tiers."""
from __future__ import annotations

from datetime import datetime

TIERS: dict = {
    "basic": {
        "name": "GEO Starter",
        "price": 97,
        "deliverables": [
            "Monthly GEO audit + delta report",
            "AI crawler access optimization (robots.txt + meta tags)",
            "Basic llms.txt setup",
            "Schema markup for homepage (Organization + WebSite)",
            "Email support, 48h response",
        ],
        "ideal_for": "Solo founders and small businesses validating AI search visibility",
    },
    "standard": {
        "name": "GEO Growth",
        "price": 497,
        "deliverables": [
            "Everything in GEO Starter",
            "Bi-weekly audits + competitor benchmarking",
            "Full schema deployment (Organization, Article, FAQ, Product, Person)",
            "Citability rewrites — up to 10 pages per month",
            "Brand mention monitoring across AI-cited sources",
            "Platform-specific optimization (ChatGPT, Perplexity, Gemini, AI Overviews)",
            "Slack support, same-day response",
        ],
        "ideal_for": "Growing brands actively competing for AI search citations",
    },
    "premium": {
        "name": "GEO Authority",
        "price": 1997,
        "deliverables": [
            "Everything in GEO Growth",
            "Weekly audits + on-call strategy",
            "Unlimited citability rewrites",
            "Custom llms.txt with semantic taxonomy + nested topic clusters",
            "Authority backlink + brand mention campaigns",
            "Quarterly E-E-A-T audit with author profile build-out",
            "Direct AI platform liaison (data feed submissions, partner pitches)",
            "Dedicated strategist + monthly strategy call",
        ],
        "ideal_for": "Established brands treating AI search as a primary acquisition channel",
    },
}


def build_proposal(
    client_name: str,
    site_url: str,
    findings: list[str],
    recommendations: list[str],
    tier: str = "standard",
) -> str:
    """Generate a complete markdown proposal."""
    tier_key = (tier or "standard").lower().strip()
    if tier_key not in TIERS:
        tier_key = "standard"
    selected = TIERS[tier_key]

    today = datetime.now().strftime("%B %d, %Y")
    findings_md = (
        "\n".join(f"- {f}" for f in findings) if findings else "- _No findings provided_"
    )
    recs_md = (
        "\n".join(f"{i}. {r}" for i, r in enumerate(recommendations, 1))
        if recommendations
        else "1. _No recommendations provided_"
    )
    deliverables_md = "\n".join(f"- {d}" for d in selected["deliverables"])
    other_tiers = "\n\n".join(
        _render_tier(k, t) for k, t in TIERS.items() if k != tier_key
    )

    return f"""# SEO + GEO Engagement Proposal

**Prepared for:** {client_name}
**Site:** {site_url}
**Date:** {today}

---

## Executive Summary

{client_name} is operating in a search landscape where AI-generated answers — from ChatGPT, Claude, Perplexity, Gemini, and Google AI Overviews — increasingly intercept the queries that used to land on classic search results. This proposal outlines a path to make {client_name} **citable, retrievable, and recommended** by those systems while strengthening the foundational SEO that still drives discovery.

## Audit Findings

{findings_md}

## Recommended Actions

{recs_md}

---

## Recommended Engagement: {selected['name']} — ${selected['price']}/month

**Ideal for:** {selected['ideal_for']}

**What's included:**

{deliverables_md}

---

## Other Tiers

{other_tiers}

---

## Timeline

| Week | Milestone |
|------|-----------|
| 1 | Kickoff, full GEO audit, AI crawler unlock |
| 2 | Schema deployment + llms.txt rollout |
| 3 | Citability rewrites on top traffic pages |
| 4 | First delta report + strategy review |
| Ongoing | Monitor, iterate, expand to long-tail pages |

## Terms

- Month-to-month, cancel anytime with 30 days notice
- Setup begins within 5 business days of agreement
- All deliverables tracked in a shared monthly report
- Custom scope available on request

## Next Steps

1. Reply to confirm tier selection
2. We send onboarding form + invoice
3. Kickoff call within 48 hours of payment

---

*Proposal valid for 14 days from {today}.*
"""


def _render_tier(key: str, tier: dict) -> str:
    deliverables = "\n".join(f"- {d}" for d in tier["deliverables"])
    return f"""### {tier['name']} — ${tier['price']}/month
{tier['ideal_for']}

{deliverables}"""
