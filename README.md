# ExportIQ — International Buyer Discovery & Lead Management

A Flask + SQLite assessment prototype based on the video workflow: discover overseas B2B prospects, organise buyer records, score profile completeness, and manage outreach drafts.

## Run on Windows
1. Install Python 3.10+.
2. Extract this ZIP and open PowerShell in the `ExportIQ` folder.
3. Run:
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```
4. Open http://127.0.0.1:5000

## Included
Overview, buyer CRUD, search and filters, manual lead capture, duplicate detection, transparent rule-based qualification, email template builder, outreach status tracker, analytics, activity log, CSV import/export, light/dark theme.

## Important limitations
Sample records are fictional, labelled DEMO and use reserved `.example` domains. The qualification score is a heuristic, not an AI model or proof of buyer legitimacy. Email validity is not externally verified. This prototype does not scrape Google/LinkedIn, connect to Gemini, or send email. Use verified business data and comply with privacy, platform and anti-spam rules.
