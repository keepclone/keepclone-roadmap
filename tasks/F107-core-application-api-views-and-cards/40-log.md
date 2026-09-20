# Log

## Handoff after phases 1, 2 and 3 — 2026-09-21

Branch `feat/F107-application-api`, one WIP commit on top of the earlier
interrupted one. **Phase 4 is what is left**, and nothing in it has been
started: no `SyncPass`, no `reproject`, no event is ever raised
(`dispatch` returns an empty `Vec<CoreEvent>`), and no page is written.

### Read first

`core/crates/keepclone-core/src/application.rs` — the module doc names
the files. Then `tests/application.rs`, which is the specification in
executable form: 28 tests, every claim phases 1–3 name.

### The gate, at the end of phase 3

All four lines green, from `core/`:

```
cargo fmt --check                                            clean
cargo clippy --all-targets -- -D warnings                    clean
cargo test                                                   61 suites ok
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
                                                             clean
cairn arch check                                             10 notices, no error
```

The wasm target and a clang that can reach it are both installed here, so
that line ran for real.

### What the interrupted draft left, and what happened to it

The draft (commit `9f36d9b`) was further along than "mid phase 1": the
vocabulary, `Application`/`dispatch`, `views.rs` (including all four
sorts), `cards.rs`, `preview.rs`, `name_order.rs`, nine tests and the
two-device fixture were written, and — although no gate line had been run
on it — the whole of it was already green when the gate was first run
here. **It was kept.** Nothing was rewritten. What was added:

- phase 1: nothing. Every phase 1 checklist item and every claim it names
  was already pinned by the draft's tests. The baseline run is the only
  thing phase 1 was missing.
- phase 2: seven tests, and the fixture helpers they arrange through
  (`operate`, `body`, `attach` with a `FakeImage`).
- phase 3: `Document::remove_meta` and its half of the editor, the three
  `Account` methods, `application/notes.rs`, the retention window on the
  trash filter, and twelve tests.

### What each new file holds

```yaml
src/application/notes.rs:
  the note commands on Application — create (and close), a register, a
  label, a move, delete forever — and the trash window read off the
  settings record. The refusal that names a note lives here, because it
  is the only one that carries an id
src/account/notes.rs (changed):
  set_note_meta / set_note_label / move_note, and the private NoteWrite
  enum behind them: one value, two ways to apply it, because a note may
  be open. apply_to_note is the rule
src/application/views.rs (changed):
  admits() now takes the retention window's start; a trashed note
  stamped before it is in no view
tests/support/two_devices.rs (changed):
  operate(note, [NoteOperation]) — a batch with the note open and closed
  again; body(note, &["…"]) — one line each, answering where each line
  starts; attach(note, w, h) — a picture through the real path, over a
  FakeImage and eight PNG bytes
```

### Decisions the plan did not dictate

```yaml
Session::clear_meta:
  the plan's Boundaries list five things that move in the document crate
  and a Session method is not one of them. Without it a register cannot
  be cleared on a note an editor holds open, which is what
  set_note_meta(None) has to do. Added as a passthrough beside
  Session::set_meta; nothing else in that crate moved
document tests/support/mod.rs:
  its Recording fake implements Document, so the new trait method had to
  be delegated there or nothing in that crate compiles. The Boundary
  about tests/support/mod.rs is keepclone-core's, not this one's
Account::seconds is pub(crate):
  the trash window's start is now minus the window, and the application
  module is a sibling of account. Visibility only; no behaviour moved
the settings key is `trash_window_days`:
  what the Dart client already writes (settings_snapshot.dart). An
  integer; anything else, anything absent and anything ≤ 0 falls back to
  seven days rather than refusing, as the plan's Risks require
a rank that will not compute is Failure::Internal:
  move_note maps a RankError to AccountError::Record, which refusal()
  turns into Internal. It is reachable only by naming two neighbours
  that are not in that order, which is a shell defect and not a state a
  list branches on. Failure has no variant for it and guessing one is
  F109's to unpick
SetPinned/SetArchived write the value, never clear it:
  archived=false stores Bool(false) rather than removing the register.
  The Dart list filters on `archived == <bool>` and reads an absent
  register as false, so both spellings read alike
views do not follow a command yet:
  a view opened before a local command still answers what it answered.
  That is phase 4's reproject, so the phase 3 tests open their view
  after the command (`fresh_cards` / `fresh_ids` in tests/application.rs
  say so). Do not mistake it for a defect to fix elsewhere
```

### What in the plan turned out wrong

```yaml
the fold's example list is not reachable through labels alone:
  the plan says name_order's test is the doc comment's own list — Apfel,
  Ärzte, Öl, Ost, Stramm, Strasse, Straße, Übel, Uhr, Zoo. "Strasse" and
  "Straße" cannot both be labels of one account: keepclone-document's
  own labels record folds case and ß, so create_label answers None for
  the second. The test uses the whole list, asserts that exactly that
  one is refused, and pins the other nine in order. The pair's
  tie-break (compare_names falling back to the originals) is therefore
  unreachable through labels; it is also unreachable through the title
  sort, whose tie-break after the fold is updated_at desc and then the
  id, as the Dart repository has it. It stays in compare_names because
  a total order is what a sort needs, not because a test can see it
the "no usize" mechanical line hits a doc comment:
  grep -n "usize\|std::ops::Range\|cfg(" over messages.rs is specified
  to print nothing and prints line 9, which is the sentence explaining
  why every count is u32. No code matches. Phase 4 decides: either the
  line grows a `| grep -v '^[0-9]*://'`, or the sentence is reworded.
  Do not delete the sentence to satisfy a grep
tests/support/two_devices.rs is not where the plan's paths say:
  the plan writes core/crates/keepclone-core/tests/support/two_devices.rs
  and that is where it is; noted only because the file is declared with
  #[path] from tests/application.rs and does not go through
  tests/support/mod.rs, which is untouched as the Boundaries require
```

### Follow-ups (not done, not this task's)

- `is_image` on a card is `mime.starts_with("image/")`, and
  `attach_picture` admits nothing else, so the flag is constant today.
  It earns its place when a non-picture attachment exists; until then no
  test can tell it from `true`.
- A projection reads every note whole and builds a card for each, once
  per view per open. Named in the plan's Risks and unchanged here; an
  index is the follow-up when an account is large.

### For phase 4

- `moved_range` is not written. `views.rs` holds `View { sort, filter,
  cards }` and the cards are what a diff compares, which is the point.
- `Origin`, `CoreEvent` and `PassOutcome` are declared in `messages.rs`
  and used nowhere. `dispatch` already takes a `command_id` and ignores
  it (`let _ = command_id;`) — that is the line to replace.
- `Command::SyncPass` falls through to `not_wired_up` in
  `application.rs`, which is the only command that still does.
- The convergence claim (restore versus trash, `SetColour(None)` versus
  a colour) is the one that exercises `Document::remove_meta` across two
  devices; the fixture hands out two `Device`s or two `Shell`s over one
  `FakeServer` and one `ManualClock`, and
  `deleting_a_note_for_good_leaves_nothing_for_a_later_pass_to_pull` is
  the worked example of driving both.
- `du -sh core/target` at the end of phase 3: **13G**.

## Phase 4 and the close — 2026-09-21

Phase 4 is done and the whole gate is green. Nothing in phases 1–3 was
rewritten; the phase 3 tests that open their view *after* a command are
still valid, because opening a view projects it fresh, and the new
claims are what pin a view following one.

### The baseline, before the first edit

Every gate line was already green at the end of phase 3 and was re-run
here unchanged: `fmt --check` clean, `clippy --all-targets` clean,
`cargo test` 61 suites ok, the wasm clippy line clean, `cairn arch
check` 10 notices and no error. The mechanical lines all printed
nothing, the corrected `usize` line included — the plan's
`| grep -v "^[0-9]*: *//"` does filter `messages.rs` line 9, so that
open question from phase 3 is closed by the plan's own current text and
the sentence about `BigInt` stays.

### Decisions the plan did not dictate

```yaml
a reprojection that will not build keeps the view it had:
  reproject has no channel to carry an AccountError — the reply is
  already decided by the time it runs, and a pass's reply is its
  outcome. A view whose projection fails therefore keeps the cards it
  last answered and raises nothing, rather than emptying itself. A list
  gone blank is worse than one a moment stale, and the next command that
  reads the account fails in the caller's hands where it can be
  answered. Written on the API page under the projection
dispatch splits on "does this command move the account":
  moves_the_account() is the one predicate dispatch branches on. A read
  raises no event and a write always may, and TrashWindow moved out of
  the write half because it only reads the settings record. The
  not_wired_up arm became not_a_write: nothing reaches it now, and it
  says which half was wrong rather than answering something plausible
the PassOutcome conversion is hand-written in the native half:
  messages.rs carries no cfg and the facade's PassOutcome is native, so
  a From impl in either direction would drag one into the other. One
  outcome_of() beside Application instead
a refusal raises no event:
  a refused command moved nothing, so there is nothing to diff. Pinned
  by an assertion added to the existing refusal test
the range runs over both lengths:
  moved_range names positions in the union of before and after, so a
  view that shrank names the rows its cards left behind — `to` may be
  past the new cards' end. That is what tells a shell to drop them
an extra test the checklist did not name:
  a_cleared_register_reaches_the_other_device. Without it the
  convergence claim can hold vacuously: a clear that never crossed the
  wire would leave both devices agreeing on the value that was never
  cleared. It pins that removing a key from the Loro map produces a
  delta the other device applies
```

### The convergence result

Both claims hold, first run, with no change to `remove_meta`:

```text
a_cleared_register_reaches_the_other_device            ok
a_cleared_trash_stamp_converges_with_one_written_elsewhere  ok
a_cleared_colour_converges_with_one_set_elsewhere      ok
```

A clear against a concurrent set lands on one of the two on both
devices, whole, and the note stands in the same view on both. Nothing in
`keepclone-document` moved in this phase — the plan's Risk about "new
ground for this document" is discharged by the tests rather than by a
fix, and the document page now states the rule beside the register's
last-writer-wins paragraph.

### Carried over from phases 1–3

The decisions above the earlier handoff records still stand as written —
`Session::clear_meta` and the document crate's `tests/support/mod.rs`
delegation, `Account::seconds` becoming `pub(crate)`, the
`trash_window_days` settings key and its fallback, a rank that will not
compute being `Failure::Internal`, and `SetPinned`/`SetArchived` writing
the value rather than clearing the register. So do the three "what in
the plan turned out wrong" entries.

### Follow-ups (not done, not this task's)

- A projection walks the account and builds a card per admitted note,
  once per open view per command or pass. Named in the plan's Risks and
  on the API page; `T027` is the task that places an index.
- `is_image` on a card is still constant, because `attach_picture`
  admits nothing but a picture. It earns a test when a non-picture
  attachment exists.
- `Account::create_note` mints a rank above every note and
  `account/notes.rs` now also writes one between two neighbours, but
  ADR-0015's `binds:` names only `src/application/**` of this crate, as
  the plan specified. A later pass over that ADR may want the facade's
  notes file too.

### The close

One commit on `feat/F107-application-api`, squashed onto `main`; the
proposed message is in `50-result.md`. `du -sh core/target`: **12G**.
