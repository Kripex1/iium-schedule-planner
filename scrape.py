"""Fetches IIUM course schedules and writes schedule.json for the planner."""
from pathlib import Path
from collections import Counter
import re, json, datetime, requests
from bs4 import BeautifulSoup

BASE = "https://myapps.iium.edu.my/StudentOnline/schedule1.php"
FACS = ["ENGIN", "KICT", "ECONS", "CFL", "CCC", "AHAS", "LAWS", "KAED", "EDUC"]
SEM, SES = "2", "2026/2027"
DMAP = {"M": 0, "MON": 0, "T": 1, "TUE": 1, "W": 2, "WED": 2, "TH": 3, "THU": 3, "THUR": 3,
        "F": 4, "FRI": 4, "S": 5, "SAT": 5}
CODE_ONLY = re.compile(r"^[A-Z]{3,4}\s?\d{4}[A-Z]?$")
CODE = re.compile(r"^[A-Z]{3,4}\s?\d{4}[A-Z]?\b")
HEAD = re.compile(r"^([A-Z]{3,4})\s?(\d{4}[A-Z]?)\s+(\S+)\s+(.*?)\s+(\d*\.\d+|\d+)$")
TIME = re.compile(r"^(\d{1,2})(?:[:.](\d{2}))?\s*(AM|PM)?\s*-\s*(\d{1,2})(?:[:.](\d{2}))?\s*(AM|PM)$")

def days_of(t):
    """'M-W' -> [0, 2], 'T-TH' -> [1, 3], 'MON' -> [0]; None if not a day cell."""
    parts = t.upper().replace(" ", "").split("-")
    if all(p in DMAP for p in parts) and parts != [""]:
        return sorted({DMAP[p] for p in parts})
    if t.upper().replace(" ", "") in ("SUN", "SU"):
        return []
    return None

def parse_time(t):
    m = TIME.match(t.upper().strip())
    if not m:
        return None
    h1, m1, a1, h2, m2, a2 = m.groups()
    h1, h2, m1, m2 = int(h1), int(h2), int(m1 or 0), int(m2 or 0)
    if a2 == "AM":
        e = (12 if h2 == 12 else h2) * 60 + m2   # IIUM writes '9 - 12 AM' for 9am-noon
        s = (12 if h1 == 12 else h1) * 60 + m1
    else:
        e = (h2 % 12 + 12) * 60 + m2
        s = ((h1 % 12) + 12) * 60 + m1 if a1 != "AM" else h1 * 60 + m1
        if s >= e:
            s = (12 if h1 == 12 else h1) * 60 + m1
    return (s, e) if s < e else None

def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    nodes = [" ".join(x.split()) for x in soup.find_all(string=True)]
    nodes = [n for n in nodes if n]
    isday = lambda n: days_of(n) is not None
    out, cur, i = [], None, 0
    while i < len(nodes):
        n = nodes[i]
        if CODE_ONLY.match(n) and i + 3 < len(nodes) and re.fullmatch(r"\d*\.?\d+", nodes[i + 3]) \
                and not isday(nodes[i + 1]):
            # normal layout: code | sect | title | credit, each in its own cell
            cur = {"code": n.replace("  ", " "), "sec": nodes[i + 1], "name": nodes[i + 2],
                   "cr": float(nodes[i + 3]), "venue": "", "lecturer": "", "slots": []}
            if " " not in cur["code"]:
                cur["code"] = cur["code"][:-4] + " " + cur["code"][-4:]
            out.append(cur)
            i += 4
        elif CODE.match(n):
            buf = [n]
            i += 1
            while i < len(nodes) and not isday(nodes[i]) and not CODE.match(nodes[i]):
                buf.append(nodes[i])
                i += 1
            m = HEAD.match(" ".join(buf))
            if m:
                cur = {"code": f"{m[1]} {m[2]}", "sec": m[3], "name": m[4], "cr": float(m[5]),
                       "venue": "", "lecturer": "", "slots": []}
                out.append(cur)
            else:
                cur = None
        elif cur is not None and isday(n):
            j = i + 1
            while j < len(nodes) and not isday(nodes[j]) and not CODE.match(nodes[j]):
                j += 1
            f = nodes[i + 1:j]
            tt = parse_time(f[0]) if f else None
            if tt:
                for d in days_of(n):
                    sl = {"d": d, "s": tt[0], "e": tt[1]}
                    if sl not in cur["slots"]:
                        cur["slots"].append(sl)
            if len(f) > 1 and f[1] != "-" and f[1] not in cur["venue"]:
                cur["venue"] = (cur["venue"] + ", " + f[1]).strip(", ")
            lec = ", ".join(x for x in f[2:] if x != "-")
            if lec and lec not in cur["lecturer"]:
                cur["lecturer"] = (cur["lecturer"] + ", " + lec).strip(", ")
            i = j
        else:
            i += 1
    return out

def get(fac, pages, extra=None):
    p = {"action": "view", "view": "50", "kuly": fac, "tot_pages": pages,
         "ctype": "<", "sem": SEM, "ses": SES}
    p.update(extra or {})
    r = requests.get(BASE, params=p, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    r.raise_for_status()
    return r.text

def faculty(fac):
    """Page k is view=50*k. Keep going until a page is empty or repeats."""
    rows, seen = [], set()
    for k in range(1, 61):
        try:
            page = parse(get(fac, 99, {"view": 50 * k}))
        except Exception as ex:
            raise RuntimeError(f"{fac} page {k} failed") from ex
        key = (page[0]["code"], page[0]["sec"]) if page else None
        if not page or key in seen:
            break
        seen.add(key)
        print(f"{fac} page {k}: {len(page)} sections")
        rows += page
    if not rows:
        print(f"WARNING {fac}: nothing found (wrong code or needs login)")
    for r in rows:
        r["fac"] = fac
    return rows

def main():
    merged = {}
    for fac in FACS:
        for r in faculty(fac):
            k = (r["code"], r["sec"])
            if k in merged:
                have = {(s["d"], s["s"], s["e"]) for s in merged[k]["slots"]}
                merged[k]["slots"] += [s for s in r["slots"] if (s["d"], s["s"], s["e"]) not in have]
            else:
                merged[k] = r
        print(fac, "total so far:", len(merged))
    courses = sorted(merged.values(), key=lambda c: (c["code"], c["sec"].zfill(4)))
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).strftime("%d %b %Y")
    target = Path("schedule.json")
    counts = Counter(c["fac"] for c in courses)
    previous = Counter()
    if target.exists():
        old = json.loads(target.read_text(encoding="utf-8"))
        previous = Counter(c["fac"] for c in old["courses"])
    # Stop on unusually large drops, including silent pagination failures.
    if not courses or any(counts[k] < n * 0.85 for k, n in previous.items()):
        raise RuntimeError(f"Suspicious faculty counts: {counts}. Keeping previous catalogue.")
    missing = sorted(set(FACS) - counts.keys())
    temp = target.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump({"missing": missing, "updated": today, "courses": courses}, f, ensure_ascii=False, separators=(",", ":"))
    temp.replace(target)
    print("saved", len(courses), "sections")

if __name__ == "__main__":
    main()
