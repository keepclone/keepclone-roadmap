# Let a large picture download on a slow link

# Abstract

A picture download gets a fixed 2 minutes, so on a link slower than
about 85 kB/s a 10 MiB picture is cut off every time, retried after
waits growing to an hour, and never arrives. If the server is set to
allow larger pictures, ordinary phone links fall short too: at 50 MiB
the same 2 minutes needs about 3.5 Mbit/s, so some pictures one device
uploaded can never be fetched by the others. Uploads already get more
time for more bytes; downloads do not.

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

- `B149` (in progress): how a stalled download is *said*. It makes a
  stall end the transfer `Completed` and leaves the put-off's lengths
  to this task. This task rebases onto it.
- `F153` (ready): writes the stall's time in `put_off_stalled`, the
  function whose length this task changes. This task lands after it.
- `B164` (backlog): a no-progress bound for uploads. This task builds
  the download half and the figure both use.
- `B178` (backlog): how many downloads go out at once. A cut that this
  task removes was metering them by accident (see the plan's Risks).
- `B165`, `B167`, `B211`: the transfer's order, a cut on leaving the
  app, and a slow *upload* reading offline. Not changed here.

## Decided (preparation under a lead, 2026-10-09; open to veto)

- **Decided: the shape is a no-progress bound.** A download's body
  ends when no byte has arrived for 30 s, whatever its size and
  however long it has run. No bound grows with the picture's size,
  so a picture at any cap the server publishes is covered, and the
  answer's `Content-Length` and the published cap are not read for
  it. This is how Android's usual HTTP clients bound a download (a
  per-read timeout, no whole-call timeout). An upload keeps its
  grown bound: its progress cannot be seen without `B164`'s body
  wrapper.
- **Decided: a stall's put-off is at least twice what the stall
  cost.** A stall can now cost minutes before it ends, so a fixed
  4 minutes no longer keeps the stalling picture to a third of the
  transfer's time. The wait is the larger of today's (4 minutes,
  doubling to an hour) and twice the time from the call to its end.

The defaults and their alternatives are in `30-plan.md`, "Open to
veto".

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

Whichever shape is taken has to hold for a picture at the cap the
server publishes, not only at 10 MiB. The no-progress bound decided
above needs no size at all, so nothing from `T048` is read.

# Goal

A picture that is arriving, however slowly, is not cut off by a bound
chosen for a faster link, and a download that has truly stalled still
ends and is put off.

# Acceptance Criteria

- A download whose body arrives steadily but slower than the fixed
  bound allows (under 85 kB/s for 10 MiB, scaled in a test) completes.
  Red at the base.
- A download whose body stops arriving ends `BodyLost` within the
  no-progress bound, whatever the picture's size and however long it
  had been arriving. A record call's body and an upload keep the
  bounds they have.
- A steady download of a picture far above the default cap (50 MiB,
  or its scaled equivalent) completes: no bound is sized for the
  default cap.
- A stalled picture is put off for at least twice what its stall cost,
  and never less than today's wait; the put-off's doc and figures
  agree with it.
- `core/doc/architecture/sync.md`'s bounds section, `attachments.md`'s
  download answers and stall section, and `mobile/doc/architecture/
  sync.md`'s "a stall can hold it for two minutes" say how a download
  is bounded now.
- The core gate in `core/CLAUDE.md` is clean, and the core still
  builds for the browser. No message, binding or migration change.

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
- At main `5c730846`: `ports.rs:129-134` (`body_for`: a download's
  body is `picture`, 120 s), `http/native.rs:54-71` (`exchange` reads
  the body with `answer.bytes()` under one timeout),
  `transfer.rs:57-75, 833-856` (the stall's lengths and
  `put_off_stalled`); `reqwest` 0.13's `Response::chunk()` needs no
  extra feature (`bytes_stream()` does)
- `B149`'s `30-plan.md` (Boundaries: "re-sizing the put-off is
  `B166`'s"); `F153`'s `30-plan.md` (row 13, Boundaries)
