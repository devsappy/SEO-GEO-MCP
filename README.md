# SEO + GEO Proposal MCP Server

A Model Context Protocol server that audits a website for SEO and GEO (Generative Engine Optimization) signals and generates a client-ready proposal as Markdown or PDF.

## Tools

Three tools, exposed over stdio:

| Tool | Purpose |
|------|---------|
| `audit_site(url)` | Fetches the page, robots.txt, /llms.txt, sitemap; analyzes JSON-LD schema, E-E-A-T signals, headings, AI crawler access, and returns structured JSON with composite 0-100 scores. |
| `generate_proposal(client_name, site_url, findings, recommendations, tier)` | Builds a markdown proposal at `basic` ($97/mo), `standard` ($497/mo), or `premium` ($1997/mo). |
| `export_pdf(markdown_text, output_path)` | Renders the proposal to a polished PDF via reportlab. |

The server returns *data*. Your calling LLM (Claude Desktop, Claude Code) interprets findings and writes the narrative — so no API key lives inside the server.

## Install

```powershell
cd "C:\Users\ajaym\OneDrive\Creative Cloud Files\Desktop\SEO_GEO MCP"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Smoke test

```powershell
python server.py
```

The process speaks MCP over stdio — it stays silent until a client connects. Press `Ctrl+C` to exit.

## Connect to Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "seo-geo-proposal": {
      "command": "C:\\Users\\ajaym\\OneDrive\\Creative Cloud Files\\Desktop\\SEO_GEO MCP\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\ajaym\\OneDrive\\Creative Cloud Files\\Desktop\\SEO_GEO MCP\\server.py"]
    }
  }
}
```

Restart Claude Desktop. Then ask:

> Audit example.com and write me a standard-tier proposal for Acme Co. Save the PDF to `C:\Users\ajaym\Desktop\acme-proposal.pdf`.

## Connect to Claude Code

```powershell
claude mcp add seo-geo-proposal -- "C:\Users\ajaym\OneDrive\Creative Cloud Files\Desktop\SEO_GEO MCP\.venv\Scripts\python.exe" "C:\Users\ajaym\OneDrive\Creative Cloud Files\Desktop\SEO_GEO MCP\server.py"
```

## Pricing tiers

Edit `seo_geo/proposal.py` (`TIERS` dict) to change copy or pricing.

| Tier key | Price | Name | Ideal for |
|----------|-------|------|-----------|
| `basic` | $97/mo | GEO Starter | Solo founders validating AI search visibility |
| `standard` | $497/mo | GEO Growth | Brands actively competing for AI citations |
| `premium` | $1997/mo | GEO Authority | Established brands treating AI search as primary acquisition |

## Files

```
SEO_GEO MCP/
├── server.py               # FastMCP entry point — 3 tools
├── seo_geo/
│   ├── __init__.py
│   ├── auditor.py          # site audit logic, AI crawler detection, scoring
│   ├── proposal.py         # markdown templates + tier definitions
│   └── pdf.py              # reportlab markdown→PDF renderer
├── requirements.txt
├── README.md
└── .gitignore
```

## Workflow in Claude

1. **Ask Claude to audit a URL.** It calls `audit_site` → gets structured JSON with scores.
2. **Claude interprets the data** — writes findings + recommendations from the audit signals.
3. **Claude calls `generate_proposal`** with the chosen tier, getting back markdown.
4. **Claude calls `export_pdf`** with an output path. PDF lands on disk, ready to send.
