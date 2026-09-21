# Land an edit where it was typed when the field is older than the core

# Abstract

An editor operation carries an offset counted in the text the shell is
showing; when a remote edit has reached the core and not yet the field,
the core applies that offset to newer text and the character lands
shifted by whatever the other device inserted before it.

# Context

`F113`'s field never waits for the core (its plan, D1): operations are
sent in order and the field is written back only after an automatic
edit, a refusal or `NoteChanged { Remote }`. Between the remote edit
reaching the core and the write-back, the field is older than the
document. `application-api.md` says an offset indexes the live document,
and nothing rebases one. `F113`'s review reproduced it against the fake:

```text
SD  the window
 core:   "oat Oat milk"      the remote "oat " is merged
 field:  "Oat milk|"         not yet written back
 key "!" -> InsertText(at: 8) -> core: "oat Oat !milk"
                                 wanted: "oat Oat milk!"
```

The window is one round trip ordinarily and **a whole composition**
while a composing region is open, because `F113` (D2) holds the
write-back until it collapses — a Gboard word, a CJK phrase. A remote
edit can open it once per sync pass. Nothing is lost; text is misplaced,
which is an anomaly Keep does not show. A shell cannot fix it: it does
not know what the remote edit changed. A worker-hosted core (`F099`) has
the same window, so the fix is the core's and is made once.

Preparation settled the mechanism. Loro hands the session what an import
changed, as a retain/insert/delete delta per root, counted in Unicode
scalar values and delivered inside `doc.import()` — the unit the
operations already speak. So the session logs the text changes the shell
did not make, an operation names the view it was computed against, and
the core transforms its offsets through the log before applying it and
transforms the log against the operation as it passes.

A remote import is not the only source: a return that continues a list
marker writes a marker and renumbers below it in a commit of its own,
which makes the field older than the core the same way. The same log
covers it.

This crosses `F110`'s serial files: a number on `Edit`, on `HoldCaret`
and on the `Note` answer, a refusal beside them, both generated halves,
the golden-path fixture and the fake. It runs alone, before `F114` is
executed and before another screen unit needs a message.

# Goal

A character typed while the field is older than the core lands where the
person typed it, on both shells, and `mobile/`'s editor carries no trap
about the window.

# Acceptance Criteria

- An operation computed against an older view is applied at the position
  it meant: an insert, a delete range and a range straddling a remote
  insertion, a mark and a heading, the title, offsets at both ends, and
  several remote edits queued — each a test through `Session::dispatch`.
- An operation that names a view the core no longer holds is a refusal
  with a name, and so is one the core cannot rebase — a line- or
  gap-indexed operation against a view that has moved. The shell's
  answer to both is a reconcile; pinned on both sides.
- Undo, anchors, fork detection and the seal on every pass are unchanged;
  `cargo test` and the live tests stay green.
- The vocabulary change is one field on `Edit`, one on `HoldCaret` —
  an anchor is taken against the older view too — one on the `Note`
  answer and one refusal; no new enum. Regenerating moves nothing
  afterwards; the golden-path fixture and `FakeCoreClient` say what the
  core says.
- `mobile/lib/notes/editor/` sends the view it computed against;
  `mobile/doc/architecture/editor.md` loses the trap about the window;
  `F113`'s by-hand check 4 reads back where both texts landed.
- `application-api.md` says what an offset indexes now.

# Evidence

- `F113`'s review, recorded in its `40-log.md` ("After the review") and
  the trap on `mobile/doc/architecture/editor.md`
- `F113`'s `30-plan.md`, D1 and D2
- `core/doc/architecture/application-api.md`, "The editor session"
- the pinned Loro read in `30-plan.md`: `loro-1.16.0/src/event.rs:60`,
  `loro-internal-1.16.0/src/handler.rs:442` and `src/event.rs:330-337`,
  with the probe output that shows the unit and the delivery
