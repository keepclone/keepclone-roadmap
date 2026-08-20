# Shorten the rank strings that reordering grows

# Abstract

Ranks grow a character every fourth drag, and nothing shortens them

# Context

`F026` built everything in ADR-0015 except this. Every note is minted with
a rank, the notes list starts on that order, and a drag writes one rank
between the two notes a card came to rest between. What no code does is
shorten the strings again, and ADR-0015's `built_note` now names the
rebalance as the only missing part of that decision.

## Why they grow

A rank is a lexicographic string, and `rankBetween(prev, next)` finds one
that sorts between its two bounds (`frontend/lib/core/util/rank_between.dart`).
Its own doc states the worst case: inserting repeatedly at the same
position lengthens the string by about one character every fourth
insertion. Nothing bounds that, and nothing measures it.

Two things make the growth cost more here than it would elsewhere. A note
syncs as one whole snapshot (ADR-0011), so a longer rank rides in every
future version of that note's payload; and a rank is ciphertext to the
server, so nobody can look at an account and say how long they have got.

## The procedure ADR-0015 specifies

Treat it as a **history-preserving rewrite, not a new version**. Compute
fresh short ranks for every note, push the rewritten snapshots, then call
`POST /sync/snapshots:purge` with the superseded sequences, so history
gains nothing and storage ends up lower after GC. It is explicit and rare,
never opportunistic — it touches every note, and therefore re-uploads every
body.

Dropping rows out from under a device whose cursor is behind is safe in
this one case, and only because the replacement is content-identical apart
from the rank.

## What `F026` corrected, and this task inherits

The ADR used to say the rebalance holds the account's advisory lock.
**No lock spans it, and none can.** `SyncService.purgeSnapshots` does take
one, through `SnapshotsRepository.lockAccount`, but it is
`pg_advisory_xact_lock` — held for that one request's transaction and
released with it. The rebalance is therefore a sequence of ordinary
requests, each serialized on the account's lock server-side and none of
them serialized against the next.

## Ties

Two notes can legitimately hold the same rank: minting is deterministic, so
two devices that were offline when they made their first note compute the
same string, and the query breaks the tie by `id`. `F026` accepted that and
wrote down the one thing it costs — a drop *between* two identically ranked
notes cannot be expressed and lands beside the pair. A rebalance is the one
pass that could remove those ties, or deliberately keep them.

# Goal

An account whose rank strings have grown is rewritten short again, without
adding a version to any note's history and without losing an edit made
while it ran.

# Acceptance Criteria

What is known now. The open questions below are why this is not more.

- Every note's rank is rewritten to a short string that preserves the order
  the account is already in — over **every** note, archived and trashed
  included, because that is the set a mint reads its bound from
  (`NoteRepository.lowestRank`).
- **No note gains a version.** The rewritten snapshots are pushed and the
  superseded sequences purged, so a history view shows what it showed
  before.
- Nothing about a note changes but its rank. The payload is otherwise byte
  for byte what it was, which is the only reason ADR-0015 calls dropping
  rows out from under a lagging device safe here.
- **No client-side lock is added and none is claimed.** ADR-0015's
  corrected wording holds: the procedure is a sequence of ordinary
  requests.
- It runs only when something asks it to, never opportunistically.
- Covered by tests: the rewrite preserves the order over a seeded account;
  a purge that names the superseded sequences and no others; and whatever
  the concurrency answer turns out to be (see below).

# Open Questions

None of these was settled with the user. The first two would change this
task's shape rather than its plan.

- **What triggers it, and does anybody see it?** ADR-0015 says "a rare,
  explicit maintenance action". Explicit to whom — a developer with a
  command, or a user with a settings entry? A user-facing trigger gives
  this a surface, a name in the user's words, and a progress state for an
  operation that re-uploads every note.
- **What says it is worth running?** Nobody has measured a rank string in a
  real account. The cheap answer is local — the longest rank on this device
  — and the thorough one is the storage figure `F027` would expose. The
  ADR's own growth claim is typed `empirical` but came from the algorithm
  rather than from a corpus.
- **What happens to an edit made while it runs?** `F026` established that
  no lock spans the procedure. A note edited between its rewrite and the
  purge has a version the rebalance never saw. Whether that is simply fine
  — it is a later version, and last write wins — or whether the purge can
  name a sequence it should not, is not worked out.
- **Does a half-finished pass have to resume?** A bulk operation over every
  note can fail in the middle and leave an account half-rewritten. The
  order is still correct at every point, since each note's new rank
  preserves its position, so this may need nothing at all — or it may need
  a resumable cursor, which is a different task.
- **Do the ties survive?** A rebalance could give every note a distinct
  rank and make "a drop between two equal ranks" unreachable, or keep the
  pairs and leave that trap standing.
- **Does the trash take part?** A trashed note has a rank and no position
  anybody looks at, and it is due to be purged anyway. Rewriting it spends
  an upload on a note that is leaving.

# Evidence

- ADR-0015 §Rebalancing — the procedure, and the corrected account of the
  lock. `built: partial`, and `built_note` names this as the missing half
- `frontend/lib/core/util/rank_between.dart` — the growth claim, in the
  algorithm's own doc, and the note that a rebalance is possible
- `frontend/doc/architecture/notes-list.md`, "What this leaves for later" —
  where the rebalance is named as unbuilt with no task
- `doc/architecture/scope-and-limits.md` and
  `frontend/doc/architecture/scope-and-limits.md` — both name it as what is
  left of ADR-0015
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:244` —
  `purgeSnapshots`, the endpoint the procedure calls, and the
  transaction-scoped lock it takes
- `F026` — its result and log, where the lock wording was corrected and the
  tie was accepted
- `F027` — the blind storage-metrics endpoint that could answer the second
  open question
