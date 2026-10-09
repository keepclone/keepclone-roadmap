# T033 — plan

## Open to veto

Prepared under a lead; the maintainer was not in the session. Each row
is a default taken where the task left a choice.

| # | Question | Default | Why | Rejected |
|---|---|---|---|---|
| V1 | What does a refused `Start` leave? | Every session closed: the loop goes on past a failed seal and answers the first failure | One Try again always cures it, whatever the store does; a 6-line change in one function; no engine change | All-or-nothing in one transaction (below); writing today's id-order split into the API page |
| V2 | Does `Start` still refuse when a seal failed? | Yes, as today | The shell already handles it (start screen, Try again); a store that refused a write is a fault the person hears of; sign-out needs the error anyway | Answering `Started` and dropping the error, as the trash emptying does: the core would fail silently and `Start` would change contract |
| V3 | Does the refusal name the notes it could not seal? | No; no core message changes | Nothing stays open, so there is nothing for a shell to act on; the bindings are not regenerated | A `Failure` carrying note ids: a message change for a case no screen draws |
| V4 | Sign-out shares the function. In scope? | Yes: its comment and the API page's sentence are made true, and a test holds it | One function, one rule; leaving the sign-out comments false is the same fault | A second task for the sign-out half |
| V5 | A refused single-note `CloseNote` has the same flaw: `Account::close_note` drops the session before the seal write, yet `close_note_and_restate` says "a close that was refused moved nothing" and restates nothing. In scope? | Yes (the lead's addition): the claim follows the code as V1 does for the loop — the note's session is gone, the seal failed, the status is restated, and the refusal is the answer. Its own test in `tests/session.rs`; the doc on `close_note_and_restate` and the API page say so | Same flaw, same file, same fix shape; a refused close that restates nothing leaves a trashed note that waited for being open unnamed by the schedule until another write reads the trash | Keeping the session until the seal commits: changes `Account::close_note`'s order and needs the store to refuse twice before a person can leave the note; a separate task |

## Analysis

```yaml
core/crates/keepclone-core/src/application.rs:610   Application::start
  self.views.clear()
  self.close_every_editor()  -> Reply::Started | Reply::Refused

core/crates/keepclone-core/src/application/editor.rs:204  close_every_editor
  editors.held.clear(); editors.answered.clear(); editors.retire_all()
  account.close_open_notes()

core/crates/keepclone-core/src/account/notes.rs:402   Account::close_note
  open_notes.remove(id)          # session gone before the write
  engine.close(id)?              # keepclone-sync engine.rs:850

core/crates/keepclone-core/src/account/notes.rs:412   close_open_notes
  for id in open_note_ids(): close_note(&id)?   # stops at the first error

core/crates/keepclone-sync/src/engine.rs:850   SyncEngine::close
  open_records.remove; kept.forget       # in memory, first
  transaction(bring_due_forward)         # the only part that can fail
```

- **What can fail is one write**: `bring_due_forward` (engine.rs:1406)
  moving a record's `due_at` to now. It touches the row only when the
  note owes an edit due later than now. A failure loses nothing: the
  edit is stored and a pass picks it once `due_at` passes
  (keepclone-sync `store.rs:190`, `due_at <= now`), one cadence after
  the last keystroke (5 s by default, ADR-0016).
- **Today's split after a refusal**: the notes before the failing one
  in id order are closed and sealed; the failing one is closed and not
  sealed; the ones after it are open in `Account::open_notes` and the
  engine's `open_records`, keep their undo stacks, and have lost every
  caret and view log (`close_every_editor` drops those first). The next
  edit to one of them meets `ViewOutOfDate`; the shell re-reads and goes
  on.
- **Callers of `close_every_editor`**: `Application::start` and
  `Session::closing` (session.rs:548), which every sign-out and the
  server's drop go through. `closing` on an error puts the application
  back and refuses (the sign-out) or raises nothing (the server's drop,
  session.rs:507-512).
- **What the person sees**: a refused `Start` is the start screen's
  `StartStop.other`, "keepclone did not start. Try again."
  (`mobile/lib/start_screen.dart`). A second `Start` with notes open
  happens on a hot restart, or when Android rebuilds the screen inside
  a process it kept while a note was open. Rare, as D023 triaged it.
- **False statements today** (each corrected by this task):
  - `application.rs:601-609`, doc on `start`: success path only.
  - `session.rs:239-247`, comment in `Session::start`: "a session that
    could not be sealed is not a session that has been dropped".
  - `session.rs:519-528`, doc on `closed`: "a close that fails hands
    the account back untouched".
  - `application-api.md:367-369`: "`Start` itself refuses nothing".
  - `application-api.md:2777-2781`: "a sign-out refused because an
    editor would not seal writes nothing".
- **Test seam that exists**: a SQLite trigger that refuses every
  `UPDATE` of one note's row in `sync_records` — `refuse_writes_of` and
  `stop_refusing_writes` in `tests/session.rs:1037-1058`, used by
  `a_refused_sign_out_leaves_the_transfer_in_flight` (:1063). It fires
  only when the seal writes, so the note must owe an edit due later
  than now — the frozen test clock gives that after a keystroke.

## Implementation Strategy

1. **`Account::close_open_notes` closes every session.** It calls
   `close_note` for each open id, keeps the first error, and returns it
   after the loop. Its doc comment says that a seal that fails leaves
   that note closed with its edit due on its cadence, and that the
   error returned is the first one.
2. **No change to `close_every_editor`'s body or to `start`'s body.**
   Both already drop everything in memory before the account call and
   answer the account's error. Their doc comments gain what a refusal
   leaves: every view dropped, every session closed, and the edit of a
   note whose seal failed due on its cadence.
3. **The two `session.rs` comments** say the new truth: a refused inner
   `Start` has closed every editor, and the phase is left for the next
   `Start` to settle; a close that fails hands the account back with
   every editor closed rather than giving the database up, and the next
   sign-out goes through.
4. **`application-api.md`**: `:367-369` says `Start` refuses only when
   the store refuses a seal; "What `Start` does to a session" (`:1020`)
   gains one paragraph on a refused `Start`; `:2777-2781` says a refused
   sign-out has closed every editor and leaves the pass in flight.
5. **Tests**, the claims each must prove (the mechanism is the
   executor's), in `tests/session.rs` beside
   `a_restart_drops_the_editor_sessions_and_keeps_the_account_open`,
   reusing its trigger helpers:
   - with three notes open and typed into, and the seal of the first
     in id order refused, a `Start` is refused and afterwards none of
     the three answers as open;
   - the two notes whose seal was written owe their edit at once (a
     pass with the clock unmoved sends them); the refused one does not;
   - once the store stops refusing, the next `Start` answers `Started`;
   - a sign-out refused the same way leaves no editor open, and the
     next sign-out answers `Done`;
   - the first test fails on the unchanged tree. Record that in
     `40-log.md` with its output.

Rejected on the way:

- **All-or-nothing**: bring every open record due in one transaction,
  and drop the sessions only once it commits. It makes "a refused
  `Start` changed nothing" true, which is what the two `session.rs`
  comments describe. But a store that keeps refusing (full disk,
  read-only file) then refuses every `Start` until the app is killed:
  the person sits on "did not start" with a Try again that never works.
  It also needs a new `SyncEngine` method in `engine.rs`, which T031
  and T032 both edit.
- **Write today's split into the API page**: the split follows id
  order, so a shell could not act on it without asking which notes are
  open, and no command answers that.
- **Name the unclosed notes in the refusal**: nothing stays open under
  V1.

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  close_open_notes (:406-417): the loop and its doc comment
core/crates/keepclone-core/src/application/editor.rs:
  close_every_editor's doc comment (:197-203) — no code
core/crates/keepclone-core/src/application.rs:
  start's doc comment (:601-609) — no code
core/crates/keepclone-core/src/application/session.rs:
  the comment in `start` (:239-247) and the doc on `closed` (:519-528)
  — no code
core/crates/keepclone-core/tests/session.rs:
  the new tests, beside :1797
core/doc/architecture/application-api.md:
  :367-369, the section at :1020, :2777-2781
```

No core message changes, so the Flutter bindings are not regenerated.
No mobile file changes: the start screen already treats a refused
`Start` as "did not start. Try again."

## Task Checklist

1. Check the assumptions under "Definition of done" against the tree.
2. Write the `Start` test; run it on the unchanged tree and record in
   `40-log.md` that it fails, with its output.
3. Change `close_open_notes`.
4. Write the remaining tests; run the three product checks.
5. The doc comments (step 2 and 3 of the strategy).
6. The three places in `application-api.md`.
7. Write `50-result.md`.

## Boundaries

- **Do not change `Account::close_note`'s code** (notes.rs:402-405).
  The single-note `CloseNote` path (`application/editor.rs:172-196`) is
  changed only as V5 says: `close_note_and_restate` restates after a
  refused close too. (This row first kept the whole path out; the
  lead's V5 took it in.)
- **Do not change `SyncEngine::close` or `bring_due_forward`**
  (keepclone-sync `engine.rs:850-856`, `:1406-1419`). T032 holds them
  as a boundary too, and T031 edits the doc next to them.
- **Do not change `Reply`, `Failure` or any other type in
  `messages.rs`.** A message change regenerates the bindings, which
  T030 and T031 also regenerate.
- **Do not change what a successful `Start` does**: the order views →
  editors → trash emptying → announce in `start_and_announce`
  (application.rs:638-648) stays, and a refused `Start` still empties
  nothing and announces nothing.
- **Do not edit the `Command::Start` row of the yaml block in
  "`Start` settles the phase"** (application-api.md:2824-2835). T031's
  S19 rewrites those lines.
- **Do not change the session's revocation path**
  (`the_server_signed_this_device_out`, session.rs:503-516). It swallows
  a refused close on purpose; T035 owns that path.
- **No change under `mobile/`.**

## Definition of done

Product checks (core only):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree, to check before the first edit:

- `close_every_editor` is called only from `Application::start` and
  `Session::closing`.
- `Account::close_open_notes` is called only from `close_every_editor`.
- `SyncEngine::close` can fail only in its transaction, after it has
  dropped the record from `open_records` and `kept`.
- No test today asserts that a note stays open after a refused `Start`
  or a refused sign-out.
- `tests/session.rs` still holds `refuse_writes_of` and
  `stop_refusing_writes` near :1037.

## Shared with tasks in flight

```yaml
T030 (in review; core and mobile):
  application.rs — view_count, view_window, follow; this task edits only
    start's doc comment. Different functions.
  application-api.md — "The projection, and how a range is computed";
    this task edits :367-369, :1020-1026, :2777-2781. Different sections.
T031 (ready, after T030; core and mobile):
  account/notes.rs — S10 in apply_to_note (:1328-1335); this task edits
    close_open_notes (:406-417). Different functions.
  application/editor.rs — S14, S15, S16 elsewhere in the file; this task
    edits one doc comment at :197-203.
  application/session.rs — no item in the code; S22 moves a paragraph
    of account.md under a trap binding session.rs. No shared lines.
  tests/session.rs — S18 at :1463; this task adds tests near :1797.
  application-api.md — S19 rewrites :2827-2832, the Start row of the
    phase yaml. This task edits :2777-2781, just above it: close, so
    whichever lands second rebases and reads the passage whole.
T032 (being prepared; core):
  engine.rs, pass.rs — not touched here.
  application-api.md — the trap at :1238-1277. Different section.
```

## Risks

- **A test that cannot fail.** The trigger fires only when the seal
  writes; a note that owes nothing, or a clock that moved past its due
  time, makes the refused note close cleanly and the test pass on the
  old code. Shown by the `Start` test failing on the unchanged tree
  (checklist step 2).
- **The refused note sorts last.** Today's loop also closes every note
  before it, so a test whose refused note is last in id order passes on
  the old code. Shown by the same failing run.
- **A pass races the seal assertion.** "Owes its edit at once" read
  through a pass is only meaningful with the clock unmoved; a clock
  that advanced a cadence makes every edit due anyway. Shown by the
  refused note's edit *not* reaching the server in the same pass.
- **The merge with T031 on application-api.md around :2777-2835** drops
  one side's words. Shown by reading the passage whole after the rebase.
