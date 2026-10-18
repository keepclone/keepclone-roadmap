# B240 plan

Prepared under a lead, 2026-10-18, reading the tree at dd3a1423. No
question carries a signal; each default below is open to veto.

## Open to veto

| # | Default | Why | The other choice |
|---|---|---|---|
| 1 | When the store refuses an attach's or a remove's write, the session's document is put back to the version it held just before the picture's change. | The session then holds exactly what it held before: nothing is added to the note's history, no picture changes place, nothing reaches another device. | Undo the change with an opposite change (take the entry off again, or put it back). It keeps the undo stack, but the pair travels to every device in the note's history, a picture put back moves to the end of the note's pictures, and a removal made at the same time on another device can lose to it. |
| 2 | After such a refusal the session's undo stack starts empty. | Loro's undo stack belongs to the document it was made over, and the put-back is a new document. The mobile editor is locked by the refusal (`B156`), and leaving it closes the session, which empties the stack anyway. | Row 1's other choice, which keeps the stack. |
| 3 | Only `attach_picture` and `remove_attachment` change. Every other refused write keeps `D045`'s rule: the session stays ahead of its row. | Keeps `D045`'s trap true for every other write and `B156`'s lock reason intact; v2.1 admits no other behaviour change. | Put the session back on every refused write: it rewrites `D045`'s trap and the reason for `B156`'s lock, which is wider than this milestone. |
| 4 | A refused `KeepCopyContent` stays out. The trap keeps naming it as a defect. The lead files it as its own task, `--milestone none`. | It leaves bytes stored on the device and the server, and nothing broken on screen. Its write spans two sessions inside a checked transaction. | Fold it in, putting both sessions back when the checked write fails. |
| 5 | The put-back lives in the document crate: a `Document` method that rebuilds the document at an earlier version it holds, and a `Session` that uses it for its picture change. The account does not rebuild the session from the stored row. | The document crate owns history and undo, and the traps about rebuilding a document are there. Rebuilding from the row would also drop an earlier refused change the session holds, which `D045`'s rule says stays. | Rebuild from the row in the account: simpler, but it also drops an earlier refused edit and the session's anchors. |
| 6 | A new trap in `core/doc/architecture/document.md` says that a put-back document reuses the dropped change's ids, so it is only for a change no store took. | Somebody reusing the method for a change that was stored would give two different changes the same id on this device's peer, and the note would differ between devices for good. | Say it only in the doc comment. |
| 7 | No repair of pictures already stored this way. | Nothing has shipped. | A repair pass over stored notes. |

## Analysis

### What the code does today (dd3a1423)

```yaml
core/crates/keepclone-core/src/account/attachments.rs:
  177-208 attach_picture: seal in memory, session.add_attachment (200),
          then engine.write_note_with_blob (201-206). Err returns with
          the entry on the session
  216-234 remove_attachment: session.remove_attachment (227), then
          engine.write_note_removing_blob (228-232). Err returns with
          the entry off the session
core/crates/keepclone-document/src/session.rs:
  490-503 add_attachment, 516-529 remove_attachment: caret_moved, a
          commit of whatever is pending as the person's step, then the
          picture's change in one commit outside undo
core/crates/keepclone-core/src/account/notes.rs:
  465-487 edit_note, 626-650 refresh_open_note: write the session's
          whole document through write_note, no blob, no delete
  664-670 nothing_reached: false while the session is ahead of the
          kept copy, so the refresh writes
core/crates/keepclone-sync/src/engine.rs:
  979-1002  write_note_with_blob: one storage transaction, blob and
            note
  1012-1046 write_note_removing_blob: one storage transaction, note and
            the queued delete
core/crates/keepclone-storage/src/lib.rs:
  150-165 transaction: committed on Ok; rolled back on Err or panic,
          a failed COMMIT included
core/crates/keepclone-core/src/application/editor.rs:
  354-376 run: Attach and Remove go through the view-counted edit
          path; account_for runs only on success (346-348)
```

So a refused attach leaves the entry on the session, and the next write
the store takes stores it without its bytes. A refused remove leaves the
entry off, and the next write stores it off with no delete queued.

### Why a put-back is safe here, and where it is not

The dropped change was made on this device's peer id (document.md, "A
peer id is minted once per device and never leaves it"). After the
put-back the session's next change takes the same ids with different
content. That is safe only because nothing outside the session kept the
dropped change:

- the write that carried it rolled back whole (`Storage::transaction`);
- the engine's kept copy is keyed to the row's bytes and is not used
  once the row differs (engine.rs 159-304, `KeptDocuments::take` and
  `describing`); `D045`'s result records that after a refusal the copy
  is taken, or keyed to rolled-back bytes;
- the change moved no text, so no view in the application layer
  counted it.

### The rebuild

`LoroDocument::for_editing` (loro/document.rs 175-201) already rebuilds
a document on the same peer: a compacted note's state at its shallow
root first, then the changes since, then a new undo manager, then
`handed_to` (234-248) carries the stamp, the token counter and the text
watch over. The put-back is the same path stopped at the earlier version
(Loro 1.16 has `ExportMode::updates_till`). The undo manager must be
installed after the imports, never before (document.md, "An undo stack
may not outlive the history it stands on": the wrong order aborts the
process on a checklist).

## Implementation Strategy

1. Write the test that shows the defect first, and see it fail on the
   tree as it is.
2. In the document crate, give a document a way to be rebuilt at an
   earlier version it holds, on the same peer, through `for_editing`'s
   path. The text watch carries over and reports nothing for the
   rebuild.
3. Give `Session` a picture add and a picture remove that take the
   store's write with them: the pending write is committed as today,
   the version is noted, the picture's change is made, the write is
   asked for, and when it fails the document is put back to the noted
   version and the failure is answered. A success is today's path.
4. `attach_picture` and `remove_attachment` use them.
5. Docs: the trap in `application-api.md`, a new trap in
   `document.md`, the doc comments of the two account methods and the
   two session methods.

Shapes rejected:

- **Store first, change the session after.** A copy of the document
  would write the change, and the session would then take it in. The
  copy writes on the device's peer id, so the session would import a
  change of its own peer that its undo stack does not know, or the
  copy needs a second peer id, which grows every note's version for
  good (document.md, "A peer id is minted once per device").
- **An opposite change on refusal** (veto row 1).
- **Put the session back on every refused write** (veto row 3).
- **Rebuild the session from the stored row** (veto row 5).

## Files to Modify

```yaml
core/crates/keepclone-document/src/document.rs:
  the rebuild at an earlier version, on the Document trait, with what
  it expects, returns and refuses
core/crates/keepclone-document/src/loro/document.rs:
  its implementation, through for_editing's path
core/crates/keepclone-document/tests/support/mod.rs:
  the test fake Recording implements the new method
core/crates/keepclone-document/src/session.rs:
  the picture add and remove that put the document back when the
  store's write fails
core/crates/keepclone-core/src/account/attachments.rs:
  attach_picture and remove_attachment use them; doc comments
core/crates/keepclone-core/tests/ (attachments.rs or a two-device
  file; the executor picks):
  the core tests
core/crates/keepclone-document/tests/ (session.rs or
  reopened_for_editing.rs):
  the document crate's tests
core/doc/architecture/application-api.md:
  the trap "A refused write leaves the open note ahead of its row": the
  attach and remove entry of the YAML block, the undo stack entry, and
  the picture paragraph (1322-1333); the KeepCopyContent sentence stays
  a named defect
core/doc/architecture/document.md:
  a new heading and trap block on the put-back (veto row 6)
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the core test for the attach and see it fail: a refused
   attach, then a write the store takes (a pass's refresh), then the
   note read on a second device. It must show the entry there.
3. Write the document-crate tests and the rebuild; then the session
   methods; then the account change.
4. Prove each claim below with a test that fails without the change.
5. Update the docs in Files to Modify; run `cairn context` on
   `account/attachments.rs` and `session.rs` and check that each trap
   it lists is true.
6. Run the checks in Definition of done.

Claims each test must prove (the executor picks the mutation):

- After an attach refused at its write, a read of the open note shows
  no entry for the picture, and after a write the store takes, a
  second device's copy of the note has no entry for it.
- After a remove refused at its write, the picture is still on the
  note after a write the store takes, on both devices; a remove the
  store then takes queues its delete.
- Text typed into the note after a refused attach and after a refused
  remove reaches the second device equal to the first device's note.
  This is what would show a clash between the dropped change's ids and
  the next change's.
- A document put back over a compacted note holding a checklist with
  marks takes edits, undo and redo afterwards without the process
  aborting.
- The rebuild reports no text change to the watch.
- An attach and a remove the store takes keep the undo stack as today:
  an edit made before them still undoes. (Existing tests may already
  prove this; the executor names them.)

## Boundaries

- No other write path changes: `edit_note`, `apply_to_note`,
  `move_note`, `keep_copy_content`, `keep_note`, `purge_label`,
  `strip_purged_after_pull` and `refresh_open_note` keep `D045`'s rule.
- `copies.rs` is not edited, `give_up_pictures` included (veto row 4).
- Nothing under `mobile/` changes, code or docs; the lock stays.
  `mobile/doc/architecture/editor.md` is only read, to confirm the
  lock paragraph is still true.
- The success path of an attach and a remove is unchanged: the same
  one transaction, the same commits outside undo, the same answers.
- `keepclone-sync` is not edited: `write_note_with_blob` and
  `write_note_removing_blob` stay as they are.
- No new peer id, no change to what a row or a delta holds, no wire
  change, no ADR change. The server never sees note content
  (ADR-0001).
- The put-back is used only after a write that returned `Err` from one
  storage transaction. It is not offered as a general undo.
- The undo manager is installed after the rebuild's imports, never
  over a blank document.
- No history narration in docs or comments.

## Definition of done

Checks, from `core/`:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn arch check
```

Assumptions about the tree, to check before the first edit:

- `Session::add_attachment` and `Session::remove_attachment` are
  called from `account/attachments.rs` and, for the remove, from
  `account/copies.rs` (`give_up_pictures`); nowhere else outside tests.
- `Document` is implemented by `LoroDocument` and the tests' `Recording`
  only.
- `write_note_with_blob` and `write_note_removing_blob` each run in
  exactly one `Storage::transaction`, and an `Err` from either means
  the row, the blob table and the delete queue are as they were.
- A picture add or remove moves no text, so the application layer's
  view log counts nothing for it.
- `tests/session.rs` refuses a note's row writes with a SQLite trigger
  (`refuse_writes_of`); a test may refuse the attach's write the same
  way, or another way the executor finds.
- `D045`'s trap is at `application-api.md` 1251-1343.

## Risks

- **The ids of the dropped change are reused.** If any path kept the
  dropped change (a write that stored part of it, a cache that served
  it), the note would differ between devices for good. Shown by the
  claim that text typed after the refusal reaches the second device
  equal; and by reading every place the session's document is exported
  between the change and the write.
- **A compacted note.** The rebuild must take the state at the shallow
  root first, as `for_editing` does. Shown by the checklist claim.
- **An import still waiting in the session** (document.md, "A local
  export leaves out an import still waiting"). A put-back built from
  exported changes may drop it. Shown if the rebuild's import reports
  pending, or a test of a note with a waiting import; log it if found.
- **`T109`** (in review) edits `loro/document.rs`. Shown as a conflict
  at rebase.
