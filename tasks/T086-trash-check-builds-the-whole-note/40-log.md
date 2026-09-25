# Log — T086

## Base and where the plan's lines moved

Branch `fix/T086-trash-check-builds-the-whole-note`, cut from `main` at
2b7ba28 (B118 landed there). The plan's line numbers are at 26eabe0;
at 2b7ba28:

```yaml
account/notes.rs:
  Account::note            282-287  (unchanged)
  Account::open_note       290-296  (B118: open_session is fallible)
  open_session             576-583  (reads the row for_editing)
  hold_session             587-595  (create_note's, was open_session)
  stored_note              606-613
application/notes.rs:
  stands_in_the_trash      88-92    (unchanged)
  delete_forever's Standing 164     (unchanged; the import stays)
keepclone-document:
  document.rs Document::meta 128, Document::note 138 (was 136)
  loro/document.rs LoroDocument::meta 379 (was 292)
```

None of the moves touches the seam: `note_meta` goes between `note`
and `open_note`'s doc comment as planned.

## Baseline at 2b7ba28

```text
cd core && cargo fmt --check                         -> clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings -> Finished, clean
cd core && cargo test                                -> first run:
  test a_tick_costs_the_same_late_in_a_session ... FAILED
  panicked at crates/keepclone-core/tests/keystroke_over_a_session.rs:450:5
  (load average 11.06 on the shared host at the time)
  the test alone right after: ok; a second full `cargo test`: every
  binary `test result: ok`, none failed
```

The tick guard is a debug-build timing ratio (late <= 2 x early) and
failed once on the base, under load, before any edit; it is not this
change's. It did not fail again in any later run.

## The measurement, before (2b7ba28) and after (the branch)

`cargo test --release -p keepclone-core --test keystroke_over_a_session
-- --ignored --nocapture --test-threads=1
what_a_keystroke_costs_over_a_session`. Both harness versions are the
same file (B118 landed before the base), so every arm ran; A0 and A
compared. Median µs, window 50.

| arm | row | before run 1 | before run 2 | after |
| --- | --- | --- | --- | --- |
| A0 | Edit N=0 | 933.8 | 893.1 | 844.3 |
| A0 | Edit N=1600 | 1087.9 | 1189.1 | 1110.2 |
| A0 | Note read N=0 | 207.4 | 189.7 | 214.8 |
| A | Edit N=0 | 5616.2 | 6279.5 | 5575.5 |
| A | Edit N=1600 | 13136.5 | 6346.5 | 5975.9 |
| A | Note read N=0 | 207.2 | 235.3 | 203.5 |

(A's N=1600 in before run 1 is the load spike: its whole row and its
Note read jump together, ratio 2.34; run 2 is flat.)

The Edit drops by 50-90 µs at N=0 on A0 and by nothing readable on A,
not by the ~200 µs the plan quoted. **The 200 µs is the facade's Note
read** (`Command::Note`: the account's note plus the message's
projection of it), not what the check paid. The check paid the
account's `Account::note` alone. Scratch run (a `T086-` test file,
release, one open 200-line note after 50 keystrokes, median of 500,
deleted afterwards):

```text
open note, 200 lines: Account::note  98.5 us, note_meta 0.39 us
open note, 200 lines: Account::note  98.3 us, note_meta 0.40 us
open note, 200 lines: Account::note 114.4 us, note_meta 0.45 us
```

So the check went from ~100 µs to under 1 µs per keystroke. That is
~10% of A0's ~0.9-1.1 ms Edit, inside its ±30% band on this host, and
~2% of A's 5.6-6.3 ms Edit (A's cost is the list view open over twenty
other notes, arm G without a view is 2.9 ms), where it cannot be seen.
A0's N=0 figure moved by about that much (844 against 893/934), which
is consistent with it but not proof of it.

## Mutations

Run with `cargo test -p keepclone-core --no-fail-fast --test
application_editor --test application --test application_copies`
for V1-V3, the full `cargo test --no-fail-fast` for V4-V5.

**V1, `stands_in_the_trash` returns `false`: red.** application.rs 2
failed (`a_list_command_on_a_note_in_the_trash_is_refused_and_changes_nothing`,
`a_second_trash_keeps_the_first_stamp_and_pushes_nothing`),
application_editor.rs 8 failed, the new test among them:

```text
test a_write_is_refused_exactly_when_the_note_reads_as_trashed ... FAILED
  left: [("never trashed", (false, false)), ("trashed here, open", (false, true)), ("restored, open", (false, false)), ("trashed here, closed", (false, true)), ("restored, closed", (false, false)), ("trashed again", (false, true)), ("trash pulled", (false, true)), ("restore pulled", (false, false))]
 right: [("never trashed", (false, false)), ("trashed here, open", (true, true)), ("restored, open", (false, false)), ("trashed here, closed", (true, true)), ("restored, closed", (false, false)), ("trashed again", (true, true)), ("trash pulled", (true, true)), ("restore pulled", (false, false))]
test result: FAILED. 56 passed; 8 failed
```

**V2, read `MetaKey::CreatedAt`: red.** application.rs 30 failed,
application_copies.rs 5, application_editor.rs 50, the new test and
`a_restored_note_takes_the_edit_it_refused_in_the_trash` among them.
Every note reads as trashed, so `trash()` itself answers `Done` and
writes no stamp; the new test shows it as a refusal with no stamp in
every state:

```text
  left: [("never trashed", (true, false)), ("trashed here, open", (true, false)), ("restored, open", (true, false)), ("trashed here, closed", (true, false)), ("restored, closed", (true, false)), ("trashed again", (true, false)), ("trash pulled", (true, false)), ("restore pulled", (true, false))]
test result: FAILED. 14 passed; 50 failed
```

**V3, read `MetaKey::Archived`: red**, the same 2 + 8 failures as V1
and the same left line in the new test.

**V4, `note_meta`'s open arm reads the stored row: red, not green as
the plan expected.** Every test the plan named stays green, but
application_sync.rs catches it through the row counter:

```text
test a_tick_that_moves_nothing_decodes_the_open_note_not_at_all ... FAILED
panicked at crates/keepclone-core/tests/application_sync.rs:2146:5:
  left: 1
 right: 0
```

The keystroke after the tick now decodes the open note's row once.
The plan's Veto table was wrong on this row; V4 is a veto, caught by
an existing test, and no measurement run was needed for it. The V4 row
and the sentence under the table in `30-plan.md` are corrected to say
so.

**V5, match `Ok(Some(_))`: green**, full `cargo test --no-fail-fast`
with no FAILED line, as the plan expected: no command writes a
non-integer stamp. The rule is held by reading, and by the doc comment
on `stands_in_the_trash` naming `Standing::of`'s rule.

## Done gate, on the branch

```text
cd core && cargo fmt --check                         -> FMT_EXIT=0
cd core && cargo clippy --all-targets -- -D warnings -> Finished, no
                                                        warning
cd core && cargo test                                -> TEST_EXIT=0;
  79 test binaries, 1201 passed, 0 failed, 46 ignored
  test a_write_is_refused_exactly_when_the_note_reads_as_trashed ... ok
the release measurement                              -> the table above
grep -n -A4 "fn stands_in_the_trash" .../application/notes.rs
  91:    fn stands_in_the_trash(&mut self, note_id: &str) -> bool {
  92-        matches!(
  93-            self.account.note_meta(note_id, MetaKey::TrashedAt),
  94-            Ok(Some(MetaValue::Integer(_)))
  95-        )
grep -n "pub fn note_meta" .../account/notes.rs
  303:    pub fn note_meta(
git diff --stat 2b7ba28 -- messages.rs views.rs editor.rs application.rs
    core/crates/keepclone-document core/bindings mobile frontend
  (empty)
git diff --numstat
  25  0  core/crates/keepclone-core/src/account/notes.rs
   7  3  core/crates/keepclone-core/src/application/notes.rs
 110  0  core/crates/keepclone-core/tests/application_editor.rs
```

The test file has only additions, so no existing test was edited.
`application-api.md`'s trash paragraph ("the stamp is read before the
command's own checks … a read that fails decides nothing") is still
true and was left alone.
