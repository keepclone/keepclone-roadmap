# Raise an event when the account's labels change

# Abstract

No core event says labels moved: a view on a label deleted elsewhere
goes home only at the next `Labels` read, and screens re-read per open.

# Context

```yaml
core/crates/keepclone-core/src/:
  application/messages.rs:774-777  StatusChanged: payload-free precedent
  application.rs:202-225, :232-253  events after a command, after a pass
  application/sync.rs:273-291       restate: raise only when it moved
mobile/lib/notes/list/notes_list_screen.dart:
  :140-148  "the core raises no event for labels, so this is the moment"
  :136, :205, :535  re-read at start, back from labels, drawer open
mobile/lib/notes/labels/labels_screen.dart:92  re-read on open
```

`B073` named it: `CoreEvent::LabelsChanged`, no payload, on any label
write here or pulled (a merge only arrives pulled); the shell asks.

**A message change: bindings regenerate, so it runs alone**, after
`B075`. Consumed unchanged: `sync_running.dart:90-99` has a `default`;
editor and views filter by type. The web client links no core
(`frontend/`'s wasm is drift's; `core/bindings/wasm` exports crypto and
storage, no `CoreEvent`). Open: raise when `Labels` moved (as
`restate`), or per labels write?

# Goal

A shell learns the labels moved when they move, from either side.

# Acceptance Criteria

- Core tests via `dispatch`, red first: each local label write raises
  one; a pass pulling a purge or merge raises it, one moving none not.
- Mobile: a view on a label purged elsewhere goes home on the event;
  drawer and labels screen follow it (widget tests).
- `application-api.md` names it; bindings regenerated; gates clean.

# Evidence

The lines above at `8b8dcf1`; `B073`'s `30-plan.md` and `50-result.md`.
