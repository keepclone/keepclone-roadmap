# Plan

Unit 2b of `F100`: the editor half of the application API, and the
defect underneath it — a note an editor holds open is pushed by no pass.
Rust only. `F109` and `T026` execute beside this on their own branches,
so the production code lands in files of its own and the shared files
take small additive hunks.

---

## Open to veto

Read this first. Each line is a choice this preparation made that the
maintainer may overturn; the reason is why it was made.

| # | Choice | Why |
|---|---|---|
| 1 | **Offsets at the boundary are Unicode scalar values**; the UTF-16 conversion stays in the shell and `F113` owns it | `NoteOperation` and `document.md` already count scalars; U009 built and unit-tested the mapping on the Dart side, and the web playground has the same pair (`cpLen`/`cpToUnits`). Moving it into the core would make the core carry one platform's text representation |
| 2 | **The seal lives in `SyncEngine::sync_pass`**, not in `Account::sync_pass` | "an open note is sealed by every pass" is the engine's rule about its own outbox; putting it there makes it true for the live tests, for `flush_on_exit` (already `due_by: None`) and for any caller, and costs one line plus one method |
| 3 | **An open note seals as whatever `kind_for` already chooses** — checkpoint or delta, unchanged | one mechanism, as the gate settled. Forcing a delta for open records was considered and rejected: a seal reads `record.document` and writes it back only when the record owes a cut, so the live `Session` is never touched, and a note that is open for hours would otherwise never get its first checkpoint |
| 4 | **`Operation` carries the editor's operations only** — no `SetMeta`, no `AddLabel`/`RemoveLabel`, no `Undo`/`Redo` | those are already `F107`'s list commands and route through the open session; two spellings of one write is what the vocabulary exists to avoid. Undo and redo are session-level and get commands of their own |
| 5 | **`can_undo`/`can_redo` ride on the `Edited` reply and on the `NoteRead` reply** | a shell repaints the undo button exactly when an edit answers; a command of its own would be a round trip per keystroke, and T024 is already about the cost of that path |
| 6 | **`Note` carries `pinned`, `archived`, `colour` and `attachments`** beyond the five fields the design note sketched | the editor screen draws the colour as its surface and the pin in its bar, and a picture's entry has to be reachable from the note a shell has open. Without them `F113`/`F116` reach past the API |
| 7 | **`Line.indented` is a `bool`**, not a depth | ADR-0007 gives Keep's checklist one nesting level, and `PreviewLine.indented` on the card is already that shape |
| 8 | **The editor's `Note` reuses `CardAttachment`** rather than a second struct or a rename | the five facts are identical; renaming it is a wide edit to a file three branches are adding variants to this week |
| 9 | **`ResolveCaret` consumes the anchor**; there is no release command, and an anchor that will not resolve is `NoSuchAnchor` | U009's use is one hold, one resolve, across one pass. A persistent anchor needs a release command a shell will forget to send |
| 10 | **The declared `mime` is not trusted and not written**: the sniffed type is what the entry carries, a disagreement is not a refusal, and the declared value appears in `PictureUnreadable`'s reason | `image.rs` already states the rule — "sniffed from the bytes and never believed from a caller" — and refusing on a mismatch would let a shell's cosmetic string (`image/jpg`) block a valid picture |
| 11 | **`AttachmentBytes` is in this unit**, not left to `F116` through `F110` | a round trip that no shell can observe is not one, and `F110` is a serial point: adding the command there later costs a regeneration of 5 500 lines |
| 12 | **A list command on a note an editor holds open also raises `NoteChanged { Local }`** | otherwise a second screen open on one note draws a stale colour, which is the exact hole `origin` exists to close |
| 13 | **Three typed bounds refusals** — `OffsetOutOfRange`, `NoSuchLine`, `NoSuchGap` — rather than one, or `Internal` | an off-by-one in a shell's UTF-16 mapping is a state `F113` has to handle by re-reading the note, not a defect report; and `Internal` carries a string a shell must not branch on |
| 14 | **`CreateNote` still creates and closes**; only the sentence explaining it changes | the note still has to be closed before the editor's `OpenNote`, because the shell decides when an editor exists. The old reason ("a note a session holds open is pushed by no pass") stops being true in this commit and must not be left on the page |
| 15 | **The live test is written and compiled here but not run by the executor** | the harness worktree has no stack and the disk is tight; `doc/toolbox.md` already treats a live run as a by-hand check belonging to no test task |
| 16 | **`Operation` is tagged `type`**, as `F107`'s enums are, not `kind` as U010's spike spelled it | one tag key across `messages.rs`; a binding that switches on one field for every message is what the rule buys |

---

## The lead's amendment, 2026-09-21: a session's lifetime

Two cases the list above does not settle, decided here and binding on
the strategy and the checklist below:

- **`Start` closes every open editor session**, as it drops every open
  view (F107): the shell that restarted knows none of them. Closing
  seals; nothing is lost, because every edit is already written. What
  goes is the undo stack and the held anchors, and the page says so.
  A command naming a note closed this way answers `NoteNotOpen`.
- **`OpenNote` on a note that is already open answers `Done` and keeps
  the session it has** — undo stack, anchors and all. There is no
  reference count: one `CloseNote` closes it, and a second screen that
  still holds the note gets `NoteNotOpen` and opens it again.

Both are claims to pin in Phase 2: a second `Start` leaves no session
open and the note is pushed by the next pass like any closed note; a
second `OpenNote` does not reset `can_undo`.

## Analysis

### What is there now

```yaml
core/crates/keepclone-core/src/application.rs:
  Application<H, C>, dispatch, write_and_follow, pass, reproject,
  moves_the_account, not_a_write, outcome_of, refusal. 492 lines
core/crates/keepclone-core/src/application/messages.rs:
  Command (17 variants), Reply (10), Failure (8), CoreEvent (3),
  Origin, ViewSort, ViewFilter, PassOutcome, Card, CardPreview,
  PreviewLine, PreviewRun, CardAttachment, Heading.
  No cfg, no usize, no document import, serde internally tagged
core/crates/keepclone-core/src/account/notes.rs:
  NoteOperation (27 variants, six carrying std::ops::Range<usize>),
  open_note, close_note, edit_note, note_anchor, note_resolve,
  refresh_open_notes, set_note_meta, set_note_label, move_note
core/crates/keepclone-core/src/account/attachments.rs:
  attach_picture(note_id, bytes, &impl Image) -> AttachmentRef, async
  because the port is; remove_attachment; attachment_bytes;
  describe_picture — size cap, sniff, measure, pixel cap, in that order
core/crates/keepclone-core/src/image.rs:
  trait Image, PictureSize, ImageUnreadable, MAX_BLOB_BYTES,
  ENVELOPE_OVERHEAD_BYTES, MAX_PLAINTEXT_BYTES, MAX_PIXELS,
  sniff_media_type
core/crates/keepclone-document/src/session.rs:
  Session<D>: every editor operation, caret_moved, undo/redo/can_undo/
  can_redo, anchor/resolve, import, add_attachment/remove_attachment
core/crates/keepclone-document/src/editor.rs:
  Edit { changed, automatic, caret: Option<usize> }
core/crates/keepclone-document/src/model.rs:
  Note { title, meta, labels, attachments, lines, updated_at },
  Line { text: RichText, heading, checked, key, parent, rank },
  Span { text, marks }, Marks { bold, italic, underline }, Anchor(Vec<u8>)
```

`CoreEvent::NoteChanged { note_id, origin }` is declared in
`messages.rs` and raised by nothing (`F107`'s `50-result.md`, follow-up
4). This unit raises it.

### Why an open note reaches nobody

The chain, read off the code rather than inferred:

```text
SD   an edit on an open note, as it stands

 edit_note ──▶ engine.write_note ──▶ write_all
                                       merge_edit(..., now + cadence)
                                       record.due_at = now + cadence
 sync_pass ──▶ seal_owed(Some(now))
                 store::records_owing(db, due_by)
                   WHERE due_at IS NOT NULL AND due_at <= ?1      ← here
 close_note ─▶ engine.close(record_id)
                 open_records.remove(id)
                 if due_at > now { due_at = now }                 ← and here
```

`SyncConfig::DEFAULT_CADENCE_MILLIS` is 5 000 and ADR-0016's rule is
"sealed once this long has passed **without another edit**" — so a
person typing continuously pushes `due_at` ahead of every pass, and
under a `ManualClock` that never advances it is never due at all. That
is why both spikes read it as "no pass ever": U010 natively in
`slice.rs::a_note_left_open_is_pushed_by_no_pass`, U009 on a device,
where the scenario had to close and reopen the note around every push.
`close()` is the only thing that brings the due date forward, and no
shell closes.

**So the whole of the defect is that nothing brings an open record's due
date forward except `close`.** `open_records` already exists on the
engine — `compact_idle_notes` reads it — so the set the fix needs is
there.

### What the seal touches, and what it does not

This matters because the trap *An undo stack may not outlive the history
it stands on* (`document.md`, binds `account/notes.rs`) describes a
**process abort**, not a catchable panic, when an undo stack is put over
a document whose history was cut.

```text
CD   what a seal reads and writes

  Session (keepclone-core, in memory)        untouched by a seal
     │ every edit is merged into ↓
  sync_records.document (SQLite)             read by Sealer::seal_as
     │                                        written back only when
     │                                        `cutting` (record.cut_due)
  outbox row (envelope)                      queued, pushed
```

`Sealer::seal_as` builds a **separate** `RecordDocument` from
`record.document`, exports a checkpoint or a delta from it, and writes
`record.document` back only when the record owes a cut. It never reaches
the `Session`, so undo, the anchors and the pending/armed state are
structurally out of its way. `compact_idle_notes`, which *does* reopen a
document and therefore does truncate, already skips every record in
`open_records` and stays that way.

A note *can* owe a cut (`apply.rs`'s `Imported::WrittenBeforeCut`, and
`rebuild::on_cut`), so the cutting path is reachable under an open
note — and is reachable today too, whenever an idle open note's cadence
elapses. What changes is frequency, not possibility. The claim is
therefore pinned by a test rather than assumed (checklist P1.4).

### The two shapes already decided upstream

```yaml
message-shaped:
  U010 crossed twelve of this API's types through a Web Worker field for
  field; every difference was frb's shape being dropped. Commands are
  one internally tagged sum type, offsets are u32, refusals are variants
one variant per operation:
  U008 priced the alternative — OperationDto is a kind plus six nullable
  fields and thirty lines of ok_or_else(missing("at")) on the way in;
  U010 found Failure::OperationIncomplete unreachable once it is an enum
```

---

## Implementation strategy

### 1. The seal: every pass brings an open record due

Two edits, both in `keepclone-sync`:

```yaml
engine.rs:
  close()'s body splits. The part that moves a due date forward becomes
  a private `bring_due_forward(db, record_id, now)`; `close` removes the
  id from open_records and calls it, exactly as now. A new
  `pub(crate) fn seal_open_records(&mut self)` walks `open_records` and
  calls it for each, in one transaction
pass.rs:
  sync_pass calls seal_open_records() immediately before
  `self.seal_owed(Some(now), Checkpoints::Allowed)`. Nothing else in the
  order of the eleven steps moves
```

Why there and not on the facade: `flush_on_exit` already seals with
`due_by: None`, so the two entry points then agree; the engine's own
live tests and any caller driving the engine get the rule; and nothing
in `keepclone-core` has to know about `due_at`.

**No second timer and no idle flush.** A pass is the one thing that
decides when an edit goes out. A record with nothing owed has
`due_at IS NULL` and is untouched, so a pass over open notes nobody has
edited queues nothing.

**What this does to `CreateNote`.** `Account::create_note` opens a
session, and `F107`'s `CreateNote` closes it again. That stays: the
shell decides when an editor exists, and `OpenNote` is the next command.
The sentence on the API page that justifies it — "a note a session holds
open is pushed by no pass" — stops being true in this commit and is
replaced.

### 2. The picture without a port

```yaml
image.rs:
  `trait Image` and `PictureSize` are deleted. ImageUnreadable, the two
  caps, ENVELOPE_OVERHEAD_BYTES and sniff_media_type stay, and the
  module doc says the shell measures
account/attachments.rs:
  attach_picture(note_id, bytes, width, height, mime) -> AttachmentRef,
  **no longer async**: nothing in it awaits once the port is gone.
  describe_picture keeps its order — byte cap, sniff, then the numbers —
  and the two zero/`MAX_PIXELS` checks now read the handed-in values
lib.rs:
  Image and PictureSize leave the re-export list; ImageUnreadable, the
  caps and sniff_media_type stay
```

The refusals are unchanged in kind: `AttachmentTooLarge` before
anything is read, `PictureUnreadable` for bytes no sniff recognises and
for a zero dimension, `PictureTooManyPixels` for `width * height` over
`MAX_PIXELS`. The declared `mime` is read into `PictureUnreadable`'s
reason when the sniff refuses ("the shell called it X; the bytes are not
a picture any shell here draws") and is written nowhere: the entry
carries the sniffed type, as it does today.

`attach_picture` becoming synchronous is what lets the attachment be an
ordinary `Operation` on the write half of `dispatch` rather than a
second asynchronous path.

### 3. The vocabulary

Everything below is **added** to the existing enums in `messages.rs`.
Nothing already there is renamed, reshaped or reordered.

```yaml
Command:                        # additive variants
  OpenNote      { note_id }                  -> Done
  CloseNote     { note_id }                  -> Done
  Note          { note_id }                  -> NoteRead { note }
  Edit          { note_id, operation }       -> Edited { .. }
  Undo          { note_id }                  -> Edited { .. }
  Redo          { note_id }                  -> Edited { .. }
  HoldCaret     { note_id, at: u32 }         -> CaretHeld { anchor_id }
  ResolveCaret  { note_id, anchor_id: u32 }  -> CaretAt { at: u32 }
  AttachmentBytes { hash }                   -> Bytes { bytes }

Reply:                          # additive variants
  NoteRead   { note: Note }
  Edited     { changed: bool, automatic: bool, caret: Option<u32>,
               can_undo: bool, can_redo: bool }
  CaretHeld  { anchor_id: u32 }
  CaretAt    { at: u32 }
  Bytes      { bytes: Vec<u8> }

Failure:                        # additive variants
  NoteNotOpen        { note_id }
  NoSuchAnchor       { anchor_id: u32 }
  OffsetOutOfRange   { at: u32, end: u32, length: u32 }
  NoSuchLine         { line: u32, lines: u32 }
  NoSuchGap          { gap: u32, gaps: u32 }
  PictureTooLarge    { size_bytes: u32, limit_bytes: u32 }
  PictureTooManyPixels { pixels: u32, limit_pixels: u32 }
  PictureUnreadable  { reason: String }
  BlobNotYetStored   { hash }
  BlobDeleted        { hash }
  BlobAddressMismatch { expected, actual }

Operation:                      # new enum, tag = "type"
  InsertText      { at: u32, text: String }
  DeleteText      { at: u32, end: u32 }
  Backspace       { caret: u32 }
  DeleteForward   { caret: u32 }
  SplitLine       { at: u32 }
  JoinWithPrevious{ line: u32 }
  CaretMoved
  ToggleMark      { at: u32, end: u32, mark: Mark }
  ClearMarks      { at: u32, end: u32 }
  SetHeading      { line: u32, heading: Heading }
  ShowCheckboxes
  HideCheckboxes  { delete_checked: bool }
  SetChecked      { line: u32, checked: bool }
  UncheckAll
  DeleteCheckedItems
  AppendItem
  Indent          { line: u32 }
  Outdent         { line: u32 }
  Drag            { line: u32, gap: u32 }
  DeleteLine      { line: u32 }
  TitleInsert     { at: u32, text: String }
  TitleDelete     { at: u32, end: u32 }
  AttachPicture   { bytes: Vec<u8>, width: u32, height: u32,
                    mime: String }
  RemoveAttachment{ hash: String }

Mark:   Bold | Italic | Underline        # new; the document's is not
                                         # importable into messages.rs

Note:                                    # new struct
  title: String
  lines: Vec<Line>
  labels: Vec<String>                    # names, resolved, in strip order
  attachments: Vec<CardAttachment>       # reused, see veto #8
  shows_checkboxes: bool
  pinned: bool
  archived: bool
  colour: Option<String>
  updated_at: Option<i64>
  can_undo: bool
  can_redo: bool

Line:   spans: Vec<Span>, heading: Heading, checked: bool,
        indented: bool
Span:   text: String, bold: bool, italic: bool, underline: bool
```

Why each shape is its shape, for the page:

```yaml
a range is two u32 fields and never a Range:
  std::ops::Range<usize> is neither serde-plain nor a shape frb carries;
  U010 crossed at/end pairs through a worker unchanged. The facade's
  NoteOperation keeps its Range — it is not on the wire
Edited carries can_undo/can_redo:
  the two buttons change exactly when an edit answers
Note repeats them:
  so a shell that has just opened a note is never in doubt, and never
  has to know that a reopened note offers nothing to undo
CaretMoved is an Operation and not a command:
  it is what the session calls it, and it ends the typing undo step the
  way every other non-typing operation does
attach is an Operation and not a command:
  it is an edit of the note — it puts an entry on the record and takes
  an undo step — and the Image port's removal makes it synchronous, so
  it runs on the same write half as every other edit
AttachmentBytes is a command and not an Operation:
  it reads, may download, and changes nothing
Undo/Redo are commands and not Operations:
  they are session-level, and an editor's Operation list is what a
  keystroke maps to
```

### 4. Where the code lives

```yaml
src/application/editor.rs (new):
  the editor commands on Application; Operation -> NoteOperation;
  Note/Line/Span from the document model; the anchor table; the
  attachment commands; note_id_of(&Command); the AccountError ->
  Failure mapping this unit adds
src/application/messages.rs:
  additive variants and the four new types. Still no cfg, no usize,
  no u64, no document import
src/application.rs:
  `mod editor;`, the re-exports, one field, one arm group in dispatch,
  the additions to moves_the_account and write, and the NoteChanged
  hunks in write_and_follow and pass
```

**The two attachment variants do not become `NoteOperation`s.**
`attachments.rs`'s module doc says why and the reason still holds: an
operation a shell can run with an arbitrary string would put an address
on a note with no bytes behind it. `editor.rs` routes
`Operation::AttachPicture` to `Account::attach_picture` and
`Operation::RemoveAttachment` to `Account::remove_attachment`, and every
other variant through `edit_note`. Both answer an `Edit`, so the reply
is the same one, and both take an undo step because the session is what
writes them.

`Application` gains **one** field, `editors: editor::Editors`, which
holds the anchor table and its counter. A struct per concern rather
than two fields, so the shared struct takes one line.

### 5. The events

```yaml
a local edit:
  write_and_follow already knows the command. After the reprojection it
  asks `note_id_of(&command)` and, when that note is open, pushes
  CoreEvent::NoteChanged { note_id, Origin::Local { command_id } }.
  That covers Edit/Undo/Redo and every F107 list command on an open
  note, which is veto #12
a pass:
  Account::refresh_open_notes records every open note it changed —
  an import that `applied`, a note a fork reset reopened, a note the
  pull deleted — into a set on Account. Application::pass drains it
  through a new `Account::take_changed_open_notes()` and pushes one
  NoteChanged { note_id, Origin::Remote } per id, in id order, after
  the ViewChanged events
```

`Account::sync_pass`'s signature does not change: the set is drained by
a separate reader, so `tests/account_sync.rs` and the three live files
compile untouched.

A note the pass deleted is reported as changed and then answers
`NoSuchNote` to `Note` — one event, one refusal, no second event type.

### 6. Anchors

```text
SD   the caret across somebody else's edit (U009, measured)

  shell caret = 8            "Oat milk"
    ├── HoldCaret { at: 8 } ──────▶ CaretHeld { anchor_id: 1 }
    │
    │   the other device inserts "oat " at 0; a pass pulls it
    │   NoteChanged { note_id, Remote }
    │
    └── ResolveCaret { anchor_id: 1 } ──▶ CaretAt { at: 12 }
                              "oat Oat milk", caret still after "milk"
```

`Editors` holds `BTreeMap<u32, (String, Anchor)>` and a `u32` counter,
as `next_view` already is. `ResolveCaret` removes the entry and answers;
an id that is not there, or an `Anchor` the document will not resolve,
is `NoSuchAnchor`. `CloseNote` drops every anchor of that note, so a
closed editor leaks none. The `Anchor` itself never crosses.

### 7. Offsets

The core counts Unicode scalar values from the start of the body, `\n`s
included, as `document.md` and `NoteOperation` already do. The
boundary's `u32`s are scalar counts, and `u32 as usize` / `usize as u32`
is the whole conversion in `editor.rs`. The UTF-16 mapping stays in the
shell: U009 wrote and unit-tested it on the Dart side and the web
playground has the same pair, so the rule is already written twice on
the side that owns the text field. This is stated on the API page as the
contract a shell is held to, and `F113` carries the device tests.

A shell whose mapping is wrong meets `OffsetOutOfRange` rather than a
silent mis-edit, which is what makes the contract checkable.

### 8. What is deliberately not here

```yaml
the per-keystroke whole-document write:  T024. Do not touch edit_note's
  write path beyond what the events need
the sync schedule, status, notices, settings, labels, devices:  F109
core/bindings/**:  F110. No binding exposes any of this yet
a new dependency:  none. Everything here is serde, std and the crates
  already in the graph
```

---

## Files to modify

**Shared** = a file `F109` or `T026` may also edit this week. Each of
those gets an additive hunk and nothing more.

```yaml
core/crates/keepclone-core/src/application/editor.rs:        NEW
  the whole of the editor session's production code
core/crates/keepclone-core/tests/application_editor.rs:      NEW
  the whole of this unit's tests; declares support/two_devices.rs
  with #[path], as tests/application.rs does

core/crates/keepclone-core/src/application/messages.rs:      SHARED
  hunk: nine Command variants, five Reply variants, eleven Failure
  variants, and the four new types (Operation, Mark, Note, Line,
  Span) appended after the existing ones
core/crates/keepclone-core/src/application.rs:              SHARED
  hunks: `mod editor;` + the pub use line; one `editors` field and its
  initialiser; one arm group in dispatch; the new write variants in
  `write` and in `moves_the_account`; the NoteChanged push in
  write_and_follow; the NoteChanged push in pass
core/crates/keepclone-core/src/lib.rs:                       SHARED
  hunk: Image and PictureSize out of the image re-export; the new
  application types in (or left to `application::messages`, if that is
  how F109 leaves it)
core/crates/keepclone-core/tests/support/two_devices.rs:     SHARED
  hunks: FakeImage and PictureSize deleted, `attach` hands in numbers;
  the `on_open` doc comment that says "a note left open is pushed by no
  pass" corrected; helpers this unit's tests arrange through, appended
core/crates/keepclone-core/src/application/notes.rs:         SHARED
  hunk: create_note's doc comment. It still creates and closes, and the
  reason it gives — "a note a session holds open is pushed by no pass" —
  stops being true in this commit
core/crates/keepclone-core/tests/application.rs:             SHARED
  hunks: two comments giving the same reason, at
  a_created_note_is_not_left_open_for_an_editor and at the pass test
  around line 1070. The second one's assertion is the one to look at:
  it proves the note was left closed *by* the note reaching the other
  device, and after this unit an open note reaches it too, so the claim
  goes vacuous. The check that still distinguishes is the one the
  first test already makes — an anchor on a closed note refuses

core/crates/keepclone-core/src/account.rs:
  a `changed_open_notes: BTreeSet<String>` field, its initialiser, and
  `take_changed_open_notes()`
core/crates/keepclone-core/src/account/notes.rs:
  refresh_open_notes records the ids it changed
core/crates/keepclone-core/src/account/attachments.rs:
  attach_picture takes width/height/mime and stops being async;
  describe_picture reads the handed-in numbers
core/crates/keepclone-core/src/image.rs:
  trait Image and PictureSize deleted; the module doc rewritten
core/crates/keepclone-sync/src/engine.rs:
  close() split; seal_open_records() added
core/crates/keepclone-sync/src/pass.rs:
  one line in sync_pass, and the step list in the module doc
core/crates/keepclone-core/tests/attachments.rs:
  F104's tests: FakeImage gone, numbers handed in
core/crates/keepclone-core/tests/live_attachments.rs:
  FixedSize gone, numbers handed in
core/crates/keepclone-core/tests/live_convergence.rs:
  one #[ignore]d test: an edit made while the note stays open reaches
  the other device, over the existing `Pair` fixture

core/doc/architecture/application-api.md:                    SHARED
  hunks: the "what is built" note; a new "The editor session" section;
  "Why CreateNote leaves the note closed" rewritten; a section on how
  an open session is sealed, with its trap block; the offsets contract
core/doc/architecture/document.md:                           SHARED
  hunk: how an open session is sealed now, beside the undo-stack trap
core/doc/architecture/attachments.md:
  the shell measures; the Image port is gone; the order of the checks
core/doc/architecture.md:                                    SHARED
  hunk: the new trap(s) in the paragraph that lists where traps live
core/doc/slices/application/application.md:                  SHARED
  hunk: editor.rs and application_editor.rs in the file map; the
  session paragraph made true
doc/adr/0038-one-rust-core-and-a-shell-per-platform.md:
  the ports line in the CD box (re-padded), the built_note sentence,
  the "keychain and the picker" sentence in "The phones", and a dated
  entry in ## Revisions
```

Everything else in `keepclone-document` stays as it is: this unit adds
no document operation and changes no editing rule.

---

## Task checklist

Three phases. One executor may carry more than one; the handoff entry
in `40-log.md` is what the next one reads. Run the gate before the
first edit so the baseline is known.

### Phase 1 — the seal, and the picture without a port

- [ ] **P1.0** Establish the baseline: every line of the done gate,
      recorded in `40-log.md`.
- [ ] **P1.1** Split `SyncEngine::close` and add `seal_open_records`;
      call it from `sync_pass` before `seal_owed`. Update the ordered
      step list in `pass.rs`'s module doc.
- [ ] **P1.2** Delete `trait Image` and `PictureSize`; `attach_picture`
      takes `width`, `height`, `mime` and is synchronous; `lib.rs`,
      `tests/attachments.rs`, `tests/live_attachments.rs` and
      `tests/support/two_devices.rs` follow.
- [ ] **P1.3** Claim: **a second device sees an edit made on the first
      while the first keeps the note open.** Two devices over one
      server, the note never closed. The inverse — the same arrangement
      failing before P1.1 — is what the baseline run records.
- [ ] **P1.4** Claim: **a pass over an open note leaves the session
      whole.** Undo after the pass takes back the step taken before it;
      an anchor held before the pass resolves after it; the note's body
      is the same on both sides. This is the trap's claim, and it is the
      one that would be permanent if it broke.
- [ ] **P1.5** Claim: **a pass over an open note that owes nothing
      queues nothing.** Two passes in a row with no edit between them
      leave the outbox as they found it.
- [ ] **P1.6** Repair what the fix makes untrue in `F107`'s own files:
      `create_note`'s doc comment, the two comments in
      `tests/application.rs`, and the pass test whose claim that the
      note was left closed goes vacuous once an open note is pushed
      too — the anchor refusal is what still distinguishes the two.
      No `grep` finds this for you; the done gate's
      `open is pushed by no pass` line is what does.
- [ ] **P1.7** Claim: **every refusal the picture path made, it still
      makes** — over the byte cap, over the pixel cap, not a picture,
      a zero dimension — with the numbers handed in and no port in
      sight. `tests/attachments.rs` stays green on its own claims.
- [ ] **P1.8** Gate green.

### Phase 2 — the vocabulary and the editor session

- [ ] **P2.1** Add the variants and types to `messages.rs`.
- [ ] **P2.2** Write `application/editor.rs`: the conversions both ways,
      the anchor table, the commands, the failure mapping.
- [ ] **P2.3** Wire `dispatch`, `write`, `moves_the_account` and the
      `editors` field.
- [ ] **P2.4** Claim: **every operation an editor needs crosses as a
      variant of `Operation`** and reaches the session — text, lines,
      marks, headings, the checklist, the title, the caret, the two
      attachment operations. One claim per variant is not required; the
      claim is that none of them is unreachable or mis-mapped.
- [ ] **P2.5** Claim: **`edit` on a closed note is `NoteNotOpen`**, and
      **an offset past the body is `OffsetOutOfRange` with nothing
      written**.
- [ ] **P2.6** Claim: **`note` answers a screen everything it draws**:
      title, lines with their spans and marks, heading, checked,
      indented, the labels' names, the attachments, `shows_checkboxes`,
      the registers, `updated_at`.
- [ ] **P2.7** Claim: **`caret_moved` ends the typing undo step** — two
      lines edited in turn undo one at a time.
- [ ] **P2.8** Claim: **undo and redo answer `can_undo`/`can_redo` that
      match what the next one will do**, and a freshly opened note
      offers nothing to undo.
- [ ] **P2.9** Claim: **an anchor held before a remote insertion
      resolves to where the caret should now be**, the anchor never
      leaves the core, resolving twice is `NoSuchAnchor`, and closing
      the note drops the anchors it held.
- [ ] **P2.10** Claim: **a picture attached through the vocabulary
      survives an open/edit/close round trip and reaches the other
      device**, and its entry is on the note the API answers.
- [ ] **P2.11** Claim: **`attachment_bytes` answers the bytes that were
      attached**, and names a hash the account does not hold as its own
      refusal rather than as `Internal`.
- [ ] **P2.12** Gate green.

### Phase 3 — the events, the pages and the close

- [ ] **P3.1** `refresh_open_notes` records what it changed;
      `take_changed_open_notes` on `Account`; `Application::pass`
      raises the events.
- [ ] **P3.2** `write_and_follow` raises `NoteChanged { Local }` for a
      command naming an open note.
- [ ] **P3.3** Claim: **a remote edit merged into an open note raises
      `NoteChanged` with `Remote`**, and **a local edit raises it with
      `Local` carrying this command's id**.
- [ ] **P3.4** Claim: **a pass that changes no open note raises no
      `NoteChanged`**, so a shell is not told to redraw an editor that
      did not move.
- [ ] **P3.5** Claim: **a list command on a note an editor holds open
      raises `NoteChanged { Local }` as well as `ViewChanged`.**
- [ ] **P3.6** Write the live test in `live_convergence.rs` (an edit
      made while the note stays open reaches the other device). It is
      `#[ignore]`d; the executor compiles it and does not run it.
- [ ] **P3.7** `application-api.md`: the editor session, the sealing
      section with its trap block, `CreateNote`'s reason rewritten, the
      offsets contract, the "what is built" note.
- [ ] **P3.8** `document.md`: how an open session is sealed now, beside
      the undo-stack trap.
- [ ] **P3.9** `attachments.md`: the shell measures; the order of the
      checks; no port.
- [ ] **P3.10** ADR-0038: the ports line in the CD box (re-padded), the
      `built_note` sentence, the "keychain and the picker" sentence, and
      a dated entry in `## Revisions`. Nothing else in the record moves.
- [ ] **P3.11** `architecture.md` and the slice registry.
- [ ] **P3.12** Gate green; write `50-result.md` with the proposed
      commit message.

---

## Boundaries

```yaml
core/bindings/**:
  not touched. F110 is the serial point and owns every generated half.
  A binding exposing this API is not this unit's

frontend/** and mobile/**:
  not touched. frontend/ is read-only reference

messages.rs holds no usize, no u64, no std::ops::Range, no cfg and no
document import:
  that is what makes the wasm clippy line a real check on it rather
  than one that passes vacuously. Every count and offset is u32 or i64

F107's existing variants are not renamed, reshaped or reordered:
  F109 and T026 are adding to the same enums on their own branches.
  Additive hunks only

Card, CardPreview, PreviewLine, PreviewRun, views.rs, cards.rs,
preview.rs, name_order.rs:
  not touched. The list side is F107's and is done. CardAttachment is
  read by the editor's Note and is not changed

moved_range and the ViewChanged range:
  not touched, and not "improved". Its trap says why a narrower diff is
  the wrong trade

Account::sync_pass and Account::flush_on_exit keep their signatures:
  the changed-note ids are drained by a separate reader, so
  tests/account_sync.rs and the three live files stay as they are

keepclone-document:
  no new operation, no change to an editing rule, no change to Session's
  behaviour, no change to Edit. This unit maps what is there. If
  something genuinely will not map, say so in 40-log.md rather than
  changing the document crate

NoteOperation gains no variant:
  the two attachment operations are the API's, and reach the account
  through attach_picture / remove_attachment. Putting them on
  NoteOperation is what attachments.rs's module doc refuses

application/notes.rs, tests/application.rs:
  touched only for the sentences the fix makes untrue (P1.6). No
  behaviour of F107's list commands changes, and CreateNote still
  creates and closes

edit_note's write path:
  T024's. Do not add a debounce, a delta write or a write-behind here,
  however obvious it looks while reading it

compact_idle_notes:
  keeps skipping open records. A seal and a compaction are not the same
  thing: one exports, the other reopens the document, and the undo-stack
  trap is about the second

the cadence, ADR-0016 and SyncConfig::DEFAULT_CADENCE_MILLIS:
  unchanged. The fix brings an open record's existing due date forward;
  it does not shorten the cadence for anything else

no new dependency:
  and none is needed

roady status commands and the store:
  the executor writes 40-log.md and 50-result.md in the task directory
  and commits neither. Status changes and store commits are the lead's
```

---

## Definition of done

From the worktree root unless the line says otherwise. Every line is
about this change, so it is the executor's baseline that says what it
printed before the first edit.

```sh
cd core && cargo fmt --check                                  # clean
cd core && cargo clippy --all-targets -- -D warnings          # clean
cd core && cargo test                                         # all green
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                          # clean
cd core && cargo test -p keepclone-core --test application_editor
cd core && cargo test -p keepclone-core --test application    # 38+ green
cd core && cargo test -p keepclone-core --test attachments    # green
cairn arch check                                              # no error
```

Mechanical lines, each printing what it is specified to print:

```sh
# the vocabulary stays plain data (the filter drops doc comments, which
# is what F107's version of this line needed)
cd core && grep -n "usize\|u64\|std::ops::Range\|cfg(" \
    crates/keepclone-core/src/application/messages.rs \
    | grep -v "^[0-9]*: *//"                                  # nothing

# the Image port is gone from the core and from every test. No comment
# filter: `ImageUnreadable` does not match `\bImage\b`, so the line can
# be strict, and a doc comment still naming a port is a doc to fix
cd core && grep -rn "\bImage\b\|\bPictureSize\b" crates bindings \
    --include=*.rs                                            # nothing

# the sentence the old behaviour left behind
cd core && grep -rn "open is pushed by no pass" crates doc     # nothing

# ADR-0038 names four ports
grep -c "SecureStore, Clock, Http, Lifecycle, Image" \
    doc/adr/0038-one-rust-core-and-a-shell-per-platform.md    # 0

# the new files are in the slice registry
cd core && grep -n "application/editor.rs\|application_editor" \
    doc/slices/application/application.md                     # 2+ lines

# nothing outside this unit's reach moved
git diff --name-only main... -- core/bindings frontend mobile  # nothing
git diff --name-only main... -- core/Cargo.toml Cargo.lock \
    core/rust-toolchain.toml                                  # nothing
```

By hand, against a running stack, and **not** part of the mechanical
gate (`doc/toolbox.md` treats a live run as a check belonging to no test
task; the harness worktree has no stack):

```sh
cd core && KEEPCLONE_SERVER_URL=<url> \
    cargo test -p keepclone-core --test live_convergence \
    --test live_attachments -- --ignored
```

The executor states in `50-result.md` that these were written and
compiled and were not run, and says which command runs them.

---

## Risks

```yaml
R1  a pass over an open note is now routine, and a record that owes a
    cut seals a cutting checkpoint, which rewrites the stored document.
    Shows as: the undo/anchor claims of P1.4 failing, or — if the undo
    stack ever did get put over a cut document — a process abort rather
    than a test failure. Watch for a test binary exiting without a
    failure report

R2  a projection runs on every pass, and a pass now seals more often.
    Nothing here makes the projection cost worse, but a slower pass is
    what T027 is about; do not conflate the two if the suite gets slower

R3  the three branches adding to messages.rs and dispatch will conflict
    at merge. Mitigated by the file split above; whichever task is
    accepted later rebases

R4  the editor's Note repeats five facts the Card already carries
    (title, colour, pinned, labels, attachments). Two answers for one
    note is a thing to keep an eye on rather than a defect: they are
    read by different screens and cut differently — a card's preview is
    bounded, an editor's lines are not

R5  a shell that never sends CloseNote keeps a session, its undo stack
    and its anchors alive for the process's life, and the note is
    sealed by every pass forever. There is no reaper, as there is none
    for a view. Say so on the page
```

---

## How this task is worked

```yaml
where:
  an isolated harness worktree that is NOT beside the store. Every
  roady read there needs `--roadmap {keepclone}/roadmap`
  (`roady task path F108 --roadmap …`). The executor runs no
  status-writing roady command — no `task ready`, `task review`,
  `task accept`, `task place` — and commits nothing in the store: the
  lead does both from the checkout beside it

branch:
  git switch -c feat/F108-editor-session main

commits:
  one commit on the task branch, `Closes F108` in the footer,
  CLAUDE.md's message format. Never pushed. The message is proposed in
  50-result.md and the maintainer accepts

git:
  if `git reset --soft` or any git command is refused by the permission
  system, stop and report. Do not find another route

phases:
  a phase boundary is a handoff: append to 40-log.md what the next
  executor could not reconstruct from the diff — a dead end, a
  correction, why the plan changed — and the gate's state. F107 took
  three executors for four phases; this unit is smaller and may not
  need three

friction:
  say `friction: none` in chat, or write the report
  (`cairn friction store`) and name its path. One file per activity,
  observation and never a proposal
```
