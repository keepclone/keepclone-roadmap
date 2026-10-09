# Log

- 2026-10-09 lead: prepared with no signal, readied. First core task of the session: runs in the agent2 slot (core/target 44 GB, under the 50 GB rule), launched after T117 lands (shared open_notes_view_test.dart). The bindings regeneration is a core-slot resource; nothing else regenerates them at the same time.

## Execution (executor, core slot)

- Branch `fix/T030-say-when-a-note-list-is-out-of-date`, cut from
  `7d57e193` (main). The brief named the slug `say-when-a-list-is-behind`
  and also said to use the task directory's slug; the directory's won.
- Plan assumptions, checked against `7d57e193`:
  - `View::current` is `None` only after a failed update: held.
    `View::new` goes through `View::redraw`, which sets it; `follow` is
    the only place that writes `None`.
  - Every failure `follow` meets is a local store fault: held. The
    reading and the walk read `Account` only (`note_changes_since`,
    `attachment_standing`, `labels_snapshot`, `notes`, `newest_change`).
  - `view_count` and `view_window` are reached only from `dispatch_now`:
    held (grep over `core/crates` and `core/bindings`).
  - The V7 test is the only one that breaks a view's update on purpose:
    held. The other row breakers (`support/unreadable_note.rs`, used by
    `application_view.rs` and `account_sync.rs`) break a note under an
    open editor; the full `cargo test` passes with the change.
  - Only `OpenNotesView` reads a view: held (`ViewCount`/`ViewWindow`
    appear in `mobile/lib` only there).
  - `_Account` can refuse a count and stop refusing, and can raise a
    `ViewChanged`: held after T117 (`refusingCountWith`,
    `account.core.raise`).
- `readable` (the shared front of both reads) calls `forget_changes`
  after a successful retry, for the reason `open_view` does: the walk
  filled the index, and the rows the database numbered slow the status
  queries until trimmed. Not in the plan; it changes no current view's
  path.
- Dead end: the empty-view test first broke the row before opening the
  empty label view. `OpenView` refuses over the same fault (as the plan
  says), so the setup now opens every view first and breaks the row
  after (`Broken::damage`).
- The shell test sits before the last test of the file, beside the
  other refusal test, not at the very end.
- Regeneration: the first run changed only doc lines in
  `third_party/keepclone_core/application/messages.dart`; a second run
  gave the same hashes for all nine generated files; `mobile/.fvmrc` was
  left unchanged.

- 2026-10-09 lead: executor tip 641e4086 over 7d57e193; rebased onto 12fc8927 (main after B062) with no conflict, tip 69dc4fa2; reviewed at 69dc4fa2 in the agent3 slot. The executor folded in a change-table trim after a successful retry read (logged); no signal reported.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 2 nits (in the result under Noticed), no RFC; the reviewer ran every probe itself in the agent3 slot. Tip 69dc4fa2, one commit over 12fc8927 (main); accepted.
