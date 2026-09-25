# Stop an editor re-reading its note without end on any refusal a read cannot cure

# Abstract

When the editor's own read of its note is refused, it asks for the
note again, straight away, and keeps asking for as long as the answer
is a refusal. `B119` stops that for a note deleted for good. Every
other refusal that a second read cannot answer — the core failing
internally, the account signed out under the open editor — still
loops without a bound, keeping the core's thread and the Dart isolate
at full CPU while the screen is open and saying nothing.

# Context

Found during `B119`'s preparation and execution, 2026-09-25 (its
result's "unbounded_reread_on_other_refusals"; raised at preparation
and deliberately not folded in).

## The loop, at f39b230

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  866-878 _afterRefusal: NoteNotOpen -> notOpen, ViewOutOfDate ->
    refused, `_ => ReconcileReason.refused`; then _reconcileWhenReady
  ~600-640 _reconcileNow: the read `_core.note(noteId)` throws
    CoreRefused -> _afterRefusal (633); the finally asks
    _reconcileWhenReady again
on fix/B119-an-editor-on-a-purged-note-spins (B119, in review):
  907-929 _afterRefusal: NoSuchNote naming this note -> _goneForGood;
    everything else as above, the `_ =>` arm unchanged
```

`ViewOutOfDate`'s comment says why it cannot loop — the read hands
over the view the next operation names. That reasoning holds for
refusals of an *edit*; for a refusal of the *read* itself nothing
changes between one ask and the next.

## Which refusals

```yaml
Failure.internal: a storage or decode fault in the core; a re-read
  meets the same fault until something outside the editor changes
SignedOut: the account closed under the editor; no read will answer
  until the person signs in, and the list is not under the editor
anything the core adds later: the arm is a catch-all, so a new
  Failure lands here by default
```

## Why before F117

`B119`'s probe measured the NoSuchNote case: 500 refusals gave 501
reads in one pump, and a refusal forever pinned `flutter_tester` at
100% CPU. The same arm on a phone is the actor thread and the isolate
spinning — a limit the shipped app would have, which the project
treats as a bug in the transition rather than a follow-up.

## Open questions

- Bound, backoff, or stop: stop on the first refused read and show the
  editor's trouble state (`_trouble`, as `_afterFailure` does for a
  non-refusal), retrying only on the next `NoteChanged`; or retry with
  a backoff and a cap. Stopping is the smallest and matches `B119`.
- What the person sees for SignedOut: the account screens already
  react to the sign-out; whether the editor closes, as `B119`'s does,
  or locks.

# Goal

No refusal of the editor's read makes it ask again without a bound;
after a refusal a read cannot cure, the editor stops asking, and the
person is not left at a screen that silently refuses typing.

# Acceptance Criteria

- A widget test over the fake core refuses the reconcile's read with
  `Failure.internal` forever and asserts a bounded count of `Note`
  reads (failing on the count, not by hanging), as `B119`'s test does
  for NoSuchNote; the same for SignedOut.
- The editor then shows what the chosen answer says (trouble state,
  or closed with a sentence), tested.
- A refusal of an *edit* that a read does answer (NoteNotOpen,
  ViewOutOfDate) still reconciles as today.
- `mobile/doc/architecture/editor.md` says which refusals end the
  reconcile and why.
- The mobile gate is clean.

# Evidence

- Source: `B119`'s preparation and execution, 2026-09-25 (its
  `50-result.md`, Findings to file).
- `mobile/lib/notes/editor/open_note_editor.dart:600-640, 856-878`
  (at f39b230)
- `fix/B119-an-editor-on-a-purged-note-spins`,
  `open_note_editor.dart:907-929`
- `B119`'s `10-description.md`: 500 refusals, 501 reads; 100% CPU
