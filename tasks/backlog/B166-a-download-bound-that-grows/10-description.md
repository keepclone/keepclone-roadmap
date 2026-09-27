# Let a large picture come down on a slow link

# Abstract

A picture download spends its bytes in the body phase, and that phase
keeps the fixed 2-minute bound (`RequestBounds::picture`): 10 MiB at
about 85 kB/s. On a slower link a large picture's body is cut off every
time (`BodyLost`), the address is put off for 4 minutes, doubling to an
hour, and the picture never comes down. `F150` (D5) grew the upload's
bound with its bytes and left the download's fixed, naming this a
finding; the stall put-off is sized against the fixed bound, so it
would have to grow with it.

# Context

Found in `F150`'s execution (its `50-result.md`, "Findings to file",
`downloads_fixed_bound`; D5 in its plan). Read on
`feat/F150-park-the-transfer-pass`.

```yaml
core/crates/keepclone-sync/src/ports.rs (F150):
  101-126  headers_for: an upload's bound grows with body_length
  128-133  body_for: Carries::Download => self.picture (fixed)
core/crates/keepclone-sync/src/transfer.rs (F150):
  53-64    FIRST_STALL_WAIT_MILLIS: "A stall costs the call the
           picture's whole bound (2 minutes) ... Twice the picture bound
           caps the share at a third on the first repeat"
  66-68    LONGEST_STALL_WAIT_MILLIS: an hour
core/doc/architecture/sync.md (F150) 1039-1042: "A download's body keeps
  the fixed bound: a download that stalls has a put-off of its own
  sized against it"
frontend/lib/core/network/api_timeouts.dart:39-45: the old client's
  blobBodyTimeout, the same 2 minutes: not a regression
```

## Why v2.1

85 kB/s is under 0.7 Mbit/s: a weak 3G or an EDGE link, not an ordinary
phone link, where 10 MiB comes down well inside 2 minutes. The old
client stopped at the same size. It is a real limit, not a v2.0 one.

## Neighbours

- `B149`: how a stalled download is *said* (offline today). This task
  is what makes a slow download a stall in the first place; the two
  touch the same answer (`BodyLost` on a GET) and may land together.
- `B164`: a no-progress bound for uploads would serve downloads too
  (a slow body that keeps arriving is not a stall).

## Open questions

- The shape: the body bound grown from the answer's `Content-Length`
  at a floor rate (the server sends it for a blob; the browser's
  `fetch` exposes it too), or a no-progress bound (`B164`'s), which
  needs no size.
- How the stall put-off is re-sized so a slow picture does not take
  most of each transfer (its doc's "a third on the first repeat").

## Widened, 2026-09-27: a raised cap brings the limit to ordinary links

Found in `T048`'s execution (its `50-result.md`, "Follow-up and
findings"). `T048` makes the per-blob cap the server's to set
(`KEEPCLONE_ATTACHMENT_MAX_BLOB_SIZE`) and publishes it on
`/server/info` as `max_blob_bytes`, which the core stores
(`keepclone-sync/src/limits.rs`). The upload's bound grows with its
bytes (`ports.rs:102-111` on `feat/T048-retry-a-refused-attachment`);
the download's is still the fixed 2 minutes (`picture: 120 s`,
`ports.rs:92`), sized for the 10 MiB default.

"Why v2.1" above rests on that default: 85 kB/s is a weak link. At a
cap of 50 MiB the same 2 minutes needs about 440 kB/s (3.5 Mbit/s),
which an ordinary phone link indoors often is not; a server configured
that way stores pictures its own devices uploaded and some of them
can never fetch. The limit is then set by the operator's cap, not by
a bad link.

This adds a third candidate to the shape: size the download's bound
from the published cap at the floor rate (the core holds it after
`T048`), beside `Content-Length` and a no-progress bound. Whichever
shape is taken has to hold for a picture at the cap the server
publishes, not only at 10 MiB. No dependency is added: the
`Content-Length` and no-progress shapes need nothing from `T048`.

# Goal

A picture that is arriving, however slowly, is not cut off by a bound
chosen for a faster link, and a download that has truly stalled still
ends and is put off.

# Acceptance Criteria

- A test over a local socket that serves a large blob's body slower
  than 85 kB/s but steadily: the download completes. Red on F150's tip.
- A body that stops arriving still ends `BodyLost` within a bound that
  does not grow without limit.
- A steady download of a picture at a raised cap (a published cap
  above 10 MiB, say 50 MiB, served at the floor rate) completes: the
  bound follows the picture's size, not the default cap's.
- The stall put-off's doc and figures agree with the new bound.
- `core/doc/architecture/sync.md`'s bounds section and
  `attachments.md`'s download answers say how a download is bounded.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `50-result.md`, "Findings to file" (`downloads_fixed_bound`);
  `30-plan.md`, D5
- `core/crates/keepclone-sync/src/ports.rs:101-133`,
  `transfer.rs:53-68`, `core/doc/architecture/sync.md:1039-1042` (on
  F150's branch)
- `frontend/lib/core/network/api_timeouts.dart:39-45` (at d4517683)
- `T048`'s `50-result.md`, "Follow-up and findings" (a raised cap
  outgrows the download bound); `core/crates/keepclone-sync/src/ports.rs:92, 102-111`
  and `limits.rs` on `feat/T048-retry-a-refused-attachment`, 2026-09-27
- Depends on `F150`: the bounds rule it rewrote
