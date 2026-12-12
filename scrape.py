"""Fetches IIUM course schedules and writes schedule.json for the planner."""
import re, json, datetime, requests
from bs4 import BeautifulSoup

BASE = "https://myapps.iium.edu.my/StudentOnline/schedule1.php"
FACS = [("ENGIN", 12), ("KICT", 5), ("ECONS", 7), ("CFL", 12), ("CCC", 1), ("AHAS", 14)]
SEM, SES = "2", "2026/2027"
DAYS = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "THUR": 3, "FRI": 4, "SAT": 5}
CODE = re.compile(r"^[A-Z]{3,4}\s?\d{4}[A-Z]?\b")
DAY = re.compile(r"^(MON|TUE|WED|THUR|THU|FRI|SAT|SUN)$")
HEAD = re.compile(r"^([A-Z]{3,4})\s?(\d{4}[A-Z]?)\s+(\S+)\s+(.*?)\s+(\d*\.\d+|\d+)$")
TIME = re.compile(r"^(\d{1,2})(?:[:.](\d{2}))?\s*(AM|PM)?\s*-\s*(\d{1,2})(?:[:.](\d{2}))?\s*(AM|PM)$")

def to24(h, m, ap):
    return (int(h) % 12 + (12 if ap == "PM" else 0)) * 60 + int(m or 0)

def parse_time(t):
    m = TIME.match(t.upper().strip())
    if not m:
        return None
    h1, m1, a1, h2, m2, a2 = m.groups()
    e = to24(h2, m2, a2)
    s = to24(h1, m1, a1 or a2)
    if not a1 and s >= e:
        s = to24(h1, m1, "AM" if a2 == "PM" else "PM")
    return (s, e) if s < e else None

def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    nodes = [" ".join(s.split()) for s in soup.find_all(string=True)]
    nodes = [n for n in nodes if n]
    out, cur, i = [], None, 0
    while i < len(nodes):
        n = nodes[i]
        if CODE.match(n):
            buf = [n]
            i += 1
            while i < len(nodes) and not DAY.match(nodes[i]) and not CODE.match(nodes[i]):
                buf.append(nodes[i])
                i += 1
            m = HEAD.match(" ".join(buf))
            if m:
                cur = {"code": f"{m[1]} {m[2]}", "sec": m[3], "name": m[4], "cr": float(m[5]),
                       "venue": "", "lecturer": "", "slots": []}
                out.append(cur)
            else:
                cur = None
        elif DAY.match(n) and cur is not None:
            j = i + 1
            while j < len(nodes) and not DAY.match(nodes[j]) and not CODE.match(nodes[j]):
                j += 1
            f = nodes[i + 1:j]
            tt = parse_time(f[0]) if f else None
            if tt and n in DAYS:
                cur["slots"].append({"d": DAYS[n], "s": tt[0], "e": tt[1]})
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

CANDIDATES = [("page", 1), ("pg", 1), ("pageno", 1), ("pagenum", 1), ("p", 1), ("start", 50), ("offset", 50)]

def faculty(fac, n):
    base = parse(get(fac, n))
    rows = list(base)
    if n > 1 and base:
        first = (base[0]["code"], base[0]["sec"])
        for key, step in CANDIDATES:
            try:
                test = parse(get(fac, n, {key: 2 * step if step == 1 else step}))
            except Exception:
                continue
            if test and (test[0]["code"], test[0]["sec"]) != first:
                for k in range(0, n + 1):
                    try:
                        rows += parse(get(fac, n, {key: k * step}))
                    except Exception:
                        pass
                print(f"{fac}: paging parameter '{key}' works")
                break
        else:
            print(f"WARNING {fac}: could not find the paging parameter, only page 1 saved")
    for r in rows:
        r["fac"] = fac
    return rows

def main():
    merged = {}
    for fac, n in FACS:
        for r in faculty(fac, n):
            k = (r["code"], r["sec"])
            if k in merged:
                have = {(s["d"], s["s"], s["e"]) for s in merged[k]["slots"]}
                merged[k]["slots"] += [s for s in r["slots"] if (s["d"], s["s"], s["e"]) not in have]
            else:
                merged[k] = r
        print(fac, "total so far:", len(merged))
    courses = sorted(merged.values(), key=lambda c: (c["code"], c["sec"].zfill(4)))
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).strftime("%d %b %Y")
    with open("schedule.json", "w", encoding="utf-8") as f:
        json.dump({"updated": today, "courses": courses}, f, ensure_ascii=False, separators=(",", ":"))
    print("saved", len(courses), "sections")

if __name__ == "__main__":
    main()
