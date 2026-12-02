---
name: session-note
description: Add a note to the re:Invent session I'm in right now (or another session I name) in session-notes/, one markdown file per session. Use when I want to jot something down about a session — a note, takeaway, question, action item or link — or mark a session attended, missed or skipped, e.g. "note: …", "add to COM404-R: …", "takeaway from this session: …".
argument-hint: "<note text> [session, defaults to the current one]"
---

# Session note

Each session has one file: `session-notes/<YYYY-MM-DD>_<HHMM>_<ABBR>.md`, for example `session-notes/2026-12-02_1330_COM404-R.md`. It contains front matter (session ID, title, time, venue, speakers and status), the abstract, and these sections:

| Section | Key | Use for |
|---|---|---|
| Key takeaways | `takeaways` | The few things worth remembering |
| Notes | `notes` | Running notes during the session (default) |
| Questions to follow up | `questions` | Open questions for the speakers, AWS or my team |
| Action items | `actions` | Things I or my team should do |
| Links and resources | `links` | URLs, repos, docs, slides |

All edits go through `python3 -I .claude/skills/session-note/notes.py`, run from the repo root. Don't hand-edit sections unless I ask you to restructure a file.

## Adding a note (`$ARGUMENTS`)

1. **Work out which session. Default to the current one.**
   - Run `notes.py now`. It reads today's plan in `session-schedule/` and prints the current, previous and next sessions. Use the current one; between sessions, use the previous one. Say which session you picked in your reply.
   - Use a different session only if `$ARGUMENTS` clearly points at one: a session code (for example `COM404-R`), or a session title introduced as the target ("add to the Aurora DSQL talk: …"). For a title, run `notes.py find <words>` and pick the run on the right date; if several could fit, ask. Topics or services mentioned inside the note itself don't change the session.
   - If there's no plan for today, or nothing is current or just finished, ask which session the note is for.
2. **Pick the section** from my wording:
   - "takeaway", "key point" or "lesson" → `takeaways`
   - "todo", "action", "follow up with the team" or "we should…" → `actions`
   - "question", "ask…" or "?" aimed at someone → `questions`
   - a URL or "link" → `links`
   - anything else → `notes`

   If one message covers several sections, split it into several `add` calls.
3. **Write my note, then add a little context.**
   - **First line: rewrite my note in a professional register**, as it would read in a trip report shared with my team and management:
     - Concise and neutral; no slang, filler or exclamations. Use complete sentences or a crisp fragment, and the right terms and capitalization for AWS services and tools.
     - Keep every fact, judgment and intent I expressed, at the same strength: "really good" becomes "Strong session", not "outstanding". Don't add claims, numbers, recommendations or certainty I didn't express, and keep hedges like "seems" or "might".
     - Put the point first: what was learned, why it matters, and what it applies to.
     - **Keep my employer and internal names out.** These files are committed and may be pushed, so replace my employer's name and any internal team, system or project name with the generic wording from the "Internal names" glossary in `user-context/about-me.md` (for example "our batch scheduler", "the platform team"). Keep the meaning and specificity of the point; only the name changes.
   - **Context:** add one or two nested sub-bullets that help when I re-read the note months later. Look up the tools, services, features, projects and acronyms I mention:
     - Start with the session's abstract in the note file and the catalog (`notes.py find`).
     - If that isn't enough, check the official docs or the project's GitHub README (with WebSearch, or the web-fetch agent).
     - Say what the thing is, what it does, and how it's used or where to get it, in a sentence or two with a link if there is one.
   - **Keep the context factual and short.** Nothing you're unsure of, no opinions, and no padding when the note is already self-explanatory.
   - **Don't guess at my own internal names** (systems, teams or projects at work), and don't look them up. If a name isn't in the glossary, write the note with a neutral placeholder such as "an internal system", and in your reply ask once what it is and what generic wording to use. Once I've explained it, add it to "Internal names" in `user-context/about-me.md` (git-ignored) and update the note to the generic wording. Never put the internal name itself, or a reworded giveaway of it, in a tracked file.
   - **Format**, sent as one stdin payload so the context lines nest under the note:
     ```
     <my note, rewritten professionally>
     - _Context:_ <what X is, one or two sentences> ([link](https://…))
     ```
4. **Add the note** by piping the text through stdin, so quotes and backticks are safe:
   ```
   printf '%s' "<text>" | python3 -I .claude/skills/session-note/notes.py add <ABBR> <section> -
   ```
   The script creates the file if it doesn't exist and stamps each bullet with the Las Vegas time.
5. **Update the status when I say so:** `notes.py status <ABBR> attended|missed|skipped|planned`. If I add notes to a session still marked `planned` after it started, set it to `attended`.
6. **Always commit, without asking; push only to a private repo.** Stage only the notes files you changed (`git add session-notes/<file>.md`; never `git add -A`) and commit on `main` with a message like `Notes: <ABBR> <section>` (for example `Notes: TNC340-R takeaways`) plus the attribution trailer. Then run `python3 -I .claude/skills/session-note/notes.py remote`:
   - `private` (exit 0): run `git push`. If the push fails, say so and leave the commit local. Don't retry with force.
   - `public`: **don't push.** Leave the commit local and say in your reply that the remote is public, so notes stay on this machine until I make it private.
   - `unknown` (not GitHub, offline, or rate-limited): don't push; leave the commit local and ask whether the remote is private.

   Push to a public or unknown remote only if I say so in this conversation, and only for that push.
7. **Reply in one line:** which file and section the note went to, the commit hash, and whether it was pushed.

## Other commands

- `notes.py list`: every note file with its status and number of entries.
- `notes.py remote`: prints `private`, `public` or `unknown` and the push URL (exit 0 only for `private`). Checks GitHub anonymously; other hosts come back `unknown`.
- `notes.py init <ABBR> …`: create files for new sessions, for example after `/plan-day` adds sessions. Existing files are left untouched.
- **"Summarise my notes for X" or "what were my action items":** read the files and answer. Don't modify them.
