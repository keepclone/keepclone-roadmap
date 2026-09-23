# Purging a label takes one undo step per id on an open note

# Abstract

`purge_label` takes a label off an open note one id at a time, each its
own undo step of that note. After deleting a label for good, undo in
that note's editor spends a press per id bringing back ids that resolve
to nothing: no chip comes back, and each press does nothing visible.

# Context

```yaml
core/crates/keepclone-core/src/account/labels.rs (2bf9507):
  :125      stored notes: editor::remove_labels, one engine write
  :130-137  open sessions: `for id in &carried { session.remove_label(id)
            }` - one Session::run, so one undo step, per id
core/crates/keepclone-document/src/session.rs:
  :420      Session::remove_labels - RemoveLabel's ids in one undo group
  :520      keep_ticked_items_whole - a write of the session's own,
            committed with commit_outside_undo
B051 50-result.md: purge's open-session loop left out of its scope
```

What a purge is (ADR-0018): the label's name is gone everywhere and
its ids are stripped from every note. An id resolving to nothing draws
no chip (`names_of`), so an undo bringing a purged id back shows
nothing - and writes the id back onto the note, on every device it
syncs to, undoing ADR-0018's strip.

Keep: a label is deleted from the label editor, and a note's undo does
not reach it. The old client (frontend/lib, `EditorSession`) wrote
labels through `NoteService`, never onto the editor's undo stack: a
purge was never undoable from an open note.

Decided in preparation (open to veto, `30-plan.md`): on an open note
the purge's removal is one commit outside undo, like the session's
untick after an import. Undo skips it; the person's own steps stay on
the stack, taken over it.

Core only: no message change, no regeneration, not the runs-alone
slot. `B075` changes `Application::purge_label` (the refusal), not this
loop.

# Goal

Deleting a label for good adds no undo step to an open note, and no
undo or redo in that note's editor brings a purged id back.

# Acceptance Criteria

- The open branch of `Account::purge_label` takes the ids off each open
  note in one commit outside undo, through one `Session` method.
- A core test through `Command`, seen red first: an open note carrying
  both ids of a merged label, the label purged; the purge leaves the
  note no undo step, and `Undo` brings back neither id.
- A core test through `Command`, seen red first: the person's own edit
  made before the purge is still one `Undo` away, and neither that undo
  nor its `Redo` brings back an id.
- Purge's existing tests stay green: stored and open notes lose the
  ids, on every device.
- `application-api.md` and `document.md` say a purge's removal on an
  open note is no undo step, and why.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
  `cargo test` clean.

# Evidence

- `B051`'s `30-plan.md` V5, `40-log.md` review round, `50-result.md`
- `ADR-0018` "Deleting a label"; `ADR-0039` r9 (undo reverts this
  device's editing operations)
- `core/doc/architecture/document.md`, trap "A write the session makes
  on its own has to be kept out of undo"
