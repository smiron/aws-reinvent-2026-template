#!/usr/bin/env python3
"""Per-session notes for re:Invent 2026: one markdown file per session in session-notes/.

  notes.py find QUERY                 search the catalog by abbreviation or title words
  notes.py now [--at HH:MM] [--date YYYY-MM-DD]
                                      the session I'm in (or just left / about to start), from session-schedule/<date>.md
  notes.py init ABBR [ABBR ...]       create note files (no-op if they exist); prints their paths
  notes.py add ABBR SECTION TEXT|-    append a timestamped bullet (TEXT "-" reads stdin);
                                      SECTION: notes|takeaways|actions|questions|links
  notes.py status ABBR STATUS         set status: planned|attended|missed|skipped
  notes.py list                       list note files with status and bullet counts
  notes.py remote                     is the push target private? prints private|public|unknown and the URL;
                                      exit 0 only for private (check before every push)

Run from anywhere with python3 -I; paths resolve against the repo root.
"""
import datetime, glob, json, os, re, subprocess, sys, urllib.error, urllib.parse, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
NOTES = os.path.join(ROOT, "session-notes")
SECTIONS = {"takeaways": "Key takeaways", "notes": "Notes", "questions": "Questions to follow up",
            "actions": "Action items", "links": "Links and resources"}
STATUSES = ("planned", "attended", "missed", "skipped")


def la_now():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("America/Los_Angeles")).replace(tzinfo=None)
    except Exception:  # no tz database: re:Invent runs in PST (UTC-8)
        return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=8)).replace(tzinfo=None)


def catalog():
    items = []
    for f in sorted(glob.glob(os.path.join(ROOT, "user-context/aws-events/catalog_pages/page*.json"))):
        items += json.load(open(f))["items"]
    return items


def resolve(abbr, cat=None):
    cat = cat or catalog()
    hits = [s for s in cat if s["abbreviation"].lower() == abbr.lower()]
    if len(hits) != 1:
        sys.exit(f"'{abbr}' matches {len(hits)} sessions; use `find` to get the exact abbreviation")
    return hits[0]


def path_for(s):
    t = s["sessionTime"]
    return os.path.join(NOTES, f'{t["date"]}_{t["time"].replace(":", "")}_{s["abbreviation"]}.md')


def existing(abbr):
    hits = glob.glob(os.path.join(NOTES, f"*_{abbr}.md"))
    return hits[0] if hits else None


def render(s, status):
    t = s["sessionTime"]
    start = datetime.datetime.strptime(t["time"], "%H:%M")
    end = (start + datetime.timedelta(minutes=int(t["length"]))).strftime("%H:%M")
    speakers = ", ".join(x["name"] for x in s.get("speakers", [])) or "—"
    fm = [
        "---",
        f'session: {s["abbreviation"]}',
        f'sessionId: {s["sessionId"]}',
        f'title: "{s["title"].replace(chr(34), chr(39))}"',
        f'date: {t["date"]}',
        f'time: {t["time"]}–{end}',
        f'venue: "{s.get("venue", "")} / {s.get("room", "")}"',
        f'type: {s["type"]}',
        f'level: "{s.get("level", "")}"',
        f"speakers: \"{speakers}\"",
        f"status: {status}",
        "---",
        "",
        f'# {s["abbreviation"]} – {s["title"]}',
        "",
        f'**{t["date"]} {t["time"]}–{end}** · {s.get("venue", "")}, {s.get("room", "")} · '
        f'{s.get("level", "")} {s["type"]} · {speakers}',
        "",
        "> " + s.get("abstract", "").replace("\n", " "),
        "",
    ]
    for title in SECTIONS.values():
        fm += [f"## {title}", ""]
    return "\n".join(fm)


def cmd_find(q):
    q = q.lower()
    words = q.split()
    for s in catalog():
        hay = (s["abbreviation"] + " " + s["title"]).lower()
        if all(w in hay for w in words):
            t = s["sessionTime"]
            note = existing(s["abbreviation"])
            print(f'{t.get("date")} {t.get("time")} {s["abbreviation"]:12} {s.get("venue", "")[:14]:14} | '
                  f'{s["title"]}{"  [note exists]" if note else ""}')


def cmd_now(at=None, date=None):
    now = la_now()
    date = date or now.strftime("%Y-%m-%d")
    hm = at or now.strftime("%H:%M")
    plan = os.path.join(ROOT, "session-schedule", f"{date}.md")
    if not os.path.exists(plan):
        sys.exit(f"no plan for {date}")
    txt = open(plan).read().split("## Schedule")[1].split("\n## ")[0]
    rows = re.findall(r"\| \*\*(\d\d:\d\d)–(\d\d:\d\d)\*\* \| \*\*([A-Z0-9]+(?:-[A-Z0-9]+)*) –", txt)
    cur = [r for r in rows if r[0] <= hm < r[1]]
    past = [r for r in rows if r[1] <= hm]
    nxt = [r for r in rows if r[0] > hm]
    print(f"{date} {hm}")
    print("current :", cur[-1][2] if cur else "-")
    print("previous:", past[-1][2] if past else "-")
    print("next    :", nxt[0][2] if nxt else "-")


def cmd_init(abbrs, status=None):
    os.makedirs(NOTES, exist_ok=True)
    cat = catalog()
    for a in abbrs:
        p = existing(a)
        if p:
            print("exists ", os.path.relpath(p, ROOT))
            continue
        s = resolve(a, cat)
        st = status or ("planned" if s["sessionTime"]["date"] >= la_now().strftime("%Y-%m-%d") else "attended")
        p = path_for(s)
        open(p, "w").write(render(s, st))
        print("created", os.path.relpath(p, ROOT))


def cmd_add(abbr, section, text):
    if section not in SECTIONS:
        sys.exit(f"section must be one of {', '.join(SECTIONS)}")
    p = existing(abbr)
    if not p:
        cmd_init([abbr])
        p = existing(abbr)
    lines = open(p).read().split("\n")
    head = f"## {SECTIONS[section]}"
    i = lines.index(head)
    j = i + 1
    while j < len(lines) and not lines[j].startswith("## "):
        j += 1
    while j > i + 1 and lines[j - 1].strip() == "":  # insert after the last bullet of the section
        j -= 1
    stamp = la_now().strftime("%H:%M")
    new = [f"- [{stamp}] {ln}" if k == 0 else f"  {ln}" for k, ln in enumerate(text.strip().split("\n"))]
    if j == i + 1:
        new = [""] + new
    lines[j:j] = new
    open(p, "w").write("\n".join(lines))
    print("updated", os.path.relpath(p, ROOT), "→", SECTIONS[section])


def cmd_status(abbr, status):
    if status not in STATUSES:
        sys.exit(f"status must be one of {', '.join(STATUSES)}")
    p = existing(abbr) or sys.exit(f"no note for {abbr}")
    txt = re.sub(r"(?m)^status: .*$", f"status: {status}", open(p).read(), count=1)
    open(p, "w").write(txt)
    print("status", status, os.path.relpath(p, ROOT))


def cmd_list():
    for p in sorted(glob.glob(os.path.join(NOTES, "*.md"))):
        txt = open(p).read()
        st = re.search(r"(?m)^status: (.*)$", txt)
        n = len(re.findall(r"(?m)^- \[", txt))
        print(f'{os.path.basename(p):45} {st.group(1) if st else "?":9} {n} entries')


def push_url():
    """URL that `git push` sends to: the current branch's upstream remote, else origin."""
    def git(*args):
        r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    branch = git("symbolic-ref", "--short", "HEAD")
    remote = (branch and git("config", f"branch.{branch}.pushRemote")) or git("config", "remote.pushDefault") \
        or (branch and git("config", f"branch.{branch}.remote")) or "origin"
    return git("remote", "get-url", "--push", remote)


def github_repo(url):
    """owner/repo for a github.com URL in https, ssh:// or scp-like form, else None."""
    m = re.match(r"^(?:https?://(?:[^@/]+@)?|ssh://(?:[^@/]+@)?|[^@/:]+@)github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    return f"{m.group(1)}/{m.group(2)}" if m else None


def visibility(url):
    """'public' if the repo can be read anonymously, 'private' if not, 'unknown' if we can't tell."""
    repo = github_repo(url)
    if not repo:
        return "unknown"  # only GitHub is checked; anything else needs a human answer
    req = urllib.request.Request(f"https://api.github.com/repos/{urllib.parse.quote(repo)}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "notes.py"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # no token: only public repos answer
            return "private" if json.load(r).get("private") else "public"
    except urllib.error.HTTPError as e:
        return "private" if e.code == 404 else "unknown"  # 404 to anonymous callers = private (or gone)
    except (urllib.error.URLError, OSError, ValueError):
        return "unknown"


def cmd_remote():
    url = push_url()
    v = visibility(url) if url else "unknown"
    print(v, url or "(no push remote)")
    sys.exit(0 if v == "private" else 1)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    c = a[0]
    if c == "find" and len(a) >= 2:
        cmd_find(" ".join(a[1:]))
    elif c == "now":
        opts = dict(zip(a[1::2], a[2::2]))
        cmd_now(opts.get("--at"), opts.get("--date"))
    elif c == "init" and len(a) >= 2:
        cmd_init(a[1:])
    elif c == "add" and len(a) >= 4:
        text = sys.stdin.read() if a[3:] == ["-"] else " ".join(a[3:])
        cmd_add(a[1], a[2], text)
    elif c == "status" and len(a) == 3:
        cmd_status(a[1], a[2])
    elif c == "list":
        cmd_list()
    elif c == "remote":
        cmd_remote()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
