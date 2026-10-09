# Keep the pinned-sections check where the next reviewer finds it

# Abstract

The notes list puts a card under Pinned or Others by the core's answer,
never by the card's own pinned flag, and the only check of that is a
search one finished task ran by hand and nothing records. The next
reviewer has no reason to run it, so a change that sorts by the flag in
the app could pass unnoticed. It becomes a widget test, and the list's
architecture page gives the rule a heading that `cairn context` names.

# Context

What main holds at 9436ff80:

```yaml
the rule:
  mobile/lib/notes/list/notes_list_screen.dart:1126-1131
    _NotesScrollView.build slices the one card list at
    view.pinnedCount: cards before it are Pinned, the rest Others
    (and Archive, in a label's view)
  mobile/lib/notes/list/open_notes_view.dart:115, :371
    pinnedCount is the core's answer to ViewCount
    (Reply_Counted.pinnedCount), clamped to the cards held
  mobile/lib/notes/list/selection.dart:94-96
    everySelectedIsPinned: the one read of Card.pinned in the list.
    It decides whether the batch bar's pin sets true or false, never
    a section (F118)
the hand search:
  F112 30-plan.md:615, 50-result.md:180
    grep -rn "\.pinned\b" mobile/lib/notes/list | wc -l    # was 0
  F118 moved the expected answer to one file, selection.dart
  doc/toolbox.md has no row for it
tests today:
  mobile/test/notes/list/notes_list_screen_test.dart:301
    three cards, none flagged, a count of 1: Pinned and Others are
    both headed. It fails if the list sections by the flag alone.
    It passes if the list also reads the flag, and it does not say
    which card sits in which section
  mobile/test/notes/list/open_notes_view_test.dart:312
    the view's pinnedCount is the core's count, with no card flagged
  no test has a card whose flag says pinned while the core puts it
  under Others
docs today:
  mobile/doc/architecture/notes-list.md:264-272 states the rule and
    the one allowed read, inside the trap "A section per masonry, an
    index space per section" (:228). That trap binds
    notes_list_screen.dart but not open_notes_view.dart, and its
    title names the masonry split, not the flag
  mobile/doc/slices/list/list.md:64 states it in the slice page
```

The invariant is real. It keeps the split a rule of the core's
(ADR-0038 r4, F052) and not a sort in the shell. A windowed shell holds
only some cards, so it cannot find the boundary by reading flags.

Decided: a widget test is the check. It runs in every
`fvm flutter test`, so the next reviewer does not have to know about
it. A toolbox row is not added. The toolbox's grep rows exist where no
test or `cairn arch check` can see a rule (its core-import row says so);
a test can see this one, and a row beside it would be a second check of
the same rule that nobody runs.

Decided: the rule gets its own trap heading on the list's architecture
page. `cairn context` then names it, by its claim, for the two files
where a flag read would go.

# Goal

A change that sections the list by a card's own pinned flag fails a
test, and a reader about to change the sectioning is shown the rule.

# Acceptance Criteria

- A widget test on the notes list asserts that a card whose own flag
  says pinned, which the core counts under Others, is drawn under
  Others. It fails when the list sections by the flag.
- The rule, and the one allowed read in `selection.dart`, stand under a
  heading of their own on `mobile/doc/architecture/notes-list.md`, with
  a `trap:` block binding `notes_list_screen.dart` and
  `open_notes_view.dart`. The page names the test as the rule's check.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F112`'s review — the `.pinned` gate line has no toolbox row
- `F112`'s `30-plan.md:615` and `50-result.md:180` — the command
- `doc/toolbox.md` — the rule that a command without a row is not
  shipped
- `F052` — the decision the check guards
- `F118`'s `30-plan.md`, V2, and its `50-result.md` follow-up — the
  one read, and "one file, not zero"
