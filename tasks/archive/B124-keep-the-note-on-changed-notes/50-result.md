# Result

## Commit

`53b2ef5c (rebased by the lead onto main f4628fca as 6efa77af)` on `fix/B124-keep-the-note-on-changed-notes`, rebased onto
`86281367` with no conflict. Committed under the lead's passed-on
permission.

```text
fix(sync): stop keep the note acting on a note that changed elsewhere

The copy review's Keep the note sent Trash for the copy, then
AcknowledgeNotice. Trash reads only the note it names, so a note
trashed on another device before the press left both notes in the
trash, a copy already trashed elsewhere answered Done with an Undo,
and a copy deleted for good was said as "no longer here" over a
comparison that no longer held.

KeepNote { copy_id } trashes the copy and ends the notice in one
checked write, refusing as KeepCopyContent does and in its order:
NoSuchNotice, then NoSuchNote or NoteInTrash for the note and then
the copy; none writes. The sync crate gains CheckedWrite::end_notice,
with no rule in it. The review sends it with Keep the copy's re-read
arm, so a moved note is drawn again. A refusal after back is said on
the page beneath, and NoteInTrash has its own sentence. Bindings
regenerated.

Closes B124
```

## Summary

*Keep the note* is one core command, `KeepNote { copy_id }` (V1-V6 as
the plan has them). The core reads the notice, the note and the copy in
the transaction that trashes the copy and ends the notice, so a note
trashed or deleted elsewhere is refused before anything is written. The
review answers those refusals as it answers *Keep the copy*'s: it reads
both notes again. B123's special catch (`_acknowledgeUnlessGone`) is
gone: the one command refuses `NoSuchNotice` before writing, so B123's
general arm closes the review. A refusal after back is now said on the
page beneath. Where to look: `account/copies.rs` (`keep_note`),
`copy_review_screen.dart` (`_keepTheNote`, `_finish`, `_refused`).

## Acceptance Criteria

```yaml
copy gone before Keep the note lands:
  copy trashed elsewhere: core refuses NoteInTrash{copy}
    (keep_the_note_over_a_copy_in_the_trash_is_refused_naming_the_copy);
    the review redraws the notice alone, no sentence, no Undo
    (widget: "a copy put in the trash before Keep the note lands ...").
  copy deleted for good: its notice goes with it, core answers
    NoSuchNotice (keep_the_note_over_a_copy_deleted_for_good_is_told
    _the_notice_is_gone); the review closes as B123 closes it, "This
    copy has already been dealt with.", no Undo (widget: "a copy
    deleted for good before Keep the note lands closes ...", and the
    Keep the note row of the "already dealt with" loop).
note in the trash before Keep the note lands:
  core: NoteInTrash{note}, nothing written, the notice stands
    (keep_the_note_over_a_note_in_the_trash_is_refused_and_writes
    _nothing); the race, the other device's trash on the page a parked
    pass has out: landing first refuses and leaves the copy live
    (keeping_the_note_after_it_is_trashed_elsewhere_names_it_and_writes
    _nothing), landing after the command keeps it (keeping_the_note
    _before_it_is_trashed_elsewhere_trashes_the_copy).
  shell: the copy alone with Got it live, no Trash sent, no sentence
    (widget: "a note put in the trash before Keep the note lands ...").
NoteInTrash has its own sentence:
  "That note is in the trash." (sync_words_test "a note in the trash is
  said as such"); the path that reaches it is a re-read refusal after
  back (widget: "a note found in the trash after the review was left is
  said on the page beneath").
a refusal after back:
  said on the page beneath, pinned for a re-read refusal (above) and an
  ordinary one (widget: "a refusal of Keep both after the review was
  left is said on the page beneath").
a widget test per case, each seen red first:
  the 7 new or changed copy_notice tests and the words test fail with
  the base copy_review_screen.dart and sync_words.dart put back in the
  working tree (git restore --source=88afcfd0 --worktree), 9 failures,
  each named above. Core: with the refusal loop in keep_note neutered,
  4 of the new core tests fail (the three refusals and the race);
  restored, all pass.
gates:
  mobile analyze: No issues found; flutter test: 1852 passed.
  core fmt, clippy -D warnings: clean; cargo test --no-fail-fast:
  1525 passed, 0 failed, 55 ignored.
```

## Changes

```yaml
core:
  keepclone-sync/src/checked.rs: CheckedWrite::end_notice, a store call
    and no rule (V4)
  keepclone-core/src/account/copies.rs: Account::keep_note and KeptNote;
    unwritable answers a private Unwritable that both keep-ones convert
  keepclone-core/src/account.rs, lib.rs: KeptNote exported beside
    KeptCopy
  keepclone-core/src/application/messages.rs: Command::KeepNote, its
    refusals documented
  keepclone-core/src/application.rs: dispatch, moves_the_account,
    notes_written (the copy alone)
  keepclone-core/src/application/rows.rs: the reply mapping
  tests/application_copies.rs: 8 KeepNote outcome and refusal tests
  tests/application_checked.rs: the race, both orders
bindings: frb_generated.rs and the Dart under lib/src/rust/,
  regenerated, never edited
mobile:
  lib/core/core_sync.dart: keepNote
  lib/sync/sync_presence.dart: keepNote, re-reads the notices whatever
    the answer
  lib/sync/copy_review_screen.dart: _keepTheNote sends KeepNote with
    rereadOn; _acknowledgeUnlessGone gone; a refusal after back said
    beneath; _restoreRefused merged into _refused; class and _onEvent
    doc comments made true (behaviour of _onEvent untouched)
  lib/sync/sync_words.dart: NoteInTrash sentence
  test/sync/copy_notice_test.dart: the World answers KeepNote; the
    claims above; _waysOut reduced to label and notes, since every way
    out now says the same thing
  test/sync/sync_words_test.dart: the sentence
```

## Tests

```yaml
core:   cargo fmt --check clean; cargo clippy --all-targets -- -D warnings
        clean; cargo test --no-fail-fast 1525 passed, 0 failed,
        55 ignored. The new tests use random ids: the keep tests of
        both files ran 20 times, 20/20 green.
bindings: generate run twice; the md5 of frb_generated.rs and every
        file under lib/src/rust matched between the runs (0 lines
        changed). The collision row prints nothing (4 benign reports).
        cargo build -p keepclone-flutter; package fvm flutter analyze:
        No issues found; package fvm flutter test (KEEPCLONE_CORE_LIB at
        this task's target dir): 19 passed.
mobile: fvm dart format . 0 changed; fvm flutter analyze No issues
        found; fvm flutter test 1852 passed.
cairn:  arch check no findings; adr check no findings.
```

Every line above was run once more on the rebased tip `53b2ef5c`. The
mobile count includes the tests main gained since `88afcfd0`. The
bindings were not regenerated: no message or generated file changed on
main. The review's two nits in `application_checked.rs` (the
81-column divider, the module doc's orphan line) are fixed in the same
commit.

## Device check

Open. The APK carries a new core library, so the lead's device batch
cross-builds it (`doc/toolbox.md`'s `cargo ndk` row) and opens one
review with *Keep the note*: the review closes, "Copy moved to trash"
with Undo, the copy in the trash with its pictures, the note as it was.
Not run here: the emulator is another task's.

## Documentation

- `core/doc/architecture/application-api.md`: the vocabulary list
  (`KeepCopyContent`, `KeepNote`), the review's three endings, a new
  section "Keeping the note is one command too, so a moved note is
  read" with its SD, and `NoteChanged`'s line.
- `core/doc/slices/application/application.md`: `src/account/copies.rs`
  listed; `rows.rs`'s line.
- `mobile/doc/architecture/sync.md`: the outcome table, *Keep the
  note*'s paragraph, the re-read paragraph for both keep-ones, the
  `NoSuchNotice` paragraph without B123's exception, a paragraph on a
  refusal after back, the `Local` paragraph.
- No ADR change: ADR-0027's "keep the note trashes the copy and then
  acknowledges it" stays true, in one write.

## Follow-up

- `FakeCoreClient` throws from `send` synchronously when its answer
  function throws, so a held reply cannot carry "the core did not
  answer". A test of a core that goes away after back needs the fake
  to return a failed future; it belongs with T083 (test fakes refuse
  what the real core refuses).

Findings folded in: `application-api.md`'s vocabulary list lacked
`KeepCopyContent`; added.
