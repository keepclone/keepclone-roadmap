# Keep the field from holding a line the note does not

# Abstract

A return on a line holding only a list marker deletes the marker and
inserts no line, so the text field holds a line the core does not until
the reconcile round trip lands and takes it away again.

# Context

```yaml
core/crates/keepclone-core/src/application/editor/lines.rs
  marker.is_whole - the marker alone on the line is removed and no line
  is inserted
mobile/doc/architecture/editor.md:195-198
  "the field then holds text the core does not - which no offset
  transform can repair. The edit answers automatic, so the reconcile
  that follows is what puts the two back together"
mobile/lib/notes/editor/open_note_editor.dart:340-341,696-697,717
  the automatic flag asks for a reconcile
mobile/lib/notes/editor/open_note_editor.dart:397,411
  _reconcileNow re-reads the note and repaints the field
```

This is a content divergence rather than an offset one, so `B041`'s
transform cannot help: the framework has already inserted the paragraph
the keyboard asked for, and the core refuses to. The repair exists and
works — it is a round trip, and the field shows the extra line until it
returns.

`F113` named it as veto row V11 and did not fix it. Nothing pins the
repair with a test, so a later change to the reconcile could drop it
without failing anything.

# Goal

Pressing return on a marker-only line leaves the field showing what the
note holds, and the behaviour is pinned.

# Acceptance Criteria

- The extra line is not shown: either the field is not allowed to keep
  the framework's insertion for a round trip, or the round trip is
  proved fast enough that it cannot be seen — measured, not asserted.
- A widget test drives a return on a marker-only line and asserts the
  field's text against the note's.
- The behaviour is checked by hand on a handset with a real keyboard,
  and the verdict recorded.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F113`'s `30-plan.md` veto row V11 and its `50-result.md` — named and
  not fixed
- `mobile/doc/architecture/editor.md:195-198` — the divergence and the
  repair
- `mobile/lib/notes/editor/open_note_editor.dart:340-341`, `:397-411` —
  the automatic flag and the reconcile
- `B041` — why no offset transform reaches this
