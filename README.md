# aws-reinvent-2026-template

A [Claude Code](https://claude.com/claude-code) workspace for planning your days and taking session notes at AWS re:Invent 2026 (Las Vegas, Nov 30 – Dec 4, 2026), driven by the AWS Events MCP server. There is no application code: just an MCP config, two Claude Code skills with their helper scripts, and the folders for the schedules and notes they produce.

At the conference, the one thing to remember: **start a message with `note:` to take notes** on the session you're in ([examples](#taking-notes-just-type-note)).

## Contents

- [Getting started](#getting-started)
- [Taking notes: just type `note:`](#taking-notes-just-type-note)
- [Local data (`user-context/`)](#local-data-user-context)
- [Skills](#skills)
- [Git](#git)
- [Layout](#layout)

## Getting started

1. Create your own copy of this repo. Keep it **private** if your schedules and notes will go in it: they show where you are during the conference and what you work on.
2. Open it in Claude Code and approve the `awsevents` MCP server.
3. Sign in when prompted. The OAuth callback listens on port 8484, and the event needs a registered attendee login.
4. Ask Claude Code to refresh the data. The steps are in `CLAUDE.md`. This writes your schedule and the session catalog to `user-context/aws-events/`.
5. Optionally, put any material that describes you and your work in `user-context/other/`, in any format, for example a profile, a bio or notes on your team and stack. Then let Claude Code prepare your two personal context files in `user-context/`. It does this on its own the first time it finds them missing, or when you ask it to "prepare my user context":
   - `about-me.md`: your role, team, background and tech stack, from that material and your answers, plus an "Internal names" glossary that maps your employer's name and the team, system and project names you use in notes to generic wording for tracked files.
   - `reinvent-preferences.md`: what you want from re:Invent (topics, levels, session formats, anything to avoid), derived from your reservations and favorites.

   Claude Code asks a few short questions for anything that material and your schedule don't cover, such as your role and tech stack. Review both files afterwards and correct anything it got wrong.

## Taking notes: just type `note:`

During a session, start any message to Claude Code with **`note:`** and write what you heard, as roughly as you like. Claude Code works out which session you're in from today's plan (run `/plan-day` first), files the note under the right heading, tidies the wording and adds a line of context. Nothing else to type, no session code needed.

| You type | It goes to |
|---|---|
| `note: dsql uses optimistic concurrency, retries are on the client` | Notes |
| `note: takeaway: cell-based routing is the default answer for blast radius` | Key takeaways |
| `note: question for the speaker: does this work cross-region?` | Questions to follow up |
| `note: action: try this on our staging cluster next sprint` | Action items |
| `note: https://github.com/aws-samples/…` | Links and resources |
| `note: add to COM404-R: slides are up on the session page` | Another session (name it by code or title) |

Between sessions, a `note:` goes to the one that just ended. You can also tell it a session was attended, missed or skipped. Each note is saved to `session-notes/` and committed straight away (see [Git](#git) for when it's pushed). `/session-note` does the same thing if you prefer slash commands.

## Local data (`user-context/`)

Everything personal lives in `user-context/`. The folder is committed empty; its contents are git-ignored and never leave your machine. `CLAUDE.md` tells Claude Code to keep personal details there and out of tracked files.

## Skills

Run these from Claude Code in the repo root.

- **`/plan-day [YYYY-MM-DD] [constraints]`** picks the day's sessions from your reservations, favorites and the full catalog, allows for queue and travel time between venues, and writes `session-schedule/<date>.md`.

- **`/session-note <text> [session]`**, or simply **`note: <text>`**, adds a note, takeaway, question, action item or link to the session you're in right now, or to another session if you name one. It can also mark a session attended, missed or skipped. See [Taking notes](#taking-notes-just-type-note) for examples.

  Notes use the generic wording from the "Internal names" glossary in `user-context/about-me.md` instead of your employer's or internal names.

The AWS Events tools that reserve or cancel seats, change favorites or edit personal time change your real schedule, so Claude Code asks before calling them.

## Git

Commits go straight to `main`; there are no feature branches.

Notes are committed as you take them but pushed only if your repo is private. On a public repo they stay on your machine and Claude Code tells you; if it can't tell (a non-GitHub host, or no connection), it asks before pushing.

## Layout

| Path | What it holds |
|---|---|
| `CLAUDE.md` | Instructions for Claude Code: how to use the AWS Events API, refresh the data and keep personal data local |
| `.mcp.json` | The `awsevents` MCP server (`https://api.awsevents.com/mcp`, OAuth on callback port 8484) |
| `.claude/skills/plan-day/` | `/plan-day` skill and `plan_day.py`, the day planner |
| `.claude/skills/session-note/` | `/session-note` skill and `notes.py`, the notes editor |
| `session-schedule/` | One schedule per day: `session-schedule/<YYYY-MM-DD>.md` |
| `session-notes/` | One notes file per session: `session-notes/<YYYY-MM-DD>_<HHMM>_<ABBR>.md` |
| `resources/` | Slide photos and other images referenced from the notes |
| `user-context/` | Local-only inputs, git-ignored (see "Local data" above) |
