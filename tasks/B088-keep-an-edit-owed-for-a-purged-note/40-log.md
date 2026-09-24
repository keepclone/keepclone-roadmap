# Log — B088

## Baseline, at e6a87a6 (branch fix/B088-keep-an-edit-owed-for-a-purged-note)

```text
cd core && cargo fmt --check                       exit 0
cd core && cargo clippy --all-targets -D warnings  exit 0
cd core && cargo test --no-fail-fast               1097 passed, 0 failed, 42 ignored
flutter_rust_bridge_codegen generate               exit 0; git status --porcelain: empty
collision line (perl)                              prints nothing
cd mobile && fvm dart format .                     211 files (0 changed)
cd mobile && fvm flutter analyze                   No issues found!
cd mobile && fvm flutter test                      +1414: All tests passed!
cairn adr check                                    no findings
cairn arch check                                   10 findings (unused), all notices
```

The plan's line numbers still hold at e6a87a6: `apply.rs:85-98`,
`fork.rs:52-57,79-117,144-182`, `store.rs:271-286`, `pass.rs:230`,
`rows.rs:144-154`, `messages.rs:1313-1318`. D020's picture table in
`fork.rs` is the one `reseal_shared_pictures` carries now.

The bindings row's `git -C ../../.. status` is refused by this
worktree's guard; the same question is asked as `git status
--porcelain` from the worktree root.

## Red, before the change

The cause constant (`DELETED_ELSEWHERE_CAUSE`) and the `NoticeCause`
variant went in first, so the tests compiled and failed on behaviour:

```text
keepclone-sync tests/notes.rs
  a_sealed_edit_owed_..._is_kept_as_a_copy            FAILED  one notice: left 0, right 1
  an_unsealed_edit_owed_..._is_kept_as_a_copy         FAILED  (same)
  a_copy_of_..._holds_its_state_and_no_history        FAILED  (same)
  a_copy_of_..._reaches_another_device                FAILED  (same)
  the_tombstone_still_wins_...                        ok (holds today; kept)
  a_note_purged_elsewhere_that_owes_nothing_...       ok (holds today; kept)
  a_note_in_this_devices_trash_...                    ok (holds today; kept)
  a_trashing_owed_..._is_dropped                      ok (holds today; kept)
keepclone-sync tests/attachments.rs
  a_copy_of_..._keeps_every_picture_it_can_open       FAILED  index out of bounds: len 0 (no notice)
keepclone-core tests/application_rows.rs
  text_typed_in_an_open_note_purged_elsewhere_...     FAILED  one notice: left 0, right 1
```

The four that held before the change were checked for bite after it:
with the trash check disabled, both trash tests fail; with the copy
built by `from_local` (history kept), the no-history test fails with
`Ok(ImportOutcome { applied: true, .. })` against `Err(BehindCheckpoint)`.

Shell: the three by-cause tests in `copy_notice_test.dart` fail (3 of
26) with every cause worded as `horizon`, which is what the shell said
before; green with the words by cause.

## Deviations

- `sealed_again` rather than the reset note is what
  `reseal_shared_pictures` takes, as the plan says; D020's table in its
  doc comment is kept as written, and the purge case is a paragraph
  below it rather than a rewrite of the table's first row.
- The sync fixture gives the other note a rank ("n") by hand: notes the
  test helper creates carry none, so "ranked first" had nothing to be
  measured against.
- `mobile/doc/architecture/sync.md`'s "The copy a horizon kept" was not
  in the plan's file list and said the only copy is a horizon's; it is
  "The copy the core kept" now, with a paragraph on the cause.
- The sync.md copy trap (D020's) said `keep_as_copy` builds the copy with
  `from_local`; after the parameterisation `behind_horizon` does, and
  that one word changed.

## Done gate

```text
cd core && cargo fmt --check                       exit 0
cd core && cargo clippy --all-targets -D warnings  exit 0
cd core && cargo test --no-fail-fast               1107 passed, 0 failed, 42 ignored (baseline 1097 + 10)
codegen generate, run 1                            frb_generated.rs 24 lines, messages.dart 21 lines changed
codegen generate, run 2                            md5sum of both files unchanged from run 1
git status --porcelain core/bindings mobile/packages  those two files, nothing else
collision line (perl)                              prints nothing
cd mobile && fvm dart format .                     211 files (0 changed) (after one formatting pass of the test file)
cd mobile && fvm flutter analyze                   No issues found!
cd mobile && fvm flutter test                      +1417: All tests passed! (baseline 1414 + 3)
cairn adr check                                    no findings
cairn arch check                                   10 findings (unused), the baseline's notices
grep DeletedElsewhere messages.rs                  1322:    DeletedElsewhere,
grep deleted_elsewhere fork.rs                     46: the constant; 104: the function
grep deletedElsewhere copy_words.dart              30, 50, 113
```

## Review round 1

Low items from the review, folded into the one commit:

- ADR-0013: rule A is claim `r5` (`kind: preference`, `owner: user`);
  rule B is listed under `alternatives:`; `binds:` gains
  `keepclone-sync/src/apply.rs` and `fork.rs`, so `cairn adr for` on
  apply.rs lists ADR-0013. The revision's prose points at r5.
- `MetaKey::CopyCause`'s doc names both causes.
- `mobile/doc/architecture/sync.md`: the 93-column line is reflowed.
- `!note.tombstoned` in `deleted_elsewhere` is **removed** as
  redundant: `delete_record` drops the outbox and `due_at`, and
  `merge_edit` refuses a write to a tombstoned record
  (`SyncError::RecordDeleted`), so such a record never owes an edit.
  The doc comment says so, and a new test pins the boundary: a note
  deleted forever here, with an edit typed first, leaves no copy on
  either device when its tombstone returns (green; it is a boundary
  pin, not a red-first test).

Gate: `cargo fmt --check` exit 0; `cargo clippy --all-targets -D
warnings` clean; `cargo test -p keepclone-sync -p keepclone-document
-p keepclone-core --no-fail-fast` 1020 passed, 0 failed, 42 ignored;
`cairn adr check` no findings. The only added Markdown line over 80
columns is a link in `sync-loop.md`, which cannot wrap.
