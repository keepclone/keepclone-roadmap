# Result — U019

## Commit

Committed by the executor under the lead's permission, on branch
`doc/U019-new-note-holding-only-a-bullet`, tip `8d3a6706`, base
`efe947c0`:

```text
doc(editor): say why a new note holding only a bullet is kept

A typed "* " becomes "• ", and a new note holding only that is kept
as a card. The editor doc said a marker keeps the note but not that
Keep and the old client keep it too, nor why the app cannot judge it
empty: a marker is characters on the line, and the marker rules are
in the core, not in Dart.

Closes U019
```

## Summary

Doc pass under RFC021 outcome (a). Keep, as checked by the maintainer
on a phone (RFC021, 2026-10-17), each in a new note:

```yaml
"* ":   becomes "•"; after back the note is kept as a card
"- ":   kept as a card
"1. ":  kept as a card
new note, Show checkboxes tapped, one empty item, back: discarded
list note from the + menu, left empty, back: discarded
```

This app does the same in every row, and so did the old client: it
stored a marker as text and trimmed the text (frontend
`note_content.dart` `_holdsText`). Nothing in code changes. The editor
doc's discard paragraph now says so, and why.

## Acceptance Criteria

- editor.md says it, as a comparison: `mobile/doc/architecture/editor.md`,
  section "A new note's pictures are read before it is closed, after the
  pick answers", discard paragraph: a new note holding only "• ", "- "
  or "1. " is kept as a card, as Keep and the old client keep it; a
  marker is characters on the line; calling a line of one marker empty
  would need the marker rules, which are the core's, not Dart's. No
  "used to" wording. Can fail: `git grep -c "as Keep and the old client
  keep it" efe947c0 -- mobile/doc/architecture/editor.md` finds nothing
  on the base; the tip has it.
- The two tests stay: `git diff efe947c0 8d3a6706` touches only
  editor.md. Both tests are on the tip:
  `open_note_editor_test.dart:1553` "a list marker alone is a character,
  and keeps a new note"; `checklist_editor_test.dart:379` "a new
  checklist whose rows are empty or spaces, one ticked, is ...
  discarded".
- No code changes, doc checks pass: the same diff (one .md file). The
  pre-commit hook ran on the amended commit and printed "no findings"
  for each of its three checks; `cairn arch check`: "no findings". The
  changed lines are 72 characters at most.

## Changes

- `mobile/doc/architecture/editor.md` — the discard paragraph carries
  the comparison with Keep and the old client, and the reason.

## Tests

No toolchain check: the plan names none under (a), and the diff is one
doc file. Pre-commit hook and `cairn arch check` as above.

## Documentation

- Updated: `mobile/doc/architecture/editor.md`.
- Left alone: `doc/differences-from-keep.md` — Keep differed from this
  app in none of the checks (plan step 3). `10-description.md` already
  carried "Decided: (a)" from the lead.

## Under a lead

The lead's brief took over: `roady task start` and `roady task review`
(the lead runs both), the branch base (`efe947c0`, not `main`), and the
commit (made by the executor under the lead's permission, amended in
review round 1).

## Follow-up

None.
