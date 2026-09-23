# B086 plan: a lifecycle flush raises `NoteChanged`

## Analysis (at `628429a`)

- `shell_lifecycle` (`application/sync.rs:190`): `Foreground` restates
  only; `Background`/`GoingAway` run `flush()` → `flush_on_exit`, then
  `reproject(Remote)`, `restate()`. A refusal raises nothing.
- `exit_flush` (`keepclone-sync/src/pass.rs:147`) pulls and refetches
  reset notes only when the last pull is 60+ days old; else seal+push.
  It never downloads (the transfer runs beside it, ADR-0014 §7).
- `refresh_open_notes` (`account/notes.rs:373`) then marks an open note
  on an applied import, a fork reset or a purge; `changed_notes`
  (`application.rs:263`) drains the marks and runs `forget_reset_views`.
  Without it a reset note's old view numbers stay rebasable until the
  next pass: wrong offsets, silently.
- Missing by oversight: F109's review listed it with `transfer()`
  (T031); F125 (`e9f2ba1`) fixed only `transferred` (`sync.rs:273`).

## Implementation strategy

In the flush arm, between `reproject(Remote)` and `restate()`, extend
the events with `changed_notes(Remote)`, as `transferred` does. An
existing event: no message or binding change. Rejected: the call in
`flush()` (it answers a `Reply`); one event per open note (redraws
editors that did not move, the P3.4 rule).

## Open to veto (defaults taken)

| Question | Default | Why |
| --- | --- | --- |
| Notices on a flush | no | a background shell may drop them unseen |
| `AttachmentsArrived` | no | a flush downloads nothing |
| `LabelsChanged` | no | F142 defers a flush's labels to the next pass |
| Reset test (AC 4) | yes | fixture exists; the worse half of the bug |
| Striking T031's line | not here | result names it; a task-update strikes it |

## Files to modify

- `core/crates/keepclone-core/src/application/sync.rs`: call, comment.
- `core/crates/keepclone-core/tests/application_sync.rs` (or beside a
  reused fixture: `application_editor.rs`, `application_view.rs:796`).
- `core/doc/architecture/application-api.md`: events yaml (`:994`) and
  "The order is fixed" (`:1008`): a flush raises views, open notes,
  status; no notices, arrivals or labels.

## Checklist

- [ ] Write the tests below; see each fail against `628429a`'s code.
- [ ] Add the call and its doc comment; update `application-api.md`;
      run the gate; `50-result.md` names T031's line as closed.

## Load-bearing tests (claim | mutation a reviewer repeats)

- A flush that pulled an edit to an open note raises one
  `NoteChanged { Remote }` for it, after every `ViewChanged`, before
  `StatusChanged` | delete the call; move it after `restate()`.
- A flush that moved no open note raises none | raise one per note
  `holds_note_open` answers.
- The pass after that flush raises no `NoteChanged` for the change |
  raise from the marks without draining them.
- After a flush reset an open note, an edit naming the view drawn
  before is `ViewOutOfDate` and writes nothing | delete the call.
- `Background` and `GoingAway` both raise it | gate it on one event.

## Boundaries

- Core only: `sync.rs`, its tests, `application-api.md`. `CoreEvent`,
  `messages.rs`, bindings, `mobile/`, `keepclone-sync`, `account/`,
  `pass()`, `changed_notes`, `transferred` stay as they are.
- F142 seam: its `LabelsChanged` goes in `pass()`/`write_and_follow`;
  add no labels compare to the flush. If F142 lands first, keep order.

## Definition of done (touch the sources first)

```sh
export CARGO_TARGET_DIR={keepclone}/keepclone/core/target
cd core && cargo fmt --check                          # clean
cd core && cargo clippy --all-targets -- -D warnings  # clean
cd core && cargo test                                 # all green
git status --porcelain -- core/bindings/flutter/src/frb_generated.rs \
  mobile/packages/keepclone_core/lib/src/rust/        # prints nothing
grep -c "self.changed_notes(" core/crates/keepclone-core/src/application/sync.rs
# 2 (transferred and shell_lifecycle; 1 today)
```

## Risks

- A flush that does not pull (last pull under 60 days) passes vacuously.
- `restate` may raise nothing: assert order where the status moves.
