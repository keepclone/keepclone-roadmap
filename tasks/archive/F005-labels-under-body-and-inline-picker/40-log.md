# Execution Log

## 2026-08-13 — agent — dependencies and context

**Action.** Verified `F003` (editor bottom action bar) and `T011` (one
name-equality rule beside `compareNames`) are both `done`. Read
`note_editor_screen.dart`, `label_chip_input.dart`, `editor_bottom_bar.dart`,
`editor_session.dart`, `label_index.dart`, `label_service.dart`,
`labels_screen.dart`, `core/util/name_order.dart` and the editor sections of
`frontend/doc/architecture.md`, plus AppFlowy Editor 6.2.0's
`AppFlowyEditor`, `PageBlockComponent`, `CharacterShortcutEvent`,
`Transaction.replaceText` and `escape_command.dart`.

**Findings that shape the work.**

- `AppFlowyEditor` takes a `footer` widget, and `PageBlockComponent` renders
  it as the last item of the same `ScrollablePositionedList` the document
  nodes live in. That *is* "the bottom of the editor's scroll container,
  below the body" — no custom scroll plumbing needed.
- Escape is already bound by AppFlowy (`exitEditingCommand`) and sets
  `editorState.selection = null`. Anything that closes the picker when the
  selection leaves the hashtag therefore gets Escape-to-dismiss for free.
- `EditorState.apply` ends by assigning `selection`, and
  `PropertyValueNotifier` fires on every assignment rather than only on a
  change. `selectionNotifier` is therefore a reliable "the document or the
  caret moved" signal — the markup toolbar already relies on this, and
  `frontend/doc/architecture.md` records it.
- `Transaction.replaceText` sets `afterSelection` to the end of the inserted
  text, which is where the caret belongs after a completion.
- AppFlowy's own `slashCommand`/`SelectionMenu` is not reusable here: it
  returns false on mobile outright, and its item model is built for
  inserting blocks.

**Next.** Refine `30-plan.md` against the code, then implement.

---

## 2026-08-13 — agent — decisions taken before writing code

**1. Chips lose their delete handle.** `10-description.md` gives the chips
exactly one gesture — tapping one opens the label-selection screen. A delete
handle would put a second gesture on the same small target for an action the
screen it opens already offers. *Reasoning:* the criterion names the gesture,
and removal has a home.

**2. The create row appears whenever no active label answers to the typed
text, not only when the filter comes back empty.** The criterion is "when
nothing matches, the first row is a create entry" — this is a superset of
that, and it is the reading under which "first" is load-bearing: with
"Workout" on file and `#work` typed, the rows are `Create "work"` then
`Workout`. Under the narrow reading the create row could only ever be the
only row, and `work` would be uncreatable inline. *Reasoning:* it satisfies
the criterion as written and matches how Google Keep offers `Create label`
beside its matches.

**3. Completing replaces `#<query>` with `#<name>` and leaves it in the
text.** `10-description.md` and `20-prompt.md` both say "completes the text
and attaches the label", so the typed prefix is completed rather than
removed. Only the span between the `#` and the caret is replaced, so a caret
parked in the middle of an existing token completes what is behind it and
leaves the rest — ordinary autocomplete behaviour.

**4. The picker is ours, not AppFlowy's `SelectionMenu`.** See above: theirs
is desktop-only and models an item as a block insertion.

**5. Filtering is folded containment, not `toLowerCase().contains`.**
`20-prompt.md` asks for T011's rule. `namesMatch` is *equality* of folded
names, so filtering needs the fold extended to containment:
`nameContains` joins them in `core/util/name_order.dart`, sharing the one
private `_fold`. `labels_screen.dart`'s own `toLowerCase().contains` is the
drift T011 exists to remove and is switched over in the same pass — one
line, same feature, and leaving a second filtering rule beside the shared one
would have been the more confusing outcome.

**Next.** Implement in the order the refined plan lists.

---

## 2026-08-13 — agent — implementation

**Action.** Worked bottom-up through the refined plan: `nameContains`,
`labelHashtagAt` / `hashtagUnderCaret`, `LabelIndex.matching` /
`nameToCreate`, `EditorSession.completeHashtag`, `InlineLabelPicker`,
`HashtagLabelPicker`, `NoteLabelChips`, then the screen. `LabelChipInput` is
deleted.

**Discovery that changed the shape.** Moving the labels into the editor's
`footer` empties the screen's `Column`: nothing is left below the editor,
and the title above it would then be pinned over a body scrolling under it.
The title and the attention strip moved into the editor's `header`, and the
`Divider` between them and the body went with them. This is more of the
screen than the acceptance criteria name, but it is forced by them rather
than chosen — recorded in `30-plan.md` under Risks before the edit was made.

**Second decision taken during implementation.** `completeHashtag` was first
written to read the caret and complete whatever hashtag it found. That is
wrong: the card outlives the frame that opened it, and AppFlowy clears the
selection when its focus node loses focus, so a tap that moved focus would
have made the completion a silent no-op. It now takes a `LocatedHashtag` —
the hashtag *and* the path it was found at — captured when the card was
shown, and verifies the text still reads `#<query>` there before writing.
An `EditorSession` test covers the refusal.

**Third.** `openLabelSelection` was extracted to `labels_screen.dart`. The
criterion is "the same route the more menu uses", and two `Navigator.push`
calls agreeing by inspection is not the same thing as one function.

**Next.** Tests, then `fvm flutter analyze` and `fvm flutter test`.

---

## 2026-08-13 — agent — validation

**Action.** Wrote `label_hashtag_test.dart` (12 cases) and
`inline_label_picker_test.dart` (16 widget cases over a real
`AppFlowyEditor`), extended `name_order_test.dart`, `label_index_test.dart`,
`editor_session_test.dart` and `note_editor_screen_test.dart`.

**Two existing cases changed**, both asserting the editor carried an
add-label `TextField`. They now assert the title's is the only field, which
is the criterion "there is no add-label field by default" stated where it
was previously contradicted.

**Failed attempts worth recording.**

1. `editorState.updateSelection(...)` does not exist in 6.2.0; the setter
   `editorState.selection = ...` is what tests use.
2. `find.text('hello')` finds nothing in the body. AppFlowy renders a
   paragraph as its own rich text, not a `Text` widget, so the test that
   proves the chips sit below the body anchors on the paragraph node's
   `key` instead.
3. Two `completeHashtag` assertions failed on an empty `session.labels`.
   Not a bug: the session is shown its own writes by the database rather
   than patching what it sent, so the chip arrives a turn later and the
   tests need `pumpEventQueue()` — the same thing the existing
   "a label the session attaches shows up as a chip" case does.

**Anchoring was the untested part**, since it is the one thing the other
cases would pass without. Added a case asserting the card's left edge sits
at the caret, its top below the caret's line, and the whole card within the
screen.

**Result.** `fvm flutter analyze` clean. `fvm flutter test`: 727 passing, 9
skipped — the `test/integration/` cases that skip themselves when no backend
is reachable, which is their normal state here. `fvm dart format` applied;
no line over 80 characters outside import URIs.

**Not done.** The app was not run on a device. The prompt names `analyze`
and `test` as the validation and both are green, and the widget tests mount
a real editor, but the card's on-screen placement has not been eyeballed.
Noted as follow-up in `50-result.md` rather than left implicit.

**Next.** `50-result.md` written; status to `review`.
