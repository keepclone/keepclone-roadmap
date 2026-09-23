# F142 result

## Commit

`eeb7e5d (44ec4da rebased onto 215b376, no conflict; both gates re-run green)` on `review/F142`, one commit on 3aaf64e (after review; the
log's review section has what it added).

```text
feat(labels): say when the account's labels change

A list on a label another device deleted went home only when the
drawer next opened: the core raised nothing for labels, so the list
had no other moment to read them.

The core now raises a payload-free LabelsChanged when the label
entries differ from the ones it last announced: after a pass, a flush
or a refused pass (after the views and open notes, before the notices
and the status), and after any of the five label commands it took.
Entries are compared, not writes counted, so a no-op trash raises
nothing, a pull of many changes raises one, and a merge that leaves
the names as they were still raises one. Bindings regenerated.

The notes list reads Labels on the event and goes home when its label
is gone; under a route it pushed the read waits for the return, so a
label trashed and restored on the labels screen keeps its view.

Closes F142
```

## Summary

- Core: `Application` keeps the label entries last announced (seeded in
  `new`); `announce_labels()` reads `Account::labels()` and raises one
  `CoreEvent::LabelsChanged` when they differ. Compare points: a
  finished pass (views, notes, **labels**, notices, status), `pulled()`
  — a flush or a pass refused after its pull (views, notes, **labels**,
  status) — and `write_and_follow` for the five label commands only,
  after the views and before the status.
- Mobile: `NotesListScreen` subscribes to the core's events and runs
  `_readLabels` (B073's go-home) on `LabelsChanged`. The routes it pushes
  go through one `_covered` wrapper that pauses the view, counts the
  route and reads an owed `Labels` when the last one is left.

## Changes

- `core/crates/keepclone-core/src/application/messages.rs` —
  `CoreEvent::LabelsChanged` and its doc (when, once, order, no payload).
- `…/src/application.rs` — `announced_labels`, its seed, the compare in
  `write_and_follow` (label commands only) and in `pass`.
- `…/src/application/labels.rs` — `announce_labels`, `moves_the_labels`.
- `…/src/application/sync.rs` — the compare in `pulled()`.
- `…/tests/application_account.rs` — five commands raise one each;
  refused and note commands raise none; a no-op trash raises none.
- `…/tests/application_sync.rs` — a pass pulling a label trash and a note
  change: one event after the last view/note, before the status; two
  pulled changes, one event; a note-only pull, none; a pulled merge with
  unchanged names, one; a flush that pulled a trash raises it and the
  next pass does not.
- `…/tests/support/two_devices.rs` — `labels_events`.
- Regenerated: `core/bindings/flutter/src/frb_generated.rs`,
  `mobile/packages/keepclone_core/lib/src/rust/frb_generated.dart`,
  `…/third_party/keepclone_core/application/messages{,.freezed}.dart`.
- `mobile/lib/notes/list/notes_list_screen.dart` — the subscription, its
  cancel, `_heard`, `_covered`, the owed read; `_theLabels` marks the
  read owed instead of reading after the push.
- `mobile/test/notes/list/notes_list_screen_test.dart` — the fake raises
  `LabelsChanged` for its label commands and answers `RestoreLabel`; four
  widget tests (trashed elsewhere, purged elsewhere, another label,
  trashed and restored on the labels screen).
- `mobile/lib/notes/labels/labels_screen.dart` — class comment only: the
  "no event" clause removed.

## Tests

- core: `cargo fmt --check` clean; `cargo clippy --all-targets -D
  warnings` clean; `cargo test` 75 suites, 1016 passed (baseline 1008); after review, on
  3aaf64e: 1025.
- bindings: regenerated with `flutter_rust_bridge_codegen generate`; a
  second run leaves the tree unchanged; the collision check prints
  nothing; `labelsChanged` is in the generated Dart.
- mobile: `dart format` 0 changed; `flutter analyze` no issues;
  `flutter test` 1220 passed (baseline 1216); after review: 1245.
- Each new test was seen red against a named mutation (40-log.md).
  Not run: the Android build, the golden-path device check.

## Documentation

- `core/doc/architecture/application-api.md` "The events": the yaml
  entry, the fixed order with labels in it, a paragraph on the
  comparison, and the flush and refused-pass orders.
- `mobile/doc/architecture/notes-list.md`: the read on `LabelsChanged`,
  and why it waits under a route and not under a drag.
- `mobile/doc/architecture/labels.md`: "Every write re-reads" no longer
  says no event exists; another device's delete goes home on the event.

## Follow-up

- The drawer's, labels screen's, `F129` sheet's and `#` picker's
  per-open `Labels` reads giving way to the event (named in the
  description; not filed).
- The sync screen is pushed by `sync_status_action.dart`, not through
  `_covered`, so an event under it is acted on at once (T071 covers the
  pause under that route; it would bring this with it).
