# Bound an account's storage, and refuse against it

# Abstract

The figure exists; nothing refuses on the strength of it

# Context

`GET /account/storage` answers what an account holds - snapshot bytes plus
blob bytes, both blind sums over columns the storing slices keep beside
what they describe (`F027`, ADR-0016). `backend/doc/architecture/api.md`
says of it: "nothing yet refuses anything on the strength of it." This
task is that refusal, and nothing else.

ADR-0035 records the decision and this description does not re-argue it.
What it settles, in the order an executor meets it:

```yaml
the_limit: >-
  Two nullable columns on `accounts`: `storage_limit_bytes` and
  `storage_limit_until`. An account with neither, or one whose `until`
  has passed, is bounded by `keepclone.account.storage.default-bytes`;
  that property absent means unlimited, which is the default. Nothing in
  this task sets the columns - ADR-0036 and `F081` do; an operator may by
  hand.
the_check: >-
  A `StorageCeiling` in `account/`, beside `AccountStorageService`: it
  reads the account's limit and the two figure ports the slice already
  declares, and answers whether N more bytes fit. `sync/` and
  `attachment/` call it over edges that already exist; no new edge, no
  new port, and `cairn arch check` stays clean.
on_push: >-
  Under the account's advisory lock, after the shape check and beside the
  version check in `refusedRecords`. Groups are checked in request order,
  each against the figure plus what this push has already accepted, so a
  later, smaller group may still fit after a larger one was refused. A
  group's bytes exclude any snapshot whose `client_change_id` is already
  stored: a replay is never counted again. A refused group is named in
  `rejected` with reason `account_full` and field null; status 200.
on_upload: >-
  After the body is read and before the row is written, in one short
  transaction that takes the account lock - the read stays outside it,
  as the service's KDoc explains. A hash the account already holds is not
  counted: a dedup hit adds nothing. Refused with 507 `account_full`.
never_refused: >-
  `records:purge`, `snapshots:purge`, `blobs:collect` and
  `PUT /account/key-material`. They are the way out, or the thing an
  account cannot open without.
the_answer: >-
  `GET /account/storage` gains `limit_bytes` and `limit_until`, both
  absent when the account is unbounded - `non_null` inclusion drops them.
the_rate_limit: >-
  Not code. `backend/README.md` already requires a reverse proxy for
  anything public; it gains a paragraph with a `limit_req` example per IP
  and per token, and says the 429 it answers is one the client already
  treats as "pause, resume, blame no row".
```

What the client does with `account_full` is `F077`'s, which now depends
on this task because it needs a server that can actually say it.

## History

Written on 2026-08-02 as "quotas, rate limits and abuse protection" with
tiers and legal terms in scope. The 2026-09-10 split of `F015` found that
a full account is not a rate limit and gave the client side to `F077`.
The 2026-09-12 design session (`doc/design-notes/2026-09-12-blind-signed-entitlements.md`)
took tiers, terms and traffic out - they are the control plane's, and how
a plan reaches this server without linking a person to an account is
ADR-0036, `F081` and `F082` - and left this task the ceiling alone.

# Goal

Refuse a push or an upload that would carry an account past its storage
limit, without reading anything, without ever refusing the calls that free
space, and without bounding a self-hosted box that set no limit.

# Acceptance Criteria

- `V4` adds `storage_limit_bytes` and `storage_limit_until` to
  `accounts`, both nullable; `keepclone.account.storage.default-bytes`
  exists, documented in `application.yml`, and is absent by default.
- A push whose record group would carry the account past its limit
  answers 200 with that group in `rejected` as `account_full`, stores
  every group that fits, and stores a later smaller group after a refused
  larger one. Just-under and just-over are both tested.
- A replayed push of snapshots already stored is never refused for the
  ceiling, however full the account is.
- An upload that would pass the limit answers 507 `{"error":
  "account_full"}` and stores nothing; an upload of a hash the account
  already holds answers as today whatever the figure says. Just-under and
  just-over are both tested.
- Two uploads racing for the last of the room do not both succeed.
- With the account at its limit, `records:purge`, `snapshots:purge`,
  `blobs:collect` and `PUT /account/key-material` all succeed.
- An account whose `until` has passed is bounded by the deployment
  default; with no default it is unbounded.
- `GET /account/storage` carries `limit_bytes` and `limit_until` for a
  bounded account and neither for an unbounded one.
- No statement added here names `content_json` or `bytes`.
- `cairn arch check` reports no findings; `account/` still imports
  neither `sync/` nor `attachment/`.
- `backend/doc/architecture/api.md` describes the limit, both refusals
  and the new fields, and drops "nothing yet refuses"; `persistence.md`
  the columns; `backend/README.md` the proxy rate-limit paragraph.
  ADR-0035 moves to `built: full`; ADR-0016 and ADR-0014 gain the
  revision line each owes for enforcement now existing.
- `tool/smoke_test.py` asserts the two fields are absent on a fresh
  account of an unbounded stack, and with `--storage-default-bytes N`
  drives a refusal against a stack started with that default.

# Evidence

- `doc/adr/0035-an-accounts-storage-is-bounded.md` - the decision
- `backend/doc/architecture/api.md` - "nothing yet refuses anything on
  the strength of it"
- `backend/src/main/kotlin/com/keepclone/backend/account/AccountStorage.kt`
  - the two figure ports the check reads
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt` -
  `refusedRecords`, where the push check sits
- `backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentService.kt`
  - `upload`, and why its body read is outside any transaction
- `F077` - the client side, now behind this
- `F081` - what sets the columns on a hosted box
