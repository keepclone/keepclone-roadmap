# Log

## Baseline, at `9db7ea9` (before the first edit)

Branch `feat/F112-mobile-notes-list` cut from `9db7ea9` by sha.

```text
cd mobile && fvm flutter analyze                    No issues found! (7.0s)
cd mobile && fvm flutter test                       All tests passed! (298)
cd mobile && fvm dart format --output=none
            --set-exit-if-changed .                 78 files, 0 changed, exit 0
cairn arch check | grep "mobile/" | wc -l           0
^import 'package:keepclone_core  (lib)              1
^import 'package:keepclone_core  (test, tool)       0
revealSecret|secretFromText       (lib)             1
appflowy|flutter_bloc|drift|cryptography|http:      0
"write a note"  in main.dart                        1   (the thing deleted)
\.pinned\b  in mobile/lib/notes/list                1   (grep: no such dir)
package:keepclone/notes in lib/core, lib/auth       0
package:keepclone/notes/list in lib/notes/editor    0
```

Every line answered what `30-plan.md`'s gate says it answered at
`9db7ea9`. No pre-existing hit is being carried.

## The view's lifecycle: every claim, and the mutation that reddened it

Each line below is a production edit, the test run under it, and the
assertion it failed on. Restored after each.

**The generation gate — the id captured before an await is compared with
the one held.** The two halves cover each other (`dispose` clears the id,
so `_viewId == id` is already false once `_disposed` is), so both were
removed together: `_stillHolds(id) => true`.
Test `a window answer that lands after the screen went is dropped`:

```text
  Expected: an empty iterable
  Actual: [Instance of 'Card', Instance of 'Card', Instance of 'Card']
  Which: is not empty
  test/notes/list/open_notes_view_test.dart 181:23
```

**`NoSuchView` re-opens and mints a new id.** Mutation: the recovery
treats every refusal as a stop (`|| true` on the branch that gives up).
Test `a view the core no longer holds is re-opened, quietly`:

```text
  Expected: 'view-2'
  Actual: 'view-1'
  test/notes/list/open_notes_view_test.dart 227:27
```

**The recovery cannot loop.** Two mutations, because the bound has two
halves.

- The bound removed — the pass after a re-open may re-open again
  (`mayReopen: false` → `true`). Test
  `a re-open the core refuses is not asked again` **does not terminate**:
  `flutter test` was killed at 120s with no output. That is the failure
  the bound prevents, and it is a red the assertion never gets to state.
- The bound kept but made silent (`if (!mayReopen) return;` before the
  refusal is recorded), so the same test reaches its assertion:

```text
  Expected: <NotesViewTrouble.refused>
  Actual: <null>
  test/notes/list/open_notes_view_test.dart 253:25
```

**`dispose` closes the view.** Mutation: the close is not sent.
Test `the screen going closes the view exactly once`:

```text
  Expected: ['view-1']
  Actual: []
  Which: has too few elements
  test/notes/list/open_notes_view_test.dart 158:27
```

**The splice rebuilds from `ViewCount`, never from what is held.**
Mutation: `length: math.max(counted.count, _cards.length)` — a splice in
place. Test `a view that shrank drops the cards it left behind`:

```text
  Expected: <3>
  Actual: <5>
  test/notes/list/open_notes_view_test.dart 323:30
```

**A push without a pause.** Mutation: `void pause() {}`.
Test `a paused view asks the core for nothing`:

```text
  Expected: <3>
  Actual: <9>
  test/notes/list/open_notes_view_test.dart 373:41
```

**A pause without a resume.** Mutation: `resume` clears the flag and does
not drain. Test `and drains once when the route on top of it is left`:

```text
  Expected: <6>
  Actual: <2>
  test/notes/list/open_notes_view_test.dart 397:30
```

**Changed ranges arriving while paused union into one.** Mutation:
`union` answers the newer range alone. Same test:

```text
  Expected: 'note-0 v2'
  Actual: 'note-0 v1'
  test/notes/list/open_notes_view_test.dart 406:35
```

That last mutation survived the first version of the test, whose three
ranges ended with one covering the whole view — the union was doing
nothing the last range did not. The test now raises two ranges at
opposite ends and asserts both positions carry the rewrite.

## The masonry's claims, and their mutations

**The prediction equals the laid-out card.** The first mutation tried —
changing `NoteCardGeometry.titleGap` from 4 to 5 — reddened **nothing**,
and that is the point of the shared constant: both descriptions read it,
so it cannot drift. The mutation that models a real drift is a literal on
the widget side the metric never sees: `SizedBox(height: 5)` in place of
`SizedBox(height: NoteCardGeometry.titleGap)`. The matrix reddens on
every case, one pixel at a time:

```text
  Expected: <121.0>   Actual: <120.0>
  Expected: <229.0>   Actual: <228.0>
  Expected: <373.0>   Actual: <372.0>
```

**The extent is the packed height.** Mutation:
`computeMaxScrollOffset => _layout.extent * 1.5`. Test
`the packed height is what the sliver reports`:

```text
  Expected: a non-empty iterable
  Actual: ()
  Which: is empty
  test/notes/list/notes_list_screen_test.dart:173
```

Scrolling to what the scrollbar calls the end lands on blank space, so
there is no last card to measure. The test had to gain that
`isNotEmpty()` first: without it the mutation threw `Bad state: No
element` out of `find.byType(NoteCard).last` instead of failing an
assertion.

**A view that shrank leaves the person at the new end.** Two mutations
were tried and the first did not redden: building the `ScrollController`
in `build()` rather than keeping it on the `State` leaves the offset
where it was, because `Scrollable._updatePosition` hands the old position
to the new controller. The one that reddens is a rebuild from scratch —
`key: ValueKey(view.cards.length)` on the `CustomScrollView`:

```text
  Expected: <1956.0>
  Actual: <0.0>
  test/notes/list/notes_list_screen_test.dart:218
```

The test also had to be corrected first: it read `position` captured
before the shrink, which is the same object afterwards, so
`isLessThan(position.maxScrollExtent)` was comparing a value with itself.
It now captures the old extent as a number and re-reads the live position
off the scroll view after the shrink.

## Where the plan was departed from, and why

- **`masonry_layout.dart` is ported without `insertionIndexAt`** and the
  nearest-centre search under it. They are the drag's, and dragging a
  card is `F119`'s; code nothing calls is noise the next reader pays for.
  `F119` brings both back with the test that justifies them.
- **`layout/attachment_box_plan.dart` is a file the plan's list does not
  name.** The plan requires the collage's box to be reserved from the
  `Card`'s attachments so a card is the same height before a download as
  after; that is `frontend`'s `attachment_grid_plan.dart` ported over
  `CardAttachment`, and it is a second subject from the metric that adds
  its height in.
- **`NotesListScreen` takes an `onAccount` callback** rather than pushing
  `AccountScreen` itself. The plan's edge list gives the `list` slice
  `core` and `editor` and no more, and the drawer naming an auth screen
  would have added a third edge for one destination. The composition root
  already reaches `auth`, so it supplies the push and the screen keeps
  the pause around it.
- **The `list -> editor` edge has two `via` entries**, not one. The lead
  asked for the drawer's dead tiles to use `F113`'s "not built yet"
  affordance, which is `mobile/lib/notes/editor/widgets/say_why_disabled.dart`.
  Nothing under `editor/` is edited; the second port is declared rather
  than the sentence being written twice.
- **`open()`'s first draw may recover from `NoSuchView` once.** The plan
  has the initial draw at `mayReopen: false`. At that setting a core that
  answered `NoSuchView` to the very first `ViewCount` left the screen
  empty and silent — no cards, no sentence, no recovery. The bound that
  matters is one re-open per refresh, so the first draw recovers like any
  other and the pass that follows it records the refusal.

## Findings that were not fixed

- `NotePalette.controlSurfaceOf` is ported whole (V4) and nothing calls
  it: it is the fill a control on a coloured note wears, which `F118`'s
  colour sheet needs. Its contrast ceiling is documented on the member
  and has no test in this tree — the frontend's was in a file this unit
  does not port.
- The `.pinned` gate line has no row in `doc/toolbox.md`. It is a
  standing invariant of this slice rather than a check of this change,
  but `doc/toolbox.md` is not in this task's Files to Modify and adding
  a row is a decision about what the project ships. Named in
  `50-result.md` as follow-up.
- `AttachmentBoxPlan` has no test file of its own. Its behaviour is
  covered through the matrix — nine of the matrix's cases are pictures,
  including the unusable-dimensions one — and every number it produces is
  asserted against a laid-out card. A unit test over the packing order
  would be `F116`'s to add beside the tiles it draws.

## Close

Five working commits were squashed onto `9db7ea9`. The pre-squash tip
was `caad9a2`; the branch `feat/F112-mobile-notes-list` is now one
commit, `36cca6d`. Nothing was pushed. No command was refused.

The gate on the squashed commit: `fvm flutter analyze` clean,
`fvm flutter test` 590 passing, `fvm dart format --set-exit-if-changed`
clean, `cairn arch check | grep mobile/` 0, and the eight grep lines at
the values the plan states.

## Rebased onto B041

`git rebase --onto a7cd678 9db7ea9` — still one commit, same message and
footer. The tip is `97a1256` and its parent is `a7cd678`; the
pre-rebase tip was `36cca6d`.

**One conflict, in `mobile/doc/architecture.md`.** Both tasks edit the
index table at the same line: B041 extends the editor row's description
with "and the view an offset is counted in", and this task adds a
`notes-list.md` row after it. Resolved by keeping both — B041's wording
of the editor row, then the new row. The table now carries every page
once.

**The seams B041 moved touch nothing here, and the analyzer is what
says so.** It was run first and answered `No issues found!` with no
edit. The reason: no file of this task ever constructs a `Note`. Where
the list pushes the editor — `phase_route_test.dart`,
`no_secret_is_rendered_test.dart`'s walk, and the list's own "the plus
makes a note" test — the fakes answer `Reply.noteCreated` and then
`Reply.done`, because what those tests assert is that the route was
pushed and that nothing the core answered was rendered, not what the
editor drew. So the required `view` on `Note`, on `Command.edit` and on
`Command.holdCaret` reaches no call site of this task's, and nothing
here names `view` at all: the only `view:` in this slice is
`_NotesScrollView(view:)`, which is this screen's own notifier.

**`Failure.viewOutOfDate` falls into a default arm that writes its own
sentence.** The list has two switches over a `Failure` and both are
non-exhaustive by design — `_sayWhyNot` ends in `_ => 'That note could
not be made. Try again.'` and `_sentenceFor` in `_ => 'Your notes could
not be read. Try again.'`. `OpenNotesView` has no `Failure` switch at
all; it tests `is! Failure_NoSuchView`. A variant added to the wire
therefore lands on a fixed sentence rather than on an analyzer error,
and the value itself is never interpolated. The cost is the one this
shell already accepts: a new variant gets a general sentence until
somebody gives it a better one.

The re-gate on `97a1256`: `fvm flutter analyze` clean, `fvm flutter
test` **594** passing (this task's 590 plus B041's 4), format check
clean, `cairn arch check | grep mobile/` 0, the eight grep lines at
their stated values, and the boundary diff against `a7cd678` empty.
