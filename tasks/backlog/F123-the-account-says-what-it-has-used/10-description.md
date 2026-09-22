# Say how much of the account's room is used

# Abstract

No reply carries the account's bytes used, so a shell can say the
account is full and never how close it is — the server answers the
figure and nothing in the core asks for it.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs:976-1008
  Status: account_state, its explanation, notes_waiting_for_room,
  attachments_not_on_device - no bytes, no total
core/crates/keepclone-core/src/application/messages.rs:972
  "the account's storage figure and the schedule are their own replies"
  - a reply that does not exist
backend/.../account/AccountStorageController.kt:25-29
  GET /account/storage
backend/.../account/dto/AccountDtos.kt:57,85
  StorageFiguresDto(count, bytes), AccountStorageResponse
```

`ADR-0035` bounds an account, and `F035` built the refusal: a push past
the limit is `account_full`, and `F077` says which attachment was too
large. What no surface can draw is the approach — the bar that tells
somebody they are at nine tenths before the refusal arrives.

The figures exist on the server, blind: counts and bytes for snapshots
and blobs, and their sum. The core has never fetched them, so the
question is where they ride and how fresh they have to be, not whether
they can be computed.

`F115` found this while planning the sync surface; `F041` is the
related view in the label maintenance list and is not this.

# Goal

A shell can draw how much of the account's room is used, from an answer
the core gives it.

# Acceptance Criteria

- A reply carries the account's bytes used and its limit, with the
  snapshot and blob halves separate, and says how old the figure is.
- The core fetches it on a schedule a shell does not have to drive, and
  a shell asking again does not force a request.
- A full account and an unbounded one are both representable, and a
  shell that has never been online draws nothing rather than zero.
- Core tests cover the fetch, the staleness and the unbounded case.
- `cd core && cargo test` and `cd backend && ./gradlew test` are clean.

# Evidence

- `F115`'s preparation — no `Reply` carries the account's bytes used
- `core/crates/keepclone-core/src/application/messages.rs:972`,
  `:976-1008`
- `backend/src/main/kotlin/com/keepclone/backend/account/AccountStorageController.kt:25-29`
- `ADR-0035`, `F035`, `F077` — the bound, the refusal and what is said
  about it today
- `F041` — the other place a figure is wanted
