# Keep the editor locked when a read answers after the lock landed

# Abstract

The editor locks in place when a read no second read cures (`B133`) or
the core stops answering (`B142`): nothing more is sent, and the fields
keep what they show so it can be copied out. A reconcile read already
in flight when the lock lands still draws its answer when it returns,
unless a refused burst is kept: `_reconcileNow` checks only that the
editor is not closed and that nobody typed, and `_show` clears the lock
(`_readRefusal`, `_trouble`) and writes the note over the fields. The
lock is gone and the text the person was meant to copy is replaced.
Pre-existing; `B152` closed it only for the case where a burst is kept.

# Context

Found in `B152`'s review round 1, 2026-09-27 (its `40-log.md`,
"Findings to file"; its `50-result.md`, Findings); read at b79caf1f.

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  897-932 _reconcileNow: after its awaits, returns early on _closed or a
    moved generation; otherwise _burstSentAgain(note), then _show
  969-980 _burstSentAgain: `if (unreadable || _gone) return true` -
    reached only when a burst (_bodyBurst or _titleBurst) is kept;
    with none it returns false first
  1067-1090 _show: _readRefusal = null; _trouble = null; ... writes the
    fields - the lock (unreadable, :288) cleared
the lock's doc: mobile/doc/architecture/editor.md, "A read that lands on
  a locked editor draws nothing" - true only when a burst is kept
```

When it is reached: a read sent before the lock and answered after it.
Commands to the core are answered in the order they were sent
(`BridgeCoreClient` serialises them since `B130`), so an answer
overtaking an earlier command's is what it takes; whether any path
reaches that today is not established. `B156` adds a third cause of the
lock and has "A read already in flight when the lock lands does not
take it away" as a criterion for its own cause; this task is the
general guard, for every cause.

# Goal

A read that answers on a locked editor draws nothing, whether or not a
burst is kept, and the lock and the fields stay as they were.

# Acceptance Criteria

- An editor test: a read held by the fake core, then a lock (`B142`'s
  trouble or `B133`'s refused read) lands, then the read answers:
  `unreadable` is still true, the fields show what they showed, and
  `refusedAnAct` is unchanged. Red at the base.
- The trap sentence in `mobile/doc/architecture/editor.md` holds with
  no burst as well.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:288, 897-932, 969-980,
  1067-1090` at b79caf1f
- `B152`'s `40-log.md`, review round 1, "Findings to file"
