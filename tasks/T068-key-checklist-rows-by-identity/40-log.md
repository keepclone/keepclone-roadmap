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

## Review (fresh reviewer, 2026-09-23)

Branch `review/T068`: the executor's 697c7cd rebased onto 340f469, the
review's changes amended in; one commit, 597f41c.

```yaml
seams:     the rebase onto 340f469 (F141) ran without a conflict. Both
           halves touch open_note_editor.dart (F141 readAgain; T068
           _showRows/_writeRow/_caretAfterDeleting/_rowWithCaret),
           note_editor_screen.dart (F141 the more sheet's stamps; T068
           _handOffToTheBody by id), note_fixture.dart (F141 updatedAt;
           T068 rowOf's id) and editor.md (F141 "The more sheet says
           when the note last moved"; T068 the checklist sections); read
           side by side, each holds. refresh() (not F141's, older) still
           writes runs by row.line without keep(): a finding below.
gates, before the review's changes:
  core:    fmt clean; clippy -D warnings clean; cargo test --no-fail-fast
           1034 passed, 0 failed, 39 ignored
  bindings: flutter_rust_bridge_codegen generate leaves the tree clean
           (byte for byte); the collision check prints nothing
  mobile:  format 0 changed; analyze no issues; test +1331 all passed
  grep carriedRowRegion mobile/lib mobile/test: nothing
gates, after:
  core:    fmt clean; clippy clean; 1036 passed, 0 failed, 39 ignored
  mobile:  format 0 changed; analyze no issues; test +1334 all passed
  commit hook: cairn arch check, the ten pre-existing core notices
```

### Mutations, each run and restored

```yaml
M1  row_ids answers line+1:          red: a_row_keeps_its_id_when_a_line_is_
                                     added_above_it (facade),
                                     ..._added_or_removed_above_it, no_section_
                                     names_two_rows_alike...
M2  id = place in the order:         red: context row id, tick and drag,
                                     added above (facade), added/removed
                                     above, no section repeats
M3  held keys ignored (newline only): red: join, undone deletion, return
                                     inside, no section repeats
M4  no collision walk for keyless:   red: no section repeats
M5  newline keys xor the local peer: red: two_synced_devices_answer_the_
                                     same_row_ids... (and 60 convergence,
                                     undo, document tests comparing Notes)
M6  facade id from item.line:        red: a_row_keeps_its_id_when_a_line_is_
                                     added_above_it
M7  context row id derived apart:    red: a_context_row_carries_the_id_of_
                                     its_line
M8  keep() finds a field by line:    red: both editor "line added/removed
                                     above a composing row" tests, both
                                     widget "focused, composing row" tests
M9  a written row keeps its region only when its text is unchanged:
                                     red: "an edit before the word in the
                                     composing row itself shifts its region"
M9b every row write clears the region: red: 9 tests (the three editor
                                     region tests, the row landing beside a
                                     composing row, the three composing
                                     gesture tests, both widget tests)
M10 the cancel removed:              red: "a drag lifted when a line
                                     arrives above ends without a send..."
M11 element keys and boxes by line, cancel removed: red: that drag test
                                     and both composing widget tests; with
                                     the cancel kept, the two composing
                                     widget tests
M12 padding dropped ({key:x}):       red: a_small_key_is_spelled_in_sixteen_
                                     digits (new; unit test in editor.rs)
M13 the cancel compares ids only:    SURVIVED the executor's suite. New
                                     test "a drag lifted when another device
                                     nests a row it passes ends without a
                                     send": red under M13, green without
M14 the cancel also fires on a change of words: SURVIVED (F132's two
                                     "names the view it was lifted in"
                                     tests draw the remote note only after
                                     the drop). New test "a drag stays in
                                     the hand when another device changes
                                     only the words of a row": red under
                                     M14, green without
M15 the cancel also applies to a held drop: SURVIVED, and is the fix
                                     below. New test "a note read before
                                     the drop with a line added above lets
                                     it go...": red on the executor's code
                                     (tops [167, 311, 215, 311]: milk's
                                     held picture over eggs), green after
```

### On paper

```yaml
id rule:   Order::key(line), else newline_keys[line], else derived_key
           (index) for a trailing line with no \n; held keys first (the
           shared-key read makes them unique), keyless lines in text
           order walk derived_key until free. Unique over all lines, so
           per section; a context row repeats its line's id across the
           two sections only. Same on every device: nothing reads the
           peer (M5).
insert/delete above, tick, drag, undone deletion: the key mark stays or
           comes back with the text; tested.
return mid-row, keyed (boxes showing mint every key, so the common
           case): the head keeps the key on the inserted \n, the tail
           gets derived_key(mint(new \n)); the head keeps the field and
           the caret moves to the tail's new field, as with line keys.
           Keyless (rare): both halves get new ids.
return at a row's start: the new empty line above is minted; the item
           keeps its \n, key and field, and the caret stays with it.
join, keyed (common): backspace at B's start deletes A's \n; the
           survivor (B's \n) takes A's attributes, key included, so the
           joined row carries A's id and A's field; B's focused field is
           retired and the focus moves. Same as with line keys, from
           this device's own key at a seam with nothing composing before
           the caret. The id cannot follow B's text: the joined line holds
           kA and A's place in the order, and the id is that key; making
           it kB would contradict the join rule (document.md). Keyless A
           joined by B: the id is what B's \n mints, i.e. B's own id, so
           the focused field is kept. Judged: no fix; editor.md now says
           which two edits still move the focus and why.
wire:      "{:016x}", lowercase, fixed width; a String, so JS-safe.
cancel:    before the drop, unchecked (id, parent) differing lets go,
           nothing sent; words-only keeps the drag and V9 refuses the
           drop. "Only before the drop is enough" does not hold: F132's
           own follow-up names a note read before the drop but drawn
           after the release, and with a line added above that note
           painted the held picture on other rows (M15's test). Fixed:
           the comparison applies to a held drop too; letting go draws
           the row at its old place for one round trip, only in that
           race.
```

### Measurement (release, host; scratch test, not committed)

```yaml
lines=20:   newline_keys 14 us; lines() 54 us; note() 84 us; checklist 87 us
lines=200:  newline_keys 230 us; lines() 666 us; note() 788 us; checklist 793 us
lines=1000: newline_keys 878 us; lines() 2895 us; note() 3702 us
```

`newline_keys` is about a third of `lines()` and a quarter of `note()`
on a 200-line checklist: ~0.23 ms per read on the host, not visible
per keystroke (a phone at several times that is still ~1 ms against a
16 ms frame). Left eager; card previews pay it too (14 us for a 20-line
card). `tool/measure` does not cover it (a plain note, and it needs a
backend and a second device).

### Changes

- `note_checklist_body.dart`: `_letGoOnceAnswered` compares the rows
  whether or not the drop is held; class and method docs say so.
- `editor.rs`: `row_id(key)` spells the wire id; two unit tests pin the
  padding and the lowercase.
- `note_checklist_body_test.dart`: the three tests above.
- `editor.md`: the cancel section's held-drop paragraph; the held
  drop's exception; the per-row section says which two edits still
  move the focus (a return, a join) and why the id cannot follow the
  lower line.
- The commit body: "A drag, or a drop held for its answer, whose rows
  change under it is let go".
