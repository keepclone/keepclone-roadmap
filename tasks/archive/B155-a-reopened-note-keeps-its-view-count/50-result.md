# Result

## Commit

Committed on `fix/B155-a-reopened-note-keeps-its-view-count` as
d4517683:

```text
fix(editor): never issue a note's view twice, so a reopen refuses old draws

A note closed and opened again got a fresh view log at view 0. A screen
still drawing it from before the close - the copy review's late
CloseNote closes the session an editor opened meanwhile - names 0 when
it has only typed since its read, so its keystroke was taken for
current and written unrebased into text a pass moved while the note
was closed; a higher view was taken too once the new log counted up to
it.

The facade now keeps one floor for the process, one past the highest
view any dropped log reached, and every log starts there. A close, a
Start and a fork reset each retire the note's log and raise it, so
every earlier view is ViewOutOfDate whatever its number. B151's
in-place restart becomes the same rule and goes.

Closes B155
```

## Summary

No view number is issued twice for a note in a process. `Editors` holds
a `floor`; `retire` drops a log and raises the floor past its view,
`renew` retires and makes a log at the floor, `log` makes one on demand
at the floor. `open_note` (a note not held), `close_note`,
`close_every_editor` and `forget_reset_views` go through them; how a
view is judged (`holds`, `is_current`, the rebase) is unchanged.

## Changes

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  Editors.floor with its doc (the rule, why the core cannot tell a
  reopen from a fresh open, that a new Application starts it at 0);
  retire, retire_all, renew, log; the module head, open_note,
  close_note, close_every_editor and forget_reset_views doc comments
  say what each does to earlier views.
core/crates/keepclone-core/src/application/view_log.rs:
  ViewLog::starting_at; restart removed; the struct doc says a log
  starts at the view it is given and why.
core/crates/keepclone-core/tests/application_view.rs:
  Window::closed / opened; five reopen tests (one through a Start);
  B151's view-0 reset
  arrangement re-founded on a note the other device wrote and the
  shell first opens after pulling it.
core/doc/architecture/application-api.md:
  "What `Start` does to a session": a note closed and opened again
  answers a view past every one drawn before; the reset paragraph under
  "An offset is counted in the view the operation names" restated as
  the one rule (a view number is never issued twice for a note in a
  process).
```

## Tests

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:                 1302 passed, 0 failed, 49 ignored
                                           (base: 1297 passed, 0 failed)
application_view reopen:                   5 passed (the first four red
                                           at the base)
application_view reset:                    6 passed, both view-0 ones
greps (default/or_default, fn restart, "the shell draws view 0"):
                                           nothing
git diff --stat mobile, document, bindings, messages.rs: nothing
mutations (log at 0 on open; reset without raising the floor):
                                           all ten reopen/reset tests red
mutation (Start clears the logs without raising the floor):
                                           the Start reopen test red
```

No device step, as the plan says: the reachable path needs the copy
review's `OpenNote` queued behind a pass, the person opening the same
note inside it, a remote change while it is closed and typing in the
reopen's gap.

## Documentation

The two paragraphs the plan names, inside the existing trap section;
no trap block added, no ADR touched.

## Known

The keystrokes sent in the reopen's gap are now refused and repainted
away by the read that follows (`B152`'s loss) rather than misplaced.

## Findings to file

- The copy review's late `CloseNote`
  (`mobile/lib/sync/copy_review_screen.dart:168-171`) closes a session
  an editor opened meanwhile on the same note: the editor loses its
  undo stack and carets and the keystroke that meets `NoteNotOpen`
  (nothing is misplaced after this task).
- A note that no longer reads loses its session in the refresh
  (`core/crates/keepclone-core/src/account/notes.rs:496-499`) but keeps
  its view log in `Editors.logs` until the next `Start` or open.

## Follow-up

None beyond the findings.
