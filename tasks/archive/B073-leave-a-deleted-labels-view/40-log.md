# B073 — log

## Baseline (2bf9507, before the first edit)

```yaml
fvm dart format .:   165 files, 0 changed
fvm flutter analyze: No issues found
fvm flutter test:    +998, All tests passed
grep gate:           3 hits, the sentences this task rewrites —
  notes-list.md:388, notes_destination.dart:37, labels.md:117
```

Branch cut from 2bf9507, not 72033c8 as the plan was written against.
F121's `_theSettings` / `onSettings` sit outside `_readLabels`, and the
hunk did not meet them.

## Load-bearing tests, each seen red

Before the fix, the three go-home tests failed on the title
(`Found 0 widgets with text "Notes"` in the AppBar). Then each mutation
went onto the fixed `notes_list_screen.dart`, and the file was restored
after each run:

```yaml
M1 drop the go-home:
  mutation: "`if (kept == null) await _show(NotesDestination.notes);`
             removed from _readLabels"
  red: [trashing the label on view sends the list home on return,
        deleting it for good does the same,
        a label trashed elsewhere sends its view home when the drawer
        opens]
M2 go home only on trashed:
  mutation: "_kept's final `return null;` (id absent) -> `return showing;`"
  red: [deleting it for good does the same]
M3 go home on any label gone or trashed:
  mutation: "`if (labels.any((label) => label.trashed)) return null;`
             added before _kept's id loop"
  red: [deleting another label leaves the view where it is]
M4 go home only on return from the labels screen:
  mutation: "_readLabels({bool onReturn = false}); the go-home gated on
             `&& onReturn`; _theLabels calls _readLabels(onReturn: true)"
  red: [a label trashed elsewhere sends its view home when the drawer
        opens]
```

"a label renamed there is the title on return" stayed green under all
four.

## Notes

- The go-home is `_show(NotesDestination.notes)` after the `setState`,
  so it goes through `showAnother`. The last destination asked for wins,
  which covers the plan's in-flight risk. `_renamed` became `_kept`,
  which returns null for a label that is gone.
- The test fake gained `TrashLabel` / `PurgeLabel` answers. "Elsewhere"
  is the account's labels changed directly, with no event raised, which
  is what the core does today.

## Review round (verdict: accept, with wording items)

- The claim that Keep answers a merged or deleted label by going back
  to Notes is dropped from `_kept`'s comment and notes-list.md. Nobody
  checked it on a device, and Keep has no merges.
- "As the old client did" is replaced, in `_readLabels`' comment and in
  notes-list.md, by a reason that stands alone: the view would be empty
  under a title that names nothing.
- Merges are left as they are. labels.md gains one sentence naming the
  known limit: `Labels` omits merged ids, so a merge sends the view
  home as a purge does.

## Rebase onto 2054129 (F119 and B072 landed)

- One conflict, in `notes_list_screen_test.dart`. B072 renamed the
  drawer's `Labels` tile to `Edit` and retitled "Edit lands on an idle
  labels screen". Both sides are kept, and the three new tests open the
  labels screen through `Edit`.
- `_readLabels` / `_kept` merged without conflict beside F119's
  masonry move.
- M1 was repeated after the rebase. The same three tests turned red.
- Gate:
  - `fvm dart format .`: 171 files, 0 changed
  - `fvm flutter analyze`: No issues found
  - `fvm flutter test`: +1061, all passed
  - the gate grep: no hits
