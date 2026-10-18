# Keep a locked editor locked when a late reload arrives

# Abstract

When the editor locks — the note cannot be read, or the core stopped
answering — the screen says the note cannot be edited and keeps the
text on screen to be copied out. A reload of the note sent just before
the lock can still be drawn after it: the editor then quietly takes
typing again under a sentence that says it cannot, and forgets that the
last act was lost. No path was found where it replaces text the person
typed; the harm is a lock that undoes itself.

# Context

Found in `B152`'s review round 1, 2026-09-27 (its `40-log.md`,
"Findings to file"; its `50-result.md`, Findings). Read again at main
`f435e901`.

Terms: the *reconcile* is the editor's read of its note, drawn into the
fields by `_show`; the *lock* is `unreadable` — a read the core refused
(`readRefusal`), a write it would not store (`writeRefusal`), or
trouble (`trouble`: the core not answering, or answering what the
command cannot have). Only `_show` clears it.

```yaml
mobile/lib/notes/editor/open_note_editor.dart (f435e901):
  1049-1104 _reconcileNow: awaits Note, then up to two ResolveCaret
    (_answeredNow, _resolvedCaret); then
    1071 `if (_closed || _writeRefusal != null) return;`  - the only
      lock it checks
    1074 the generation check (typing since the read: ask again)
    1086 _burstSentAgain(note), then 1089 _show
  1136 _burstSentAgain: `if (unreadable || _gone) return true;` -
    reached only when a burst is kept; with none it returns false first
  1239-1268 _show: clears readRefusal, writeRefusal, trouble,
    refusedAnAct
  1301 _showBody: every draw holds the caret, so an anchor is usually
    there for _resolvedCaret to spend
```

How it is reached. Commands are answered in the order they were sent
(`BridgeCoreClient` since `B130`), but the reconcile sends its
`ResolveCaret` only after its `Note` answered. An act the person makes
while the `Note` is out is sent before that `ResolveCaret`, so its
answer lands first:

```text
SD  a lock landing between the reconcile's read and its draw (today)

 person     editor                                core (in order)
            reconcile: Note ──────────────────▶   1
  taps Pin  SetPinned ────────────────────────▶   2
            ◀────────────────── 1: the note
            ResolveCaret ─────────────────────▶   3
            ◀────────────────── 2: not answered as asked
            trouble: locked, the sentence said
            ◀────────────────── 3: the caret
            no write refusal, generation unmoved, no burst:
            _show — the lock is gone, refusedAnAct false
```

The same holds for a caret move's `Edit` meeting trouble, and for a
refused read (a pin taken, its `refresh` refused as a fault while a
checklist reconcile still has its second `ResolveCaret` out). A refused
write is guarded since `B156` (1071), and a kept burst since `B152`
(1136). Typing during the read moves the generation, so the read is
dropped; that is why no typed text is overwritten.

Google Keep has no locked editor to compare with. The rule comes from
this app: ADR-0043 r6 (typed text is never silently lost) and the lock
trap in `mobile/doc/architecture/editor.md` ("A read no second read
cures ... locks the editor": only `_show` clears it, and after the
first draw nothing asks for one).

Decided (by the preparer, open to veto in `30-plan.md`): the guard is
one check in `_reconcileNow` that also covers a note found gone; reads
asked after a lock (`refresh`, the acts `T113` names) stay `T113`'s;
`open()` keeps drawing, since it is Try again.

# Goal

A reconcile read that answers on a locked or gone editor draws nothing,
whichever cause locked it and whether or not a burst is kept: the lock,
the fields and `refusedAnAct` stay as they were.

# Acceptance Criteria

- A reconcile read sent before trouble locks the editor, and answered
  after, leaves the editor locked: `trouble` still set, the fields show
  what they showed, `refusedAnAct` unchanged.
- The same for a lock by a refused read (`readRefusal`).
- A note found gone while the reconcile's read is out: the read draws
  nothing, and nothing kept from a burst is sent again.
- On the screen, after such a late read, the lock's sentence is the
  one said, and the field still shows the person's text and takes no
  typing.
- What holds today still holds: a refused write's late read draws
  nothing (`B156`); a burst on a locked editor is not sent past the
  lock (`B152`); Try again before the first draw opens the note.
- `mobile/doc/architecture/editor.md` says once, for every cause of the
  lock, that a read already out when it lands draws nothing.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart` at `f435e901`:
  1049-1104, 1127-1162, 1239-1268, 1301
- `mobile/test/notes/editor/open_note_editor_test.dart` at `f435e901`:
  2881 "a read in flight when a button act locks the editor neither
  takes the lock away nor draws its answer" (the write-refusal case,
  green), 1026 (the burst case, green)
- `B152`'s `40-log.md`, review round 1, "Findings to file"
