# Stop the blob sweep paying for the whole account on a quiet day

# Abstract

The sweep transfers O(account) every run to answer "nothing to do"

**Deprecated on 2026-09-13.** There will be no sweep left to make cheap.
The 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`, ADR-0014) made
deleting an attachment explicit, and `F084` removes the sweep, its listing
and `:collect` altogether. This task's first open question — whether the
client should hold every blob — was answered yes (`F086`).

# Context

`F071` shipped blob collection. It works and its rails are sound; what it
is not is cheap. Every sweep drains `GET /attachment/blobs` — the account's
**whole** stored set — subtracts the reference set, and on almost every run
finds no orphan and proposes nothing.

That makes it the only part of sync that transfers **O(account) rather than
O(changes)**. A cursor-incremental pull moves almost nothing in the steady
state; this re-enumerates the store each time, and it cannot be made
incremental naively, because a blob stored a year ago becomes an orphan the
moment a note is edited today.

## What it costs, measured

`(hash, size)` JSON at the shape the backend serializes, 500 rows a page:

```text
108 bytes/row measured over the real DTO shape

 attachments  pages    plain     gzipped
       1,000      2   0.10 MB    0.04 MB
      10,000     20   1.03 MB    0.38 MB
      50,000    100   5.16 MB    1.92 MB
     100,000    200  10.32 MB    3.84 MB
```

Two multipliers on top:

- **Response compression is off.** `application.yml` has no
  `server.compression` block and Spring Boot's default is disabled, so the
  plain column is what actually crosses. Measured gzip ratio on hash
  payloads is 2.69x. This is one property and it helps every JSON endpoint.
- **The cadence is per app run, then daily.** Twenty app opens in a day is
  twenty listings, not one. `F071`'s own log records that
  `10-description.md` ("once per app run, and every 24 hours after that")
  and `30-plan.md`'s Risks ("at most daily") disagreed, and the acceptance
  criterion won.

The maintainer's objection, and the one this task exists for: **300 KB a
day, on nearly every day leading to no action at all.**

## The cheap check that already exists

`F027` shipped `GET /account/storage`. It is authenticated, blind, takes no
parameters, and nothing on the client calls it yet:

```json
{"snapshots":{"count":812,"bytes":1210880},
 "blobs":{"count":1240,"bytes":1301184000},"total_bytes":1302394880}
```

`blobs.count` is the size of the stored set. The client already computes the
size of the reference set — `COUNT(DISTINCT ciphertext_hash)` over
`note_attachments`, the same covering index `referencedBlobHashes()` scans.

**The invariant that makes comparing them sound.** In exactly the state the
rails already require — pull drained, nothing quarantined or held, outbox
empty — `|stored|` and `|distinct referenced|` must be equal. Dedup does not
break it: one blob referenced by three notes is one distinct hash and one
stored row. So a difference in the counts is a sound trigger, and one gate
catches **both** directions:

```text
stored > referenced   ->  an orphan exists         (the proposal)
referenced > stored   ->  the account lost a blob  (the heal)
equal                 ->  nothing to do, and nothing possible
```

The heal therefore stays effectively unconditional. It is conditioned only
on "there is some discrepancy", which is precisely when it could have work.

## What is a fact, and what is not

```yaml
facts:
  - the wire figures above are measured, not estimated
  - GET /account/storage exists, is blind, and no client code calls it
  - the |stored| == |distinct referenced| invariant holds in the
    rail-satisfied state
  - server-side response compression is currently off
  - the only writers of the local `blobs` table are BlobService.attach and
    BlobService.open, so it mirrors what this device sealed or drew --
    never what the account stores
  - `frontend/doc/architecture/attachments.md` states that nothing evicts a
    blob, so the local cache already grows monotonically toward the
    reference set for anything ever drawn

known_hole:
  a compensating pair -- exactly one orphan AND exactly one missing blob --
  leaves the counts equal and hides both. Neither rare enough to ignore
  outright: a detach on one device plus the residual upload race on another
  produces it. Comparing `bytes` as well would nearly eliminate it, but the
  client CANNOT: a note's attachment entry carries mime/width/height and
  never a size, so the client does not know the byte size of a referenced
  blob it has never fetched. Count only.

assumption_to_check:
  that a rare full listing is the right way to close that hole, rather
  than a server-side digest or something else. Not established.
```

## The design space, as it stands today

None of these is decided. They are what the session that produced this task
had reached, and the point of the task is to go further:

```yaml
a_cheap_check_then_the_listing:
  shape: /account/storage each interval; the full listing only when the
    counts disagree; a rare full listing as a backstop.
  cost: client-only, no backend change, uses a built endpoint.
  open: the interval (daily is ~0.5 KB/day and reclaims within a day;
    hourly is ~12 KB/day and reclaims within the hour -- headers dominate
    either way), and whether the backstop is needed.

b_a_stored_set_digest:
  shape: the server answers an order-independent digest of its stored
    hashes (XOR or sum, plus the count); the client digests its reference
    set and compares. No compensating pair, so no backstop needed.
  cost: a backend change -- a new field or endpoint, and ideally a column
    on `accounts` maintained incrementally rather than a scan per request.
  note: strictly better than the count. Rejected for F071 only because it
    spans two repositories; that objection does not bind this task.

c_a_candidate_ledger:
  shape: orphans are CREATED by events a client sees -- a detach, a purge,
    or a remote record arriving with a shorter attachments list. Record the
    hashes that lost their last reference and propose those.
  cost: more code than (a).
  weakness: it does not remove the listing, because the heal still needs
    the stored set; it is per-device and lossy, so a device wiped between
    detaching and proposing leaks the orphan; and the freed-bytes figure
    has no source.

d_a_local_mirror_of_the_stored_set:
  shape: keep the account's stored set in a local table, ask the server
    only for what changed, reconcile occasionally.
  cost: needs a time-ordered listing cursor on the backend -- today the
    listing is keyset by hash -- plus a rule for blobs a sibling's sweep
    collected.
  note: this is what genuinely removes the O(account) transfer rather
    than making it conditional.

e_hold_every_blob_locally:
  see the section below. It would delete this task's premise rather than
  optimise it.
```

## Should the client hold every blob at all?

Raised by the maintainer, and it is the question that could make everything
above moot rather than one more option beside them.

**Today** `ADR-0014` states: *"Blob bytes are fetched lazily — only what
something is about to draw. A device holds the whole reference set while
caching almost none of it."* That lazy fetch is the reason the local `blobs`
table is not the stored set, and therefore the reason the sweep needs the
wire at all.

**If a device held every blob**, the local table would *be* a mirror of the
stored set, and orphan detection would be a local join costing nothing. The
sweep's transfer problem disappears instead of being reduced.

What has to be weighed, and none of it is settled:

```yaml
for:
  - the sweep becomes local, and this whole task collapses into one query
  - this is an offline-first app, and a note whose picture cannot be drawn
    offline is a real gap rather than a subtlety
  - the cache already grows monotonically -- nothing evicts -- so on a
    long-lived device the difference is smaller than it first looks
  - it would also close the heal cheaply: a blob the device holds and the
    account lost is visible without asking

against:
  - a blob is capped at 10 MiB. 10,000 attachments is up to ~10 GB, which
    is not a phone. The ceiling is the account's, not the device's.
  - it inverts an explicit claim in ADR-0014, so it is an ADR revision and
    not an implementation choice
  - a fresh enrolment would download the account's whole blob store before
    it is useful, which is the opposite of what lazy fetching bought
  - metered connections

middle_ground_worth_examining:
  - per-platform: desktop holds everything, mobile stays lazy. Then only a
    desktop can sweep locally, and a mobile-only account still needs a wire
    mechanism -- so it does not remove the need for (a)-(d), only the
    frequency.
  - a size budget with eviction, which `attachments.md` already anticipates
    ("a budget can be added later without changing anything here"). Note
    that eviction and "the local table is the stored set" are mutually
    exclusive.
  - prefetch what is likely to be drawn -- recent notes, pinned notes --
    rather than everything or nothing. This helps offline-first without
    claiming to mirror the store.
```

This wants a `design-sparring` session before it is a plan. It reaches
`ADR-0014`, the caching model in `frontend/doc/architecture/attachments.md`,
and `F069`'s pipeline.

# Open Questions

1. **Should the client hold every blob, some, or only what it drew?** The
   section above. It is upstream of everything else here: answered "every
   blob", most of this task disappears. Reaches `ADR-0014`.
2. **Cheap check, digest, or local mirror** — (a), (b) or (d)? (a) is
   client-only and available now; (b) is sounder and needs the backend;
   (d) removes the O(account) transfer rather than making it conditional.
3. **Is a rare full listing the right backstop**, or does the compensating
   pair only matter if the answer to 2 is (a)? A digest has no such hole.
4. **What is the interval**, and is it durable across app runs? `F071`'s
   cadence lives in memory, so relaunching re-runs the sweep; making the
   `last_blob_sweep` row gate it is a small change with a latency cost that
   `Reclaim now` already covers.
5. **Where does the freed-bytes figure come from** once there is no
   listing? `:collect` answers with hashes, not sizes. Options: carry sizes
   locally where known (partial, so misleading), report a count instead of
   bytes, or widen `CollectBlobsResponse.collected` to `(hash, size)` —
   which is a backend change and would want the maintainer.
6. **Should response compression be turned on regardless?** One property,
   2.69x measured, helps every endpoint. Arguably its own task rather than
   this one's.

# Goal

Make a sweep that finds nothing cost approximately nothing, so that
reclaiming storage stops scaling with the size of the account and starts
scaling with what actually changed — without weakening any of the five
rails that keep it from deleting a live blob.

Decide, with the maintainer, whether the client's lazy blob cache is still
the right model; that answer determines whether this is an optimisation or
a deletion.

# Acceptance Criteria

- A sweep on an account where nothing has changed transfers a bounded
  amount independent of how many attachments the account holds.
- A sweep still collects every orphan it collects today, and still heals
  every missing blob it heals today, on the run after the one that detects
  the discrepancy at the latest.
- The five rails of `ADR-0014` are unchanged. Nothing here weakens the
  conditions under which a device may propose.
- Whatever detects "there is something to do" is sound in the direction
  that matters: it never reports "nothing to do" in a way that can lose a
  blob permanently. A detection hole that only *delays* a sweep is
  acceptable and is written down as such.
- The sync screen still says when this device last reclaimed and what it
  freed, or the task records what that sentence becomes and why.
- `ADR-0014` is revised if the mechanism changes, and
  `frontend/doc/architecture/attachments.md` describes what actually runs.
- If the answer to open question 1 changes the caching model, `ADR-0014`'s
  lazy-fetch claim is revised rather than contradicted in silence.

# Evidence

- `frontend/lib/sync/domain/blob_collector.dart` — `sweep`, and
  `_transport.storedSet()` as its unconditional first call
- `frontend/lib/sync/domain/blob_transport.dart` — `storedSet()` walks
  every page of the listing
- `backend/.../attachment/AttachmentProperties.kt` — `listPageSize = 500`
- `backend/.../account/AccountStorageController.kt` and
  `AccountStorageService.kt` — the blind `(count, bytes)` the cheap check
  would read; shipped by `F027`, uncalled by any client
- `backend/src/main/resources/application.yml` — no `server.compression`
  block, so the default (off) stands
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` — "Finding an
  orphan costs no bytes" is true of blob bytes and not of the listing;
  "Blob *bytes* are fetched lazily" is the claim open question 1 reopens
- `frontend/doc/architecture/attachments.md` — "Nothing evicts a blob", and
  the sweep section `F071` wrote
- `F071` — the sweep as built, and its log's note on the two cadences
- `F077` — the neighbouring quota-UX task; related but disjoint, it is
  about what a user is told, not what the sweep transfers
