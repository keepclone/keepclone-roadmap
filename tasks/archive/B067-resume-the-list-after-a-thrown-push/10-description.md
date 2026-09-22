# Resume the notes list after a push throws

# Abstract

The list pauses its view before any push and resumes it after, but the
shared push helper resumes without a `finally`, so a push that
throws leaves the list paused and silent for good.

**Deprecated on 2026-09-22; absorbed by `F120`.** `F120` gives
`_pushAndDrainOnReturn` its `finally` in its own review round, since it
adds push sites to the helper.

# Context

```yaml
the person:
  opens a note (or the trash, or the labels screen) and the push
  itself throws - a navigator refusing the route, a bug at a push
  site. Back on the list, nothing they or another device change
  shows up until the app restarts. An error inside the pushed screen
  does not reach the push's future, so this is rare; it is also
  silent and permanent.
why:
  _pushAndDrainOnReturn is pause; await push; resume. The account
  route (_theAccount) and a batch run both resume in a finally, and
  notes-list.md says why: pauses are counted, and one left standing
  keeps the list quiet.
```

`F118` through `F121` each add push sites to this helper, so it is the
one place to fix. `F120`'s log has no fix for it.

# Goal

A push that throws leaves the list live.

# Acceptance Criteria

- `_pushAndDrainOnReturn` resumes the view in a `finally`.
- A widget test makes the push throw and sees the list redraw a
  later change, seen red first.
- `notes-list.md`'s paragraph on the account route names this helper
  alongside it.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F120`'s `50-result.md`, Follow-up — the finding
- `mobile/lib/notes/list/notes_list_screen.dart` — `_pushAndDrainOnReturn`
  against `_theAccount`
- `mobile/doc/architecture/notes-list.md`, "A batch is one command per
  note, drained once"
