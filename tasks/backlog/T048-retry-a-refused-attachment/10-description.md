# Let a refused picture be tried again

# Abstract

`retry_refused_attachments` exists on the account facade and no
`Command` reaches it, so a 413 is permanent from every shell: nothing a
person does — including making room — ever offers the picture again.

# Context

```yaml
core/crates/keepclone-core/src/account/attachments.rs:158-160
  pub fn retry_refused_attachments(&mut self) -> Result<(), AccountError>
  { Ok(self.engine.retry_refused_blobs()?) }
```

Searching the core, the bindings and `mobile/lib/core/` for that name
finds the definition and nothing else — no `Command` variant, no
dispatch arm, no caller. The mark it clears is what keeps the blob out
of the owed query (`keepclone-sync/src/blobs.rs:244-246`), so a picture
refused once is left out of every pass afterwards.

`ADR-0035` says a full account is never a trap: there is always a way
back under the limit. Deleting notes makes room, and the picture that
was refused while the account was full stays refused.

`F077` is what says the picture was too large; this is what undoes it.

# Goal

A picture the server refused can be offered again, from the app.

# Acceptance Criteria

- A `Command` reaches `retry_refused_attachments`, dispatched like the
  rest and answering a reply a shell can act on.
- Who triggers it is decided: a person, or the core itself once the
  account is under the limit again — and the reasoning is written down.
- A core test refuses a picture with a 413, makes room, retries and
  asserts the picture is offered and stored.
- `cd core && cargo test` is clean.

# Evidence

- `F116`'s preparation — no `Command` calls `retry_refused_attachments`
- `core/crates/keepclone-core/src/account/attachments.rs:158-160`
- `core/crates/keepclone-sync/src/blobs.rs:222-246` — the mark and the
  filter it feeds
- `ADR-0035` — a full account always has a way out
- `F077`, `U012` — what is said about the refusal
