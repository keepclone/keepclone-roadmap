# Move the sort and layout saves to the settings, and test the sort's refusal

# Abstract

The calls that save the list's sort order and layout sit with the sync
commands, though they write this device's settings; they landed there by
accident. Separately, the sentence the list says when saving a sort
order is refused has no test, while the layout's has one.

# Context

```yaml
mobile/lib/core/core_sync.dart:98-104:
  setNoteSort and setNoteLayout are in the CoreSync extension. They
  write this device's settings, not sync state; they landed there by
  accident
mobile/lib/notes/list/notes_list_screen.dart:533, :554:
  the two callers
test gap:
  the sentence the list says when a sort write is refused has no
  list-screen test (the layout's was added with F137)
```

# Goal

The two writes sit with the other settings commands, and the sort's
refusal sentence is pinned.

# Acceptance Criteria

- `setNoteSort` and `setNoteLayout` move to the extension that holds
  the device's settings commands; the callers compile unchanged or
  change their import only.
- A list-screen test refuses a sort write and finds the sentence.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `F137`'s preparation findings (the lead's note of 2026-09-23)
- `mobile/lib/core/core_sync.dart:98-104`
