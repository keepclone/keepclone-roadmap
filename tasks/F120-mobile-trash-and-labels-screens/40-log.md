# Log

## Baseline, at aee658b (main, F118 landed), before the first edit

```yaml
fvm flutter analyze:                        No issues found!
fvm flutter test:                           All tests passed! (788)
dart format --set-exit-if-changed:          0 changed (134 files)
cairn arch check | grep mobile/:            0
diff vs main, the wire and the seam:        0
diff vs main, layout/preview/card/editor:   0
keepclone_core imports under lib/notes:     0
_NotBuiltYet Trash|Labels|Create new label: 3 (the tiles this task fills)
the four greps over the new files:          n/a, the files do not exist
```

## Plan corrections

- **V11 was decided the other way by F118 landing first.**
  `OpenNotesView.open(sort, filter)` takes the filter per open (F118's
  shape), and the plan's own rule for this collision is that the
  lands-second keeps F118's. The trash calls
  `open(sort, const ViewFilter.trash())`; `OpenNotesView` and its test
  are not changed, and checklist step 2 is void.
- **Empty trash reuses F118's `actOnEach`.** The plan wrote a loop of
  its own only because `act_on_selection.dart` was a file this task
  could not create; it is on `main` now, in this same slice. One runner
  for "one command per note", not two.
- **The trash opens under the list's sort.** The plan named no
  `ViewSort`. The notes list already holds the device's `noteSort`, so
  it hands it over; the core's Trash order has no pinned prefix
  whichever sort it is.
- **The drawer is F118's, not the plan's tile list.** F118 filled
  Archive and the label rows; this task fills Labels, Create new label
  and Trash; Settings and Help & feedback stay `_NotBuiltYet`. The
  Boundaries line saying Archive stays `_NotBuiltYet` is stale.

## Judgement calls inside the plan

- **The trashed card's two buttons are the card's own, per card (V2 as
  written).** The standing answer is that the trash card keeps its
  Restore and Delete forever "on the card", as the old client's did.
  V2 honours it: each card carries both, in a fixed-height row in that
  card's own masonry cell, directly beneath its `NoteCard`. What differs
  from the old client is only that the row sits under the coloured
  surface rather than inside it, which is what keeps `note_card.dart`
  and the metric untouched. By-hand check 1 is where the maintainer sees
  whether that reads as "on the card".
- **"A rename that changes nothing sends nothing"** is an exact equality
  between the rename field and the text it opened with — about the edit,
  not a name rule. Nothing is trimmed or folded: `Work ` is sent, and a
  test says so.
- **The trash takes the list's column count** as well as its sort, so it
  is laid out as the person last chose; it has no toggle of its own.
- **`Empty trash` refused only by `NoSuchNote`** says "N note(s) was/were
  no longer in the trash", since the person's goal happened elsewhere;
  any other refusal counts what could not be deleted.
- **`setState` moved out of the `try` in both reads.** The first mutation
  of the trash window's `mounted` guard stayed green: `setState` after
  dispose threw inside the `try`, the `catch` swallowed it, and the
  second guard hid the bug. Reading in the `try` and writing state after
  it makes the first guard load-bearing, and its mutation goes red.

No core message was found missing. Every command sent is one F110 typed.

## main moved during execution

F114 (`f91e505`, the editor's checklist) landed on `main` while this
ran. The two `git diff main` gate lines therefore count F114's files;
measured against this branch's point (`aee658b`) they answer 0. The
branch merges onto the new `main` with one conflict, in
`mobile/doc/architecture.md`'s index table: F114 rewrote the editor
row, this task added the labels row under it and extended the
notes-list row. Resolution is to keep both.

## Claims and the test carrying each (every one seen red, below)

```yaml
trash:
  opened under Trash, closed with the screen:  trash_screen_test "is opened under the Trash filter" (T1)
  window from TrashWindow, not seven:          "states the window TrashWindow answered" (T2)
  follows a re-open:                           "follows a different window on a re-open"
  no deadline on a card:                       "no card carries a deadline"
  no Pinned header though counted:             "draws no Pinned header" (T3)
  restore is one Restore:                      "restore sends exactly one Restore" (T4)
  delete forever asks, cancel sends nothing:   "delete forever asks first" (T5)
  confirm sends one DeleteForever:             "confirming sends exactly one DeleteForever"
  Empty trash asks, counts:                    "asks first, naming how many" (T6b)
  Empty trash cancel sends nothing:            "cancelling sends nothing"
  one per id, paused, drained once:            "sends one DeleteForever per note and redraws once" (T6)
  not offered when empty:                      "an empty trash says so, and offers no Empty trash" (T13)
  NoSuchNote one sentence, no half state:      "a note deleted on another device" (T7)
  the rest of a run still goes:                "a note gone meanwhile is said once" (T8)
  a refusal renders nothing the core carried:  "any other refusal", "a run refused otherwise"
  tap is readOnly, no operation on return:     "a tap opens the note read-only" (T9)
  Nothing in Trash:                            "an empty trash says so" (T10)
  cell exactly as packed, 4 arrangements:      "a trashed cell is exactly as tall" (T11, T11b)
  screen gone, no notify:                      restore, Empty trash run, TrashWindow (T12, window)
  pushed under the list's pause, its sort:     notes_list_screen_test "Trash opens the trash" (S1)
labels:
  order as answered, trashed under heading:    labels_screen_test "in the order Labels answered" (L9), "under their own heading"
  create sends what was typed, re-reads:       "creating sends what was typed" (L1, L11)
  no row added by the screen:                  "drawn only from what Labels answers" (L10)
  rename / trash / restore / purge re-read:    "renaming sends", "trashing asks first", "restoring", "purging asks first" (L1)
  LabelNameInUse keeps the row, one sentence:  "a name in use leaves the row open" (L3, L4)
  LabelNameEmpty, NoSuchLabel own sentences:   "an empty name", "a label gone elsewhere" (L12, L13)
  create reviving a trashed label as answered: "a create the core answers with a trashed label"
  trash / purge ask first, say what happens:   (L5, L6); cancel: "cancelling the trash/purge question"
  unchanged rename sends nothing:              "a rename that changes nothing" (L2)
  entry points idle / focused:                 "Labels lands on an idle screen", "Create new label lands" (L7);
                                               list: "Labels lands…", "Create new label lands…" (swap mutation red)
  screen gone, no notify:                      "a create…", "a re-read…", "a refusal that lands after" (L8, re-read guard)
drawer:                                        notes_drawer_test "<tile> closes the drawer and asks for its screen" (D1)
nothing a Failure carries is rendered:         no_secret_is_rendered_test, the walk over both screens answered
                                               and refused, and the labels screen refused (W1, W2)
```

## Mutations (each applied alone, the named test run, then restored)

All red: T1 filter→notes; T2 `$days`→7; T3 a Pinned sliver when
counted; T4 restore→deleteForever; T5/T6b no question; T6 no pause;
T7 failure interpolated; T8 gone-sentence→generic; T9 readOnly false;
T10 empty text; T11 packed +8; T11b row −8; T12 `_say` unguarded;
T13 offered when empty; the window's first `mounted` guard (after the
`setState` move above); L1 no re-read; L2 no unchanged check; L3 every
refusal closes the row; L4 name interpolated; L5/L6 no question; L7
autofocus off; L8 `_say` unguarded; the re-read's `mounted` guard; L9
order reversed; L10 local append (a first attempt at this one was the
same edit as L1 and stayed green — the mutation, not the test, was
wrong); L11 trim; L12/L13 generic sentence; D1 Trash tile calls
onLabels; W1/W2 failure interpolated on each screen; S1 trash under
manual sort; the list pushing `.edit` for Create new label.

## Gate, at the end

```yaml
fvm flutter analyze:                        No issues found!
fvm flutter test:                           All tests passed! (846), from 788
dart format --set-exit-if-changed:          0 changed (142 files)
cairn arch check | grep mobile/:            0
diff vs aee658b, the wire and the seam:     0   (vs main: 3, F114's)
diff vs aee658b, layout/preview/card/editor: 0  (vs main: 14, F114's)
the fold/compare/sort grep:                 0
pinnedCount in trash_screen.dart:           0
readOnly: true in trash_screen.dart:        1
_NotBuiltYet Trash|Labels|Create new label: 0
keepclone_core imports under lib/notes:     0
```
