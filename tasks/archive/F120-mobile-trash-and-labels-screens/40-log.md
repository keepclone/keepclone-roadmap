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

## Rebased onto main at f91e505 (F114 landed; B065 below it, core only)

- One conflict, `mobile/doc/architecture.md`'s index: kept main's editor
  row, this task's labels row and its longer notes-list row. Nothing
  else conflicted.
- What the trash's read-only push relies on is unchanged by F114:
  `NoteEditorScreen`'s constructor is the same, and `readOnly` reaches
  the checklist body — each box's tap is null and the body answers with
  `Notes in Trash cannot be edited.`. The editor slice tests that on its
  own screen; nothing drove it through the trash, so
  trash_screen_test "a trashed checklist draws its boxes and refuses
  them" does: one box ticked, a tap on the open one says the sentence
  and sends nothing. Seen red with the trash pushing `readOnly: false`.
- Gate after the rebase: analyze No issues found; test All tests passed!
  (943, F114's included); format 0 changed (155 files); arch check 0
  under mobile/; both `git diff main` lines 0 (against main now that it
  is the base); fold/compare/sort 0; pinnedCount 0; readOnly: true 1;
  the three _NotBuiltYet tiles 0; keepclone_core imports 0.

## Review round 1 (accept with fixes), at 049e851

Every item below was seen red before it passed: the three changed
label expectations failed against the old code; every other fix and
every guard was undone alone and its test file failed (the runner is a
scratch script; its output is summarised here).

1. **Empty trash read its ids before the question.** `DeleteForever` in
   the core does not check that a note is trashed, so a note another
   device restored while the question was up was destroyed on confirm.
   The ids are now read from the view after the answer ("deletes what
   the trash holds once the question is answered", red with the ids
   read first: sent a, b, c). One card's delete now sends nothing and
   says the note is no longer in the trash if the view no longer holds
   it ("a note restored elsewhere while the question was up is not
   deleted"). **The shell narrows the window to one command's time; the
   core closes it** — a `DeleteForever` that refuses a note not in the
   trash, which the lead files.
2. **A renamed label kept its old title on the list.** Every `Labels`
   read now retitles a label destination by id, and the list reads
   `Labels` on return from the labels screen ("a label renamed there is
   the title on return"; red with either half undone). B066 is this.
3. **Screen-gone guards.** Every `mounted` check in both screens is now
   driven by a test and was seen red alone (trash: window refused,
   window read, busy reset, delete confirmed after, empty confirmed
   after, `_say`; labels: read refused, read, busy reset, `_forget`,
   create taken, rename taken, trash confirmed after, trash taken, purge
   confirmed after, `_say`). A screen taken away under an open dialog is
   driven by `NavigatorState.removeRoute` on the screen's route. Two
   were removed, each with the reason in a comment: the trash's
   `_redraw` (its listener is removed before the view is disposed) and
   the create row's focus listener (it acts only on a gain of focus,
   which a field out of the tree cannot have).
4. **`_pushAndDrainOnReturn` had no `finally`.** The pause is now
   `OpenNotesView.pausedDuring`, which every push, the trash's editor
   push and the account route go through, and which resumes in a
   `finally` and answers whether the route threw; the screen says so.
   Tested in open_notes_view_test ("a route that throws still resumes
   the view…"), and the existing account-route screen test now drives
   the same method. A screen-level test through a throwing
   `NavigatorObserver.didPush` was tried and dropped: an observer that
   throws leaves the navigator's own debug lock set, so it tests Flutter
   rather than this screen. B067 is this.
5. **One send per tap.** Both screens hold a `_busy` flag, as the
   account screen does: the handler returns early while one is out, and
   the trash's card buttons, Empty trash and the label trash's buttons
   are drawn off. The handler guard is what a second tap in the same
   frame hits (tests tap twice before a pump); the drawn-off buttons
   are asserted too. Each half was seen red alone.
6. **The create row matches `frontend/`.** Read from
   `frontend/lib/notes/presentation/labels/labels_screen.dart`:
   `_submitCreate` cancels on an empty name (no sentence), shows
   `"<name>" already exists` on a clash, and on success calls
   `_cancelCreate` — clear, unfocus, row idle. That last part is what
   the old client did, so it is matched as is: **the row does not stay
   ready for another name after Enter; it closes.** The one difference:
   the old client trimmed before its empty check, and this screen checks
   only for an empty field, sending a name of spaces as typed so the
   core's blank rule answers it (`A label needs a name.`), because a
   trim here would be the name rule in Dart.

The notes-list.md sentence on the card buttons now says what is drawn
and why, per the maintainer's choice B (2026-09-22): a row beneath the
card's coloured surface in its own cell, the old client having drawn
them inside the colour, until the Keep UI is adopted.

Gate: analyze No issues found; test All tests passed! (961); format 0
changed (155 files); arch check 0 under mobile/; both `git diff main`
lines 0; fold/compare/sort 0; `trim()` under labels 0; pinnedCount 0;
readOnly: true 1; the three `_NotBuiltYet` tiles 0; keepclone_core
imports 0.
