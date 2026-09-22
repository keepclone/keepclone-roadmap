# Tell the shell when a picture has arrived

**Deprecated 2026-09-22 — absorbed into `F125`.** The per-picture
delivery state and the event that says it moved are one answer: a tile
drawing "not here yet" needs both, and shipping the mark without the
event would leave it refreshed by the poll this task exists to remove.
`F125` carries every acceptance criterion below, and `F116`'s plan now
takes the mark and the arrivals from it. Nothing here is dropped.

# Abstract

A transfer pass raises no `NoteChanged` and no per-hash event, so a
shell showing a placeholder tile learns that the picture landed only by
watching an account-wide counter move.

# Context

```yaml
core/crates/keepclone-core/src/application/sync.rs:238-262
  transfer: reproject(Origin::Remote) and restate(), nothing else
core/crates/keepclone-core/src/application.rs:285-310
  reproject raises CoreEvent::ViewChanged alone
core/crates/keepclone-core/src/application/messages.rs:761
  NoteChanged exists and is never raised from this path
core/crates/keepclone-core/src/application/messages.rs:1008
  Status.attachments_not_on_device - the count a shell polls instead
```

`F116`'s plan works around it: a `PictureArrivals` reader re-reads the
count on every `statusChanged` and redraws on a change. That is the
shell inferring a fact the core already has, which is what
`ADR-0038`'s division of state forbids — and it redraws every open
picture when any one of them lands.

# Goal

A shell is told which picture arrived, and redraws that one.

# Acceptance Criteria

- A transfer pass raises an event naming what arrived — the hash, and
  the note if one is open on it.
- An open editor redraws the tile that landed and nothing else.
- The account-wide count still moves, for the surfaces that use it.
- Core tests assert the event for a single arrival and for a pass that
  delivered nothing.
- `cd core && cargo test` is clean.

# Evidence

- `F116`'s preparation — no `NoteChanged` and no per-hash event, so the
  shell polls
- `core/crates/keepclone-core/src/application/sync.rs:238-262`
- `core/crates/keepclone-core/src/application.rs:285-310`
- `core/crates/keepclone-core/src/application/messages.rs:761`, `:1008`
- `ADR-0038` — rule state is the core's
