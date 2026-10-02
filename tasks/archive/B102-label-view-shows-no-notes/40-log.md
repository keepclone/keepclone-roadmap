# Log

## 2026-09-24 — step 1, the reproduction (lead, before execution)

Run on emulator-5554 with the debug APK of main 044e912, the build
the maintainer walked. The device already held the reported state:
label `ug` read "Nothing in ug" while Archive held one note, "1",
carrying the `ug` chip (frames in `screenshots/B102-044e912/`:
`B102-repro-0-ug-baseline.png`, `B102-repro-0-archive-baseline.png`).
Each way of attaching a label was then tried on a note of its own,
synced throughout, one frame each (`B102-repro-<n>.png`; 2a is
`B102-repro-2a-before-archive.png`). Empty view: a note archived, then
given `ug` from the Archive's selection bar (1); a note given `ug` from
the Notes bar, shown (2a), then archived (2). Shown: the Notes bar
(3), the editor's Labels sheet (4) and chip (4c), `#` creating a new
label (5), picking `ug` (6), or `Create "UG"` over `ug` (6b: it
attached `ug` and made no second label), a label made in the drawer
(7). A label from another device was not tried: no second device.

Result: the view is empty exactly when the labelled note is archived,
whichever came first. Every path on a live note shows the note. H1
holds; H2 to H6 are ruled out. The core admits only live, unarchived
notes to a label view (`views.rs` `admits`), as the old client did:
not a regression. Branch A of the plan applies, and it is a product
decision (what Keep shows in a label view) with a message change, so
the task is held at backlog for the maintainer's answer.

## 2026-09-24 — the maintainer's answer (task-update, before execution)

The maintainer decided Branch A with titled sections: a label's view
shows archived notes, under an `Archive` heading below `Pinned` and
`Others`. V1 and V3 stand, V2's default and V4 are vetoed. The
description and the plan were rewritten for it; Branches B and C are
dropped. Reading `mobile/lib/notes/list/` showed the Pinned section's
end is the core's `pinned_count`, never a scan of `Card.pinned`
(`open_notes_view.dart`, `application-api.md` "Filters and orders"),
so the plan counts the Archive section in the core as well (D1) and
keeps the scan as the alternative.

## 2026-09-24 — execution (branch fix/B102-label-view-shows-no-notes, base 1e2fb38)

### Baseline, before any edit

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  Finished, no warnings
cd core && cargo test                                 1135 passed, 0 failed
cd mobile && fvm dart format --output=none --set-exit-if-changed .
                                                      211 files (0 changed)
cd mobile && fvm flutter analyze                      No issues found!
cd mobile && fvm flutter test                         +1417: All tests passed!
```

### Seen red

The pinning tests could only compile against the new message shape,
so the two fields went in first with placeholder values
(`card_of` answering `archived: false`, `view_count` answering
`archived_count: 0`) and the tests ran against main's `admits`,
`order_key` and `pinned_count`:

```text
a_label_view_holds_its_archived_notes_after_every_live_one  FAILED
  left: [lead, live]   right: [lead, live, filed]
only_a_label_view_counts_an_archive_section  FAILED
  left: Counted { count: 1, pinned_count: 0, archived_count: 0 }
  right: Counted { count: 2, pinned_count: 0, archived_count: 1 }
a_pinned_archived_note_stands_in_a_label_views_archive_section  FAILED
  left: [live]   right: [live, filed]
a_card_says_whether_its_note_is_archived_in_every_view  FAILED
  left: [(filed, false)]   right: [(filed, true)]
test result: FAILED. 85 passed; 5 failed
```

(The fifth, `a_card_crosses_as_plain_data_and_carries_no_body`, is the
card's field-list contract; it now lists `archived`.)

The widget tests, after the bindings were regenerated and before the
shell change (`notes_list_selection_test.dart`, group `a label view`):

```text
draws Pinned, Others and Archive ...  Found 0 widgets with text "Archive"
with live and archived notes heads both ...  Found 0 widgets with text "Others"
offers Unarchive for archived cards ...  Expected: ['Unarchive', 'Delete']
                                         Actual: ['Archive', 'Delete']
Unarchive leaves the notes in the view ...  Found 0 widgets with type
  "ListTile" that are ancestors of widgets with text "Unarchive"
a mixed selection archives only its live notes ...
  Expected: [(o, true)]   Actual: ((o, true), (z, true))
a mixed selection unarchives only its archived notes ...  Found 0
  widgets with type "ListTile" ... "Unarchive"
+37 -6: Some tests failed.
```

The two `OpenNotesView.archivedCount` tests were red at compile time:
`The getter 'archivedCount' isn't defined for the type 'OpenNotesView'`.
The two tests pinning today's behaviour (no heading over live unpinned
notes only; Notes and Archive offer one action each) passed before and
after, as they should.

### Bindings

`flutter_rust_bridge_codegen generate` run twice; the generated files
were staged after the first and the second left nothing unstaged. The
collision check printed nothing. After the commit a third run left
`git status --porcelain core/bindings/flutter mobile/packages
mobile/.fvmrc` empty. (The toolbox row's `git -C ../../..` form is
refused by this worktree's guard, so the status ran from the worktree
root.) `golden_path.rs` green over the fixture with `archived` on its
card and `archivedCount` on its `Counted`.

### Choices inside the plan

- One rule for the order and both counts: `leads(pinned, archived,
  filter)` and `in_the_archive_section(archived, filter)` in
  `views.rs`, read by `order_key` from `Standing` and by
  `pinned_count`/`archived_count` from the card. `pinned_count`'s early
  return for the trash folds into `leads`.
- `SelectionAppBar` takes nullable `onArchive` and `onUnarchive` (null =
  not offered, as `onLabel` already was) instead of `inArchive`; the
  screen computes each list of ids once per build (`_changedBy`):
  in Notes and Archive the whole selection as before, in a label view
  `selectedChangedBy` over `Card.archived`. `NotesDestination.isLabel`
  is new.
- `OpenNotesView.archivedCount` is clamped to `cards.length -
  pinnedCount`, so the two slices never overlap when the count and the
  window disagree.
- In a label view an archive or unarchive leaves the notes in the view,
  so the selection stays (it is pruned only by what leaves the view).
  Not what Keep does after a batch; filed below rather than folded in.
- The trap block also binds `notes_list_screen.dart` and
  `selection.dart`, where the bar reads `Card.archived`.
- `cairn adr for` on the changed paths names ADR-0013, 0015 and 0038;
  none speaks of what a label view admits, and ADR-0018 (the task's
  `derives_from`) is the wire's records. No record needs a revision.

### Done gate (tip 651ae66)

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  Finished, no warnings
cd core && cargo test                                 1139 passed, 0 failed
cd mobile && fvm dart format .                        211 files (0 changed)
cd mobile && fvm flutter analyze                      No issues found!
cd mobile && fvm flutter test                         +1428: All tests passed!
flutter_rust_bridge_codegen generate (x2)             nothing moved
collision check                                       printed nothing
grep -n "Notes, and carrying the label" core/doc/architecture/application-api.md
                                                      printed nothing
cairn arch check                                      10 notices (unused
                                                      may_depend_on), no
                                                      finding on a changed path
```

### Emulator (emulator-5554, debug APK of 651ae66)

Built with the toolbox's `cargo ndk` row (main checkout's target) and
`fvm flutter build apk --debug --target-platform android-arm64,android-x64`
(the lead's protocol; the plan's checklist said release). Frames in
`screenshots/B102-651ae66/`.

- Reproducing path: the device still held the state of the
  reproduction at 044e912 — notes "B102 repro 1" (path 1: archived,
  then labelled `ug` from the Archive's bar), "B102 repro 2" (path 2:
  labelled, then archived) and the maintainer's note "1", all archived
  and carrying `ug`. Drawer > `ug` now draws `Others` with the five
  live `ug` notes and `Archive` under them with those three
  (`01-ug-label-view.png`). Long-pressing "B102 repro 1" there offers
  `Unarchive` and `Delete`, no `Archive`
  (`02-archived-selected-overflow.png`).
- B095 step 6 on the `ug` label view: long-press a card, back — the
  selection clears and the bar reads `ug` again; back again — the bar
  reads `Notes` (`03`..`05`). Passes.

Afterwards `keepclone-e6a87a6-debug.apk` was reinstalled on the
emulator.

## 2026-09-25 — review round 2 (tip 468176d, base d04fe2b)

Rebased onto d04fe2b (F127) with `git rebase d04fe2b`: no conflict.
F127 touched `doc/adr/0027`, `mobile/doc/architecture/sync.md`,
`mobile/lib/core/core_sync.dart`, `mobile/lib/sync/*` and
`mobile/test/sync/copy_notice_test.dart`; none of this task's files.
It carries no message change, so the bindings did not move.

The reviewer's four points, each fixed as the lead specified:

- **F1**, an empty `Others` heading over a label view holding pinned and
  archived notes only. `headsOthers` is now `others.isNotEmpty ?
  (pinned.isNotEmpty || archived.isNotEmpty) : (pinned.isNotEmpty &&
  archived.isEmpty)`, so Notes still heads an empty Others under Pinned
  alone, as on main.
- **F2**, D4 was not pinned where Pinned would be the leading run. Two
  core tests added.
- **F3**, a list held short of the count put live cards under Archive.
  `OpenNotesView` now keeps `_archiveStart = count - archivedCount`
  and `archivedCount` answers `cards.length - clamp(start, pinnedCount,
  cards.length)`. The getter keeps its name and meaning (how many held
  cards stand in Archive), so the screen did not change.
- **F4**, the trap heading in `notes-list.md` became "A section per
  masonry, an index space per section". Nothing linked to the old
  anchor. The heading paragraph was rewritten to state the rule, and a
  paragraph says why the start is kept rather than a count from the end.

### Seen red

F2, under the reviewer's mutation (`!in_the_archive_section` dropped
from `leads`); the two tests pass on the unmutated code:

```text
a_label_view_holding_only_a_pinned_archived_note_counts_it_archived FAILED
  left: Counted { count: 1, pinned_count: 1, archived_count: 1 }
  right: Counted { count: 1, pinned_count: 0, archived_count: 1 }
a_pin_does_not_lead_inside_a_label_views_archive_section FAILED
  left: [second, first]   right: [first, second]
test result: FAILED. 90 passed; 2 failed
```

F1 and F3, against the round-1 code:

```text
open_notes_view_test: a list held short of the count draws no Archive
  rather than a wrong one [E]   Expected: <0>  Actual: <3>
notes_list_selection_test: a label view with pinned and archived notes
  and no others draws no Others [E]
  Expected: no matching candidates
  Actual: Found 1 widget with text "Others"
```

The second F1 test (every note archived: only `Archive`, no empty
sentence) passes on the round-1 code, whose rule already left it
right. It is red under the reviewer's mutation `headsOthers =
pinned.isNotEmpty || archived.isNotEmpty`, which is what it pins:

```text
a label view with pinned and archived notes and no others draws no
  Others [E]   Found 1 widget with text "Others"
a label view with every note archived draws only Archive, not the
  empty sentence [E]   Found 1 widget with text "Others"
+8 -2: Some tests failed.
```

### Done gate (tip 468176d)

```text
cd core && cargo fmt --check                          clean
cd core && cargo clippy --all-targets -- -D warnings  Finished, no warnings
cd core && cargo test                                 1141 passed, 0 failed
cd mobile && fvm dart format .                        211 files (0 changed)
cd mobile && fvm flutter analyze                      No issues found!
cd mobile && fvm flutter test                         +1447: All tests passed!
flutter_rust_bridge_codegen generate (x2)             0 files moved
collision check                                       printed nothing
grep -n "Notes, and carrying the label" core/doc/architecture/application-api.md
                                                      printed nothing
```

(Mobile's count includes F127's tests from the rebase.) No second
emulator walk: the round-2 changes are pinned by tests, and the lead
covers them with the next APK batch from main.
