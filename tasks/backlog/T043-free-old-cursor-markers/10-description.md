# Free old cursor markers instead of keeping one per keystroke

# Abstract

Every cursor move asks the core to remember the cursor's place in the
note, and nothing ever tells it to forget the previous one. A long
editing session therefore keeps one unused marker per keystroke until
the note is closed. They cost no measurable time; what they cost in
memory is not yet measured.

# Context

```yaml
mobile/lib/notes/editor/open_note_editor.dart:353-366
  _holdCaret asks the core for a fresh anchor and overwrites _anchorId
  (declared :113); the previous id is dropped on the Dart side and the
  core is never told
mobile/lib/notes/editor/open_note_editor.dart:275,313,500
  the call sites - a caret move, a keystroke, a reconcile
mobile/lib/core/core_editor.dart:75-90
  "the token is spent by resolving it, and there is no release command"
```

An anchor names a character rather than an offset, which is what lets a
caret survive another device's edit (`document.md` D14). The shell only
ever needs the newest one; every earlier one is dead the moment it is
replaced, and the session holds them all until `CloseNote`.

Nothing is wrong on screen today. What a long session costs has since
been measured (`B109`, 2026-09-24, release, one 200-line note, 1,650
keystrokes): a `HoldCaret` costs 3–5 µs at the start of the session and
the same after 1,600 anchors, and a session typed without any
`HoldCaret` grows as fast as one typed with them. The anchors cost no
measurable time; what they retain in memory is still unmeasured, and
`T040` is the sibling question for `restate()`.

# Goal

An anchor that has been superseded stops costing anything, without the
shell having to remember which ones it has minted.

# Acceptance Criteria

- A superseded anchor is let go: either the session drops the previous
  anchor when the same caller holds a new one, or a release command
  exists and the shell calls it — decided with a measurement, not a
  guess.
- The reconcile and the remote-edit paths still resolve the anchor they
  hold; `B041`'s offset rules are untouched.
- A core test drives a thousand holds on one open note and asserts what
  the session retains.
- `cd core && cargo test` and, if the shell changes,
  `cd mobile && fvm flutter test` are clean.

# Evidence

- `F113`'s `50-result.md` — one unreleased anchor per keystroke until
  `CloseNote`
- `mobile/lib/notes/editor/open_note_editor.dart:353-366` — the mint
- `mobile/lib/core/core_editor.dart:75-90` — no release command
- `core/doc/architecture/document.md` D14 — what an anchor is
- `T040` — the other unmeasured per-keystroke cost
