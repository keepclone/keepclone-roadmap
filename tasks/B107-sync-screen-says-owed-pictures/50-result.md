# Result: B107

## Commit

Committed on `fix/B107-sync-screen-says-owed-pictures` as `df94f9b`,
on `468176d`:

```text
fix(sync): say on the sync screen which notes hold a picture not sent

While a picture waited to be uploaded, its tile said "Not uploaded
yet" and the sync screen said "Nothing is waiting to go out.": the
sentence read only queued rows, and the status named no note with an
owed picture.

The status now lists those notes by id (trashed ones included, no
count, off every axis, as ADR-0032 r2026-09-16 keeps it), probing the
blob table before any note is read. The sync screen draws them under
"Pictures waiting to go out", each with "Open note", and says nothing
is waiting only when no row is queued and no note is listed.

Closes B107
```

## Summary

The core's `Status` gains `notes_with_pictures_owed: Vec<String>`:
the notes naming a picture this device sealed and the account has
neither stored nor refused, in note-id order, trashed notes included.
It is built by probing `owes_uploads` and walking `Account::notes()`
only when something is owed. No axis reads it. The sync screen draws
the list as its own section between the summary and "What is set
aside". Each card is `Note · <id head>` / "Not uploaded yet." ("…,
waiting for room." on a full account) / "Open note". `outboundImpact`
returns null when no row is queued and a note is listed. V1-V8 as
the plan set them. ADR-0032 is untouched.

## Changes

```yaml
core/crates/keepclone-core/src/account/attachments.rs:
  notes_with_owed_attachments: probe, then walk; names_one_of
core/crates/keepclone-core/src/application/messages.rs:
  Status.notes_with_pictures_owed, with its doc
core/crates/keepclone-core/src/application/status.rs:
  status_over fills it; no axis function changed
core/crates/keepclone-core/tests/application_sync.rs:
  eight status tests: join on attach, leave on upload, stay while one
  of two is owed, too-large not owed, removal, trash, full account,
  second note = one StatusChanged with no axis moved
core/crates/keepclone-core/tests/attachments.rs:
  the no-decode claim, at the account (see Deviations)
core/bindings/flutter/src/frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust/:
  regenerated; Status alone moved
mobile/lib/sync/sync_words.dart:
  outboundImpact -> String?, picturesWaitingHeading,
  pictureOwedSentenceFor
mobile/lib/sync/widgets/pictures_owed_section.dart:
  new: the cards, from the status on every build
mobile/lib/sync/widgets/row_card.dart:
  new: RowCard (was set_aside_card's private _RowCard) and
  OpenNoteButton (the push PicturesTooLargeCard made), now shared
mobile/lib/sync/widgets/set_aside_card.dart:
  uses both; behaviour unchanged
mobile/lib/sync/sync_screen.dart:
  _HeadingSliver for both section headings; the owed section's slivers
  drawn only while the list is non-empty; null outbound left out
mobile/test/sync/status_fixture.dart: notesWithPicturesOwed = []
mobile/test/sync/sync_words_test.dart: V6's cases, the two card lines
mobile/test/sync/sync_screen_test.dart: eight widget tests of the section
```

## Tests

- Every new test was seen failing first (see 40-log.md), except two
  that hold by construction and pass at the base: queued rows are still
  counted, and there is no section while the list is empty.
- Done gate at `df94f9b`: fmt, clippy clean; `cargo test` green (78
  result lines, none failing); regeneration moved 3 files once and
  nothing more; collision line printed nothing; `dart format` 0
  changed; `analyze` no issues; `flutter test` +1458 all passed (base
  1447); `cairn arch check` same 10 notices as the base; the grep lines
  as expected.
- The ADR-0032 / keepclone-sync / frontend line is judged against
  `468176d` (empty). At `e6a87a6` it lists B088's six sync-crate files,
  which were already there at the base.
- Frames: `{keepclone}/screenshots/B107-df94f9b`, from
  a widget-test rendering (light offline, light account full, dark
  offline, two notes each). They are not from the emulator.
- Phone steps: none. The fake core covers the section, and the core
  tests cover the list against the fake server. An emulator walk of
  "attach while offline, open Sync" is still worth making once
  someone holds the emulator lock.

## Documentation

- `core/doc/architecture/application-api.md`, "The status": the counts
  line and a paragraph on the list (trash, ids not counts, the probe,
  off every axis, the second walk being T040's).
- `core/doc/architecture/attachments.md`: the facade surface row and
  where an owed picture surfaces.
- `mobile/doc/architecture/sync.md`: "What the core answers", the
  surfaces tree, and a new section "A picture not uploaded yet has a
  section of its own" (why not set-aside, why not the headline).
- `mobile/doc/slices/sync/meta.yml`: one sentence in the editor edge's
  why. No new edge.
- ADR-0032: not edited.

## Deviations

- The "decodes no note" test is in `tests/attachments.rs` at the
  account level, which the plan's file list does not name. Through the
  application `not_on_device` decodes every closed note anyway, so the
  claim cannot be told apart there.
- `_RowCard` became the shared `RowCard` in a new `row_card.dart`, one
  of the two options the plan left open.
- Frames come from a widget-test rendering and not the emulator (the
  lock file could not be read; see 40-log.md).

## Follow-up

Findings to file:

- The done gate's last line compares against `e6a87a6`, where B088's
  sync-crate changes already show. A gate line written against the
  preparation commit goes stale once other work lands before the task.
- The regeneration gate line's `git -C ../../..` is refused in an
  isolated agent worktree. The same `git status` run from the root
  answers it.

No product findings.
