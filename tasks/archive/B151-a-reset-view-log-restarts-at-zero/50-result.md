# B151 result

Branch `fix/B151-a-reset-view-log-restarts-at-zero`, tip `ebeff18e`, two
commits on `main` at `d172a3a5`.

## Commit

```text
fix(editor): refuse a keystroke drawn before a reset, view 0 too

A fork reset gave the open note a fresh view log, starting again at
view 0. A shell that had only typed since opening the note also names
0, so its keystrokes were taken as current and written unrebased into
the pulled version: characters inside the other device's words, a
backspace taking one of them. The log now restarts in place with its
count running on, so every view drawn before the reset is refused.
```

```text
doc(editor): say a fork reset retires every view drawn before it

The view-log section said how a view goes out of date by pruning, not
by a reset; a shell author reading it could take view 0 after a reset
for the start of a fresh count.

Closes B151
```

## Summary

A reset no longer reuses view numbers. `ViewLog::restart` clears the
entries and moves the view one past the highest issued, in place;
`forget_reset_views` calls it for every note the reset reopened instead
of inserting a default log. Every view a shell drew before the reset,
0 included, now fails `holds` and answers `ViewOutOfDate` with nothing
written; the read after it answers a view that holds, and operations
under it land where typed. No message, binding or shell change.

## Changes

```yaml
core/crates/keepclone-core/src/application/view_log.rs:
  ViewLog::restart, with why the count runs on
core/crates/keepclone-core/src/application/editor.rs:
  forget_reset_views restarts the note's log (log_of creates one if the
  facade held none); its doc says every earlier view is refused, 0
  included, and that it must run before any operation is served against
  the reopened session (the F151 ordering)
core/crates/keepclone-core/tests/application_view.rs:
  three new tests (view-0 InsertText refused, view-0 Backspace refused,
  a read after the reset answers view > 0 and a keystroke under it
  lands at its offset in the pulled text); the view-0 arrangement closes
  and reopens the note after the import; the horizon run shared as
  runs_past_the_horizon; pulled() is the other device's body, which
  proves the reset; assert_the_old_view_is_spent now asserts
  view() > drawn instead of view() == 0
core/doc/architecture/application-api.md:
  one bold paragraph under "An offset is counted in the view the
  operation names"; no new trap block
```

## Tests

- Red at `d172a3a5` (tests only): all six `reset` tests fail, the two
  view-0 operations answering `Edited` (40-log.md).
- Green after the fix; mutation (default-log insert restored) turns the
  same six red with the base's messages.
- Gate: fmt clean, clippy `-D warnings` clean, `cargo test
  --no-fail-fast` 1261 passed / 0 failed / 46 ignored over 80 binaries
  (base 1258); the grep and diff-stat lines as the plan expects; `cairn
  arch check` unchanged from the base.
- No device step: a fork under a live editor with keystrokes in flight
  cannot be staged by hand.

## Documentation

`application-api.md`'s view-log section gains the reset paragraph; the
trap block and T045's bound paragraph are untouched. No ADR: the
decision is local to the log and recorded in its doc comments.

## Deviations

- Status in `00-meta.yml` left untouched and `roady task review` not run:
  in this run status changes are the lead's.
- The two commits were made on the branch, as the lead asked.

## Follow-up

- `B152` (v2.1, default open to veto): keystrokes refused across a reset
  are lost, as the description names; after this they damage nothing.
- The plan's finding stands, unfiled here: a note closed under a live
  editor (`copy_review_screen`'s dispose) reopens with a log at 0, so a
  keystroke naming 0 between the reconcile's `OpenNote` and its read is
  applied unrebased. The view-0 arrangement in these tests uses exactly
  that close-and-reopen to reach view 0.
- `F151` must keep `forget_reset_views` ahead of any operation served
  against a reopened session; the doc comment says so.
