# Say which of a note's pictures the account holds

# Abstract

`CardAttachment` carries the hash, the type and the size and nothing
about delivery, and the `too_large` mark a 413 writes never leaves the
sync crate — so no tile can say "not uploaded yet" or "too large".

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

# Goal

A shell can draw, per picture, whether the account holds it and whether
it was refused.

# Acceptance Criteria

- Each attachment in a card's and a note's answer carries its delivery
  state: held by the account, still owed, or refused.
- The refused state carries what `U012` decided should be said, and no
  shell invents wording the core does not supply.
- A picture whose mark is cleared stops reading as refused without the
  shell restarting.
- Core tests cover an owed picture, a held one and one a 413 refused.
- `cd core && cargo test` is clean.

# Evidence

- `F116`'s preparation — no per-picture delivery state on the wire
- `core/crates/keepclone-core/src/application/messages.rs:905-917`,
  `:1008`
- `core/crates/keepclone-sync/src/blobs.rs:77`, `:222-246`
- `core/crates/keepclone-sync/src/transfer.rs:256-259`
- `U012` — what is said about a picture the account refused
- `F077` — what the Dart client said about it
