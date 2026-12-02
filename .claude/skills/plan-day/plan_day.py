#!/usr/bin/env python3
"""Plan one re:Invent day: pick the best feasible chain of sessions given queue and travel times.

Reads user-context/aws-events/catalog_pages/*.json and user-context/aws-events/schedule_raw.json (relative to the repo root).

  python3 -I .claude/skills/plan-day/plan_day.py --date 2026-12-03 [--from 07:00] [--until 19:00]
        [--seat SESSION_ID=unavailable ...] [--exclude ABBR ...] [--include ABBR ...]
  python3 -I .claude/skills/plan-day/plan_day.py --verify session-schedule/2026-12-03.md
"""
import argparse, glob, json, math, os, re, sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

# ---- preferences (keep in sync with user-context/reinvent-preferences.md) ----
# Topic interest is derived from the sessions you reserved or favorited (see interest_profile):
# their catalog tags and distinctive title/abstract words become weights, and every candidate is
# scored by its overlap with them. THEMES adds optional keyword boosts on top: {regex: weight}.
THEMES = {}
THEME_MAX = 8  # topic score for a session as on-topic as your typical reserved or favorited one
NEUTRAL_THEME = 6  # topic score for every session when there are no reservations or favorites yet
TAG_FIELDS = ("topics", "areasOfInterest", "services")
WORD_WEIGHT = 0.5  # title/abstract words count half as much as catalog tags
STOPWORDS = set("""about after also among and any are build building can customers deep demo dive
every explore from have help how into its join just learn learning more most new our real session
sessions their them these this through use using what when where which while will with without you
your aws amazon""".split())
FORMAT = {"Chalk talk": 1.5, "Code talk": 1.5, "Builders' session": 1.5, "Lab": 1,
          "Workshop": 1, "Breakout session": 0, "Lightning talk": -1, "Keynote": 0.5}
NEVER_TYPES = set()  # session types never to plan, for example {"Workshop"}
LEVEL = {"5": 2.5, "4": 2, "3": 0.5}
MIN_SCORE = 8  # sessions below this are not worth a slot

# ---- logistics ----
V = {"MGM Grand": "MGM", "Caesars Forum": "CF", "Caesars Palace": "CP", "Venetian": "VEN",
     "Wynn/Encore": "WYNN", "Wynn": "WYNN"}
TRAVEL = {("MGM", "CF"): 30, ("MGM", "CP"): 30, ("MGM", "VEN"): 35, ("MGM", "WYNN"): 40,
          ("CF", "CP"): 15, ("CF", "VEN"): 15, ("CF", "WYNN"): 25, ("CP", "VEN"): 15,
          ("CP", "WYNN"): 25, ("VEN", "WYNN"): 15}
SAME_VENUE = 10


def travel(a, b):
    if a is None or b is None:
        return 30  # unknown venue: assume a cross-campus hop
    return SAME_VENUE if a == b else TRAVEL.get((a, b)) or TRAVEL[(b, a)]


def venue_code(name):
    if not name:
        return None
    for k, v in V.items():
        if name.startswith(k) or k in name:
            return v
    return None


def mins(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m


def fmt(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def base(abbr):
    return abbr.split("-")[0]


def load():
    cat = []
    for f in sorted(glob.glob(os.path.join(ROOT, "user-context/aws-events/catalog_pages/page*.json"))):
        cat += json.load(open(f))["items"]
    sch = json.load(open(os.path.join(ROOT, "user-context/aws-events/schedule_raw.json")))["schedule"]
    return cat, sch


def features(s):
    """Catalog tags plus distinctive words from the title and abstract, used to match interests."""
    tags = {f"{f}:{t}" for f in TAG_FIELDS for t in s.get(f, [])}
    words = re.findall(r"[a-z][a-z0-9-]{3,}", (s["title"] + " " + s.get("abstract", "")).lower())
    return tags | {f"w:{w}" for w in words if w not in STOPWORDS}


def interest_profile(cat, liked_ids):
    """Score every catalog session 0..THEME_MAX by overlap with the reserved and favorited sessions.

    Each feature is weighted by how often it appears among those sessions times its rarity in the
    catalog (TF-IDF), so generic tags count for little. Returns ({sessionId: score}, top features).
    """
    feats = {s["sessionId"]: features(s) for s in cat}
    liked = [i for i in liked_ids if i in feats]
    if not liked:
        return {i: NEUTRAL_THEME for i in feats}, []
    df = Counter(f for fs in feats.values() for f in fs)
    tf = Counter(f for i in liked for f in feats[i])
    n = len(cat)
    w = {f: (c / len(liked)) * math.log(n / df[f]) * (WORD_WEIGHT if f.startswith("w:") else 1)
         for f, c in tf.items()}
    raw = {i: sum(w.get(f, 0) for f in fs) for i, fs in feats.items()}
    ref = sorted(raw[i] for i in liked)[len(liked) // 2] or 1  # median reserved/favorited session
    scores = {i: THEME_MAX * min(1.0, r / ref) for i, r in raw.items()}
    top = [f.split(":", 1)[1] for f, _ in sorted(w.items(), key=lambda x: -x[1])[:12]]
    return scores, top


def queue_minutes(s, reserved, seat):
    """User rule: queue at least 30 min; longer for in-demand walk-ups."""
    if s["sessionId"] in reserved:
        return 30
    if s["type"] == "Keynote":
        return 45
    if seat == "unavailable":
        small = s["type"] in ("Chalk talk", "Code talk", "Builders' session", "Lab")
        return 60 if small and s.get("level", "")[:1] in "45" else 45
    if seat in ("veryLimited", "limited"):
        return 45
    return 30


def verify(path):
    cat, sch = load()
    by_id = {s["sessionId"]: s["abbreviation"] for s in cat}
    by_id.update({i["sessionId"]: i.get("abbreviation") for i in sch.get("invitedSessions", [])})
    names = {v: k for k, v in by_id.items()}
    ok = True
    for name, sid in re.findall(r"\| ([A-Z0-9]+(?:-[A-Z0-9]+)*)[^|]*\| `(\w+)`", open(path).read()):
        actual = by_id.get(sid)
        good = actual == name or (actual is not None and name not in names)  # free-text label for an invite
        flag = "OK " if good else "BAD"
        ok &= good
        print(f"{flag} {name:12} {sid} -> {actual}")
    sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--from", dest="start", default="07:00", help="earliest time to join a queue")
    ap.add_argument("--until", default="19:00", help="latest time the day can end")
    ap.add_argument("--seat", action="append", default=[], help="live seat status override ID=status")
    ap.add_argument("--exclude", action="append", default=[], help="session abbreviation to exclude")
    ap.add_argument("--include", action="append", default=[], help="session abbreviation to force in")
    ap.add_argument("--free-reservations", action="store_true",
                    help="let the planner drop reservations for better sessions (default: keep them as anchors)")
    ap.add_argument("--verify", help="check the session-ID table of a plan file")
    a = ap.parse_args()
    if a.verify:
        verify(a.verify)
    if not a.date:
        ap.error("--date is required")

    cat, sch = load()
    fav, res = set(sch["favorites"]), set(sch["reserved"])
    seats = dict(x.split("=", 1) for x in a.seat)
    by_id = {s["sessionId"]: s for s in cat}
    earlier = [by_id[i] for i in fav | res if i in by_id and by_id[i]["sessionTime"].get("date", "") < a.date]
    attended = {base(s["abbreviation"]) for s in earlier if s["sessionId"] in res}
    fav_earlier = {base(s["abbreviation"]) for s in earlier}
    topic, top_interests = interest_profile(cat, fav | res)

    def score(s):
        txt = (s["title"] + " " + s.get("abstract", "") + " " +
               " ".join(s.get("services", []) + s.get("areasOfInterest", []))).lower()
        sc = topic.get(s["sessionId"], 0) + sum(w for p, w in THEMES.items() if re.search(p, txt))
        lv = s.get("level", "")[:1]
        sc += LEVEL.get(lv, 0 if s["type"] == "Keynote" else -9)
        sc += FORMAT.get(s["type"], -9)
        b = base(s["abbreviation"])
        if s["sessionId"] in fav:
            sc += 4
        elif b in fav_earlier:
            sc += 3
        if s["sessionId"] in res:
            sc += 4  # guaranteed seat
        elif s.get("isReservable") and seats.get(s["sessionId"], s.get("seatAvailability")) == "unavailable":
            sc -= 1.5  # walk-up line only: risk of not getting in
        if b in attended:
            sc -= 20
        return sc

    start, until = mins(a.start), mins(a.until)
    nodes = []
    # fixed commitments: invites and personal time on this date
    for inv in sch.get("invitedSessions", []) + sch.get("personalTime", []):
        t = inv.get("sessionTime") or {}
        if t.get("date") != a.date:
            continue
        st = mins(t["time"])
        nodes.append(dict(id=inv.get("sessionId", ""), abbr=inv.get("abbreviation", "PERSONAL"),
                          title=inv.get("title", inv.get("name", "Personal time")), st=st,
                          en=st + int(t.get("length", 60)), q=0, v=venue_code(inv.get("room", "")),
                          room=inv.get("room", ""), sc=1000, fixed=True, seat="invited", s=None))
    for s in cat:
        t = s["sessionTime"]
        if t.get("date") != a.date or s["type"] in NEVER_TYPES or s["abbreviation"] in a.exclude:
            continue
        v = venue_code(s.get("venue"))
        if v is None:
            continue
        seat = seats.get(s["sessionId"], s.get("seatAvailability", "open"))
        st = mins(t["time"])
        en = st + int(t["length"])
        q = queue_minutes(s, res, seat)
        forced = s["abbreviation"] in a.include
        if st - q < start or en > until:
            continue
        sc = score(s)
        anchor = forced or (s["sessionId"] in res and not a.free_reservations)
        if sc < MIN_SCORE and not anchor:
            continue
        # anchors dominate the objective: keep as many as can coexist, then maximise score
        nodes.append(dict(id=s["sessionId"], abbr=s["abbreviation"], title=s["title"], st=st, en=en,
                          q=q, v=v, room=f'{s["venue"]} / {s["room"]}', sc=sc + (500 if anchor else 0),
                          fixed=anchor, seat=seat, s=s))
    nodes.sort(key=lambda n: n["en"])

    def fits(p, n):
        return p["en"] + travel(p["v"], n["v"]) <= n["st"] - n["q"]

    best = []
    for i, n in enumerate(nodes):
        b = (n["sc"], [i])
        for j in range(i):
            if fits(nodes[j], n) and best[j][0] + n["sc"] > b[0]:
                b = (best[j][0] + n["sc"], best[j][1] + [i])
        best.append(b)
    if not best:
        print("No feasible sessions.")
        return
    chain = [nodes[i] for i in max(best, key=lambda b: b[0])[1]]

    def tag(n):
        if n["s"] is None:
            return "INVITED"
        t = []
        if n["id"] in res:
            t.append("RESERVED")
        if n["id"] in fav:
            t.append("FAV")
        return ",".join(t)

    def line(n):
        lvl = n["s"].get("level", "")[:3] if n["s"] else ""
        typ = n["s"]["type"] if n["s"] else "Fixed"
        return (f'queue {fmt(n["st"] - n["q"])} ({n["q"]}m) | {fmt(n["st"])}-{fmt(n["en"])} '
                f'{n["abbr"]} [{lvl} {typ}] {n["room"]} | seat={n["seat"]} {tag(n)} | '
                f'score={n["sc"] if n["sc"] < 500 else "anchor"} | {n["title"]} | id={n["id"]}')

    print(f"# Plan for {a.date} (queue from {a.start}, end by {a.until})")
    if top_interests:
        print(f"# Interests derived from {len(fav | res)} reserved/favorited sessions: {', '.join(top_interests)}\n")
    else:
        print("# No reservations or favorites yet: topic scores are neutral (add THEMES boosts or use --include)\n")
    prev = None
    for n in chain:
        if prev:
            tr = travel(prev["v"], n["v"])
            print(f'    travel {prev["v"]}->{n["v"]} {tr}m, slack {n["st"] - n["q"] - prev["en"] - tr}m')
        print(line(n))
        prev = n

    print("\n# Alternates per slot (same constraints)")
    for k, c in enumerate(chain):
        if c["fixed"]:
            continue
        pv = chain[k - 1] if k else None
        nx = chain[k + 1] if k + 1 < len(chain) else None
        alts = [n for n in nodes if n is not c and not n["fixed"]
                and (pv is None or fits(pv, n)) and (nx is None or fits(n, nx))]
        print(f'-- instead of {c["abbr"]}')
        for n in sorted(alts, key=lambda n: -n["sc"])[:4]:
            print("   " + line(n))

    chosen = {n["id"] for n in chain}
    day_ids = {s["sessionId"] for s in cat if s["sessionTime"].get("date") == a.date}
    print("\n# Reservations on this date NOT in the plan (offer to cancel)")
    for i in sorted(res & day_ids - chosen, key=lambda i: by_id[i]["sessionTime"]["time"]):
        s = by_id[i]
        print(f'   {s["sessionTime"]["time"]} {s["abbreviation"]} {s["venue"]} | {s["title"]} | id={i}')
    print("\n# Planned sessions that are not reserved but show seats (verify live, then offer to reserve)")
    for n in chain:
        if n["s"] and n["id"] not in res and n["s"].get("isReservable") and n["seat"] not in ("unavailable",):
            print("   " + line(n))


if __name__ == "__main__":
    main()
