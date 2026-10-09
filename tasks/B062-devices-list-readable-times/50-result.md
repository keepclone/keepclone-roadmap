# B062 result

## Commit

Tip `ea08d724` on `fix/B062-devices-list-readable-times`, cut from
`1f65aa71`, two commits:

- `ad17f730` `fix(auth): say when a device was last seen as a time a
  person reads`, footer `Closes B062`
- `ea08d724` `doc(auth): say the devices screen shares the words only
  under a week`, the task id in the body, no footer

Steps the lead's brief took over from the skill:

- status changes: the lead ran `roady task start`; no `roady task`
  status command was run here, `roady task review` included, and
  nothing was committed in the store
- the commit: made on the task branch with the lead's permission, no
  push; no message proposed
- escalation: to the lead, in the report (no signal raised)

## Summary

The devices screen said the server's raw ISO stamps. It now says them
in `relativeTime`'s words under a week and as a local date from a week
on, through a new `relativeTimeOrDate` beside `relativeTime`. The
screen takes an optional clock and parses each stamp in one private
function; text that does not parse is shown as it came. `auth` gains
one recorded edge to `editor`, through `relative_time.dart` only.

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| Last seen, Created, Last used and the revoke label read words under a week, a local date from a week on | `test/auth/devices_screen_test.dart` group "the times on the rows" and the first test; `test/notes/editor/relative_time_test.dart` group "under a week the words…" | pass on the branch: "Last seen 1 hour ago", "This device · last seen 3 minutes ago", "Created May 2", "Created Sep 12, 2025", "Last used 2 hours ago", labels "Revoke the key created May 2" / "…Sep 12, 2025"; "6 days ago" at 6 d 23 h, "May 10" at 7 d. With `_said` returning the stamp raw, 6 of the screen's tests fail (the five above plus the revoke test that finds the label by its date) |
| Text that does not parse is shown as it came | test "a stamp that does not parse is shown as it came" ("Last seen a while back") | passes. It also passes with the raw stamp: it guards against an error or a throw, which the base could not show |
| Last synced, Edited, Deleted, Tried unchanged | `relativeTime` and its callers untouched (`git diff 1f65aa71 -- mobile/lib/sync mobile/lib/notes/editor/widgets` is empty); `relativeTime`'s own tests unchanged and passing | same words |
| Tests cover a wire stamp, a relative bucket, the date in this year and another, an unparseable value | the literal `2026-10-08T14:03:11.482913Z` against a UTC clock reads "Last seen 1 day ago"; the rest as above | all present, all pass |
| analyze, test, arch check clean | see Tests | clean. `cairn arch check` without the new edge reports `devices_screen.dart:7 … 'auth' → 'editor' is an edge the registry does not declare` |

## Changes

- `mobile/lib/notes/editor/relative_time.dart`: `relativeTimeOrDate`
  beside an unchanged `relativeTime`; written month names, no `intl`.
- `mobile/lib/auth/devices_screen.dart`: optional `now` clock, read
  once per build and handed to both tiles; `_said` parses a stamp with
  `DateTime.tryParse`; the four places use it.
- `mobile/test/auth/devices_screen_test.dart`: local-noon clock,
  fixtures written as the wire's UTC text with microseconds, a second
  key used two hours ago and created in 2025, the time claims.
- `mobile/test/notes/editor/relative_time_test.dart`: the new
  function's claims.
- `mobile/doc/slices/auth/meta.yml`, `auth.md`: the edge to `editor`;
  they say the devices screen shares `relativeTime`'s words under a
  week and says a date from a week on, which no other screen does yet.
- `relativeTime`'s doc comment names its callers, the devices screen
  through `relativeTimeOrDate` among them; its code is unchanged.
- `mobile/doc/slices/editor/editor.md`: the `relative_time.dart` row
  and "Its edges" name `auth`.

## Tests

- `cd mobile && fvm dart format .`: 0 changed
- `cd mobile && fvm flutter analyze`: No issues found
- `cd mobile && fvm flutter test`: All tests passed (+1994)
- `cairn arch check`: no findings
- By hand on the emulator: not run; the plan leaves it to the lead.

No test depends on the host's zone or the year it runs in: dates are
set in local time at noon, and the one literal UTC stamp is asserted
only as relative words against a UTC clock.

## Documentation

The slice registry and both slice pages, as above.
`mobile/doc/architecture/editor.md` (the "Edited …" words reach
`relativeTime`, which sync reaches too) stays true and was left alone.

## Follow-up

- `B221` (already filed) is the lead's finding: "Last synced …" never
  turns into a date, so past a week the sync and devices screens
  disagree.
- Merge with `B058`: the `_DeviceTile` hunk's three context lines are
  the end of `_NameADevice`; a conflict there would be the closing
  braces only.

# Noticed
- mobile/doc/slices/auth/meta.yml line 38 is 91 characters after the reflow; no check enforces 80 in YAML (reviewer, nit).

Tip after the lead's rebase onto 7d57e193: `12fc8927` (two commits, the same change as ea08d724).
