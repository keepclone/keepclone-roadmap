# Log — F147

## Baseline (e6a87a6, before the first edit)

```text
cd core && cargo fmt --check                          exit 0
cd core && cargo clippy --all-targets -- -D warnings  exit 0
cd core && cargo test --no-fail-fast                  every result ok, 1097 passed
```

Decision 1 was answered (c) in `10-description.md`; the plan's *(1)*
rows stood as written.

## The line diff: new lines go in after the lines they replace

The first cut deleted the note's unshared lines and then inserted the
copy's in their places. The concurrent test showed where that puts a
remote insert made inside a replaced line: on the start of the *next
shared line* (`["milk", "cheese", "brown fresh bread"]`), because the
new lines and the remote text then share a left origin and Loro
orders the new lines first. Inserting each run of new lines after the
run it replaces, then deleting the old run, walked from the end, puts
it beside the replacing line instead (`["milk", "brown cheese",
"fresh bread"]`), which is the plan's Risk line ("lands beside the
copy's line"). The test pins that exact result.

## Red before green

```text
keepclone-document tests/content.rs, against a write_content stub that
writes nothing:  7 FAILED, 2 ok
  ok: a_copy_the_note_already_reads_as_writes_nothing,
      the_write_is_no_undo_step (a stub that writes nothing passes both)
  with the real write but commit() for commit_outside_undo():
      the_write_is_no_undo_step FAILED,
      the_steps_on_the_stack_stay_and_none_takes_the_write_back FAILED
keepclone-sync tests/attachments.rs keeping_*, against a stub
write_copy_onto_note returning Ok(()): 2 FAILED
keepclone-core tests/application_copies.rs, against a handler that
answers Done and writes nothing: 11 FAILED, 1 ok
  ok: the_note_keeps_its_own_rank_creation_and_marks; red once Rank
      was added to the registers the write copies
```

`a_copy_the_note_already_reads_as_writes_nothing` is a guard: it is
red only against a write that writes unconditionally, which was not
tried.

## Corrections on the way

- The engine's all-or-nothing test first deleted the copy to make the
  transaction fail; `store::forget_record` removes the copy's notice
  with it, so the arrangement proved nothing. It now names the
  settings record as the second record (a `TypeMismatch` in
  `merge_edit`) after one exists; a record that does not exist yet is
  created as a note, which is why the settings record is written
  first.
- Same fact at the command: a copy deleted for good takes its notice,
  so its answer is `NoSuchNotice`, never `NoSuchNote { copy }`. The
  refusal stays in the order the plan drew; the docs say which answer
  a deleted copy gets.
- `StatusChanged`: a write whose edits have not reached their cadence
  moves no status, so the event is not raised for this command in the
  test's arrangement, as for any write. The test asserts nothing about
  it rather than a bound that could not fail.
- The stale `Edit` after the write was rebased, not refused: offset 3
  inside the replaced line reads as the place that line was deleted
  from, so `X` lands at the start of the copy's first line. The test
  pins it (either `ViewOutOfDate` with nothing written, or exactly
  `["Xbread", "cheese"]`).

## Not tested, and why

The plan's Risk line asks for a test with a purged label on the copy.
No dispatch path leaves one: `strip_purged_after_pull` reads every
note when a pull brings a purge not seen before, the copy included,
and `set_note_label` / `AddLabel` refuse a purged id. The filter in
`Account::content_to_keep` stays, on `set_note_label`'s rule, and is
exercised by no test.

## Gate (e6a87a6 base)

See `50-result.md`, Tests. Bindings regenerated twice: the second run
moved no file (sha256 of every file under `core/bindings/flutter` and
`mobile/packages/keepclone_core`, before and after, identical); the
collision line printed nothing; `mobile/.fvmrc` unchanged.

## Rebased onto B088 (8d02935)

The rebase onto 8d02935 applied without conflict, generated files
included. The bindings were regenerated on the rebased tree anyway:
the first run moved no file against the rebase's textual merge, the
second none either (checksums), and the collision line printed nothing.

B088's review asked that a `DeletedElsewhere` notice be refused. It
already is: the note's record is forgotten, so the per-note check
answers `NoSuchNote { note }`.
`a_copy_of_a_note_deleted_elsewhere_is_refused_naming_the_note` pins
it, on B088's arrangement; it passed on first run (a pin of existing
behaviour, never red). `application-api.md` says so.

Gate on the rebased tip: fmt, clippy, the wasm clippy clean; cargo
test 1132 passed, none failed; mobile format 0 changed, analyze clean,
test 1417 passed; `cairn adr check` no findings.

## Review round 1

**The concurrent-edit claim held for one peer order only.** The first
section above read the fixture's result (`["milk", "brown cheese",
"fresh bread"]`) as where the line diff puts an edit. With the phone
as peer 2 it is `["milk", "brown fresh cheese", "bread"]`: the insert
at the start of "bread" and the phone's new "cheese\n" share both
origins, and Loro orders them by peer. Measured in both orders on
Loro 1.16, and now pinned by four tests in `tests/content.rs`:

```text
inside a kept line              stays in it                 both orders
anywhere in a replaced run      start of the run's first    both orders
                                new line ("eg|X|gs" -> "Xcheese";
                                "h|Y|am" in a two-line run -> "Ycheese")
at the start of a kept line     that line, or the START of  by peer
  after a replaced run          the run's first new line (with a
                                two-line new run: "Fcheese", "butter")
a tick on a kept row            kept                        both orders
a tick on a rewritten row       on the new row, or lost     by peer
```

The review said "the end of the run's last new line" for the third
row; measured with a two-line new run it is the start of the first,
and the docs say that. The reason for "insert after, then delete" is
now the second row: deleted first, such text went onto the start of
the next kept line (measured then on peer order 1 only). Reworded:
the `content.rs` module and `write_body` docs, the test docs, and
`application-api.md`'s paragraph on the note's history.

Also: `application-api.md`'s refusal paragraph reflowed (87 columns);
`rows.rs` says why the account error after the checks names the note
(both notes were just read and one command runs at a time, so no
`NoSuchNote` comes there); the note's history is pinned (the document
test imports the pre-write export into the written note and nothing
applies; the dispatch undo test asserts `can_undo` after the write);
`another_device_merges_the_write_with_its_own_edit` asserts the exact
lines, `["fresh bread", "cheese"]` (the second row above).

Gate: fmt exit 0, clippy exit 0, cargo test 1135 passed and none
failed, `cairn adr check` no findings. The bindings did not change.
