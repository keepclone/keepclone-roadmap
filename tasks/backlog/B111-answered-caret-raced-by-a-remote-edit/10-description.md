# Carry a return's or join's caret across a remote edit that lands before the reconcile

# Abstract

`B103` left one path on which a checklist row's caret is still drawn in
coordinates the text has moved out of. An operation that decides the
caret — a return (`SplitLine`), a join (`JoinWithPrevious`), a row
value that brought a line break, a button's operation — keeps the
offset the core answered in `_answeredCaret` until the reconcile reads
the note, and the reconcile prefers it to the resolved anchor. If
another device's edit lands between the answer and that read, the
offset counts the body from before it, and the caret moves by the size
of that edit, in the direction `B103` fixed for typed characters.

# Context

```yaml
shell, mobile/lib/notes/editor/open_note_editor.dart at 6718c10:
  _answered (≈476-486):   _answeredCaret = decidesCaret ? edited.caret : null
  _reconcileNow (537-569):
    note   = await _core.note(noteId)
    caret  = await _resolvedCaret()            # the held anchor
    _show(note, caret: answered ?? caret,     # the raw answer wins
          caretAnswered: answered != null)
  _holdCaret (496-506): holds an anchor at a caret, naming `_view`,
    "before, not after" a pass can run
core:
  Reply::Edited { caret: Option<u32>, .. }    # messages.rs:505, a raw offset
  hold_caret(note_id, at, view)               # application/editor.rs:224
    maps `at` from `view` through the view log's unseen changes
    (view_log.rs map_offset), then takes a document anchor
  resolve_caret spends the token and answers CaretAt
```

The window is the time between the core's answer and the reconcile's
`note()` read: milliseconds, and only while another device is editing
the same note. It is the stale-coordinates shape `B103` fixed, through
a different trigger; `B103` did not reproduce it.

Related, not dependencies: `B094` (a remote insert exactly at the
caret, `hold_caret`'s anchoring), `T043` (anchors are never released;
option A adds one per deciding operation, not per keystroke).

## Open question: where the answered caret becomes an anchor

```yaml
A_core_answers_an_anchor:
  what:  for an operation that decides the caret, the core holds an
         anchor at the caret it answers and returns its token beside
         (or instead of) the offset; the shell resolves it at the
         reconcile as it resolves its own
  for:   the caret is in a coordinate a remote edit carries from the
         moment it exists; no window at all
  cost:  a Reply field and regenerated bindings; the core must know
         which operations decide the caret (today the shell decides
         that, B103's decidesCaret), or answer a token to every edit
B_shell_holds_it:
  what:  on a deciding answer the shell holds an anchor at the
         answered offset against the view it named, through the
         existing hold_caret, and the reconcile resolves that anchor
         instead of drawing the raw offset
  for:   no message change; the machinery exists
  cost:  a remote edit can still land between the answer and the hold;
         it is carried only if the answered offset is in the
         coordinates of the view the shell names — preparation has to
         establish which coordinates Edited.caret is counted in when
         unseen changes were rebased under the operation
```

# Goal

After a return, a join or a row value with a line break in a checklist,
a remote edit that lands before the reconcile leaves the caret on the
character the operation put it on.

# Acceptance Criteria

- A widget test over the fake core: a return answered with a caret,
  then a remote line added above before the reconcile reads the note;
  the caret is drawn where the anchor says. Seen red on today's code.
- The same for a join and for a line removed above.
- If the core changes: a core test pins that the answer's caret
  survives an unseen change landing after it.
- `B103`'s tests and the "which answers count" section of
  `mobile/doc/architecture/editor.md` stay true, or are corrected in
  the same change.
- The gates in `CLAUDE.md` for every component touched are clean.

# Evidence

- `B103`'s `50-result.md`, Follow-up: "A return's answered caret raced
  by a remote edit ... Fixing it needs the answer's caret in a
  coordinate a remote edit carries (an anchor from the core)."
- `mobile/lib/notes/editor/open_note_editor.dart` `_answered`,
  `_reconcileNow`, `_holdCaret`
- `core/crates/keepclone-core/src/application/editor.rs` `hold_caret`,
  `resolve_caret`; `application/view_log.rs` `map_offset`;
  `application/messages.rs` `Reply::Edited`
