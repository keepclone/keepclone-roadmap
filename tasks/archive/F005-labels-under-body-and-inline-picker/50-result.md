# Result

## Commit

```
feat(labels): put labels under the note body, and behind #

The note's labels sat above the body, pinned there by the screen's own
Column, next to a permanent "Add label" text field. They now ride in the
editor's footer, inside the same scroll container as the document, and read
under the body the way Keep's do. Tapping one opens the label-selection
screen — the same route the more menu takes, now one `openLabelSelection`
rather than two Navigator calls. The add-label field is gone.

What replaces it is the `#` picker. Typing `#` at the start of a word opens
a card of matching labels, narrowing as the user types; tapping one spells
the hashtag out and attaches the label, and a name nothing answers to is
offered for creation as the first row, carrying the text verbatim.

The card's whole behaviour is one rule asked again on every selection
change: `#` mid-word never opens it, and a space, a deletion, a moved caret
or Escape all close it because each makes that rule return null.

The title and the attention strip move into the editor's header, which the
labels move forces: with the footer inside the scroll container, a pinned
title would leave the note in two independently scrolling pieces.
```

## Summary

Two pieces that meet at `EditorSession`.

**Where labels read.** `AppFlowyEditor` takes a `footer`, and
`PageBlockComponent` renders it as the last item of the same
`ScrollablePositionedList` that holds the document's nodes — so the
acceptance criterion "the bottom of the editor's scroll container, below the
body" needed no scroll plumbing of our own, only the right slot.
`NoteLabelChips` offers one gesture (tap opens the label-selection screen)
and no field, and renders nothing at all on an unlabelled note.

**How one is attached while writing.** `HashtagLabelPicker` derives its
state rather than tracking it: on every `selectionNotifier` fire it
recomputes `hashtagUnderCaret`, and that single rule gives open, filter and
every form of dismissal at once — including Escape, which AppFlowy already
binds to `selection = null`. The one thing it does track is the dismissal,
because a completion leaves `#Work` behind with the caret at its end, which
is a hashtag the recomputation would reopen on.

**Three decisions worth naming**, all recorded in `40-log.md` with their
reasoning:

- The create row appears whenever no *active* label answers to the typed
  text, not only when the filter comes back empty. That satisfies the
  criterion as written and is the reading under which "the first row" is
  load-bearing: with "Workout" on file, `#work` offers `Create "work"`
  first and `Workout` under it.
- The chips lost their delete handle. The description gives them one
  gesture, and removing a label lives on the screen that gesture opens.
- Completing spells the hashtag out and leaves it in the text, because both
  `10-description.md` and `20-prompt.md` say "completes the text".

## Changes

| File | What |
| --- | --- |
| `lib/core/util/name_order.dart` | `nameContains`: T011's fold, extended to containment |
| `lib/notes/presentation/labels/labels_screen.dart` | filters through it; `openLabelSelection` extracted |
| `lib/notes/domain/label_hashtag.dart` | **new** — `labelHashtagAt`, `hashtagUnderCaret`, `LocatedHashtag` |
| `lib/notes/domain/label_index.dart` | `matching`, `nameToCreate`, `labelIndex` exposure |
| `lib/notes/domain/editor_session.dart` | `completeHashtag`, `labelIndex` |
| `.../note_editor/widgets/inline_label_picker.dart` | **new** — the card, presentation only |
| `.../note_editor/widgets/hashtag_label_picker.dart` | **new** — watches, anchors, dismisses |
| `.../note_editor/widgets/note_label_chips.dart` | **new** — the strip under the body |
| `.../note_editor/widgets/label_chip_input.dart` | **deleted** |
| `.../note_editor/widgets/editor_bottom_bar.dart` | more menu uses `openLabelSelection` |
| `.../note_editor/note_editor_screen.dart` | header / footer / picker wiring |

`labels_screen.dart`'s `toLowerCase().contains` was the second filtering
rule T011 exists to remove, and it is switched over in the same pass — one
line, same feature, and leaving it beside the shared rule would have been
the more confusing outcome.

## Tests

`fvm flutter analyze` — clean. `fvm flutter test` — **727 passing, 9
skipped** (the `test/integration/` cases that skip themselves when no
backend is reachable).

New:

- `test/notes/label_hashtag_test.dart` — 12 cases on the rule alone: `C#`
  and `a#b` do not open it, `##` does not either, a space or a newline ends
  it, a bare `#` asks with an empty query, only text behind the caret counts.
- `test/notes/inline_label_picker_test.dart` — 16 widget cases over a real
  `AppFlowyEditor` and no note: opening, narrowing, the create row's
  position, tapping, closing four ways, read-only, and that the card is
  anchored at the caret and stays on screen.

Extended: `name_order_test.dart` (`nameContains` folds both sides),
`label_index_test.dart` (`matching` / `nameToCreate`, including the trashed
name that is offered for creation because nothing else can reach it),
`editor_session_test.dart` (`completeHashtag` spells out, attaches, keeps a
mid-token tail, and refuses a hashtag that has since changed),
`note_editor_screen_test.dart` (labels below the body inside the editor,
tapping opens the screen, read-only opens nothing, unlabelled shows no
strip).

Changed: the two cases asserting the editor had an add-label `TextField`
now assert it has only the title's.

## Documentation

`frontend/doc/architecture.md` gains two sections — "The note is one
scrolling column, header to footer" and "Typing `#` attaches a label" —
covering the header/footer decision, the derived-state design, why the card
is placed a frame late, and why AppFlowy's own `SelectionMenu` was not
reusable. No ADR is affected: this changes no decision, and ADR-0018's
resolution rules and ADR-0024's read-only rule are both honoured rather than
altered.

## Follow-up

- **Not run on a device.** Validation is `analyze` and `test`, as
  `20-prompt.md` asks; the widget tests mount a real editor and assert the
  card's placement geometrically, but nobody has looked at it on a phone.
  Worth a glance when the next editor task opens the app.
- **The `#` picker is the body's only.** Typing `#` in the title does
  nothing, which matches Keep. Nothing depends on that staying true.
- **Completion leaves `#Work` in the text.** That is what the task asked
  for. If Keep is later found to strip the token instead, it is a one-line
  change in `EditorSession.completeHashtag` and a test.
