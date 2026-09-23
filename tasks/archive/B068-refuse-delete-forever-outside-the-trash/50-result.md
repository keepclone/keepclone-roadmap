# Result — B068

## Commit

```text
fix(notes): refuse to delete forever a note that is not in the trash

DeleteForever tombstoned whatever note it named, so an Empty trash or
a Delete forever confirmed on one phone destroyed a note restored
meanwhile, here or on a device whose restore had been pulled. The
core reads the trash stamp in the same command and answers
NoteNotInTrash, writing nothing; a note the device does not hold
answers NoSuchNote rather than Done. The trash screen says so for one
card and passes over it when emptying the trash.

Closes B068
```

## Summary

- Core: `Application::delete_forever` reads the note through
  `Account::note`, refuses with `Failure::NoteNotInTrash { note_id }`
  when `Standing::of(&note).trashed_at` is `None`, and tombstones
  otherwise. No shared transaction: one command runs at a time, a pull
  happens only inside `SyncPass`, and nothing awaits between the read
  and the write. A missing note goes through the existing `refused()`
  and answers `NoSuchNote`.
- Bindings regenerated: the new variant, and `Failure`'s tags after it
  renumbered; nothing else moved.
- Shell: one card's refusal says "Restored on another device — not
  deleted."; Empty trash drops `NoteNotInTrash` refusals before deciding
  whether to say anything. The after-the-answer view re-read, the busy
  guard and `actOnEach`'s every-note rule are unchanged (V6); the
  editor's Delete forever is untouched (V5).

## Changes

```yaml
core:
  crates/keepclone-core/src/application/messages.rs:
    Failure::NoteNotInTrash beside NoteNotOpen, documented
  crates/keepclone-core/src/application/notes.rs:
    delete_forever reads the stamp and refuses; its doc says why no
    transaction is needed
  crates/keepclone-core/tests/application.rs:
    five new tests (restored, never trashed, not held, trashed again
    after a restore, a restore pulled from the other device); the
    existing delete test trashes its note first
  doc/architecture/application-api.md:
    the notes block (DeleteForever -> Done, or NoteNotInTrash) and a
    paragraph beside the Failure one
bindings (generated):
  core/bindings/flutter/src/frb_generated.rs
  mobile/packages/keepclone_core/lib/src/rust/frb_generated.dart
  mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages{,.freezed}.dart
mobile:
  lib/notes/list/trash_screen.dart:  the two mappings, the comments
  test/notes/list/trash_screen_test.dart:
    the fake refuses an untrashed note as the core does; three new
    tests (one card; Empty trash alone; Empty trash beside a NoSuchNote)
  doc/architecture/notes-list.md:
    the Empty trash row and the paragraph state the core's refusal
store:
  F126 10-description.md: a Context paragraph naming the refusal
  B068 10-description.md: the sentence carries its full stop
```

## Tests

Each load-bearing test was seen red under the mutation in `40-log.md`.

```yaml
cd core && cargo fmt --check:                        clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test:                               871 passed, 0 failed (baseline 866)
flutter_rust_bridge_codegen generate (twice):        second run moved nothing
collision check (perl line):                         prints nothing
cd mobile/packages/keepclone_core && fvm flutter analyze: No issues found
cd mobile && fvm dart format .:                      0 changed
cd mobile && fvm flutter analyze:                    No issues found
cd mobile && fvm flutter test:                       964 passed (baseline 961)
grep NoteNotInTrash in the generated Dart:           > 0
grep "does not check that" mobile/lib mobile/doc core/doc: nothing
```

## Documentation

`core/doc/architecture/application-api.md` and
`mobile/doc/architecture/notes-list.md` state the refusal. ADR-0013 is
unchanged: an unpulled restore reaching a purged note is its r4, and
the decision here is inside what it already says.

## Follow-up

None from this task beyond what the board already holds (T061, one
command over the whole trash; F126, the sweep).
