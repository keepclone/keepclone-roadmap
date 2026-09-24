# Result — B088

## Commit

```text
fix(sync): keep an edit owed for a note deleted elsewhere, as a copy

A pulled tombstone forgot its record whole before anything sealed, so
an edit this device still owed of a note purged on another device -
a queued row, an unsealed edit, the text of an open editor - was
dropped without a word. ADR-0013 r4 says it comes back as a note of
its own and the person is told.

The tombstone arm now copies the note's state (no history) before the
picture deletes and the forget, with every picture sealed again, and
a notice of a new cause, DeletedElsewhere. A note in this device's
trash gets no copy. The shell words the banner and the copy review
by cause; the horizon sentences are unchanged.

Closes B088
```

## Summary

- **Core, sync**: `apply.rs`'s tombstone arm is `apply_tombstone`,
  which calls `fork::deleted_elsewhere` while the stored document still
  holds the owed edit, then merges account records, queues the picture
  deletes and forgets, as before. The copy is `export_checkpoint` then
  `from_checkpoint` of the note (state, no history), marked
  `forked_from` / `copy_cause: deleted_elsewhere`, ranked first, due now,
  with a `sync_notices` row. No copy for a non-note, this device's own
  delete, a note owing nothing, or a note in this device's trash (rule 1
  = A, the maintainer's, 2026-09-24; it also drops an edit that is only
  a trashing).
- `keep_as_copy` takes a `Kept` (document, note id, cause, addresses to
  seal again) instead of choosing them; `reseal_shared_pictures` takes
  the addresses. Horizon behaviour and its tests are unchanged.
- **Core, application**: `NoticeCause::DeletedElsewhere` (unit
  variant), mapped from `deleted_elsewhere` in `rows.rs`. Bindings
  regenerated; both halves in the change.
- **Shell**: `copyNoticeSentence`, `copyReviewLead` and
  `copySubheading` are functions of `NoticeCause`, with the plan's
  wording for `deletedElsewhere`; banner and review pass the notice's
  cause.

## Changes

```yaml
core/crates/keepclone-sync/src/apply.rs:   apply_tombstone; copy before forget
core/crates/keepclone-sync/src/fork.rs:    deleted_elsewhere, DELETED_ELSEWHERE_CAUSE,
                                           Kept, owes_an_edit, addresses_of;
                                           keep_as_copy / reseal parameterised
core/crates/keepclone-sync/src/lib.rs:     exports the cause
core/crates/keepclone-sync/tests/notes.rs: 9 tests, the purge copy and own delete
core/crates/keepclone-sync/tests/attachments.rs: the picture test
core/crates/keepclone-core/src/application/messages.rs: the variant
core/crates/keepclone-core/src/application/rows.rs:     the mapping
core/crates/keepclone-core/tests/application_rows.rs:   open editor + notice
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/.../application/messages.dart: regenerated
mobile/lib/sync/copy_words.dart:           sentences by cause
mobile/lib/sync/widgets/copy_notice_banner.dart: banner by cause
mobile/lib/sync/copy_review_screen.dart:   lead and subheading by cause
mobile/test/sync/copy_notice_test.dart:    3 tests by cause
```

## Tests

- Red first, recorded in the log; all green after. Core
  `cargo test --no-fail-fast`: 1107 passed, 0 failed, 42 ignored.
  `fvm flutter test`: 1417 passed. fmt, clippy, analyze clean; the
  bindings second run changed nothing; the collision line prints
  nothing; `cairn adr check` no findings; `cairn arch check` the
  baseline's 10 notices.
- **Not run: a device.** No emulator was available. By hand, on two
  devices of one account: on A, open a note and type into it, go
  offline (or stay before the cadence); on B, trash the note and delete
  it forever; bring A back. Expected: the note leaves A's list, a new
  note with A's text stands first, the banner says "A note you had
  changed here was deleted on another device, so your changes were kept
  as a new note."; *Review* shows the copy alone with the
  deleted-elsewhere lead, the subheading "What this device had" and
  `copyAloneExplanation`; *Keep both* clears the banner. Repeat with the
  note in A's trash before the purge: no copy, no banner. The Android
  library has to be rebuilt through `cargo ndk` for the core half to be
  in the APK.

## Documentation

- `core/doc/architecture/sync.md`: pass step 4; a new trap, "A
  tombstone forgets an owed edit unless the copy comes first", bound to
  `store.rs`, `apply.rs`, `fork.rs`; D020's copy trap kept, one word
  (`behind_horizon` builds the horizon copy).
- `core/doc/architecture/application-api.md`: both causes.
- `doc/architecture/sync-loop.md`: a section for the second copy.
- `doc/architecture/deletion.md`: "Resurrection" says the core copies on
  a tombstone; finding a purge by absence on rejoin is still not the
  core's.
- `doc/adr/0013`: a 2026-09-24 revision (tombstone as evidence; state
  without history; rule 1), `revised:` updated; `built` left as it is.
- `mobile/doc/architecture/sync.md`: "The copy the core kept", by cause.

## Follow-up

- **A delta pushed after the tombstone** (the purge landing between
  this device's pull and its push, or an exit flush without a pull) is
  still stored by the server under the purged id, and every other
  device imports it into a blank note it cannot read. The plan's Risk;
  a finding to file (server refusal of a push for a tombstoned record,
  or a client check), not this task's.
- F124 (a copy says so on its card and in the editor) may want the
  cause too.
