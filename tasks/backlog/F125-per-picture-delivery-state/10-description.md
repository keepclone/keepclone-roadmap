# Say which of a note's pictures the account holds

# Abstract

`CardAttachment` carries the hash, the type and the size and nothing
about delivery, and the `too_large` mark a 413 writes never leaves the
sync crate — so no tile can say "not uploaded yet" or "too large", and
a transfer pass that lands the bytes says nothing about which picture
arrived.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs:905-917
  CardAttachment { hash, mime, is_image, width, height }
core/crates/keepclone-core/src/application/messages.rs:1008
  Status.attachments_not_on_device - one account-wide count
core/crates/keepclone-sync/src/blobs.rs:77,222-234
  the too_large column, its mark and its clearing
core/crates/keepclone-sync/src/transfer.rs:256-259
  a 413 marks the blob too large
core/crates/keepclone-sync/src/blobs.rs:244-246
  and the owed query then filters it out: WHERE state = ?1 AND
  too_large = 0
core/crates/keepclone-core/src/application/sync.rs:238-262
  transfer: reproject(Origin::Remote) and restate(), nothing else
core/crates/keepclone-core/src/application.rs:285-310
  reproject raises CoreEvent::ViewChanged alone
core/crates/keepclone-core/src/application/messages.rs:761
  NoteChanged exists and is never raised from this path
```

The core knows, per blob, whether the account holds it and whether the
server refused it. Both facts stop at the sync crate. A shell drawing a
note's pictures has one account-wide number and cannot say which tile
it is about, so the state a person needs — this one is still going up,
that one never will — is unreachable without the shell re-deriving what
the core already computed.

Keep marks the individual picture. `U012` decides what this app says
about a refused one; this task is what makes saying it possible, and
also covers the ordinary case of a picture that has simply not
travelled yet.

## The arrival event is this task's other half (2026-09-22)

The state is only half an answer: a tile that draws "not here yet" has
to learn when that stops being true. A transfer pass raises no
`NoteChanged` and no per-hash event, so the only thing a shell can
watch is `Status.attachments_not_on_device` — one account-wide count.
It cannot say which tile it is about, so **every** picture on screen
redraws when any one of them lands, and the shell is inferring a fact
the core already holds, which `ADR-0038`'s division of state forbids.

The per-blob state and the event that says it changed are one answer
written twice if they are two tasks, so `T049` is deprecated into this
one and its acceptance criteria are carried below. `F116` then draws
the mark from this wire and drops the poll.

`T048` — no `Command` reaches `retry_refused_attachments` — stays a
task of its own: it is an action, not an answer.

# Goal

A shell can draw, per picture, whether the account holds it and whether
it was refused — and is told which picture arrived, rather than
watching a count.

# Acceptance Criteria

- Each attachment in a card's and a note's answer carries its delivery
  state: held by the account, still owed, or refused.
- The refused state carries what `U012` decided should be said, and no
  shell invents wording the core does not supply.
- A picture whose mark is cleared stops reading as refused without the
  shell restarting.
- A transfer pass raises an event naming what arrived — the hash, and
  the note if one is open on it — so a shell redraws that tile and
  nothing else.
- The account-wide count still moves, for the surfaces that use it.
- Core tests cover an owed picture, a held one and one a 413 refused,
  and assert the event for a single arrival and for a pass that
  delivered nothing.
- `cd core && cargo test` is clean.

# Evidence

- `F116`'s preparation — no per-picture delivery state on the wire
- `core/crates/keepclone-core/src/application/messages.rs:905-917`,
  `:1008`
- `core/crates/keepclone-sync/src/blobs.rs:77`, `:222-246`
- `core/crates/keepclone-sync/src/transfer.rs:256-259`
- `U012` — what is said about a picture the account refused
- `F077` — what the Dart client said about it
- `T049`, deprecated into this task on 2026-09-22 — the arrival event,
  and the shell-side polling it removes
- `core/crates/keepclone-core/src/application/sync.rs:238-262`,
  `application.rs:285-310`, `messages.rs:761`
- `ADR-0038` — rule state is the core's
