# Keep the caret on the new item if another device edits just after a return

# Abstract

In a checklist, after a return, joining two items, or an item change
that brings a line break, an edit from another device that arrives in
the moment before the screen reads the note back moves the caret by the
size of that edit. For example, pressing return after "bread" just as
another device adds "tea" at the top puts the caret inside "bread"
instead of on the new empty item, so the next letters go into the word
above. The fix needs the core to keep track of that caret across such
edits; how is held for the maintainer, and a marker the core keeps for
the caret is recommended.

# Context

```yaml
shell, mobile/lib/notes/editor/open_note_editor.dart (main 44dc3fab):
  _answered:        _answeredCaret = decidesCaret ? edited.caret : null
  _reconcileNow:
    note   = await _core.note(noteId)
    caret  = await _resolvedCaret()            # the held anchor
    _show(note, caret: answered ?? caret,     # the raw answer wins
          caretAnswered: answered != null)
  _holdCaret: holds an anchor at a caret, naming `_view`, "before, not
    after" a pass can run
core, keepclone-core/src/application/editor.rs:
  edit():   absorbs unseen changes, rebases the operation through them,
            runs it, answers Reply::Edited { caret: edit.caret, .. }
  hold_caret(note_id, at, view): maps `at` from `view` through the view
            log's unseen changes (view_log.rs map_offset), then anchors
  resolve_caret spends the token and answers CaretAt
```

**Which coordinates `Edited.caret` is counted in (settled in
preparation):** the document's, as the operation left it — the
document crate's `Edit.caret`, passed through `edited()` untouched. When
an unseen change was absorbed before the operation and rebased under
it, the answer already counts that change. So holding the answered
offset against the shell's view (the description's former option B)
maps it through that change a second time: it moves today's correct
case (a remote edit served before the return) off by the change's size.

**The window is real.** The Flutter actor serves one inbox: a pass's
next step comes back as an `Envelope::Arrived` behind whatever is
queued (`core/doc/architecture/bindings.md`, "The actor thread owns the
runtime"), so an import can be served between the `Edit` and the
reconcile's `Note`. The shell sends that `Note` only after the answer
(`_inFlight` has to be 0), so the window is one bridge round trip.
Not reproduced on a device: it is milliseconds wide.

The old client (`frontend/`) had no such carry: every arrival replaced
the `EditorState` whole (`EditorSession._showWhatArrived`), which drops
the selection. Keep keeps the caret on its character when an edit lands
above it; that is the target.

Related, not dependencies: `B094` (a remote insert exactly at the
caret, the anchor's tie), `B115`/`B129` (the typed insertion's tie),
`T043` (anchors are never released), `B084` (the next message change,
ready: the bindings are a serial merge point).

## Held for the maintainer: where the answered caret becomes an anchor

`30-plan.md`, "Held for the maintainer", has the drawing and the
options. In short: every shape that closes the window needs the core
either to answer a token for the caret it answers (A, a message change
and a regeneration, recommended) or to answer that caret in the shell's
view so the shell can hold it (C, no message change, an inverse mapping
through the view log). Leaving the window (D) is not recommended.

# Goal

After a return, a join or a row value with a line break in a checklist,
a remote edit that lands before the reconcile leaves the caret on the
character the operation put it on, and the row holding it keeps the
focus.

# Acceptance Criteria

- A widget test over the fake core: a return answered with a caret,
  then a remote line added above before the reconcile reads the note;
  the caret is on the new row, which has the focus. Seen red on
  today's code.
- The same for a join with a line removed above, and for a row value
  that brought a line break with a line added above.
- A remote line that landed **before** the return was served (the
  answer already counts it) still leaves the caret on the new row:
  green before and after.
- A core test pins that the caret an edit answers is carried across an
  unseen change landing after the answer, and one that it is not moved
  a second time by an unseen change landing before it.
- `B103`'s tests and the "which answers count" section of
  `mobile/doc/architecture/editor.md` stay true, or are corrected in
  the same change.
- The gates in `CLAUDE.md` for every component touched are clean.

# Evidence

- `B103`'s `50-result.md`, Follow-up: "A return's answered caret raced
  by a remote edit ... Fixing it needs the answer's caret in a
  coordinate a remote edit carries (an anchor from the core)."
- `mobile/lib/notes/editor/open_note_editor.dart` `_answered`,
  `_reconcileNow`, `_holdCaret`, `_splitRow`, `_joinRow`, `_acceptRow`
- `core/crates/keepclone-core/src/application/editor.rs` `edit`,
  `edited`, `hold_caret`, `resolve_caret`; `application/view_log.rs`
  `map_offset`; `application/messages.rs` `Reply::Edited`
- `core/crates/keepclone-document/src/editor/lines.rs` `split`: a
  return at an item's end answers `end + 1`, the new row's start
- `core/doc/architecture/bindings.md`, the actor's one inbox
