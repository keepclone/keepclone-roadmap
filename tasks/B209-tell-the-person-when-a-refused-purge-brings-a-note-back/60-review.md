# B209 — review, round 1

Reviewed 2026-10-09 at `bcc2a923` (base `e5d8095f`), in slot agent2,
detached; every probe reverted. Scratch outputs: `B209-review-*.txt`
in the reviewer's scratchpad.

## Criteria

```yaml
criteria:
  - criterion: one event naming the notes a refused delete brought back,
      in the step whose fetch applied them; tap and emptying alike; no
      reason
    shown: yes
    by: C1, C2, C3 and the engine's once-test; mutations run here - the
      account's notes filter dropped (V3 test red), the event after the
      status (C1, C2 red), every owed id named (both C8 tests red), the
      set never emptied (C6, C7, C9, C10 and the engine's once-test red).
      The variant has one field, note_ids.
  - criterion: the fork case raises the same event; its delete is not
      sent again
    shown: yes
    by: a_note_deleted_before_a_forks_refetch_is_named_once_never_resent
      (three passes, DELETEs [0]); red when the set is never emptied.
  - criterion: a temporary failure raises nothing and stays owed; an
      unraced delete raises nothing; no other device raises it
    shown: yes
    by: C4 red when an ended delete owes a fetch (pass.rs probe); C5;
      the laptop's events in C1/C2; C8.
  - criterion: a toast; one note has Open that opens it; nothing stored
    shown: yes
    by: S1-S3; Open doing nothing (S1 red), several given the one-note
      sentence (S2 red), the arm dropped (S1-S3 red). No migration, no
      table touched (diff stat).
  - criterion: the wording says changed on another device and back;
      no internal state
    shown: yes
    by: notes_list_screen.dart:236-243 matches V7 word for word.
  - criterion: ADR-0013 in V9's words; r4 unchanged
    shown: yes
    by: read against 30-plan.md H2; only ADR-0013 changed; cairn adr
      check no findings.
  - criterion: bindings regenerated; a second run changes nothing
    shown: yes
    by: run 1 left git status clean (equal to the commit); md5 of 9
      files equal after run 2; the "randomly pick one" filter prints
      nothing (4 known collisions).
```

## Findings

```yaml
findings:
  - what: RFC005's "a 400 stays as B182 left it" has no test. Made a 400
      owe a fetch, as a 409 does; nothing went red. With that change a
      400 would bring the note back and show "changed on another
      device", which is false for a 400. The two race files are already
      in the change, so the fold-in rule applies.
    shown_by: |
      core/crates/keepclone-sync/src/pass.rs:526, probe
        refusal.code().as_deref() == Some(RECORD_CHANGED)
            || refusal.status == 400
      cd core && cargo test --no-fail-fast -p keepclone-sync -p keepclone-core
        -> 1113 passed, 0 failed (56 binaries)
    asks: one test - the fake server answers the next record DELETE with
      400 applied_seq_invalid (no such hook exists today), and the
      record is forgotten, no records:fetch goes, and no
      DeletedNotesReturned is raised.
```

## Noticed

- V10 holds by reading (`_say` removes the current snackbar), but no
  test checks it: without `removeCurrentSnackBar` in
  `notes_list_screen.dart:521`, all 629 tests under `test/notes/list`
  pass. This is true of every `_say`, so it is not this task's own
  gap; B128 is close to it.
- ADR-0013:540 says the device shows "a short message with a way to
  open the note". With several notes there is no Open (V7). This is
  V9's own text, for the maintainer to read at the accept.
- notes-list.md:885 "emptied from the trash by its seven days" is
  hard to read. "after its seven days in the trash" says the same.

## The executor's additions

- The V3 held-rows test: the obvious reading. Without it, the
  account's filter could be dropped with every test still green.
- `delete_forever`'s doc: it said "with no notice", which this change
  makes false. Editing it follows "keep docs true".
- `notes_among` made `pub(super)`: the narrowest visibility that lets
  the method be reused.
- C10 set 60 days on: the exit flush pulls only after
  `HORIZON - margin`, so the plan's arrangement never fetches in the
  flush. Moving the clock is the only way to test the claim as the
  plan wrote it.
- A failed account read in `returned_notes` names nothing, as
  `raise_notices` does. This is logged as a choice and is a default.

None needs the lead.

## Re-derived on paper

- A refusal, then the fetch on this device: the 409 sets
  `refetch_due`. In step 5, `forget_refused_deletes` and
  `mark_fetched` run in one transaction, and the set is filled after
  the commit. `record_events` takes the set: once.
- The laptop that restored never holds a tombstone, so it is never
  owed a fetch and names nothing.
- A stop between the refusal and the fetch: `refetch_due` is stored,
  so the next process fetches the note and names it once.
- The exit flush: `fetched` fills the set and `pulled` does not take
  it. The first record step afterwards names the note.
- Two notes: one `records:fetch` with every id, so one `fetched` and
  one event.
- An ended fetch breaks before its transaction, so nothing is named
  and the fetch stays owed.

## The fakes

The fake server refuses a DELETE as `SyncController` does: 400 when
`applied_seq` is missing, not a number or below 0, and 409
`record_changed` over a live row above it. The Dart fake raises what a
test hands it. The real core never raises an empty `note_ids`, and the
shell handles that case anyway.

## Suites at bcc2a923

```yaml
cargo fmt --check:                         clean
cargo clippy --all-targets -D warnings:    clean
cargo test --no-fail-fast:                 1670 passed, 0 failed, 57 ignored (97)
dart format --set-exit-if-changed:         224 files, 0 changed
flutter analyze:                           No issues found
flutter test:                              1918 passed
flutter test tool/measure:                 5 passed; release library and
                                           second device, own stack
                                           keepclone-b209-review (8219/9219),
                                           taken down with down -v
bindings, two runs:                        identical; filter prints nothing
cairn adr check / arch check:              no findings
```

## Wording

Google Keep says nothing when a deleted note comes back. Its snackbar
with one action is the form used here. A person who does not know a
purge was refused still gets a true account in plain words: a note
they deleted was changed elsewhere and is back. They also get a way
to see which note. "Changed" covers a restore without naming one.

```yaml
exit: back
```
