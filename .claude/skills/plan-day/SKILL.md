---
name: plan-day
description: Build my re:Invent 2026 schedule for one day (today by default). Picks the sessions I'd enjoy most from my reservations, favorites and the full catalog, allowing for queue and travel time between venues, and writes session-schedule/<date>.md. Use when I ask to plan, build or redo the schedule or agenda for a day at re:Invent.
argument-hint: "[YYYY-MM-DD] [extra constraints]"
---

# Plan a re:Invent day

Build the schedule for the date in `$ARGUMENTS`, or today in Las Vegas time (`TZ=America/Los_Angeles date`) if none is given. Treat any other text in `$ARGUMENTS` as extra constraints for this plan.

Read `CLAUDE.md` first, then `user-context/about-me.md` and `user-context/reinvent-preferences.md` (both git-ignored). Those two files are the basis for choosing sessions.

## Rules (from me; don't relax them without asking)

- **Skip any session types I've ruled out** in `user-context/reinvent-preferences.md` (they're listed in `NEVER_TYPES` in `plan_day.py`). All types are allowed by default.
- **Queue at least 30 minutes before every session.** For fully booked sessions with only a walk-up line, allow 45 minutes, or 60 for level 400–500 chalk talks, code talks and builders' sessions (small rooms).
- **Allow travel time.** Within a venue, 10 min. MGM Grand ↔ Caesars Forum or Caesars Palace, 30. MGM ↔ Venetian, 35. MGM ↔ Wynn, 40. Caesars Forum ↔ Caesars Palace or Venetian, 15. Caesars Palace ↔ Venetian, 15. Venetian ↔ Wynn, 15. Caesars Forum or Caesars Palace ↔ Wynn, 25.
- **Don't plan lunch or meal breaks.** Leave gaps as plain free time.
- **Keep reservations unless they can't be reached** under the rules above. Fixed commitments such as invites and personal time can't be moved.
- **Never reserve, cancel or change favorites without my go-ahead in this conversation**, except where I asked for it in `$ARGUMENTS`.

## Steps

1. **Refresh my schedule.** Call the awsevents `GetSchedule` tool for `reinvent2026`. Compare it with `user-context/aws-events/schedule_raw.json`. If it changed, overwrite the file with the new response as compact JSON. If the reservations or favorites changed, regenerate `user-context/aws-events/my_reinvent2026_sessions.json` and `.csv` the way `CLAUDE.md` describes.
2. **Run the planner** from the repo root:
   ```
   python3 -I .claude/skills/plan-day/plan_day.py --date YYYY-MM-DD --from HH:MM --until HH:MM
   ```
   - `--from` is the earliest time I can join a queue. For today, use the current time plus about 15 min; otherwise 07:00.
   - `--until` is when the day must end (default 19:00). Evening invites are picked up automatically as fixed commitments.
   - `--include ABBR` forces a session in, and `--exclude ABBR` drops one. Both can be repeated.
   - `--free-reservations` lets the planner drop reservations for better sessions. Use it only if I ask.

   The output gives the best feasible sequence (reservations and invites act as anchors), alternates for each slot, reservations that don't fit, and planned sessions that still show open seats.
3. **Apply judgment; don't just copy the planner's pick.** Its topic score comes from overlap with my reserved and favorited sessions (catalog tags and title/abstract words; the header of its output lists the interests it derived), so it can't tell a good fit from a session that only shares vocabulary. Read the abstracts of the picks and alternates, check them against my preferences in `user-context/reinvent-preferences.md`, and swap anything that matches on tags or wording but misses the point (for example, a vendor pitch on a favorite topic). Prefer sequences that stay in one venue or move in one direction along the Strip. Re-run with `--include` and `--exclude` to check that a hand-made sequence is feasible. If you knowingly bend the queue rule, such as 50 minutes instead of 60, say so in the plan.
4. **Check live seat status** with `GetSession` for every planned session you'll show and each backup, in parallel. The catalog's seat data can be hours old.
5. **Write `session-schedule/YYYY-MM-DD.md`** in this format (match earlier days' files if there are any):
   - a title, plus a line saying when the plan was built and from what (for example "from the planner and live seat checks"). Don't copy the planner's "Interests derived from…" header or list my interests: the file is tracked and pushed, so keep the "Why" column to short per-session reasons too.
   - a short "Rules used" section listing the queue and travel times
   - a schedule table with the columns `Join queue | Time | Session | Where | Seat | Why`, where Time is one `HH:MM–HH:MM` column. Bold the sessions; add free and travel rows with an empty queue cell.
   - a note under the table on any reservation for that day that isn't on the schedule
   - "Watch out" (tight changes), "Dropped" (what was left out and why) and "Backups if a walk-up line is full"
   - a "Session IDs" table: `| ABBR | \`sessionId\` |`, one row per session mentioned
6. **Verify the IDs.** Run `python3 -I .claude/skills/plan-day/plan_day.py --verify session-schedule/YYYY-MM-DD.md` and fix any `BAD` row before reporting back.
7. **Create note files** for the scheduled sessions: `python3 -I .claude/skills/session-notes/notes.py init <ABBR> …`. Existing files are left untouched.
8. **Report back briefly.** Give the schedule highlights, the tight changes, any reservation that should be cancelled, and any planned session with open seats that I could reserve. Ask before acting on either. Don't commit unless I ask; when I do, commit straight to `main`.

## Keeping the planner in sync

Topic interest is derived automatically from my reservations and favorites each time the planner runs, so refreshing my schedule is usually enough. The weights at the top of `plan_day.py` (`THEMES` keyword boosts, `FORMAT`, `NEVER_TYPES`, `LEVEL`) mirror the rest of `user-context/reinvent-preferences.md`. When I state a new preference, update both, keeping personal details out of `plan_day.py` (it is tracked).
