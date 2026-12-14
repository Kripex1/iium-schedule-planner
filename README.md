# IIUM Course Planner · Semester 2, 2026/2027

An unofficial timetable planner for IIUM students. Check final times and registration availability with IIUM.

## Build a timetable

1. Search by course code, title or lecturer. Add one section of each subject, even if the initial choices clash.
2. Set days off under **Filters & sort**. Open **Generate a timetable** and choose your earliest start, break window and daily meeting limit.
3. Rank by fewer days on campus or shorter gaps. Expand an option to review every meeting before applying it to the active plan.

The generator checks up to 50,000 section choices and returns up to five results. It excludes sections without fixed times. Large searches may be incomplete. Plans are saved in the current browser. Recheck saved plans against the official timetable after updates.

## Development

Serve the repository with `python -m http.server 8000` and visit http://localhost:8000.
Run `python -m pip install -r requirements.txt`, then `python -m unittest test_scrape` and `node test_generator.js`.

GitHub Pages serves the root of main. The Update schedule workflow runs every six hours. To refresh locally run `python scrape.py`. A network error, empty catalogue or faculty count drop above 15% stops publication. Investigate the source and pagination before accepting large changes, especially at semester rollover. Counts cannot detect every missing record.
