# Plan

## Open to veto

Closed by the preparer under a lead, each with the best-grounded
default.

| # | Question | Default | Why | Rejected |
| --- | --- | --- | --- | --- |
| V1 | Is T034 still needed? | **Deprecate it.** Every claim of the filed criteria is shown by an existing test (`10-description.md`, Context). If the maintainer keeps it, this plan is the task. | The filed claim — "every fork test runs with no editor holding the note" — was already wrong at filing: `an_open_note_a_fork_resets_is_opened_again_on_the_accounts_state` (F098, 2026-09-17) opens the note, types, forks, and checks notice, copy and reset. B041, B093, B157 and F151 added what the shell is told. What is left is one combination, and its parts share no state: the notice is read from the store's notice rows (`rows.rs:154`) whatever is open; the copy is decided from the row (`fork.rs:154`) whatever is open. | Keep the filed criteria: they would be met by pointing at tests that exist. |
| V2 | If kept: which layer? | **The facade** (`keepclone-core`'s `Application`, what a shell drives). | It is the one layer where the combined case has no test; the account and engine layers have it. | The account layer: a third copy of `an_open_note_a_fork_resets_...`. The engine: the session is not there. |
| V3 | If kept: open-note text due or not yet due when the fork arrives? | **Not yet due.** The person types, and the pass starts before the cadence runs out. | A person typing keeps `due_at` ahead of every pass (`engine.rs:860-864`); it is the state an open note is in. Every horizon-fork test has the edit due or in the outbox. | Due: the account test already covers it. |
| V4 | If kept: which file? | **`core/crates/keepclone-core/tests/application_view.rs`**, beside `a_note_a_fork_reset_forgets_what_was_counted_against_it`. | It holds the open-window fork fixtures (`a_window_a_fork_will_reset`, `runs_past_the_horizon`, `pulled`) and no task in flight edits it. | `application_record.rs`, beside the tombstone version (B088): its fixtures build the tombstone case, not the horizon one. `account_sync.rs`: wrong layer. |
| V5 | If kept: does a failing test get fixed here? | **No. Stop and report it.** A failure means typed text is lost or the person is not told — data loss in `keepclone-sync`/`keepclone-core` source, which this task does not change. | The task is a test; a fork defect is a change to sync behaviour with its own review. | Fix in place: a behaviour change under a test-only task. |

## Analysis

The tree at `aea760ac`.

```yaml
the pass order (keepclone-sync/src/pass.rs:1-33):
  4 pull       a note behind the horizon forks (fork.rs behind_horizon)
  5 fetch      the forked note's rows again
  7 bring open records due   seal_open_records (engine.rs:875),
                             called at pass.rs:429 — after the pull
  8 seal, 10 push            the copy is queued to push now

the fork (keepclone-sync/src/fork.rs):
  behind_horizon :60   copy only if owes_an_edit
  owes_an_edit   :154  due_at.is_some() || outbox rows — a due_at in
                       the future counts
  reset row            refetch_due; the id lands in reset_records
                       (engine.rs:443), drained by take_reset_records
                       (engine.rs:1133)

the open session (keepclone-core/src/account/notes.rs):
  refresh_open_notes :558  a reset id reopens, others import
  reopen_reset_note  :587  drops the session, reopens on the reset row,
                           marks the note changed and reset
the facade (keepclone-core/src/application):
  editor.rs:495 forget_reset_views  renews the note's view log, so
                                    every view drawn before is
                                    ViewOutOfDate
  rows.rs:154                       one NoticeRaised per copy not yet
                                    told
```

Tests that already show each part: `10-description.md`, Context.

The gap, if kept: no facade test has an open editor note with text not
yet due when a horizon fork arrives, and checks in one pass both events,
the reset note, the copy's text, the stale view and the other device.

## Implementation Strategy

Only if V1 is vetoed. One test in `application_view.rs`, built from that
file's own fork fixtures: the shell's window has drawn the note, the
other device runs past the horizon, the shell types into the open note
without the clock passing the cadence, and one pass runs. The test
names the behaviour (for example "text typed in an open note when a fork
arrives is kept as a copy and the shell is told").

What it has to show, from the pass's events and reads after it:

- one `NoteChanged { origin: Remote }` for the note and one
  `NoticeRaised` naming the note and a copy id different from it
- the note reads as `pulled()`: nothing typed here is in it
- the copy holds the typed text
- the view drawn before the pass answers `ViewOutOfDate`
- after the other device's pass, it holds the note as `pulled()` and
  the copy with the typed text

Rejected: a parameterised test over open and closed notes ("detected
exactly as with no session") — the closed case is pinned at three
layers already, and a shared driver for two different fixtures costs
more than it reads.

## Files to Modify

```yaml
core/crates/keepclone-core/tests/application_view.rs:
  one test, and any helper it needs kept local to this file
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the test.
3. Confirm it can fail: with the copy decision or the notice broken in
   a scratch edit that is reverted, the test fails on that claim.
4. Run the core's product checks.
5. If the test fails on the unchanged tree, stop: V5.

## Boundaries

- **No file under `core/crates/*/src` changes.** The task is a test.
- **No existing test changes**, and none of the fixtures in
  `core/crates/keepclone-core/tests/support/` (`two_devices.rs`) —
  shared by most facade tests. A helper goes in `application_view.rs`.
- **Do not touch** `tests/session.rs` (T031, T033),
  `tests/application_sync.rs` and `tests/application_rows.rs` (T031).
- **No live test.** A live (`#[ignore]`d) version adds a by-hand run for
  a case the fake server already shows.
- **No doc change expected.** The behaviour is described in
  `core/doc/architecture/application-api.md` (the reset paragraphs near
  :1059, :1137, :2481-2493) and `doc/architecture/sync-loop.md`
  ("Forks"). Change a doc only if the test shows it wrong.

## Definition of done

Product checks (core only; no core message changes, so no binding
regeneration, and no mobile or backend checks):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree, to check before the first edit:

- `application_view.rs` has `a_window_a_fork_will_reset`,
  `runs_past_the_horizon`, `pulled` and `Window::edit`; `sync_as`
  (`support/two_devices.rs`) runs one whole pass, answers its events,
  and does not advance the clock.
- `owes_an_edit` (`fork.rs:154`) counts a `due_at` in the future.
- The pull runs before `seal_open_records` in a pass (`pass.rs:429`).
- A horizon copy is pushed in the pass that made it.
- No task in flight edits `application_view.rs`.

## Shared with tasks in flight

```yaml
written by T034:  core/crates/keepclone-core/tests/application_view.rs
                  — no task in flight names it
read, changed by others:
  T031 (ready):   account/notes.rs (S10, refresh_open_note — beside
                  reopen_reset_note, which this test drives),
                  keepclone-sync/src/engine.rs:860-864 (seal doc),
                  tests/session.rs, application_sync.rs,
                  application_rows.rs
  T033 (review):  tests/session.rs, application/session.rs,
                  application/editor.rs, account/notes.rs:402
  T035 (preparing): application/session.rs, application/messages.rs
```

No shared file is written. If T031's S10 lands first and this test
fails, the cause is in S10, not here.

## Risks

- **The test fails on the unchanged tree.** Then typed text is lost or
  the person is not told in the common fork case: V5, stop and report.
- **The fixture's typing reaches the server before the fork.** Then no
  copy is owed and the test shows nothing. What would show it: the copy
  claim fails, or the other device holds the typed text under the
  note's id.
- **A claim cannot fail.** Shown by checklist step 3.
