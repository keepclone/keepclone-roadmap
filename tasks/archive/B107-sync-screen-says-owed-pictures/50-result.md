# Result: B107

## Commit

Committed on `fix/B107-sync-screen-says-owed-pictures` as `c8c60b3`,
on `0cddf6b`:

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
only when something is owed. No axis reads it.

The sync screen draws the list as its own section, between the summary
and "What is set aside". Each card shows:
- `Note · <id head>`
- "Not uploaded yet.", or "Not uploaded yet, waiting for space." on a
  full account. Both are the tile's own words (`delivery_mark.dart`).
- "Open note"

`outboundImpact` returns null when no row is queued and a note is
listed. V1-V8 are as the plan set them, except V5's full-account word:
"space" replaces "room" (the lead's call in review). ADR-0032 is
untouched.

## Changes

```yaml
core/crates/keepclone-core/src/account/attachments.rs:
  notes_with_owed_attachments: probe, then walk; names_one_of
core/crates/keepclone-core/src/application/messages.rs:
  Status.notes_with_pictures_owed, with its doc
core/crates/keepclone-core/src/application/status.rs:
  status_over fills it; no axis function changed
core/crates/keepclone-core/tests/application_sync.rs:
  eleven status tests: join on attach, leave on upload, stay while one
  of two is owed, a second owed picture on a listed note moves nothing,
  too-large not owed, owed and too-large in both lists, removal, trash,
  full account, second note = one StatusChanged with no axis moved,
  a fork copy and its note both listed and cleared by one transfer
core/crates/keepclone-core/tests/attachments.rs:
  no note decoded while nothing is owed; the open note read from its
  session, not its row (see Deviations)
core/crates/keepclone-core/tests/support/two_devices.rs:
  checkpoint_on made pub for the fork test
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

- **Seen failing first:** every new test, except two that already
  pass at the base: queued rows are still counted, and there is no
  section while the list is empty.
- **The round-2 tests** were seen failing under the reviewer's two
  mutations and under two of mine: listing a note once per picture;
  walking the rows instead of `notes()`; leaving out a note that also
  holds a refused picture; `.take(1)`. See 40-log.md.
- **Done gate at `c8c60b3`** (base `0cddf6b`, every core test source
  touched first):

  | Check | Result |
  |---|---|
  | `cargo fmt --check`, `cargo clippy` | clean |
  | `cargo test` | 78 result lines, 1164 passed, no failures |
  | Bindings regeneration, twice | nothing moved |
  | Name-collision check | printed nothing |
  | `fvm dart format .` | 0 files changed |
  | `fvm flutter analyze` | no issues |
  | `fvm flutter test` | +1469, all passed |
  | `cairn arch check` | the same 10 notices as at the base |
  | The grep lines | as expected |
  | ADR-0032 / keepclone-sync / frontend diff against `0cddf6b` | empty |

- **Frames:** `{keepclone}/screenshots/B107-c8c60b3`
  (light offline, light account full, dark offline; two notes each).
  They come from a widget-test rendering, not the emulator.
- **Phone steps:** none. The fake core covers the section, and the
  core tests cover the list against the fake server. The emulator walk
  of "attach while offline, open Sync" was made on 2026-09-25, see
  Device check.

## Documentation

- `core/doc/architecture/application-api.md`, "The status": the counts
  line and a paragraph on the list (trash, ids not counts, the probe,
  off every axis, the second walk being T040's).
- `core/doc/architecture/attachments.md`: the facade surface row and
  where an owed picture surfaces.
- `mobile/doc/architecture/sync.md`: "What the core answers", the
  surfaces tree, and a new section "A picture not uploaded yet has a
  section of its own" (why not set-aside, why not the headline; both
  card lines are the tile's own words).
- `mobile/doc/slices/sync/meta.yml`: one sentence in the editor edge's
  why. No new edge.
- ADR-0032: not edited.

## Deviations

- **The account-level tests** are in `tests/attachments.rs`, which the
  plan's file list does not name. Two claims live there: no note is
  decoded while nothing is owed, and the open note is read from its
  session. They cannot be told apart through the application, because
  `not_on_device` decodes every closed note anyway.
- **Review F4 asked for "the same picture on two notes". That cannot
  be arranged.** Every attach seals afresh, and so does a fork's copy,
  so no two notes name one address. The test is instead "a fork copy
  and its note are both listed, and one transfer clears both".
- **Card code:** `_RowCard` became the shared `RowCard` in a new
  `row_card.dart`, one of the two options the plan left open.
- **Frames** come from a widget-test rendering, not the emulator (the
  lock file could not be read; see 40-log.md).

## Follow-up

Findings to file:

- **"Open note" on a note purged elsewhere loops without end.** This
  is the editor's existing `NoSuchNote` spin, B119's territory. It is
  reachable from F135's too-large cards and from this section's cards.
  (From the review.)
- **The owed-list walk costs about 4 ms a keystroke** in a debug build
  while any picture is owed. That is T040's figure. (From the review.)
- **The done gate's last line compares against `e6a87a6`**, where
  B088's sync-crate changes already show. A gate line written against
  the preparation commit goes stale once other work lands before the
  task.
- **The regeneration gate line's `git -C ../../..` is refused** in an
  isolated agent worktree. The same `git status` run from the root
  answers it.

## Device check

```yaml
date:    2026-09-25
by:      the lead's agent
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
device:  emulator-5554
frames:  {keepclone}/screenshots/26eabe0
```

Offline here is Wi-Fi and data switched off (`svc wifi`, `svc data`):
with `adb reverse --remove` the emulator still reaches the stack
through 10.0.2.2.

- **Offline, a new note with a picture: PASS.** The sync screen lists
  it under "Pictures waiting to go out" as "Note · d2f586ed", "Not
  uploaded yet.", *Open note*. Frame: `B107-pictures-waiting-offline.png`.
- **Open note: PASS.** It opens that note, and its tile says "Not
  uploaded yet". Frame: `B107-open-note.png`.
- **Back online: PASS.** The section is gone, and the screen reads
  "Nothing is waiting to go out." Frame: `B107-online-section-gone.png`.
