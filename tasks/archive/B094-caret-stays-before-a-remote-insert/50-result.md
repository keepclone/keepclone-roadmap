# B094 result

## Commit

```text
fix(editor): keep the caret before text another device puts at it

The core's anchor named the character at the caret, which at a line's
end is the line's \n: another device's insert there landed before it,
so the caret resolved behind the inserted text, and the shell's glue
rule then cleared the word the keyboard was composing (Wond| became
WondREMOTE| with "Wonder Mote" suggested). The anchor now names the
character before the caret and resolves one past it, except on a
line's start, where a return on the item above writes its \n; the
hold ties the same way through the view log. The shell keeps a region
a change only touches, and clears one its written caret does not.

Closes B094
```

## Summary

- Core: `anchor(at)` names the character before `at` (Loro `Side::Right`
  as this document's mark) and `resolve` adds one while that character
  is live; a deleted one resolves to where it stood. On a line's start
  (the body's start and end included) it names the character at `at`,
  as before (D1). `HoldCaret` against an older view maps `Backward`,
  and `Forward` where `Backward` lands on a line's start in the
  document.
- Shell: `carriedRegion` loses the glue rule (D2): a change against
  either end keeps the region, only one reaching into it clears it.
  `NoteBodyController.writeValue` writes no region its caret does not
  touch (the `Wond Wond` ambiguous diff).
- Unchanged: messages, bindings, `mobile/packages`, the view log's
  rebase (D3), B103's answered caret, `_placeCaret`, `carriedOffset`.

## Changes

```yaml
core/crates/keepclone-document/src/loro/document.rs: starts_a_line; anchor
  names the caret's side; resolve adds one for a live Side::Right id
core/crates/keepclone-document/src/document.rs: starts_a_line; the anchor
  and resolve contract
core/crates/keepclone-document/src/session.rs: starts_a_line; anchor doc
core/crates/keepclone-document/src/model.rs: Anchor's doc
core/crates/keepclone-core/src/account/notes.rs: note_starts_a_line
core/crates/keepclone-core/src/application/editor.rs: hold_caret through
  held_offset (Backward, Forward on a line's start)
core/crates/keepclone-core/src/application/view_log.rs: Anchoring's doc only
core/crates/keepclone-document/tests/session.rs: 11 anchor cases
core/crates/keepclone-document/tests/checklist.rs: the return probe reads
  food's \n by its key
core/crates/keepclone-document/tests/support/mod.rs: Recording forwards
  starts_a_line
core/crates/keepclone-core/tests/application_editor.rs: Wond| + REMOTE
  over a real pass
core/crates/keepclone-core/tests/application_view.rs: the insert absorbed
  before the hold; a line at a row-start caret before the hold
mobile/lib/notes/editor/input/composing_region.dart: D2, its doc
mobile/lib/notes/editor/note_body_controller.dart: the caret-touch guard
mobile/test/notes/editor/input/composing_region_test.dart: four glue
  tests flipped to kept/shifted
mobile/test/notes/editor/note_editor_screen_test.dart: WondREMOTE keeps
  the region; Wond Wond clears it
mobile/test/notes/editor/note_checklist_body_test.dart: a row's
  WondREMOTE keeps the region, caret 4
```

## Tests

Every new or flipped test was seen red first (`40-log.md`). The gate,
after the change:

```yaml
cargo fmt --check:                      clean
cargo clippy --all-targets -D warnings: clean
cargo test:                             1083 passed, 0 failed, 39 ignored
                                        (baseline 1069; 14 new)
fvm dart format .:                      Formatted 207 files (0 changed)
fvm flutter analyze:                    No issues found!
fvm flutter test:                       +1402: All tests passed!
                                        (baseline 1399; 3 new)
glue helpers left:                      none
messages/bindings/packages diff:        empty
view_log First::/Anchoring argument diff: empty
cairn context loro/document.rs:         lists "An anchor names the
                                        character on the caret's side of
                                        its line"
```

### Phone check (S23, SwiftKey)

Build the core for the phone first (`doc/toolbox.md`, the cargo ndk row).

1. B070 step 2: phone types `Wond` and leaves it composing; the other
   device types `REMOTE` at the note's end. Expect `Wond|REMOTE`,
   SwiftKey still suggesting "Wonder".
2. B070 step 8: phone types `Wond`; the other device types `er` at its
   end; after the sync, tap the "Wonder" suggestion. Expect `Wonder |er`.
3. D1: a checklist `milk`, `tea`; phone's caret at the start of `tea`
   (and, second run, on an empty row under `milk` just made by a
   return); the other device returns at the end of `milk`. Expect the
   phone's caret and focus to stay on `tea` (on the empty row).

All three passed: by the maintainer on 2026-09-24 on a debug build of
main at e6a87a6, and again on 2026-10-02 on dcb097b. Step 2 gave
`Wonder |er`: the keyboard replaces `Wond` with `Wonder ` and leaves its
caret after what it wrote, before the remote `er`.

## Documentation

- `core/doc/architecture/document.md`: "Anchors: a caret across an
  import" states the rule with the case table; new trap "An anchor
  names the character on the caret's side of its line" bound to
  `loro/document.rs` and `application/editor.rs`; D14 carries the two
  added lines.
- `core/doc/architecture/application-api.md`: "A held caret ties the
  other way", beside the operation's tie.
- `mobile/doc/architecture/editor.md`: the glue bullet replaced by the
  kept-region rule and the caret-touch guard.
- Left alone: the operation's tie paragraph (D3, unchanged) and the
  rebase comment in `view_log.rs`, which still describes the operation.

## Follow-up

- D3's window: a keystroke typed between the pass and the reconcile
  lands after the remote text at the same offset and splits the word —
  filed as B115, since done.
