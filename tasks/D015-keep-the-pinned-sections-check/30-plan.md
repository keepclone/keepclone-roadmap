# Plan: D015

The description's Context says where the rule lives on main at
9436ff80, which tests touch it and where the docs state it. Read it
first.

## Open to veto

Defaults taken while preparing under a lead. Each is open to veto.

| # | Default | Rejected alternative |
| --- | --- | --- |
| 1 | The check is one widget test in `notes_list_screen_test.dart`, beside the test at :301 | A unit test on `OpenNotesView`: the view hands out a count, and the split happens in `_NotesScrollView`, which only the screen reaches. A toolbox row with the grep: a test sees the rule, so the row would be a second check nobody runs (description, "Decided") |
| 2 | The paragraph at `notes-list.md:264-272` moves under a heading of its own, stating the claim, with a `trap:` block binding `notes_list_screen.dart` and `open_notes_view.dart` | Leave it inside "A section per masonry, an index space per section": `cairn context` already reaches it, but by a title about the masonry split, and not at all for `open_notes_view.dart`. A new paragraph: the rule is already written, once is enough |
| 3 | The new heading's prose names the test file as the rule's check, and keeps the grep sentence | Drop the grep sentence: it is still true and is the quickest look for a reader. Name the test by its full name: a renamed test then leaves the doc wrong |
| 4 | The slice page (`mobile/doc/slices/list/list.md:64`) is not changed | Add the test there too: the page already says "each is checked"; one place naming the check is enough |
| 5 | No change under `mobile/lib/` | — |

## Boundaries

- Change only `mobile/test/notes/list/notes_list_screen_test.dart` and
  `mobile/doc/architecture/notes-list.md`.
- No change under `mobile/lib/`, the test fakes in `test/support/`, or
  `doc/toolbox.md`.
- Do not change the header rule (`headsOthers`, `notes_list_screen.dart`
  :1133-1137) or the doc paragraph on headings (`notes-list.md`
  :257-262). B127 is changing both.
- Do not edit the test at :301 or the tests in `open_notes_view_test.dart`;
  the new test adds the direction they miss.

## Definition of done

Product checks:

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree, to check before the first edit:

- `_NotesScrollView.build` is the only place the list splits cards into
  Pinned and Others, and it slices at `view.pinnedCount`.
- `everySelectedIsPinned` in `selection.dart` is the only read of
  `.pinned` under `mobile/lib/notes/list`.
- The `_Account` fake in `notes_list_screen_test.dart` answers
  `ViewCount` with its own `pinned` field, independent of any card's
  flag, and `_card` builds every card with `pinned: false`.
- No other `trap:` block in `mobile/doc/` binds
  `open_notes_view.dart` for this rule.

## Phase 1: the test

Add one widget test to `notes_list_screen_test.dart`. Its claim: a card
whose own `pinned` is true, at a position the core's count puts under
Others, is drawn under Others, and Pinned holds only the cards the
count names. Name it after that behaviour.

The test must say which section a card is drawn in, not only which
headers exist. It must not depend on the Others heading over an empty
section, which B127 removes.

Show in `50-result.md` that it fails when the list sections by the
flag: make that change in `lib/` by hand, run the test, record the
failure, and revert. The executor picks the mutation.

## Phase 2: the doc

In `mobile/doc/architecture/notes-list.md`, give the paragraph at
:264-272 a heading of its own that states the claim (for example,
"A card's own `pinned` never sections the list"), then a `trap:` block
binding:

```yaml
trap:
  binds:
    - mobile/lib/notes/list/notes_list_screen.dart
    - mobile/lib/notes/list/open_notes_view.dart
```

Keep the paragraph's words. Add one sentence that names
`notes_list_screen_test.dart` as the rule's check. Check that the
"A section per masonry" trap above it still has its own prose.

Show with `cairn context` on both bound files that the new trap is
listed, and that `cairn arch check` reports nothing about it.

## Risks

- B127 or D041 edit `notes-list.md` near this section at the same time.
  A conflict shows at merge; the paragraph moved here is :264-272 only.
- A test that checks only header counts passes a list that also reads
  the flag. The mutation run in Phase 1 is what shows it does not.
