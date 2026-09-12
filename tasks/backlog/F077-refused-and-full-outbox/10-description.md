# Answer an attachment the server refuses, and an account that is full

# Abstract

ADR-0028 files quota under "temporary", and a full account never frees itself

# Context

`F015`'s split on 2026-09-10 found this gap: `F068` refuses an oversized
upload and `F069` uploads, and nothing owns what the client does when the
answer is no. It is not one case but two, and ADR-0028 already answers one
of them wrongly.

## What ADR-0028 says today

Its §3 classifies a failure as permanent or temporary:

> Temporary — unreachable, 5xx, 429, **quota** — leaves rows queued for the
> next tick, as today. Permanent — the 4xx class that says *this content*
> will never be accepted — holds the offending row instead.

That was written on 2026-08-09 when **quota meant a rate limit**, and for a
rate limit it is right: the window frees, the row goes. ADR-0035 §5 keeps
exactly that reading for the 429 a reverse proxy answers.

**A storage quota is not that.** An account that is full does not free
itself by waiting. Left under the temporary rule, the outbox retries
forever, sync never completes, and nothing tells the user the one thing
they could act on. ADR-0035 §3 names this task as the one that corrects §3.

## What the server answers

`F035` built the ceiling, so the refusals are no longer hypothetical
(`doc/architecture/wire-contract.md`, "A full account refuses what adds,
never what frees"):

```text
POST /sync/push          200; every snapshot of the refused record named in
                         `rejected` with reason account_full and no field;
                         every record that fits is stored
PUT  /attachment/blobs/… 507 {"error": "account_full"}; nothing stored
GET  /account/storage    limit_bytes, and limit_until when that limit
                         lapses, beside total_bytes; both absent when
                         nothing bounds the account
```

The purges, blob collection and replacing key material are never refused,
so everything the user could do to free space still works on a full
account.

## What today's client does with each

**Neither refusal reaches the status classifier §3 describes**
(`classifySyncFailure`). A push refusal arrives inside a 200 and an upload
refusal is caught where blobs are delivered, so each channel does
something of its own, and both are wrong for a full account:

```yaml
push:
  where: SyncEngine._holdRejected
  does: >-
    holds the record's rows as `rejectedPermanently`, as it does for every
    reason except `record_version_moved`.
  user_sees: >-
    content the server will never accept, with the remedy "report" - a bug
    report for a full account. Freeing space does not release the rows:
    only a newer version of the record, or a retry that re-assembles it,
    does.
upload:
  where: BlobService.uploadPending
  does: >-
    treats only `hash_mismatch` and `blob_too_large` as a refusal. A 507 is
    read as the server failing, like any 5xx: the upload pass stops and the
    blob stays pending, tried again every flush. (`blob_too_large` is
    logged as severe and stays pending too.)
  user_sees: >-
    nothing. The note waits under `blobsNotYetStored`, the one hold that is
    deliberately never reported, so a note with an attachment on a full
    account quietly never syncs.
```

Harmless while nothing sets a limit, which is every self-hosted box. The
first thing that sets one on purpose is `F081`, and it waits for this task.

## The two classes

```yaml
too_large:
  what: >-
    An attachment above F068's per-blob cap. Permanent in ADR-0028's own
    sense - this content will never be accepted, by this server or any
    other - and `rejected-permanently` already exists as the reason.
  new: >-
    Nothing today produces that reason from an *upload* failure rather than
    a push failure, and the user's remedy is specific: remove or shrink the
    attachment, which F046's screen does not currently offer.

account_full:
  what: >-
    Persistent, but neither permanent nor temporary. It frees when the user
    frees it - by deleting notes, emptying the trash, or removing
    attachments - and F071's collection may free it without the user doing
    anything.
  channels: >-
    Two, answering in different shapes: a reason code on each refused row
    of a push, and a status on one blob upload. A push refusal lands on
    outbox rows; an upload refusal lands on a blob, and has to reach the
    note waiting on it.
  new: >-
    A third classification, or an explicit re-reading of "temporary" that
    stops the retry and says what would clear it. Which of the two is this
    task's to decide, and it revises ADR-0028 §3 either way.
```

## History

Written on 2026-09-10 out of `F015`'s split, before the ceiling existed.
Updated on 2026-09-12 once `F035` built it: the server's answers are now
concrete, and reading the client against them found that neither goes
through the classifier this task was framed around. The push half - a
full account reported as a permanent refusal - was not in the task
before. The criterion to correct `F035`'s description was dropped: that
description now keeps the temporary reading only for a rate limit, where
it is right.

# Goal

Make a refused attachment something the user can see and fix, and stop an
account that is full from being retried forever as though it were a rate
limit.

# Acceptance Criteria

- An attachment the server refuses as too large holds its note's outbox row
  with a typed reason, and is not retried.
- The held-records surface names the offending attachment and offers the
  remedy - removing it releases the row and sync completes.
- An account reported full - `account_full` in a push's `rejected`, or a
  507 `account_full` on an upload - stops the retry loop and says what
  would clear it, rather than queueing indefinitely or blaming the row.
  A pushed record refused this way is not held as `rejectedPermanently`
  and its remedy is not "report"; a note waiting on a blob refused this
  way is not left under the unreported `blobsNotYetStored`.
- A rate limit still behaves as ADR-0028 and ADR-0035 §5 decided: pause,
  resume, no row blamed. This task does not change that case.
- Freeing space - deleting notes, emptying the trash, or `F071` collecting
  - releases what was held for a full account, pushed rows and pending
  blobs alike, without the user retrying by hand.
- ADR-0028 §3 is revised: its list of temporary failures stops saying
  "quota" without qualification, and the revision is recorded in its
  `## Revisions` section per `doc/adr/00-RULES.md`.

# Open Questions

- **Whether "full" is a third classification or a re-read of temporary.**
  Both satisfy the criteria above; the first is more honest and touches
  more of `F043`'s classifier. Neither refusal passes through that
  classifier today (above), so either answer also has to reach
  `SyncEngine._holdRejected` and `BlobService.uploadPending`.
- **How the client learns the account has room again.** Trying the held
  write on a later flush, or reading `limit_bytes` against `total_bytes`
  on `GET /account/storage` - the first costs a refused request per pass,
  the second a read the client does not make today.
- **The wording on the surface**, which is the one thing here a user reads.

# Evidence

- `doc/adr/0028-outbox-gate.md` - §3, the classification this corrects, and
  `rejected-permanently`, the reason that already exists
- `doc/adr/0035-an-accounts-storage-is-bounded.md` - §3, the two refusals
  and the fields, and that this task corrects ADR-0028 §3
- `doc/architecture/wire-contract.md` - "A full account refuses what adds,
  never what frees"
- `frontend/lib/sync/domain/sync_engine.dart` - `_holdRejected`, which holds
  every refusal but a moved version as permanent
- `frontend/lib/sync/domain/blob_service.dart` - `uploadPending` and
  `_isRefusal`, which read a 507 as the server failing
- `frontend/lib/sync/domain/outbox_hold.dart` - `blobsNotYetStored`, "not a
  fault", and `rejectedPermanently`, cleared only by a newer version
- `frontend/lib/sync/domain/sync_status.dart` - the remedy a permanent
  refusal is given
- `F043` - the classifier that owns the axis
- `F046` - the held-and-quarantined surface this adds a remedy to
- `F035` - the ceiling, built: both refusals and the limit fields
- `F068` - the per-blob cap that makes `too_large` live in v2
- `F081` - the first thing that sets a limit, which waits for this
- `F015` - the split that found this gap
