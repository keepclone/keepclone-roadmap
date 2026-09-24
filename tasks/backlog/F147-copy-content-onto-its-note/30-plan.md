# Plan — F147

**Decision 1 needs the maintainer's word before execution.** This plan
is written for the recommended option (c), the line diff; the rows
marked *(1)* are the ones that change under (a) or (b). Decisions 2-4
are defaults open to veto (`10-description.md`).

## Analysis

```yaml
command surface:
  messages.rs Command: AcknowledgeNotice { copy_id } is the notice's
    one write today; Failure already has NoSuchNotice, NoSuchNote,
    NoteInTrash, Internal. No new Failure and no new type
  application.rs: moves_the_account lists every write; write() maps
    it; write_and_follow raises NoteChanged { Local } for the single
    note_id_of(command) an editor holds open. writes_into_the_note /
    refused_in_the_trash read one note id
  application/rows.rs: notices(), acknowledge_notice() (reads the
    ledger, refuses NoSuchNotice)
note writes:
  account/notes.rs apply_to_note: through the open session if any,
    else on the stored note; engine.write_note stores one record
  keepclone-sync engine.rs: write_records stores several records in
    one transaction; write_note_removing_blob queues a delete unless a
    note still names the address after the write; acknowledge_fork_
    notice removes a notice row in a transaction of its own
  session.rs: write_trash_stamp, strip_labels, remove_attachment each
    commit pending writes first, then commit_outside_undo
document:
  Document trait primitives cover everything the write needs:
  insert/delete_text, set_mark, set_line_attribute (Heading, Checked,
  Key, Placement), insert/delete_title, set_meta/remove_meta,
  add/remove_label, add/remove_attachment
  fork.rs reseal_shared_pictures: a picture list's draw order is the
  order its entries were added, so it re-adds each in a commit of its
  own (ADR-0034)
copy of a note (fork.rs keep_as_copy): shares no address with the note
  (§4), so every picture on B is one only B has, D020's included
shell: copy_review_screen.dart opens both notes to read them and
  closes both on the way out; Delete the copy is Trash then
  AcknowledgeNotice
```

## Implementation strategy

One command, `KeepCopyContent { copy_id }`, beside `AcknowledgeNotice`.

```text
SD  KeepCopyContent { copy_id }

shell ─▶ dispatch ─▶ write_and_follow
  1 the ledger: a notice naming copy_id?      no ─▶ NoSuchNotice
  2 the note (notice.note_id), then the copy:
      readable?  ─▶ NoSuchNote { that id }
      trashed?   ─▶ NoteInTrash { that id }
  3 read the copy's Note (its session's if open, else stored)
  4 B: write content from the copy       (session if open, else stored)
       body and title        (1) line diff
       Pinned, Archived, Colour, ShowCheckboxes   set or cleared to A's
       labels                A's set, less ids this device knows purged
       pictures              B's all off, A's added in A's order
       every commit outside undo
  5 A: every picture off, trash stamp now  (session if open, else
       stored), outside undo
  6 engine: one transaction ─ merge B, merge A, queue the delete of
       each address B dropped that no note names after, remove notice
  ─▶ Done; reproject; NoteChanged{Local} for B and A where open;
     restate
```

- **The content write is the document crate's**, as an editor rule
  over the `Document` trait (a new module under `editor/`), with a
  `Session` method that commits pending writes first and then writes
  outside undo, as `strip_labels` does. The source is a `Note` (model
  values), so the stored path and the session path share it.
- **What moves and what stays** is the old client's `_chosen`:
  title, body, Pinned, Archived, Colour, ShowCheckboxes, labels and
  pictures move; Rank, CreatedAt, ForkedFrom, CopyCause, TrashedAt stay
  B's (B is out of the trash, or step 2 refused).
- **The pictures are re-added one commit each**, in A's order, on
  `reseal_shared_pictures`' argument, so B draws them as A did.
- **The ledger is the source of the pair**: the note is the notice's
  `note_id`, never A's `forked_from`.
- **One storage transaction** for both records, the queued deletes and
  the notice: a new engine method beside `write_records` and
  `write_note_removing_blob`, reusing their merge and the §5 "no note
  still names it" check.
- `write_and_follow` learns to raise `NoteChanged` for both notes this
  command wrote; how it learns the note id (a lookup of the notice
  before the write, or the reply) is the executor's.

Rejected on the way: S2 and keeping B-only pictures (description,
decisions 2 and 3); an undo step (decision 4); a new `Document` trait
method or a Loro-level replace (the primitives suffice, and a trait
method is a second CRDT's burden too); sealing anything (§4 says
nothing is sealed); a new `Failure` variant (the existing four say
every case).

## Files to modify

```yaml
core/crates/keepclone-document/src/editor.rs (+ a module under editor/):
  the content write over the trait (1)
core/crates/keepclone-document/src/session.rs: the outside-undo
  Session method
core/crates/keepclone-sync/src/engine.rs: the one-transaction write
  (two notes, queued deletes, notice removal)
core/crates/keepclone-core/src/account/ (notes.rs, or a copies.rs
  beside it): the account method; reads both notes, writes through
  sessions or stored documents, calls the engine
core/crates/keepclone-core/src/application/messages.rs: the variant
  and its doc
core/crates/keepclone-core/src/application.rs: moves_the_account,
  write(), write_and_follow's NoteChanged for two notes
core/crates/keepclone-core/src/application/rows.rs: the handler, beside
  acknowledge_notice, with the refusal order
core/crates/keepclone-document/tests or src tests: the line diff's own
  cases (1)
core/crates/keepclone-core/tests/application_rows.rs (the copies
  section) or a new tests/application_copies.rs: the dispatch tests
core/bindings/flutter/src/frb_generated.rs, mobile/packages/
  keepclone_core/lib/src/rust/: regenerated only
core/doc/architecture/application-api.md: the command, answers,
  events, document and history, pictures (beside "What is not moving:
  held rows, the quarantine, the notices"); "A list command on an open
  note is an undo step" names this write as an exception
core/doc/architecture/document.md: the trap "A write the session makes
  on its own has to be kept out of undo" gains this write; binds stay
core/doc/architecture/sync.md: "Only the device behind the horizon
  forks" gains how a copy is resolved onto its note (one paragraph)
core/doc/architecture/attachments.md: only if its table of copies
  lacks the conflict-review row; point at ADR-0014 §4
```

## Task checklist

- [ ] Confirm decision 1 is answered in `10-description.md`; if it is
      not (c), redo the *(1)* rows before starting.
- [ ] Baseline: core gate green, bindings regenerate to nothing.
- [ ] Document crate: the content write's tests, seen red, then the
      write. Claims to prove: B's title, lines (text, marks, heading,
      tick, key, placement), the four registers, labels and pictures
      read as the source's; lines both share keep their `\n` (1); a
      source with an empty body leaves B's body empty; the write is no
      undo step and leaves the steps already on both stacks.
- [ ] Engine: the transaction's test, seen red: both records stored,
      no delete for an address B now names, a delete for one only B
      named, the notice gone, all or nothing.
- [ ] `Command::KeepCopyContent` and the dispatch path.
- [ ] Core dispatch tests from the acceptance criteria, each seen red.
      Build the pair from a real fork (`a_note_behind_the_horizon`),
      then give each side its differences with ordinary commands.
- [ ] Regenerate the bindings; regenerate again, nothing moves; the
      collision line prints nothing; the mobile gate.
- [ ] Docs as listed; `cairn adr check` and `cairn context` on the
      touched files.
- [ ] `50-result.md`, with "What F127 needs" carried over.

## Boundaries

- **`fork.rs` is not touched**: `keep_as_copy`, `reseal_shared_pictures`
  and the D020 rule stay exactly as they are.
- **`NoteWrite`, `apply_to_note` and every existing command keep their
  undo behaviour**: a list command on an open note is still an undo
  step, the trash stamp is still outside undo. The new write is outside
  undo by its own session method, not by a change to those.
- **`writes_into_the_note` keeps its list.** The new command checks
  both notes itself; adding it there would check only one.
- **`Trash`, `Restore`, `AcknowledgeNotice` and `DeleteForever`
  answer as they do today**; `Restore` of the copy is what `F127`'s
  undo sends, unchanged.
- **No `Failure`, `Notice`, `NoticeCause` or `Reply` shape changes**,
  and no new type crosses the binding (no stub under
  `core/bindings/flutter/src/third_party/`).
- **No change to the `Document` trait or `src/loro/`** *(1: under (a)
  this may not hold; stop and say so)*.
- **Nothing is sealed and no blob is downloaded** by the command
  (ADR-0014 §4, r15).
- **`mobile/lib/` is `F127`'s**: only the regenerated package moves. If
  the analyzer names a non-exhaustive `switch` over `Command` in a test
  fake, adding the arm is the only edit there.
- **`frontend/` is read-only**; ADR-0027 and ADR-0014 are not edited
  (their text already says this). If the work finds either wrong, stop
  and ask.

## Definition of done

The runs-alone core slot: the lead names the `CARGO_TARGET_DIR`; touch
sources before each cargo run when the target is shared.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings              # messages.rs stays wasm-clean
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l    # 0 against the first run's tree
# the toolbox's collision line: prints nothing
cd mobile && fvm dart format . && fvm flutter analyze && fvm flutter test
grep -n "KeepCopyContent" core/doc/architecture/application-api.md   # found
grep -n "KeepCopyContent" core/crates/keepclone-core/src/application/messages.rs  # the variant
cairn adr check                                    # no findings
```

The second regeneration is checked against the tree the first one
left (commit or stage it first, as the toolbox row assumes).

## What F127 needs

```yaml
send:      KeepCopyContent { copy_id: notice.copyId }, with both notes
           still open as the review holds them; close both after
Done:      snackbar "Copy moved to trash", Undo = Restore { copy_id };
           the restored copy has no pictures and no notice
refusals:  NoSuchNotice ─ the notice is already gone: close
           NoSuchNote(copy) / NoteInTrash(copy) ─ the notice-alone case
           NoSuchNote(note) / NoteInTrash(note) ─ the copy-alone case
           (both already drawn by B079's _Review)
events:    NoteChanged { Local } for both; the review re-reads only on
           Remote, so it does not redraw its own write
words:     "Your edit becomes the note, and this copy goes to the
           trash." (the old client's); the class comment's "two
           outcomes and not three" goes
```

## Risks

- **A concurrent remote edit to B** merges as decision 1 decides; the
  pass test is what shows it, and under (c) an edit inside a replaced
  line lands beside the copy's line rather than being lost.
- **Draw order of the moved pictures**: one commit for all adds would
  put them in tag order; the order test shows it.
- **A label this device knows is purged** on the copy must not be
  written onto B (`set_note_label`'s rule); a test with a purged label
  on the copy shows it.
- **The engine write fails after the sessions moved**: the same
  exposure every session write has today (the session is ahead of the
  store until the next write); not new, and not widened by writing two.
- **The view log** keeps 64 unseen text changes (`KEPT`); the content
  write must land as few text changes as it can (body and title in one
  commit; the pictures' commits move no text), or an open editor's
  next keystroke answers `ViewOutOfDate` where it could have rebased.
  The open-editor test shows which.
