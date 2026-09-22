# Result

## Commit

```text
feat(notes): select notes on the list and act on them together

The list drew notes and could do nothing with them. A long press now
selects; the batch bar pins, colours, archives and trashes the
selection, the sort sheet chooses the order, and the drawer opens the
archive and each label as views of their own.

The core has no command over a set of notes, so a batch is one command
per note with the view paused for the run and drained once, and what it
did is composed from the replies: what applied stays, the refused notes
stay selected, and one sentence says how many. A view's sort and filter
are fixed when it opens, so a sort or a destination closes one view and
opens another behind the same generation guard.

The label sheet is built and not offered: nothing the core answers says
which selected notes carry a label by id.

Closes F118
```

## Summary

Acceptance criterion 5 (the label sheet over the selection) is open:
it needs a core message, and the maintainer took it as a follow-up (see
`40-log.md`, "Escalated"). Everything else is built and tested, and
every load-bearing claim was seen red against a mutation.

A reply that lands after the screen went touches neither the selection
nor the view; the account route resumes the view in a `finally` and
answers a thrown route with a sentence; the `Undo` notice dismisses
itself (`persist: false`).

Where to look:

- `act_on_selection.dart` and `_run` in `notes_list_screen.dart` — the
  whole of "a batch": one command per note, the pause in a `finally`,
  the refused notes left selected.
- `open_notes_view.dart` — `open(sort, filter)`, `showAnother`, pauses
  that nest, and an open in flight that follows the newest destination.
- `notes_list_selection_test.dart` — the screen's claims, over a fake
  core that a write changes and a filter selects from.

The fourteen defaults (V1–V14) were taken as written.

## Changes

```yaml
new, mobile/lib/notes/list/:
  selection.dart             NotesSelection (ids; selecting is the set
                             being non-empty); everySelectedIsPinned,
                             the one read of Card.pinned; sharedColourOf,
                             the colour sheet's seed
  act_on_selection.dart      actOnEach and BatchOutcome
  notes_destination.dart     a ViewFilter and its title; the empty
                             sentence; isArchive
  widgets/selection_app_bar.dart   facts and callbacks; Unarchive in the
                             archive; no label control when onLabel is
                             null
  widgets/note_colour_sheet.dart   ported: live, stays open, Default
                             first
  widgets/sort_order_sheet.dart    ported over ViewSort: four orders, the
                             arrow on the row in force, Manual with none
  widgets/label_sheet.dart   tri-state by label id over untrashed
                             labels; built, tested, not yet offered
  widgets/confirm_trash.dart the question, naming TrashWindow's days
changed:
  notes_list_screen.dart     the bar swap, the sort action, the title,
                             the destination, tap and long press,
                             PopScope, the plus and the swipe off while
                             selecting, the prune on every redraw, the
                             runs and their sentences, undo
  open_notes_view.dart       the filter a parameter; showAnother;
                             retry() without arguments; nested pauses
  widgets/note_card.dart     `selected` (a BorderSide on Card.shape) and
                             `onLongPressStart` on one GestureDetector
  widgets/notes_drawer.dart  Notes, Archive and one row per untrashed
                             label are live and marked when showing; a
                             refused Labels read is said
docs:
  mobile/doc/architecture/notes-list.md   selecting notes; two traps
                             (the one long-press recognizer, a batch is
                             one command per note); the label gap; one
                             screen, several destinations; nested
                             pauses; the Card.pinned paragraph narrowed
  mobile/doc/architecture.md one index row extended
  mobile/doc/slices/list/list.md          the file map; what is not here
tests, new: selection_test, act_on_selection_test,
  selection_app_bar_test, note_colour_sheet_test, label_sheet_test,
  sort_order_sheet_test, notes_drawer_test, notes_list_selection_test
tests, changed: open_notes_view_test (open's signature; six new),
  no_secret_is_rendered_test (the walk grows the bar, the sheets, the
  question and the sort, answered and refused), phase_route_test (one
  scroll to Account)
```

Nothing under `core/`, `frontend/`, `mobile/lib/core/`,
`mobile/test/support/`, `mobile/packages/`, `mobile/lib/notes/editor/`,
`mobile/lib/main.dart`, `layout/` or `preview/` is touched, and
`mobile/pubspec.yaml` gains no entry. The slice registry is unchanged.

## Tests

`cd mobile && fvm flutter test` — **All tests passed! (788)**, from 704
at the branch point, with no core library present. `fvm flutter
analyze`: No issues found. `fvm dart format --set-exit-if-changed`:
0 changed. Every grep line of the gate answers what the plan says;
`40-log.md` has the table and every mutation with its red output,
including the review round's six.

### By hand, by the maintainer, on a physical Android phone

The plan's seven checks stand as written; none can be seen in a widget
test. No APK was built.

Verdicts, the maintainer's, 2026-09-23 — build `d9e5509` on a Galaxy
S23 (Android 16, SwiftKey), the emulator as the second device:

```yaml
1: pass
2: pass
3: pass — under "last edited" the recoloured notes reorder, which is
   fine; under manual the list is stable
4: pass
5: partly — the titles are fine, but Trash is pushed on top of the
   current screen instead of being a destination like Archive with the
   drawer marking it current (`B071`);
   and the drawer's "Labels" entry should be
   a section title with an "Edit" text button, as the old client had
   (`B072`)
6: pass
7: pass — the batch applies offline and syncs on reconnect, also after
   the USB cable is unplugged and plugged back in
```

## Documentation

`mobile/doc/architecture/notes-list.md` carries the selection, a batch,
the destinations and the label gap; its two new `trap:` blocks bind
`note_card.dart`, `act_on_selection.dart` and `notes_list_screen.dart`.
`frontend/doc/` is untouched.

## Follow-up

- **A core read of each card's label ids** (a `Card.label_ids`, or a
  command answering them per note), so the label sheet can seed its
  tri-state. Until then the batch bar offers no label control. This is
  what keeps criterion 5 open.
- The system back during a run clears the selection, and the run's
  hold of the refused notes then re-enters selection mode.
- A partly refused tap under the open colour sheet narrows the
  selection, so later swatches colour only the refused notes.
- A destination chosen before the settings are read opens under the
  manual sort, and the start's own open then does nothing: the device's
  sort is never applied.
- The `.pinned` gate now answers one file; `D015` (the toolbox row) is
  already on the board and should say "one file", not zero.
