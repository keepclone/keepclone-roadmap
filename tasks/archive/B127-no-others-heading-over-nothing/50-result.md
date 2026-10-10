# Result — B127

## Commit

```text
fix(notes): draw no Others heading when every note is pinned

With every note in a view pinned and none archived, the list drew
Pinned, its cards, and an Others heading over an empty section. Keep
and the old client draw no Others there. Others is now headed only
when it holds a card and another section is drawn.

Closes B127
```

Committed on branch `fix/B127-no-others-heading-over-nothing` under the
lead's permission, tip `7c4db261` on main `52a4a96a`. Steps the lead's brief took over: the branch base,
`roady task start` and `roady task review`, and the store commit.

## Summary

One condition in `_NotesScrollView.build`
(`mobile/lib/notes/list/notes_list_screen.dart`) decides whether the
`Others` heading is drawn. Its empty branch gave true for "some pinned,
none archived, no others". The rule is now
`others.isNotEmpty && (pinned.isNotEmpty || archived.isNotEmpty)`
(V1). The `Others` `MasonrySection` is still built in every case (V2).
The comment above the rule, `_SectionHeader`'s doc and the heading
paragraph of `notes-list.md` say the rule and its two reasons.

## Acceptance Criteria

- **Every note pinned, none archived: no `Others`, in Notes and in a
  label's view.** Two new widget tests:
  - `notes_list_screen_test.dart` "and only Pinned when every note is
    pinned": two cards, both counted pinned; `Pinned` once, no
    `Others`, two `NoteCard`s, each text once.
  - `notes_list_selection_test.dart`, group `a label view`, "with every
    note pinned draws only Pinned, though notes outside the label are
    not": two pinned notes labelled Work and one unlabelled unpinned
    note. Notes first draws `Others` (asserted, so the account does hold
    an unpinned note); the Work view draws no `Others`, no `Archive`,
    not the outside note, and `Pinned` above both cards.
  - Can fail: run against the old rule, each failed on its `Others`
    assertion, "Found 1 widget with text "Others""
    (`notes_list_screen_test.dart:359`,
    `notes_list_selection_test.dart:1342`). Both pass with the change.
- **The other heading cases still hold.** The eight tests the plan
  lists (three in `notes_list_screen_test.dart` at 310-351, five in
  `a label view` at 1280-1360) are unchanged and pass in the full run
  (Tests). They passed on the old rule too (the red run: 100 passed, the
  2 new ones failed), so they show the change kept them, not that it
  made them.
- **Doc and comments say what the code does.** `notes-list.md`'s
  heading paragraph and the two comments state the new rule. A grep
  for `as in Notes`, `empty Others` over `mobile/lib` and `mobile/doc`
  finds nothing; at `7a590648` it finds `notes_list_screen.dart:1152`
  and `notes-list.md:394`.

## Changes

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  _NotesScrollView.build: headsOthers is one conjunction; its comment
    gives the rule and why
  _SectionHeader: doc names both reasons a header is not drawn
mobile/doc/architecture/notes-list.md:
  "A section per masonry, an index space per section", last paragraph:
    when Others is headed, and the two reasons
mobile/test/notes/list/notes_list_screen_test.dart: one test, Notes
mobile/test/notes/list/notes_list_selection_test.dart: one test, a
  label's view
```

## Tests

```yaml
cd mobile && fvm dart format .:     0 changed
cd mobile && fvm flutter analyze:   No issues found
cd mobile && fvm flutter test:      +2248, All tests passed (on 7c4db261)
device: none (V4)
```

## Documentation

Changed: the one heading paragraph of `mobile/doc/architecture/notes-list.md`.
Left alone: every other paragraph, in particular the batch section and
the trash yaml T061 rewrote.

## Follow-up

None.

Accepted tip after the lead's rebase onto `a9df9091`: `1de4f4ee` (the reviewed change, unchanged in content).
