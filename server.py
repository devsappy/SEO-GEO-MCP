"""SEO + GEO proposal MCP server.

Exposes three tools over stdio:
  - audit_site(url): structured GEO + SEO audit JSON
  - generate_proposal(...): markdown proposal at the chosen tier
  - export_pdf(markdown_text, output_path): client-ready PDF
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from seo_geo.auditor import audit_site as _audit
from seo_geo.pdf import render_pdf
from seo_geo.proposal import build_proposal

mcp = FastMCP("seo-geo-proposal")


@mcp.tool()
async def audit_site(url: str) -> dict:
    """Audit a URL for SEO + GEO signals.

    Returns structured data covering:
      - AI crawler access (GPTBot, ClaudeBot, PerplexityBot, Google-Extended, ...)
      - /llms.txt presence and shape
      - JSON-LD schema markup (count, types, sameAs/author/publisher hints)
      - E-E-A-T signals (author byline, dates, outbound citations)
      - Technical SEO basics (canonical, viewport, h1, title/description length)
      - 0-100 scores per pillar plus a composite

    Use this output to write findings + recommendations, then call generate_proposal.
    """
    return await _audit(url)


@mcp.tool()
def generate_proposal(
    client_name: str,
    site_url: str,
    findings: list[str],
    recommendations: list[str],
    tier: str = "standard",
) -> str:
    """Build a markdown proposal for an SEO + GEO engagement.

    Args:
        client_name: Prospect or company name.
        site_url: The audited URL.
        findings: Bullet-style issue findings derived from the audit.
        recommendations: Numbered action items the engagement will deliver.
        tier: 'basic' ($97/mo), 'standard' ($497/mo), or 'premium' ($1997/mo).

    Returns a complete markdown proposal ready to send or pass to export_pdf.
    """
    return build_proposal(client_name, site_url, findings, recommendations, tier)


@mcp.tool()
def export_pdf(markdown_text: str, output_path: str) -> str:
    """Render a markdown proposal to a client-ready PDF.

    Args:
        markdown_text: Full proposal in markdown.
        output_path: Absolute file path where the PDF should be written.

    Returns the absolute path of the saved PDF.
    """
    return render_pdf(markdown_text, output_path)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
