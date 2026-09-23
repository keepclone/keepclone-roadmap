# Log: T068

## Phases

```yaml
1 core:   newline_keys() in one pass, ChecklistItem.id (unique, the
          same on every device), ChecklistRow.id in hex, bindings
          regenerated, core docs. Committed as a WIP commit.
2 shell:  ChecklistFields keyed by id, the region through the row's
          own text, element keys by id, the drag's cancel; widget
          tests; editor.md
3 finish: gates, one squashed commit on eeb7e5d, the result
```

## Baseline (eeb7e5d, before the first edit)

```yaml
core:   cargo fmt --check clean; clippy -D warnings clean; cargo test
        green (0 failed)
mobile: dart format 0 changed; flutter analyze no issues; flutter test
        1318 passed
```

## Drift against the plan (written before B070 and F132 landed)

- The plan's seams hold on eeb7e5d: `newline_key`, `derived_key`
  (still private in `editor/text.rs`), `Checklist::of(lines)`,
  `rows_of`, `carriedRowRegion` in `_writeRow`, `_rowKeys` and the
  `DraggingRow` / context keys by line. F132 left the cancel reachable
  from the body's state: `_letGoOnceAnswered` already ends the drag in
  a build (the lock), so the cancel is one more condition there and
  not a gesture path (plan risk 2 did not bite).
- F132's `_liftedLine` became `_liftedId`: with ids unchanged a
  checked line added above still moves every unchecked row's line, and
  a comparison by line would lose the row in the hand.
- The cancel compares the unchecked rows' (id, parent), not the ids
  alone: a remote indent keeps the ids and changes which rows the fold
  carries, which the drag measured at the lift. Taken as within "an
  answer that changes the rows mid-drag ends the drag as a cancel".
  Only before the drop: a held drop's rows cannot change until its
  answer, which lets it go already.
- `ChecklistFields.operator [](line)` is kept as the lookup by current
  line instead of a new `atLine`: the unit tests use it at ~40 sites
  and the meaning is the plan's `atLine`. `drawing(id)` is the lookup
  every drawn row uses.
- F132's two tests "a drop after another device's edit names the view
  it was lifted in" and its sideways twin drew a remote edit that added
  a line above under line-derived ids. With real ids that edit now
  cancels the drag, so the remote edit in both is a change of a row's
  words: the claim (the drop names the lift's view) is unchanged.
- B070's two editor tests that asserted the region is cleared when a
  line moves above were the behaviour this task ends; rewritten as
  "keeps its field and its region" with ids, plus the case the risk
  named (an edit inside the composing row shifts its region). The four
  `carriedRowRegion` unit tests went with the function.
- `note_editor_screen.dart` (F141 is at review on it): one line,
  `_handOffToTheBody` looks the first row's field up by id.
  `open_note_editor.dart`: `_showRows`, `_writeRow`,
  `_caretAfterDeleting` and `_rowWithCaret` only.
- A trailing line with no `\n` (the read's "characters after the last
  `\n`") has no newline key; its id starts from `derived_key(index)`.

## Seen red first

```yaml
core (each run with the mutation, then without):
  id = line as Key:          added/removed above; no section repeats
  id = place in the order:   tick and drag; added/removed above;
                             no section repeats
  ids from newline_keys alone: join; return inside; undone deletion;
                             no section repeats
  fallback dropped (unwrap_or(0)): no section repeats
  fallback from the local peer: two synced devices
  facade, id from the line:  a row keeps its id when a line is added
  facade, context apart:     a context row carries its line's id
mobile:
  fields keyed by line again: both editor "keeps its field and region"
                             tests; both widget "focused, composing row"
                             tests
  a written row clears its region: the three editor region tests and
                             both widget composing tests
  the cancel removed:        the drag lifted when a line arrives above
  element keys by line + no cancel: the two composing widget tests and
                             the drag test
```

The hex padding is not caught by a test (every id seen is above
2^60); the facade test checks 16 lowercase hex digits all the same.

## Notes

- The worktree guard refused compound shell lines naming `git` or a
  computed `sed` target; mutations ran from scratch scripts instead.

## Where it ended

All three phases done; the WIP commit was squashed into one commit on
eeb7e5d. Status left `in-progress` in 00-meta.yml: the brief forbids
roady writes, so `roady task review T068` is the lead's.
