# B094 log

Branch `fix/B094-caret-stays-before-a-remote-insert`, cut from `main` at
f14ed83 (the plan was prepared against 929c11a; nothing between touches
the files it names).

## Baseline, untouched tree

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean (Finished)
cargo test:                              1069 passed, 0 failed, 39 ignored
fvm dart format .:                       Formatted 207 files (0 changed)
fvm flutter analyze:                     No issues found!
fvm flutter test:                        +1399: All tests passed!
```

## Red before the change

Core, `keepclone-document/tests/session.rs` against today's anchor —
4 red, the rest green as the plan's table says they are today:

```text
a_remote_insert_at_a_caret_inside_a_word_lands_after_the_caret    left: 3   right: 2
a_remote_insert_at_a_caret_on_a_lines_end_lands_after_the_caret   left: 10  right: 4
a_remote_return_at_a_caret_on_a_lines_end_leaves_the_caret_on_its_line
                                                                  left: 5   right: 4
a_caret_after_its_own_text_stays_there_when_the_merge_puts_it_first
                                     left: Some(("WonderXY", 8)) right: Some(("WonderXY", 6))
green today and after (must stay): line start, note start, row start
under a checklist return, empty row under the same return, delete
spanning the caret, delete of the character before it
(`a_deleted_character_before_the_caret_resolves_to_where_it_stood`), merge puts it
second
```

Core, the application:

```text
application_editor  a_caret_held_across_a_remote_insertion_at_it_stays_before_it
                    left: CaretAt { at: 10 }  right: CaretAt { at: 4 }
application_view    a_caret_held_against_a_view_older_than_an_insert_at_it_stays_before_it
                    left: CaretAt { at: 10 }  right: CaretAt { at: 4 }
application_view    a_caret_held_on_a_row_start_older_than_a_line_there_stays_on_its_row
                    green today; it is the one that fails if the hold maps
                    Backward without D1 (5 lands on the new line's start)
```

Shell:

```text
composing_region_test  the four glue tests flipped to kept/shifted:
                       Expected 0..4 / 1..5 / 0..4 / 4..8, Actual -1..-1 each
note_editor_screen_test  WondREMOTE, resolvesTo 4:
                       Expected composing 0..4, Actual -1..-1
note_editor_screen_test  Wond Wond + `Wond ` at the start, resolvesTo 14:
                       Expected composing -1..-1, Actual 5..9
note_checklist_body_test row Wond -> WondREMOTE:
                       Expected composing 0..4, Actual -1..-1
```

## What the plan did not name

- **The hold needs the document's line start**, and nothing on the
  path from `Application` to the document answered it. Added
  `Document::starts_a_line` (the Loro document's own `anchor` uses it
  too), `Session::starts_a_line`, `Account::note_starts_a_line`, and the
  forwarding line in the tests' `Recording`. The plan's step 2 asks for
  it ("decide against the document"); its file list did not carry the
  two forwarding files. No message, binding or view-log behaviour moved.
- **"Live or deleted" is read from `update: None`**: Loro's live path
  (`get_relative_position`) answers `update: None`, and the trace-back
  path answers `handler.get_cursor(..)`, which is `Some` for an attached
  text even at the end (an id-less cursor). A delete of only the
  character before the caret pins it.
- **`checklist.rs`'s probe** now names `food`'s `\n` by
  `newline_key(0)` before and after the return: no anchor offset names
  a `\n` any more (at 4 it names `d`, at 5 the next line's first
  character), and the key is minted from exactly that `\n`'s identity.
- The mobile guard goes on whatever region `writeValue` writes, the
  explicit one a row passes included; `_putBack*` pass `TextRange.empty`
  and are unaffected.

## Gate, after the change

```yaml
cargo fmt --check:                       clean (after one `cargo fmt`)
cargo clippy --all-targets -D warnings:  clean (Finished)
cargo test:                              1083 passed, 0 failed, 39 ignored
fvm dart format .:                       Formatted 207 files (0 changed)
fvm flutter analyze:                     No issues found!
fvm flutter test:                        +1402: All tests passed!
grep _joinsTheWord|_isLetter:            nothing
git diff --stat f14ed83 -- messages.rs core/bindings mobile/packages: empty
view_log.rs First::/Anchoring argument lines changed: none
cairn context loro/document.rs:          lists the new trap
```

## Findings for the lead

- D3's window: a keystroke typed between the pass and the reconcile
  still lands after the remote text at the same offset and splits the
  word (the plan's own Risks row).
