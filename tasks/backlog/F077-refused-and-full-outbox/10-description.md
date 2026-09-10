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
rate limit it is right: the window frees, the row goes. `F035` records the
same reading — "the client treats a limit response as temporary: sync
pauses and resumes when the window frees; queued rows stay queued and no
row is blamed."

**A storage quota is not that.** An account that is full does not free
itself by waiting. Left under the temporary rule, the outbox retries
forever, sync never completes, and nothing tells the user the one thing
they could act on.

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
  new: >-
    A third classification, or an explicit re-reading of "temporary" that
    stops the retry and says what would clear it. Which of the two is this
    task's to decide, and it revises ADR-0028 §3 either way.
```

**The enforcement is not here.** `F035` still owns setting an account
ceiling and refusing against it; `F027` owns the figure it would be
enforced on. This task owns what the client does with the refusal, and it
is in v2 rather than v5 because `F068`'s per-blob cap makes `too_large`
live the moment attachments ship.

# Goal

Make a refused attachment something the user can see and fix, and stop an
account that is full from being retried forever as though it were a rate
limit.

# Acceptance Criteria

- An attachment the server refuses as too large holds its note's outbox row
  with a typed reason, and is not retried.
- The held-records surface names the offending attachment and offers the
  remedy - removing it releases the row and sync completes.
- An account reported full stops the retry loop and says what would clear
  it, rather than queueing indefinitely or blaming the row.
- A rate limit still behaves as ADR-0028 and `F035` decided: pause, resume,
  no row blamed. This task does not change that case.
- Freeing space - deleting notes, emptying the trash, or `F071` collecting
  - releases a row held for a full account without the user retrying by
  hand.
- ADR-0028 §3 is revised: its list of temporary failures stops saying
  "quota" without qualification, and the revision is recorded in its
  `## Revisions` section per `doc/adr/00-RULES.md`.
- `F035`'s description is corrected where it states the temporary reading
  for storage.

# Open Questions

- **Whether "full" is a third classification or a re-read of temporary.**
  Both satisfy the criteria above; the first is more honest and touches
  more of `F043`'s classifier.
- **The wording on the surface**, which is the one thing here a user reads.

# Evidence

- `doc/adr/0028-outbox-gate.md` - §3, the classification this corrects, and
  `rejected-permanently`, the reason that already exists
- `F043` - the classifier that owns the axis
- `F046` - the held-and-quarantined surface this adds a remedy to
- `F035` - quota enforcement, and the temporary reading it repeats
- `F068` - the per-blob cap that makes `too_large` live in v2
- `F015` - the split that found this gap
