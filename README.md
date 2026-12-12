# IIUM Course Planner (Sem 2 2026/2027)
Static site (index.html) + schedule.json that is refreshed every 6 hours by GitHub Actions (scrape.py).
1. Upload all files (including the .github folder) to a public repo.
2. Settings > Pages > Branch: main, folder: / (root).
3. Actions tab > "Update schedule" > Run workflow. Check the log for the paging message.
Run locally: pip install -r requirements.txt && python scrape.py
