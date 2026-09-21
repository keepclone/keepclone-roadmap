# Plan

# Open to veto

Defaults this plan took so the executor has none to take. Strike a row
and the rest of the plan follows it.

| # | Default | What striking it means |
| --- | --- | --- |
| V1 | The field is `view: u32`, on `Command::Edit`, `Command::HoldCaret` and the `Note` answer | another name (`since`, `basis`) or a wider number |
| V2 | The view counts only changes that **move an offset**; a mark-only or checked-only change does not advance it | count every change the shell did not make, and the shell reconciles more often for nothing |
| V3 | A position that *opens* (an insert point, a range start) anchors to the text after it; one that *closes* (a range end, a backspace's caret) anchors to the text before it | one rule for both ends, which either deletes text the person never saw or types inside somebody else's word |
| V4 | A delete range straddling a remote insert **keeps the remote text**: the delete is two spans in **one** commit (**D2**) | take the remote text with the delete, which is a deletion the CRDT itself would never produce and which says nothing |
| V5 | An operation indexed by **line or gap** that names a stale view is refused, not rebased (**D1**) | keep the shell's view text in the core to rebase them |
| V6 | The log keeps at most **64** unseen changes per open note; past that the oldest goes and anything naming it is refused | another cap, or a byte budget |
| V7 | One refusal, `Failure::ViewOutOfDate { note_id, view, held }`, for both "the log no longer reaches that view" and "this operation cannot be rebased" | two names, two shell branches |
| V8 | The delta comes from a Loro **subscription** on the live document, not from `LoroDoc::diff` (**Analysis**) | `diff` between frontiers, one extra history walk per import |
| V9 | An **automatic** edit's own commits are logged as unseen, so the same mechanism covers them (**D3**) | only remote imports are logged, and the automatic window stays open |
| V10 | `Undo`, `Redo` and every list command keep their shape: they name no offset | — |
| V11 | Nothing is done for the *content* divergence a marker-only return leaves in the field (**Risks R3**) | a separate task |

---

# Analysis

## What happens today

```text
core/crates/keepclone-core/src/application/messages.rs:118   Command::Edit { note_id, operation }
core/crates/keepclone-core/src/application/messages.rs:323   Operation, every at/end/line/gap a u32
core/crates/keepclone-core/src/application/editor.rs:106     Application::edit -> editing_of -> account.edit_note
core/crates/keepclone-core/src/account/notes.rs:325          edit_note: operation.run(session), then engine.write_note
core/crates/keepclone-core/src/account/notes.rs:370          refresh_open_notes: session.import(&arrived) into the LIVE session
core/crates/keepclone-document/src/session.rs:453            Session::import
core/crates/keepclone-document/src/loro/document.rs:554      LoroDocument::import -> doc.import(bytes)
```

An offset indexes the live document at the instant the command is
dispatched. Nothing records what an import moved, so an offset computed
against an older text is applied to a newer one.

**The import goes into the session's own live document** (`notes.rs:390`),
which is what makes a delta from that import the right thing to
transform through. The seal is the separate document (`Sealer::seal_as`,
application-api.md, "A seal never touches the live session") and is not
involved.

## What Loro hands over (pinned `loro = "=1.16.0"`)

Read, and then probed with a throwaway test in `keepclone-document`
(built debug, not committed):

```text
loro-1.16.0/src/lib.rs:1056   subscribe_root — "events are emitted after a
                              transaction is committed … doc.import(data) is called"
loro-1.16.0/src/event.rs:60   Diff::Text(Vec<TextDelta>)
loro-internal-1.16.0/src/handler.rs:442
                              TextDelta = Retain{retain, attributes}
                                        | Insert{insert: String, attributes}
                                        | Delete{delete}
loro-internal-1.16.0/src/event.rs:330-337
                              "When wasm is enabled it should use utf16 indexes.
                               When wasm is disabled it should use unicode indexes."
loro-1.16.0/Cargo.toml:37-40  features = counter (default), jsonpath, logging —
                              the crate exposes no `wasm` feature, so loro-internal's
                              is off in every build here, native and wasm32 target alike
loro-1.16.0/src/lib.rs:1496   LoroDoc::diff(a: &Frontiers, b: &Frontiers) -> DiffBatch
loro-1.16.0/src/lib.rs:159    fork_at(&Frontiers) -> LoroDoc
loro-1.16.0/src/lib.rs:2813   LoroText::get_cursor(pos, side) — over the CURRENT state
loro-1.16.0/src/lib.rs:1232   get_cursor_pos(&Cursor) -> PosQueryResult
```

Probe output, verbatim (a body of `"𝄞Oat milk"` on one device; the other
inserts `"oat "` after the astral character, deletes two characters, and
edits the title — one update):

```text
IMPORT EVENT:
  Root("body" Text) Import origin="" [Retain { retain: 1 }, Insert { insert: "oat " },
                                      Retain { retain: 4 }, Delete { delete: 2 }]
  Root("title" Text) Import origin="" [Insert { insert: "! " }]
body="𝄞oat Oat lk" unicode=11 utf16=12 utf8=14
REPLAYED IMPORT EVENTS: []
TWO IMPORTS: [ … Insert "A" … , … Insert "B" … ]        # one event per import
LOCAL-THEN-IMPORT: [ … Local origin="" Insert "Z" … ,
                     … Import origin="" Insert "Y" … ]  # apply order, exactly
```

Four things this settles:

1. **The delta is handed over, per import, as retain/insert/delete**, one
   `ContainerDiff` per root — `body` and `title` separately, in one event.
2. **The unit is Unicode scalar values.** `Retain { retain: 1 }` stands
   for the astral character that is 1 scalar and 2 UTF-16 units. That is
   the unit `Operation` already counts in, so nothing converts.
3. **It is delivered synchronously inside `doc.import()`** — the probe
   read its sink immediately after the call and the entry was there.
4. **A replayed import fires nothing**, and a local commit fires an event
   whose `triggered_by` is `Local` (with `origin` readable, e.g.
   `"outside-undo"`). So what the shell did not see is distinguishable
   from what it did, per commit, in apply order.

## The alternative that needs no delta bookkeeping, and why it is rejected

*An `Edit` names a Loro version and the core maps the offset from that
version to now with the cursor machinery.*

`LoroText::get_cursor(pos, side)` reads the **current** state
(lib.rs:2813); there is no "cursor at frontiers F" constructor. To mint
one at a past version the core must materialise that version —
`fork_at(&Frontiers)` (lib.rs:159) or `checkout` (lib.rs:359) — i.e. a
document fork or a state rebuild **per keystroke**, against a keystroke
cost the project measures (`doc/toolbox.md`, `fvm flutter test
tool/measure`). Two further holes: a cursor cannot be minted at a
position whose character the remote delete removed, which is exactly the
case the refusal exists for; and a cursor carries no rule for a *range*
— a delete's two ends need opposite stickiness (V3), which one anchor
cannot express. Rejected.

`LoroDoc::diff(a, b)` (lib.rs:1496) is the second way to the same delta
and the probe shows it returns the identical `Diff::Text`. Rejected as
the mechanism (V8) because the subscription hands over what Loro already
computed to update its own state, while `diff` walks the history again
and builds the history cache a checkout needs. Kept as the fallback if
the subscription proves awkward to hold.

## What the shell holds, and why the transform is Jupiter's

`open_note_editor.dart` on `F113`: `_shown` is the text the shell
accepted, operations are sent in order and never awaited
(`_sendEdit`, l. 315), the field is written back only in `_show`
(l. 463). So

```text
the shell's view = the note it last drew  +  every operation it has sent since
```

and the core's document is that **plus** the changes the shell has not
seen, which landed *interleaved* with those operations. That is exactly
the server side of Jupiter: transform the arriving operation through the
unseen changes, and transform each unseen change against the operation
as it passes, so the log stays in the document's own coordinates.

Every operation the keystroke path emits is indexed by a text offset —
`insertText`, `deleteText`, `backspace`, `deleteForward`, `splitLine`,
`titleInsert`, `titleDelete`, `caretMoved`
(`mobile/lib/notes/editor/input/body_operations.dart:63-78`,
`title_operations.dart:20-22`). **No line-indexed operation is ever sent
fire-and-forget**; the line ones come from buttons, which are awaited and
followed by a `refresh()`. That is what makes D1 cheap.

---

# Decisions for the maintainer

## D1 — what a stale *line-indexed* operation does

**The person's side.** They tick a checkbox, press the heading button or
drag a line in the half-second after another device's edit landed and
before the field has been written back. The line numbers they are
pointing at are the old ones.

Keep's own behaviour is **unverifiable**: Keep gives no per-operation
answer to look at, and its checklist rows are not addressed by index on
any surface a user can see.

```text
SD  a tick in the window

 field   1 milk        core   1 oat          (remote inserted a line)
         2 oats               2 milk
 tap box on line 2 ─────────▶ SetChecked{line: 1}  → ticks "milk"… or "oats"?
```

| | Option | Pro | Con |
| --- | --- | --- | --- |
| a | **Refuse** with `ViewOutOfDate`; the shell reconciles and the person taps again | honest, tiny, no new state; no keystroke can ever hit it (only buttons are line-indexed) | one lost tap in a rare window |
| b | Rebase the line index too, by keeping the shell's view text in the core | every operation lands | a second copy of the text that can drift silently; a delete delta carries no text, so the pre-image must be captured too |
| c | Apply it as-is (today) | no work | the wrong line is ticked, silently — the anomaly this task exists to remove |

**Recommendation: (a).** It cannot cost a keystroke, and (b) buys the
rare tap at the price of a second source of truth that fails quietly.

## D2 — a delete range straddling a remote insert

**The person's side.** They select a phrase and delete it. While the
selection was open, the other device typed inside it.

Keep's behaviour: **unverifiable** (no observable per-operation rule).

```text
SD  field "buy oat milk"   select "oat" (4..7), press delete
    core  "buy oaXXXt milk"   the other device typed XXX inside the selection
```

| | Option | Pro | Con |
| --- | --- | --- | --- |
| a | Delete `4..10`: the remote text goes too | one range, no new document call | **deletes text the person never saw, silently** — and it is a deletion the CRDT itself would never produce: a concurrent delete removes the character identities it was generated over, and `XXX` is not among them |
| b | Delete `9..10` then `4..6`, keeping `XXX` | what a true concurrent delete does; nothing unseen is lost | one more document helper, and a delete that joins lines has to keep its line-attribute rule per span |

**Recommendation: (b)** — and it is the plan's written choice. The reason
(a) was recommended in the first draft was a wrong premise about undo,
checked and dropped:

```yaml
one commit, two deletes:
  Document::delete_text writes into the open transaction and does not
  commit — core/crates/keepclone-document/src/loro/document.rs:381-388;
  the commit is the editor's, in editor::finish — src/editor.rs:90-97.
  The shape already exists: delete_line and delete_checked_items delete
  several ranges through delete_lines/delete_where and then commit once
  — src/editor/checklist.rs:171-184, 262-276, 442.
one undo step:
  the UndoManager records one checkpoint per committed transaction and
  pushes one CounterSpan over it, however many calls produced the ops —
  loro-internal-1.16.0/src/undo.rs:538 (record_checkpoint), :559 (the
  span), :585-591 (the push). Its own merge interval is 0 here and the
  session does the grouping (document.md, "Undo").
the log is unaffected:
  the rebase takes what the operation did from the document's own event
  for that commit, so two spans arrive as one delta
  [Retain, Delete, Retain, Delete]. Nothing in the transform counts
  spans.
```

So (b) costs one `Edit`, one commit, one undo step, one `Edited` and one
log entry — exactly what (a) costs. What it really costs is the helper
and its care: `editor::delete_text` gives the first line's attributes
back when a delete joins lines and unticks items holding unticked rows
(`src/editor/text.rs:256-274`), and that rule has to hold for each span,
which is why the spans are deleted **right to left** — the earlier
offsets stay valid, and each span reads the body as it stands.

**The `Operation` on the wire does not change**: `DeleteText { at, end }`
stays one range, and the several spans are the core's own
`NoteOperation`, behind the facade.

## D3 — the automatic edit is the same defect, and gets the same fix

`core/crates/keepclone-document/src/editor.rs:4` — "Two operations add an
automatic edit as a second commit of its own": a return that continues a
list marker (`editor/lines.rs:109`) and `* ` becoming `• `
(`editor/text.rs:67`). The bullet is length-neutral, so it moves no
offset. **The list continuation is not**: it inserts `"3. "` after the
caret and renumbers the lines below, and the shell's next keystrokes are
computed against a field that does not have it yet — the same anomaly
from a second source. `F113`'s write-back answers it only after the
in-flight operations drain (`_reconcileWhenReady`, l. 381).

Since those commits are separate events on the same subscription, logging
**every change an `Edit` produced after its first one** costs nothing
beyond the rule itself and closes the second source. Recommended, and
taken in this plan (V9).

---

# Implementation Strategy

## The vocabulary, whole

```rust
Command::Edit      { note_id: String, operation: Operation, view: u32 }
Command::HoldCaret { note_id: String, at: u32, view: u32 }
Note               { …, view: u32 }
Failure::ViewOutOfDate { note_id: String, view: u32, held: u32 }
```

Four lines. No new enum, so no third-party stub and nothing for
`core/bindings/flutter/tests/vocabulary_stubs.rs` to catch; a variant on
the existing `Failure` and a field on the existing `Note` cross as they
are (`bindings.md`, "A third-party enum with data is opaque unless an
override says not" — the stub is per *enum*, and `Failure` already has
one). No name is introduced, so nothing can collide
(`bindings.md`, "A type's bare name has to be unique").

**Which answer tells the shell what it now holds: the `Note`.** It is the
only reply that hands over text, so it is the only one that can move the
shell's view. `Edited` does not carry it — the shell never draws from
`Edited` — and `NoteChanged` stays a bare "redraw": a number on an event
would be a second way to learn the same thing, on a path the shell
answers by fetching anyway.

## What `view` counts

**It counts the changes to the open note's text that the shell did not
make**, in the order the core applied them: one per remote import that
moved an offset, one per commit an `Edit` made beyond its first, one per
undo, redo or repair the core wrote on its own. It advances at the moment
such a change is absorbed, never on a mark, a colour or a checked flag
(V2), and never on the shell's own operation. `Note` answers the count as
it stands; an `Edit` names the count the shell last drew.

```text
SD  one keystroke inside the window, and where the number moves

 shell (field "Oat milk")        core session                  unseen log
 ────────────────────────        ───────────────────────       ──────────
 Note ◀─────────────────────────  view: 0                      []
 "Oat milk", view 0

 types "!" at 8
 Edit{view: 0, Insert(8,"!")} ─┐
                               │  pass lands first:
                               │   import "oat " at 0  ──────▶ [#1 retain0 +"oat "]
                               │   view: 1
                               └▶ named 0, log holds #1:
                                    8 ─(#1)─▶ 12   apply
                                    #1 rebased against the insert
                                    drop entries ≤ 0
 Edited ◀──────────────────────   "oat Oat milk!"
 NoteChanged{Remote} ◀─────────
 reconcile: Note ◀─────────────   view: 1
 field "oat Oat milk!", view 1
 next Edit names 1 ────────────▶  log empty, nothing to transform
```

An `Edit` naming the current view with an empty log takes no transform at
all — the keystroke path costs one comparison.

## Where each piece lives

```text
keepclone-document  Document gains two methods, implemented over Loro only:
                      watch_text_changes(&mut self)   installs the subscription
                      take_text_changes(&mut self) -> Vec<TextChange>
                    TextChange { field: TextField::Body | Title,
                                 delta: Vec<TextEdit> }
                    TextEdit   { Retain(u32) | Insert(u32) | Delete(u32) }
                    — lengths, not strings: nothing here needs the text, and a
                      log of note-sized strings is the memory bound (V6) made
                      large for nothing. loro::TextDelta never crosses the
                      trait; the crate's own type does, so a Document that is
                      not Loro can answer it.
keepclone-core      account/notes.rs: open_session watches; take_text_changes
                      (note_id) forwards; refresh_open_notes leaves the sink
                      alone — the facade drains it.
                    application/editor.rs: Editors gains
                      logs: BTreeMap<String, ViewLog>; ViewLog holds
                      view: u32, oldest: u32, entries: VecDeque<TextChange>.
                      The transform is a module of its own beside it.
```

`Editors` is already per-`Application` state and already dropped for a
note by `close_note` (l. 68) and for all by `close_every_editor` (l. 80);
the log goes with it, so `Start` drops it exactly as it drops a session.

## The order of one `Edit`

```text
1  absorb account.take_text_changes(note_id)          # anything unseen since
2  refuse ViewOutOfDate unless oldest <= view <= now  # names a view we hold
3  positionless op? apply untouched
   line/gap op and view < now? refuse ViewOutOfDate   # D1
   offset op? rebase its offsets through entries after `view`
4  account.edit_note(rebased)
5  changes = account.take_text_changes(note_id)
6  rebase every kept entry against changes[0]         # what the op itself did
7  absorb changes[1..]                                # the automatic tail
8  drop entries whose view <= the named view
```

Step 6 takes the operation's own effect from the document rather than
re-deriving it from the `Operation` — the same delta language, and it is
right by construction even where the editor wrote more than the offsets
said. Step 1 is what makes a pass landing between two keystrokes
harmless: the session is one thread, so nothing lands between 1 and 5.

`HoldCaret` runs 1-3 and then takes the anchor. `Note` runs 1 and answers
the view it now holds. `Undo`, `Redo` and the list commands run 1 and then
absorb everything they wrote — they are changes the shell did not predict.

## The transform rules

`at` is the offset the operation carries, in the view; each row is one
test through `Session::dispatch` (`core/crates/keepclone-core/tests/`).

| # | Unseen change | Operation | Lands | The claim the test pins |
| --- | --- | --- | --- | --- |
| 1 | insert of *n* before `at` | insert | `at + n` | text typed after somebody else's insertion keeps its place |
| 2 | insert of *n* after `at` | insert | `at` | an insertion further on moves nothing |
| 3 | insert of *n* **at** `at` | insert | `at + n` | an opening position anchors to the text that followed it, so the typing lands where the person pointed (V3) |
| 4 | insert of *n* **at** `end` | delete `at..end` | `end` unchanged | a closing position anchors backwards: text nobody saw is never deleted (V3) |
| 5 | insert of *n* **at** `caret` | backspace | `caret` unchanged | the backspace takes back the person's own character, not the other device's |
| 6 | insert of *n* strictly inside `at..end` | delete | two spans, one commit: `at..i` and `i+n..end'` | **D2(b)**: the remote text survives a delete drawn around it, and the person's own text on both sides goes |
| 6a | insert of *n* strictly inside `at..end` | delete | one `Edited`, `can_undo` true, one undo takes the whole delete back | a two-span delete is one change and one undo step, not two |
| 6b | two inserts inside `at..end` | delete | three spans, one commit | the rule is the number of remote inserts, not one special case |
| 6c | insert of *n* strictly inside a **title** range | `titleDelete` | two spans, one commit | the title's delete follows the body's rule |
| 6d | insert of *n* strictly inside `at..end`, the range joining two lines | delete | the surviving text keeps the first line's attributes, and no ticked item holds an unticked row | the line-attribute rule of `editor::delete_text` holds per span |
| 7 | delete covering `at` | insert | start of the deleted span | a position whose text is gone falls back to where it was |
| 8 | delete covering part of `at..end` | delete | the surviving remainder | a range half-deleted deletes what is left, and nothing twice |
| 9 | delete covering all of `at..end` | delete | nothing to do, `changed: false` | an operation with nothing left to do is not a refusal |
| 10 | any | `toggleMark`/`clearMarks` range | both ends by rows 3-8 | a mark lands over the characters it was drawn over |
| 10a | insert of *n* strictly inside `at..end` | `toggleMark` | one range, **covering** the remote text | a mark is **not** split the way a delete is: a mark is two anchors and a concurrent insert between them is inside the range, so covering it is what the CRDT does too (`src/loro/body.rs:11-19`). Marking text nobody saw costs nothing back; deleting it cannot be undone by the other device |
| 11 | any | `setHeading`, `setChecked`, `indent`, `outdent`, `drag`, `deleteLine`, `joinWithPrevious` | refused (**D1**) | a line index the core cannot rebase is a named refusal, not a wrong line |
| 12 | title insert/delete | `titleInsert`/`titleDelete` | by rows 1-9, over the title's own delta | the title has its own log and never borrows the body's |
| 13 | insert at 0 | insert at 0 | `n` | the head of the text is not a special case |
| 14 | insert at the end | insert at the end | end of the text | the tail of the text is not a special case |
| 15 | three unseen changes queued | insert | through all three, in order | several passes in one window compose |
| 16 | one unseen change, two operations named against the same view | both | each through the same entry, the second also through the first's effect | the shell's own in-flight operations are not double-counted (Jupiter's other half) |
| 17 | none, view == now | any | untouched | the ordinary keystroke takes no transform |
| 18 | log pruned past `view` | any | `ViewOutOfDate { view, held }` | a permanent refusal with a name, and nothing written |
| 19 | `view` newer than the core's | any | `ViewOutOfDate` | a number the core never issued is refused, not guessed |
| 20 | insert before a held caret's `at` | `HoldCaret` | anchor taken at the rebased offset | the anchor is placed where the person's caret was, not where the older number pointed |
| 21 | any | `caretMoved`, `showCheckboxes`, `uncheckAll`, `appendItem`, `deleteCheckedItems`, `hideCheckboxes`, `attachPicture`, `removeAttachment` | applied whatever the view | an operation that names no position never refuses |
| 22 | an automatic list continuation, then a keystroke naming the older view | insert | past the marker the core wrote | **D3**: the second source of the anomaly is closed by the same mechanism |
| 23 | 65 unseen changes (cap 64, V6) | an operation naming the oldest | `ViewOutOfDate`, `held` naming what is kept | the memory bound is real and says so rather than rebasing from a log it dropped |

Offsets are validated **after** the transform, against the document, so
`OffsetOutOfRange` keeps its present meaning (a shell whose UTF-16
mapping is wrong) and a rebased offset can no longer be out of range for
a reason that is not the shell's fault.

**Does the tie-break agree with where the CRDT would put it?** The
question does not arise, and saying so is the point: the shell's
operation is not concurrent with the import in Loro's sense. The import
was applied first, the operation is applied after it, and Loro's own
interleaving rule never sees the two. The tie-break is therefore ours to
choose, and V3 chooses the one the session already uses for a caret —
`note_anchor` mints a cursor with `Side::Middle`
(`core/crates/keepclone-document/src/loro/document.rs:448`), which keeps
the caret with the character that followed it. One rule, two places.

**The refusal is permanent, and that is a design point.** Retrying the
same operation cannot succeed: the view it names is gone and no wait
brings it back. So `ViewOutOfDate` is documented as a state with exactly
one answer — read the note again and recompute — and the shell's
`_afterRefusal` is where that is pinned on its side. This is what
`application-api.md` gains, beside "Offsets are Unicode scalar values":

> **An offset is counted in the view the operation names.** Every `at`,
> `end` and `caret` indexes the text the shell last drew, not the
> document as it stands, and the core rebases it through what has landed
> since. `Note` answers the view it hands over, an `Edit` and a
> `HoldCaret` name the view they were computed against, and one naming a
> view the core no longer holds — or one indexed by a line, which cannot
> be rebased — is `ViewOutOfDate`, with nothing written. There is no
> retry: the shell reads the note again.

## The shell's half

* `_sendEdit` and `_holdCaret` name `_view`, a field beside `_shown`.
* `_show` adopts `note.view` in the same statement that takes `_shown`
  (l. 479) — and `refresh()` (l. 647) does **not**, because it writes no
  text.
* `ViewOutOfDate` maps to `ReconcileReason.refused` in `_afterRefusal`
  (l. 533), which is already the reconcile the criterion asks for.
* `mobile/doc/architecture/editor.md` loses "An operation sent in that
  window carries an offset that has moved" (its trap block and the SD)
  and gains one line where the reconcile is described: an operation names
  the view it was computed against, and the core rebases it.

---

# Files to Modify

**This is the `F110` serial set. It lands alone** (`bindings.md`,
"`api.rs` and the two generated halves are a serial merge point"), on a
branch cut after `F113` is on `main`.

| File | Why |
| --- | --- |
| `core/crates/keepclone-document/src/document.rs` | `TextChange`, `TextField`, `TextEdit`; two methods on the `Document` trait, documented as what they expect and answer |
| `core/crates/keepclone-document/src/loro/document.rs` | the subscription and its sink; the handle held in `LoroDocument`, renewed where the document is rebuilt (`compact_to`, `reopened_as_self`) |
| `core/crates/keepclone-document/src/session.rs` | `Session` forwards the two methods; no rule of its own |
| `core/crates/keepclone-document/src/editor/text.rs` | **D2(b)**: a delete over several spans, right to left, in one commit, each span keeping `delete_text`'s line-attribute rule; `title_delete` the same |
| `core/crates/keepclone-core/src/account/notes.rs` (`NoteOperation`, l. 35) | the internal delete carries spans rather than one range — behind the facade; the wire's `Operation::DeleteText` is unchanged |
| `core/crates/keepclone-core/src/account/notes.rs` | `open_session` watches; `take_text_changes(note_id)` |
| `core/crates/keepclone-core/src/application/messages.rs` | `view` on `Edit` and `HoldCaret`, `view` on `Note`, `Failure::ViewOutOfDate` |
| `core/crates/keepclone-core/src/application/editor.rs` | the log on `Editors`, the order above, `note_of` carrying the view, the refusal |
| `core/crates/keepclone-core/src/application/view_log.rs` *(new)* | the log and the transform, with its own unit tests |
| `core/crates/keepclone-core/src/application.rs` | `Command::Edit`'s arm (l. 348) and `HoldCaret`'s pass the new field |
| `core/crates/keepclone-core/fixtures/golden-path.json` | `"view": 0` on each `edit` step; `"view": 0` in the `noteRead` note |
| `core/crates/keepclone-core/tests/golden_path.rs` | replays it; no edit expected beyond what the fixture says |
| `core/crates/keepclone-core/tests/` | the rows of the table above |
| `core/bindings/flutter/src/frb_generated.rs` | regenerated |
| `mobile/packages/keepclone_core/lib/src/rust/**` | regenerated (`messages.freezed.dart` included) |
| `mobile/test/support/golden_path.dart` | the decoder builds `Command.edit(… view:)` and `Note(… view:)` |
| `mobile/test/support/fake_core_client.dart` | only if the decoder's shape reaches it; it is the shared seam and is named here so nobody copies a second one |
| `mobile/lib/core/core_editor.dart` | `edit` and `holdCaret` take the view; the doc comment says what it indexes |
| `mobile/lib/notes/editor/open_note_editor.dart` | `_view`, the send sites, `_show` adopting it, the refusal |
| `mobile/test/notes/editor/**` | every call site the analyzer names (`bindings.md`, "A field renamed in Rust is a Dart analyzer error at every call site") |
| `mobile/doc/architecture/editor.md` | the window trap goes; the reconcile section gains the new rule |
| `core/doc/architecture/application-api.md` | "Offsets are Unicode scalar values" says what an offset indexes now: the view the operation names |

Not touched, and checked: **`core/bindings/flutter/src/api.rs`** — a new
message costs zero lines there (`bindings.md`, the serial-merge-point
trap), and `Command`/`Reply` cross whole. **`core/bindings/wasm/src/lib.rs`**
— it carries the crypto and storage surface only and names no
`Command`, `Reply` or `Edit` (`grep` over its 198 lines).
**`core/bindings/flutter/src/third_party/keepclone_core/application/messages.rs`**
and **`core/bindings/flutter/tests/vocabulary_stubs.rs`** — no enum is
added; if the maintainer strikes V7 into a *new* enum, both join the list.

---

# Task Checklist

1. `TextChange`/`TextField`/`TextEdit` and the two `Document` methods;
   the Loro subscription behind them, with a test in
   `keepclone-document` that an import, a local commit and an automatic
   second commit each report what the probe above showed.
2. `Account::take_text_changes`, and `open_session` watching.
3. `view_log.rs`: absorb, rebase an operation, rebase an entry, prune,
   the cap. Unit tests for the table's rows that need no session.
4. The vocabulary: the two command fields, the `Note` field, the
   refusal. `cargo test` red everywhere it should be.
5. `application/editor.rs`: the order above, `note_of`, the refusal, and
   `HoldCaret`.
6. The session tests, one per row of the table.
7. The fixture and `golden_path.rs`.
8. Regenerate both halves; the collision line; `.fvmrc` untouched.
9. The Dart seam, the editor, its tests, the two docs.
10. The done gate, top to bottom.

---

# Boundaries

* **Do not touch the seal.** `Sealer::seal_as` and everything under
  `keepclone-sync` stay as they are; this task reads a delta the live
  session already received and adds no export, no cadence and no pass
  behaviour (application-api.md, "Every pass seals the note an editor
  holds open").
* **Do not change undo.** No new `end_undo_group`, no grouping rule, no
  origin, and no `set_merge_interval`. The armed automatic edit, the
  typing step and the pending toggle in
  `keepclone-document/src/session.rs` keep their current behaviour.
  D2(b)'s several spans go in **one** commit, which is what keeps this
  boundary and the decision compatible: an undo step is a commit
  (`loro-internal/src/undo.rs:538`), not a call.
* **Do not change what an offset is.** Unicode scalar values, the shell
  converting from UTF-16, unchanged; only *which text it counts in* is
  stated anew.
* **Do not widen the vocabulary beyond the four lines above.** No view on
  `Undo`, `Redo`, `Note`'s *command*, or any list command; no second
  refusal; no new enum.
* **`loro::TextDelta` must not appear outside `src/loro/`.** The crate's
  own type crosses the `Document` trait
  (`core/CLAUDE.md`, the dependency direction; `document.md`).
* **Do not touch `F113`'s three rules**: no keystroke awaits the core,
  nothing is written into a field while a composition is open, the caret
  is held before an import can land. `_reconcileWhenReady`'s gate,
  `_generation`, `_inFlight` and `_MineToo` are not this task's.
* **Do not edit `frontend/`.** It is a read-only reference and its
  editor is not on this wire.
* **No back-compat.** Nothing has shipped: the old `Edit` shape is
  replaced, not accepted alongside, and no document or comment says what
  it used to be.

---

# Definition of done

Every line is a row in `doc/toolbox.md` and was run at `be482b7` while
this plan was written, so a failure is the change's.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
  cargo ndk -t x86_64 clippy -p keepclone-flutter -- -D warnings
cd core && ANDROID_NDK_HOME=~/Android/Sdk/ndk/28.2.13676358 \
  cargo ndk -t arm64-v8a -t x86_64 \
    -o ../mobile/android/app/src/main/jniLibs \
    build --release -p keepclone-flutter
cd core && cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter mobile/packages \
     | grep -v '^??' | wc -l          # 0: regenerating moves nothing
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate 2>&1 \
  | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                      # prints nothing
cd mobile/packages/keepclone_core && fvm flutter test
cd mobile && fvm flutter analyze      # no issues
cd mobile && fvm flutter test
cd core && cargo build --release -p keepclone-flutter
cd core && cargo build --release -p keepclone-flutter --examples
cd mobile && KEEPCLONE_CORE_LIB=../core/target/release/libkeepclone_flutter.so \
  fvm flutter test tool/measure       # the whole slice: enrol, a note, two
                                      # hundred keystrokes, a pass, the other
                                      # device's edit landing in the open note
```

`KEEPCLONE_SERVER_URL` defaults to `http://localhost:8080` — the
machine-wide stack — and `KEEPCLONE_SECOND_DEVICE` to
`../core/target/release/examples/second_device`, which the line above
builds (`mobile/tool/measure/support/measure.dart`). Quote no number
from a debug library.

And the claims no command states:

```sh
grep -rn "ViewOutOfDate" core/crates/keepclone-core/src mobile/lib | wc -l   # > 0 on both sides
grep -rn "offset that has moved" mobile/doc/architecture/editor.md           # nothing
grep -rn "TextDelta" core/crates/keepclone-document/src --include=*.rs \
  | grep -v "src/loro/"                                                      # nothing
```

**The stack is machine-wide and shared: it is not restarted, rebuilt or
wiped** for `tool/measure`, and neither is the emulator. `tool/measure`'s
whole slice needs the running backend and `second_device`; the version
check alone needs only the debug library.

By hand, on the device, `F113`'s check 4: two devices on one note, type
into one while the other's edit lands, and read back where both texts
landed.

---

# Risks

* **R1 — the log is rebased against the wrong thing.** Step 6 takes the
  operation's own effect from the document's first reported change. An
  operation that writes in two commits without being `automatic` would
  put its second commit in the log as unseen and rebase nothing against
  it. What would show it: row 16 and row 22, and the
  `keepclone-document` test of step 1, which is where the commit
  boundaries are asserted rather than assumed.
* **R2 — the subscription outlives or misses a document.** `compact_to`
  replaces the document in place (`loro/document.rs:538`). A renewed
  subscription that is dropped leaves an open note reporting nothing,
  and the transform silently stops. What would show it: a session test
  that compacts an open note and then types against an older view.
  Compaction skips records held open today, which is why this is a risk
  and not a defect — the executor must keep it that way.
* **R3 — the other divergence, named and not fixed.** A return on a line
  holding only a marker deletes the marker and inserts no line
  (`editor/lines.rs`, `marker.is_whole`). The field then holds text the
  core does not, which no offset transform can repair; `automatic` is
  true, so the shell reconciles. This plan does not close it (V11) and
  does not pretend to: it is a content divergence, not a moved offset.
* **R4 — the keystroke cost.** The fast path is one comparison, but the
  subscription makes Loro compute a diff on every local commit as well.
  `fvm flutter test tool/measure` over the release library is what says
  whether that is visible; the number is quoted from the release build
  only.
* **R5 — the regeneration.** `messages.freezed.dart` is over 400 KB and
  conflicts nobody can merge by reading. The mitigation is the one the
  trap names: this lands alone, after `F113`.
