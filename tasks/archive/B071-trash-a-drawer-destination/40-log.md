# B071 — log

## Baseline (fa28938, before the first edit)

```yaml
fvm dart format --set-exit-if-changed .: 0 changed
fvm flutter analyze:                      No issues found
fvm flutter test:                         All tests passed (1052)
cairn arch check:                         10 findings, all "unused" notices
                                          under core/doc/slices
```

A first baseline run showed `-2`: the file rename landed while that run
was still collecting. Re-run on a clean checkout of fa28938, it is the
green line above. The fvm guard refuses a second worktree outside this
one, so the clean run was on a parked WIP commit, since squashed away.

## Against the plan

- The plan was written against 72033c8; F119, F121 and B051 had landed
  since. F119 took `_MasonrySection` into `masonry_section.dart` and
  limits the drag to `_showing == NotesDestination.notes`, so the trash
  needed no drag gate of its own: `TrashView` draws its own masonry,
  which never wires a long press. The isTrash gate first put in
  `_pressed` was unreachable for that reason and was taken out again.
- The Strategy's defaults were taken as written (the caller's
  instruction): one screen and one view, `TrashActions`, F120's bar plus
  the sync indicator, no FAB and no selection, back as from Archive.
- The questions stay widgets': `TrashActions.deleteForever` and
  `emptyTrash` are handed `confirm` callbacks, which the list screen
  builds from `confirmDeleteForever` / `confirmEmptyTrash` over its own
  context. `mounted` in F120 became `_disposed` in `TrashActions`, and
  F120's `_say` (silent once the screen had gone) became `_tell`
  (silent once the trash has been left).
- The editor's "could not be opened" sentence under the trash is the
  list's own ("That screen could not be opened. Try again."): the tap
  goes through `_pushAndDrainOnReturn`, as the plan says.
- `tester.longPress` on a trashed card ends as a tap and opens the
  read-only editor, because the card has no long-press recognizer (as on
  F120's screen). The no-selection test therefore holds the press past
  the timeout, checks there, and cancels.

- Outside the plan's Boundaries by one test file:
  `test/auth/no_secret_is_rendered_test.dart` walks the drawer's trash
  and left it with `pageBack`, which a destination has no button for
  (three cases failed with no `CupertinoNavigationBarBackButton`). The
  walk now leaves the trash by choosing Notes in the drawer; what it
  checks on the trash is unchanged. F120 grew this walk the same way.

## Rebase onto e9f2ba1 (B072, B073, F125 landed)

Three conflicts, each kept both sides:

- `notes_destination.dart`: `isTrash` kept, over B073's
  `emptySentence` comment (a deleted label's view goes to Notes).
- `widgets/notes_drawer.dart` class comment: B072's Labels heading with
  Edit, and Trash as a destination. The Trash `_DestinationTile` merged
  cleanly beside the heading.
- `notes-list.md` "What is reserved": B072's heading sentence, with
  Trash as a destination.

Auto-merged, checked by hand: B073's `_kept` goes home through `_show`,
so it disposes the trash's actions like any other destination switch
(it only acts on a label destination). B072's walk in
no_secret_is_rendered_test taps Edit and still leaves the trash by
Notes. After the rebase: format 0 changed, analyze clean, all 1068
tests pass, both greps as the plan says, `cairn arch check` 10 unused
notices as on main.

## Review round 1: tests only

Three tests were added (table below). With them: format 0 changed,
analyze clean, all 1070 tests pass, both greps as the plan says, arch
check as on main. The editor-open failure sentence under the trash is
not pinned: nothing in the suite makes a push throw, and doing so is
more than a one-line test.

## Red first

Each mutation was applied by hand, the named test run and seen failing,
then reverted.

| Test | Mutation | Failure |
| --- | --- | --- |
| notes_list_screen_test "Trash shows in place, under the menu button, titled Trash, re-opened under the device's sort" | `_show` pushes `Scaffold(appBar: AppBar(title: Text('Trash')))` through `_pushAndDrainOnReturn` for the trash and returns | no `Open navigation menu` tooltip found |
| notes_drawer_test "Trash is marked while the trash is showing" | the Trash tile back to `_ScreenTile(onTap: () => onDestination(NotesDestination.trash))` | `selected` false |
| notes_list_screen_test "under Trash there is no plus and a long press selects nothing; Notes brings the plus back" | FAB gate `selecting \|\| _showing.isTrash` → `selecting` | `New note` found under Trash |
| trash_view_test "a destination chosen during the run is left open and unpaused, even when part of the run was refused" | `TrashActions.emptyTrash` without its `finally { await _view.resume(); }`; and (review) the resume skipped when the trash was left and the run had refusals, `if (!_disposed \|\| outcome.isClean) await _view.resume();` | `m` never drawn on Notes, both times |
| trash_view_test "a refusal that lands after the trash was left says nothing on the view chosen" (review) | `_tell` speaks after the trash was left: `_say(sentence)` without the `_disposed` check | a `SnackBar` on Notes |
| trash_view_test "a selection made on Notes is gone in the trash and on the way back" (review) | `_redraw` skips `keepOnly` while the trash shows | `SelectionAppBar` found under Trash |
| trash_view_test "under the manual sort a card held and moved lifts nothing, selects nothing and sends nothing" | `_body`'s trash branch only when `trash.busy`, and `_offersDrag` without the notes check, so the trash draws with the list's draggable sections | 2 widgets with text `a` (the lifted copy) |
| trash_view_test "back from Trash leaves the screen" | `canPop: !selecting && !_showing.isTrash` | `NotesListScreen` still found; the Archive case stays green |

The mutation for the drag test needs two edits because the trash never
builds a draggable section: F119's gate alone cannot be removed to make
it lift.

## F120's claims, re-hosted

All 33 test declarations of `trash_screen_test.dart` keep their names in
`trash_view_test.dart` (38 declarations now, with the five new ones
above), driven through the drawer on `NotesListScreen` pushed over a
host. Two changed what "leaving" means, since the trash is no longer a
route: "is opened under the Trash filter and closed on leaving it"
(Notes chosen, the trash view closed) and "follows a different window on
a re-open" (Notes, then Trash again). "The screen went" is the list's
route removed, as a sign-out does. The packed-cell test measures the
same four arrangements; its one-column case sets the column count with
the list's own toggle before choosing Trash.
