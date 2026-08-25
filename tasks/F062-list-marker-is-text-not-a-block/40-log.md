# Log

## Baseline, before the first edit

```
cd frontend && fvm flutter analyze                   No issues found!
cd frontend && fvm flutter test                      1625 passed
cd frontend && fvm dart format --set-exit-if-changed .   0 changed
cairn arch check                                     no findings
```

Nothing in the tree was failing before the branch, so every line the gate
below shows is this change's.

## Two corrections to the plan

**The hold while the boxes show lives in `MarkerTyping`, not in a wrapper
around the character events.** The plan asked for `_heldWhileBoxesShow`
"generalised" over the allow-list. It cannot be: two of the three routes into
the marker rule are not character events — the backspace arrives as a
`CommandShortcutEvent` and as an `AppFlowyKeyboardServiceInterceptor` — so a
wrapper over the character list would have left the undo live in a checklist,
which is exactly what the acceptance criterion forbids. One guard inside
`MarkerTyping`, consulted by all three edits, is the same rule in the one
place all three pass through, and `_heldWhileBoxesShow` disappears with the
packaged list conversions it existed for.

Read literally, "the whole set … is held while the boxes show" would also
hold `insertNewLine` and stop return working inside a checklist. Taken as the
marker machinery being held whole, which is what the AC says.

**`toggleH3` cannot be named.** The plan's command deny-list assumed the
packaged singletons were reachable. `heading_command_shortcut.dart` is not
exported: `toggleH1`, `toggleH2`, `toggleH3`, `toggleBody` and
`toggleHeadingCommands` are all private to the package, and they reach
`standardCommandShortcutEvents` through a spread. The other eight removals
are compared by identity; H3 is removed by the package's own key string, and
`note_editor_style_test.dart` asserts the *difference* between the two lists
so a key that goes stale in an upgrade fails there rather than quietly
letting H3 back into a note.

## Where the interceptor is registered

The plan put the registration in `note_editor_screen.dart`, following the
session's `EditorState`. It is in `MarkerTyping._arm` instead, at the moment
an automatic edit arms a pending edit. Both problems the risk table names are
answered there and nowhere else: the keyboard service's `GlobalKey` resolves
to nothing until the editor has been laid out — so a registration at
`_adoptSession` time finds no service at all, and the session arrives *before*
the editor is built — and an automatic edit is proof the user has just typed
into this editor, so its service exists and is the current one. The screen
still calls `follow(editorState)` from both places, which is what re-points
the transaction subscription and drops the pending edit across a swap.

## What the "ordinary new line" case actually reads

`Enter` with the caret at or before the marker's end falls through to
`insertNewLine`, per the plan. On `• milk` with the caret at 0 that leaves
`''` then `• milk` — the empty line goes *above*. Worth knowing before
reading the test: it is the packaged behaviour, not a marker rule, and the
alternative is the `• • milk` the risk table names.

## The divider fixtures were kept

`bulletedListNode` fixtures had to go — the type is gone. `dividerNode()`
ones stayed: a note can no longer make one either, but a node with **no
delta** is exactly what the error builder exists to rescue and what
`ChecklistView`'s "a line is a node that carries a delta" rule is about, and
there is no other deltaless node to write it with. Each surviving use says so
in a comment.
