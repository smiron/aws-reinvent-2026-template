# reinvent-2026

Personal workspace for planning AWS re:Invent 2026 (Las Vegas, Nov 30 – Dec 4, 2026). No application code: the repo holds an MCP config and data pulled from the AWS Events API.

## About me and my preferences

Both live in git-ignored files under `user-context/`, so they stay on this machine:

- @user-context/about-me.md: my role, team, background and tech, from any background material in `user-context/other/` and my answers, plus the "Internal names" glossary.
- @user-context/reinvent-preferences.md: "My re:Invent preferences", derived from my reservations and favorites. Use it to suggest, rank or fill gaps in my schedule.

Address me as an expert practitioner. Put new personal details (about me, my employer, my preferences or my schedule) in those files, never in tracked files.

### Preparing the user context

If either file is missing (for example on a fresh clone), or I ask you to prepare or rebuild my user context, prepare it before anything else, and tell me in one line that you're doing so:

1. **Gather the inputs.** If `user-context/aws-events/` has no data yet, refresh it first (see "Refreshing the data"). Read any background material I've put in `user-context/other/`.
2. **Ask only for what's missing**, in one round of at most four questions: for example my role and team, my main tech stack, the topics I care most about at re:Invent, and session types or levels to avoid. Skip any question that material or my schedule already answers. If I don't answer, write what you can and mark the gaps `TODO`.
3. **Write `user-context/about-me.md`** with these sections:
   - **Role and team:** my title, team and what we're responsible for.
   - **Background:** a few lines on my experience and past roles.
   - **Tech:** the languages, platforms and AWS services I work with.
   - **Internal names:** a glossary of my employer's name and the team, system and project names I use in notes, as `- NAME: what it is → generic wording for tracked files`. Start it empty unless I give you some.
4. **Write `user-context/reinvent-preferences.md`** under the heading "My re:Invent preferences":
   - **Topics:** themes ranked by interest, derived from the topics, services and abstracts of my reserved and favorited sessions (`user-context/aws-events/my_reinvent2026_sessions.json`) and my answers.
   - **Levels and formats:** the levels and session types I pick and any I avoid.
   - **Avoid:** topics or session types I don't want.
   - **Rules:** any planning rules I've stated, such as queue times.
5. **Keep the planner in sync.** The planner derives topic interest from my reservations and favorites on its own. Update `FORMAT`, `NEVER_TYPES` and `LEVEL` in `.claude/skills/plan-day/plan_day.py` to match the stated levels, formats and exclusions, and add `THEMES` keyword boosts only for interests I stated that my schedule doesn't show, using generic keywords (the file is tracked).
6. **Report back** with a short summary of both files and any `TODO` gaps. Don't commit `user-context/` (it's git-ignored).

## Skills

- `/plan-day [YYYY-MM-DD]` (`.claude/skills/plan-day/`) builds a day's schedule into `session-schedule/<date>.md`, allowing for queue and travel time. Its planner script, `plan_day.py`, also checks a plan's session IDs with `--verify`.
- `/session-notes [session] <text>` (`.claude/skills/session-notes/`) adds a timestamped note, takeaway, question, action item or link to the session's notes file. Without a session named, it uses the session happening now according to today's plan.

## Session notes (`session-notes/`)

**`note: <message>` shortcut:** whenever my message starts with `note:`, treat it as `/session-notes <message>` against the *current* session (`notes.py now`: the session in progress, or the one that just ended if I'm between sessions). Do it straight away without asking, pick the section from my wording, commit the notes file, push it only if `notes.py remote` says the remote is private, and reply with one line naming the file, section, commit and whether it was pushed. If I name a different session in the message, use that one instead.

One markdown file per session I attend or plan to attend: `session-notes/<YYYY-MM-DD>_<HHMM>_<ABBR>.md`. Each has front matter (sessionId, title, time, venue, speakers, `status: planned|attended|missed|skipped`), the abstract, and the sections Key takeaways, Notes, Questions to follow up, Action items, and Links and resources. Edit them with `.claude/skills/session-notes/notes.py`.

## Git

Never create feature branches. Commit directly to `main`.

Before any push that includes session notes or schedules, run `python3 -I .claude/skills/session-notes/notes.py remote`. Push only if it prints `private`; otherwise keep the commit local and tell me, unless I've said in this conversation to push anyway.

## AWS Events MCP

`.mcp.json` configures the `awsevents` HTTP MCP server (`https://api.awsevents.com/mcp`, OAuth, callback port 8484). Its tools cover AWS *conferences* (sessions, reservations, favorites), not AWS accounts or resources.

- Event id: `reinvent2026` (requires attendee sign-in).
- `GetSchedule` returns only session **IDs** for `reserved` and `favorites`. Full details come from `ListSessions` or `GetSession`. `invitedSessions` come back with details inline.
- `ListSessions` returns 250 sessions per page (2,957 in total, so 12 pages). Pass `nextToken` from the previous page; the last page has no `nextToken`.
- Each `ListSessions` page is about 300 KB, larger than the tool-output limit, so the harness saves it under the session's `tool-results/` directory instead of showing it. Copy that file into `user-context/aws-events/catalog_pages/pageNN.json` and read `nextToken` from it with a script. Don't read pages into context.
- `ListSessions` items carry the same fields as `GetSession` (including `seatAvailability`), so a full catalog walk replaces per-session `GetSession` calls.
- Write operations (`ReserveSessions`, `CancelReservation`, `AssociateFavorites`, `DisassociateFavorite`, personal time) change the user's real schedule. Confirm with the user before calling them.

## Data (`user-context/aws-events/`, git-ignored)

| File | Contents |
|---|---|
| `catalog_pages/page01..12.json` | Raw `ListSessions` pages: `{items, nextToken, totalCount}` |
| `schedule_raw.json` | Raw `GetSchedule` response: `{schedule: {reserved, favorites, invitedSessions, personalTime}}` |
| `my_reinvent2026_sessions.json` | Catalog records for every reserved or favorited session, each with an added `mySchedule: {reserved, favorite}`, sorted by date/time. The top level also has `invitedSessions` and `personalTime`. |
| `my_reinvent2026_sessions.csv` | The same sessions flattened to one row each (list fields joined with `; `) |

Session record fields: `sessionId`, `abbreviation` (e.g. `STG406-R`), `title`, `abstract`, `type`, `level`, `venue`, `room`, `sessionTime {date, time, length}` (local Las Vegas time, length in minutes), `speakers [{name}]`, `topics`, `areasOfInterest`, `services`, `roles`, `industries`, `features`, `isReservable`, `isAllDaySession`, `seatAvailability`. Optional fields are omitted, not set to null. `seatAvailability` is present only on reservable sessions.

## Refreshing the data

1. Call `GetSchedule` and overwrite `user-context/aws-events/schedule_raw.json`.
2. Walk `ListSessions` and overwrite `user-context/aws-events/catalog_pages/` (only needed if the catalog or seat availability may have changed).
3. Rebuild the merged files: take the union of `reserved` and `favorites` IDs, look each one up in the catalog pages, add `mySchedule`, sort by `(date, time, abbreviation)`, and write the JSON and CSV. Check that no schedule ID is missing from the catalog.

Run Python that reads `user-context/aws-events/` files with `python3 -I`.

## Privacy

Personal data stays in the git-ignored `user-context/`: `about-me.md`, `reinvent-preferences.md`, and the AWS Events data (`schedule_raw.json` and `my_reinvent2026_*` describe my personal schedule). Keep it there; don't copy personal details into tracked files.

Session notes and schedules are tracked and may be pushed. Keep my employer's name, internal team, system and project names and confidential details about how we work out of them: use the generic wording from the "Internal names" glossary, and keep anything more specific in `user-context/`.
