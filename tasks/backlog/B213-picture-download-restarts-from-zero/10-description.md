# Let a large picture arrive on a link that drops before it finishes

# Abstract

When the connection drops partway through a picture download, every
byte already received is thrown away and the next try starts from zero.
On a link that drops more often than the picture takes to download, that
picture never arrives on this device: a 5 MB photo at 50 kB/s takes about
100 s, so on a link that drops every minute each try ends with about
3 MB received and discarded. A person on a train or at the edge of
coverage sees the picture's space empty for good, though the other
device uploaded it.

# Context

Found in `B166`'s preparation (its `30-plan.md`, row 6 of "Open to
veto", and "Finding for the lead"). `B166` stops a slow download from
being cut by a fixed 2-minute bound; it leaves a download that is cut
by the link itself starting from zero.

## What happens today (main `5c730846`)

```yaml
core, the request:
  http.rs:165-179 blob_request: a blob GET is Carries::Download; no
    Range header is ever set on it
core, the read:
  http/native.rs:54-71 exchange: answer.bytes() reads the whole body
    under one timeout; a read error or the timeout gives
    Unreachable::AfterHeaders, and the bytes read so far are dropped
    with the future
  ports.rs:139-160 Response is { status, body } with no answer headers;
    Unreachable::AfterHeaders carries no bytes. The port has no way to
    hand back part of a body
core, the answer:
  transfer.rs:770-813 downloaded(): AfterHeaders on a blob call is
    BlobExchange::BodyLost -> put_off_stalled(address); nothing of the
    body is kept
  transfer.rs:833-856 put_off_stalled: 4 minutes, doubling to an hour.
    The next try asks for the whole blob again
backend:
  AttachmentController.kt:79-86 download returns a ByteArray;
  AttachmentService.kt:123-130 reads the whole row (BlobsRepository.find)
  Spring MVC handles a Range header only for a Resource return value;
  a ByteArray is written whole. So a GET with Range today answers 200
  and every byte, with no Accept-Ranges header. Read in the code and
  Spring's rule; not run against a stack.
wire contract:
  doc/architecture/wire-contract.md:225-228: "a GET that returns those
    bytes unchanged". backend/doc/architecture/api.md:27, :333: 200 with
    the bytes, 410 blob_deleted, 404 blob_not_found. Nothing about Range,
    206 or a partial answer in either, nor in ADR-0014
```

## The fix needs the backend too, and a port change in the core

Resuming is not core-only. Three pieces:

- **backend**: the blob `GET` answers a `Range: bytes=N-` request with
  206 and the bytes from N, and says `Accept-Ranges: bytes`. Returning
  a `Resource` instead of a `ByteArray` gets this from Spring with no
  hand-written parsing. The bytes stay opaque: a byte range of
  ciphertext is not content, so ADR-0001 holds. The column is stored
  `external` (`backend/doc/architecture/persistence.md`, "The blob
  column is `external`"), so a `substring` read in SQL could fetch only
  the asked-for part; whether that is worth doing is the preparer's.
- **wire contract**: `wire-contract.md` and `api.md` gain the ranged
  `GET` and its 206. This is an addition; nothing shipped reads the
  `GET` differently.
- **core**: the `Http` port can hand back the bytes a cut body had
  delivered; the engine keeps them for the address and asks with
  `Range` from where they end; the whole is checked against the address
  as today. The browser's adapter (`F099`) reads the same port rule.

The content address makes the check simple: the kept part plus the rest
must hash to the address, as every download must today. A server or
proxy that ignores `Range` and answers 200 with the whole blob is read
as a fresh whole download.

## What Keep does

Not checked. Nothing found grounds whether Google Keep's Android client
resumes a picture download.

# Open questions

- **Where the received part is kept.** In memory, it survives a drop
  and the retry in the same run of the app, but not leaving the app
  (`B167`'s case, for uploads). On the device's storage, it survives
  both but is a new store, needs a cap and a rule for when it is
  thrown away (a 410, a picture removed, an account left).
- **How a ranged answer is checked.** By status 206 and the final hash
  alone, or also by reading `Content-Range`, which needs the port's
  `Response` to carry answer headers.
- **Whether a drop that made progress keeps the stall's put-off.**
  Today any cut body waits 4 minutes or more (`B166` changes the
  length). A drop after real progress might be retried sooner; a
  resume that is put off for an hour helps little on such a link.
- **Placement.** This task has no milestone. v2.1's goal admits a found
  task only if it loses data or blocks a task already there; its goal
  also names "a dropped link" and "nothing ... stuck for good". A
  picture that never arrives on a link that drops often is stuck for
  good on that device, though not lost: the server still has it. If
  the maintainer reads it that way, it goes to v2.1 after `B166`;
  otherwise v4.

# Related

- `B166` (ready, depends on): bounds a download by progress instead of
  2 minutes and sizes the stall's put-off. This task lands after it and
  builds on its read loop and its put-off.
- `B149` (in progress): how a stalled download is said; a stall ends
  the transfer `Completed`, not offline. Unchanged here.
- `F153` (ready): says on the sync screen what is missing and lets a
  person retry one picture. Today such a retry starts from zero too;
  after this task it resumes.
- `B165` (backlog): downloads waiting behind uploads. A resumed
  download is shorter, so it holds the one transfer in flight for less
  time; the order itself is `B165`'s.
- `B167` (backlog): the same restart from zero, for an upload cut by
  leaving the app.

# Goal

A picture download that is cut after bytes have arrived continues from
where it stopped on its next try, so a picture arrives on a link that
drops more often than the whole picture takes.

# Acceptance Criteria

- The backend's blob `GET` answers `Range: bytes=N-` with 206 and the
  stored bytes from N, unchanged, and a `GET` without `Range` answers
  as today (200, 404, 410). Driven over HTTP in the backend's tests.
- A download whose body is cut after some bytes asks on its next try
  with `Range` from the first byte it lacks, and the picture is stored
  once the whole hashes to its address. Red at the base.
- A ranged answer whose bytes do not complete the address (a wrong
  part, a server that sent something else) is thrown away and the
  picture is asked for whole; nothing that fails the hash is stored.
- A server that ignores `Range` and answers 200 with the whole blob
  still gives a stored picture.
- `doc/architecture/wire-contract.md`, `backend/doc/architecture/api.md`
  and `core/doc/architecture/attachments.md` say how a download
  resumes.
- The core gate in `core/CLAUDE.md` and the backend's tests are clean;
  the core still builds for the browser.

# Evidence

- `B166`'s `30-plan.md`, "Open to veto" row 6 and "Finding for the
  lead"
- At main `5c730846`: `core/crates/keepclone-sync/src/http.rs:165-179`,
  `http/native.rs:54-71`, `ports.rs:139-171`,
  `transfer.rs:770-813, 833-856`
- `backend/src/main/kotlin/com/keepclone/backend/attachment/AttachmentController.kt:79-86`,
  `AttachmentService.kt:123-130`, `BlobsRepository.kt:122-142`
- `doc/architecture/wire-contract.md:225-228`,
  `backend/doc/architecture/api.md:27, 333`; `grep -i range` over
  `doc/adr/0014-*`, `wire-contract.md` and `api.md` finds no ranged
  `GET`
- `roady roadmap search` for "resume", "Range header", "partial body",
  "from zero": no task covers it
