# Say it when the core refuses to store what was typed, instead of showing text the note does not hold

# Abstract

When the core cannot store an act on an open note, it answers
`Failure::Internal`, and the open session **keeps** what the act did:
`Account::edit_note` runs the operation on the session and only then
writes the row, so a refused write leaves the session ahead of the row.
The editor treats the refusal as any refused act: it reads the note
again, and the read — which answers the session — shows the text the
row lacks, so the field keeps it and nothing is said. Closing the note
drops the session and the text with it. When the cause is sticky, every
act after it is refused the same way and lost the same way.

After this task an act the core would not store locks the editor in
place, as a read no retry cures (`B133`) and a core that does not answer
(`B142`) already do: nothing more is sent, the fields keep what they
show so it can be copied out, and the screen says the note could not be
saved and that what was typed last was not kept.

# Context

## The path, at 8c044ab8

```yaml
core, where the refusal comes from:
  core/crates/keepclone-core/src/account/notes.rs:
    390-414  edit_note: run_on_session (the session takes the
             operation), then engine.write_note; an Err leaves the
             session holding it
    297-302  note: an open note is read from its session, not its row
    344-348  close_note: the session is dropped before the row is
             sealed; what only the session held is gone
  core/crates/keepclone-sync/src/engine.rs:
    1193-1233 merge_edit: `imported.pending` -> DocumentError::Refused
             (B050), the transaction rolled back
  core/crates/keepclone-core/src/application.rs:
    783-797  refusal: anything not a list state -> Failure::Internal
             (a storage fault - a full disk - the B050 refusal, a record
             that will not decode)
mobile/lib/notes/editor/open_note_editor.dart:
  650-665   _sendEdit: a refusal -> _actRefused, _afterFailure
  1070-1098 _afterFailure -> _afterRefusal: any failure but
            NoSuchNote(this) -> one read (ReconcileReason.refused)
  810-857   _reconcileNow -> _show: the read answers the session's
            text, so the field keeps what the row lacks; no lock
  1681-1706 _operation, 1756-1794 _picture, 1811-1831 _rewind,
  1838-1852 _changed: every other act ends in _afterRefusal too
```

## When it is reached

- **A storage fault on the write** (a full disk, a database that will
  not write): the most reachable path. Transient or not, the shell
  cannot tell: `Internal` carries a message a shell must not branch on
  (`core/doc/architecture/application-api.md`, "Failure names the
  states a list can actually meet").
- **`B050`'s refusal**: a local edit whose import would wait on history
  the row lacks. The one known path is `B157` (a pre-reset session left
  open after a failed refresh); it is sticky until the session is
  dropped.
- A record that will not decode, or any other defect under `Internal`.

Rare, but when it happens everything typed from that moment is lost at
close, in a field that looks kept.

## The reference

Keep's local write does not fail, and Keep never shows text it has not
kept. The old client logged a failed local write at severe and said
nothing (`frontend/lib/notes/domain/editor_session.dart`). The bar is
therefore: no silent divergence between the field and the note.

## Neighbours: every refusal an act can meet, and who owns it

| Refusal of an act | Owner |
|---|---|
| `NoSuchNote` naming this note | `B119` (closes) |
| `NoteInTrash` | the trash lock (read, then locked) |
| `NoteNotOpen`, `ViewOutOfDate` of typed text | `B152` (resend, or say and offer Copy) |
| `ViewOutOfDate` of a line-indexed act | unchanged (read); `T044` |
| `OffsetOutOfRange`, `NoSuchLine`, `NoSuchGap` | unchanged (read) |
| the three picture refusals that wrote nothing | unchanged (answered) |
| `NoAccount`, `AccountNotOpen`, `SignedOut` | `B133` (read, then locked) |
| a failure that is not a refusal | `B142` (locked) |
| **`Internal`, and any other refusal** | **this task** |

`30-plan.md` draws the whole table (what the field shows, what is said,
whether it locks).

## Decided (defaults open to veto, listed in `30-plan.md`)

- It locks, as `B133` and `B142` do: one lock, a third cause. A sentence
  without the lock would let the next keystroke into a core that refuses
  it the same way.
- The shell does not branch on `Internal` by name: a refused act locks
  unless its refusal is one a read cures or the account's, so a failure
  the core adds later locks too (`B133`'s shape for reads). No message or
  binding change; the core keeps `Internal`.
- The unstored text stays in the fields, selectable, under the lock
  (`B142`'s call); no Copy action.

## Widened, 2026-09-27: the view burst an `Internal` refusal silences

Found in `B152`'s execution and review, 2026-09-27 (its `50-result.md`,
Findings, "B156 meets `_typedRefusedOtherwise`"). No plan change: the
lock this task adds already keeps the fields and sends no read; the
widening is what its tests have to hold.

```yaml
at b79caf1f, since B152:
  mobile/lib/notes/editor/open_note_editor.dart:740-751
    a typed value refused ViewOutOfDate or NoteNotOpen joins the burst
    that is resent (or handed over) after the read; any other refusal
    sets _typedRefusedOtherwise
  :981-983 _burstSentAgain: with _typedRefusedOtherwise set the burst
    is neither resent nor handed over - the read repaints it, silently
the case:
  one burst of typing in which one keystroke is refused Internal and
  others are refused for a retired view (either order, before the
  read): today the read repaints the field and the view-refused typing
  goes with the Internal one, and nothing is said
```

Under this task's lock no read is made, so the view-refused part stays
in the field with the rest, copyable, and the lock's sentence covers
it. The criteria below gain one test for that burst. An
`OffsetOutOfRange` in the same burst also sets the flag; that refusal
still leads to the read, as the criteria keep, and is not widened here.

The lock's sentence is said through the same messenger as `B152`'s
Copy offer and removes it if it stands (`B200`); nothing to do here,
but a test of the lock should not assume that offer survives it.

# Goal

When the core will not store what the person did on an open note, the
editor stops taking acts, says the note could not be saved and that what
was typed last was not kept, and keeps what the fields show so it can be
copied out.

# Acceptance Criteria

- An editor test with the fake core refusing a keystroke's `Edit` with
  `Failure.internal`: the editor is locked (`acceptsEdits` false), no
  further `Edit` and no read is sent, the field still shows what was
  typed, and `refusedAnAct` is true. Red at the base.
- The same lock for a button act (a mark, a checklist operation), an
  undo, a meta write (a pin) and a picture's attach refused that way.
- A read already in flight when the lock lands does not take it away.
- One burst in which one keystroke is refused `Internal` and others
  are refused `ViewOutOfDate` (added 2026-09-27): locked, no read, and
  the field still shows every keystroke of the burst. Red at the base
  (the read repaints it).
- A widget test: after such a refusal the screen says "This note could
  not be saved, so it cannot be edited. What you typed last could not
  be kept." once, and again on a tap on the locked note.
- A refusal a read cures (`ViewOutOfDate`, `NoteNotOpen`,
  `OffsetOutOfRange`, `NoteInTrash`) and an account refusal
  (`NoAccount`) still lead to one read, as today; `B133`'s, `B142`'s and
  `B152`'s tests pass, save `B152`'s claim that an `Internal` keystroke
  refusal repaints, which this task turns into the lock.
- `mobile/doc/architecture/editor.md`'s lock section names the refused
  write as the third cause, and its "a refused act" row no longer says
  one read whatever the failure.
- The mobile gate in `mobile/CLAUDE.md` is clean; nothing under `core/`,
  `mobile/packages/` or `mobile/lib/core/` changes.

# Evidence

- `core/crates/keepclone-core/src/account/notes.rs:297-302, 344-348,
  390-414`, `core/crates/keepclone-sync/src/engine.rs:1193-1233`,
  `core/crates/keepclone-core/src/application.rs:783-797` (at 8c044ab8)
- `mobile/lib/notes/editor/open_note_editor.dart:650-665, 810-857,
  1070-1098`
- `B050`'s result and review; `B133`'s and `B142`'s results; `B152`'s
  plan (its Boundaries hand the `Internal` arm to this task)
- Found in `B050`'s review, 2026-09-26; prepared 2026-09-27
