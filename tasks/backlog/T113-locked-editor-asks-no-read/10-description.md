# Stop the editor asking to read its note after an act has locked it

# Abstract

When the core refuses an editor act in a way that locks the note
("This note could not be saved", or the core not answering), some acts
still ask to read the note afterwards: a bold or a heading sends the
read, and a checklist change or a restore leaves one waiting that the
lock never lets run. Nothing visible goes wrong, but it breaks the
editor's own rule that a locked note waits on no read, which the next
developer to touch the lock trips over first. A cleanup for after v2.1,
since it loses nothing and freezes nothing.

# Context

Found in `B156`'s execution (its `50-result.md`, Findings: "`_checklist`
asks for an `automatic` reconcile after its operation even when that
operation locked the editor"). Read again at main `a9ad5609`, which
showed the same for two more acts.

Terms: a *reconcile* is the editor's read of the note from the core,
drawn into the fields; *owed* means `_reconcile` is set and runs at the
next safe moment; the *lock* is `unreadable` — a read the core refused,
a write it would not store, or trouble.

```yaml
the_rule:
  _lock (open_note_editor.dart:1456): "What every cause of [unreadable]
    leaves behind: no reconcile owed" - it sets _reconcile = null
  _reconcileWhenReady (:912): returns while unreadable, so an owed read
    never runs on a locked editor
acts_that_break_it:
  _checklist (:1657): _operation, then _wants(automatic) and
    _reconcileWhenReady with no look at the lock. A refusal that locked
    leaves a read owed; B156's test "a checklist operation refused as a
    fault answers, locks the editor and is said lost" checks that no
    read is sent (readsSince == 0), and it is not.
  restore (:1877): _changed, then _wants(automatic) the same way.
  _styled (:2003), behind toggleMark and setHeading: _operation, then
    refresh() (:1940), which has no lock check and sends a Note read
    whose answer repaints the runs (bold, italic, headings) on the
    locked field. It does not clear the lock (refresh never calls
    _show). B156's test for a refused mark does not count reads.
what_it_costs_today: >-
  One wasted bridge round trip per refused mark or heading; an owed
  read that sits on a locked editor until the lock clears, which only a
  read clears, and that read empties _reconcile first. No case found in
  which a person sees a difference.
it_was_already_so: for the trouble lock, before B156 (its result says so)
related:
  B202: >-
    keeps a locked editor locked when a read already in flight lands
    after the lock; same lock, a different path (a read sent before the
    lock, not one asked after it). Whoever prepares B202 may take this
    in, since both guard the same rule.
```

Default, open to veto: the guard sits once, in `_wants` (no reason
taken while locked) and in `refresh` (no read while locked), rather
than in each act, so an act added later is covered too. Either place
gives the same outcome; it must keep `_afterRefusal`'s read-cured arms
and the account's read (`B133`) working, which run before any lock.

# Goal

After an act that locked the editor, the editor neither sends a read
nor keeps one owed; a locked editor owes no read, as `_lock` says.

# Acceptance Criteria

- An editor test per act — a mark, a heading, a checklist operation, a
  restore — refused as a fault: locked, no `Note` read sent after the
  refusal, and no read owed (shown by clearing the cause the test can
  clear, or by a getter the plan names). The mark and heading tests are
  red at the base.
- `B156`'s, `B142`'s and `B133`'s editor tests stay green: a refusal a
  read cures still reads once.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart` at `a9ad5609`:
  `_reconcileWhenReady` :912, `_lock` :1456, `_checklist` :1657,
  `restore` :1877, `refresh` :1940, `_styled` :2003.
- `mobile/test/notes/editor/open_note_editor_test.dart`, group "a write
  the core will not store locks the editor" (:2486): the checklist test
  counts reads, the mark test does not.
- `B156`'s `50-result.md`, Findings.
