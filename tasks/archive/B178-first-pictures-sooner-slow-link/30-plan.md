# B178 plan

## Open to veto

Prepared under a lead at main `58f8009c` (with `B164`), with no
maintainer in the session, against main plus what `F153` and `B166`
add (below). Each row is the default taken; the task follows it unless
the maintainer says otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | **A cap and an order**: at most `2` drawing downloads out at once; the rest wait in the application | Two is enough to hide a request's round trip on a fast link (one in flight while the other's headers come), and keeps the first picture to about two pictures' time on a slow one. Chosen, not measured | `1`: first picture soonest, but one stalling picture holds every tile until its bound ends it, and a fast link idles between calls. `4` (Android loaders' usual pool): first picture at about four pictures' time |
| 2 | **The ask made last goes next** (most recent first) | No ask is ever withdrawn (row 3), so the screen the person is on now is the last one asked for. Opening a note asks again for its pictures at the editor's width, and those go first; so does `F153`'s tap to try a picture again | The ask made first goes first: a screen fills top to bottom, but after a scroll or opening a note, everything scrolled past goes before it |
| 3 | **An ask that left the screen stays queued, and is answered in its turn** | The shell cannot say a tile left (a `Command` and a shell change: wider than this task). On a phone the full copy downloads every picture anyway (ADR-0014 §8), so the queued ask costs no extra bytes; at its turn it is answered from the device if the picture landed meanwhile | A command withdrawing an ask, sent when a tile is disposed: a message, a binding regeneration and a shell change |
| 4 | **One download per picture.** An ask is not sent while a drawing's download of the same picture is out; at its turn it is answered from what that one left | Two asks for one picture are ordinary (a card tile and the editor are two keys), and a second download of a picture already half down costs the whole picture again on the slow link | Send both, as today |
| 5 | **While a drawing's ask is queued or out, the transfer downloads no picture**; its uploads, the free and the limits read go on. The hold is read from the asks the application holds at each step, and nothing is stored for it | ADR-0014 §8 puts the transfer's downloads "behind ... anything a drawing is waiting on"; this makes "behind" hold for the link, not only for the queue's order. Read fresh, it cannot outlive the last ask | **Skip only**: the transfer leaves out the pictures a drawing has queued or out and downloads others. Simpler predicate; the tiles then share the link with one background picture (a third of it, with row 1) |
| 6 | **A drawing's download is started when it goes out**, not when it is asked for: its `sent_at` is the clock then, and the device is checked again first. The ask still marks the picture as wanted at once | With `B166`, a stall's put-off is twice its cost from `sent_at`; a `sent_at` from the ask would count the time in the queue as the stall's | Keep the request made at the ask and stamp the time at sending |
| 7 | **`Application::dispatch`'s path stays uncapped** | It drives one command's call in place, for a caller with nothing else to serve (tests, the account's one-call `attachment_bytes`); it never has two out | Route it through the cap |
| 8 | **The device check stays a criterion**, run in the lead's emulator batch with `D048`'s findings written into this plan | The task exists for what a person sees on a slow link; the host proves the cap and the order, and only a link shows the time. `B169`'s run, the only evidence, may not have been shaped at all (`D048`) | Offer the run for a later batch and close on the host tests |
| 9 | **No ADR edit.** ADR-0014 §8's order is kept and made stricter in time (row 5) | Nothing it decided moves | An ADR-0014 revision entry naming the hold |
| 10 | (executor) **The split**: the engine's `want_download` (check, stall put-off, mark wanted, no request) under `download_start`; the account's `attachment_bytes_asked` at the ask, `attachment_bytes_start` at the turn. A queued ask is `Waiting::Drawing`, an ask out `Waiting::Bytes` | Each half reuses what the whole did; the one-call paths (`Account::attachment_bytes`, `download_blob`) are unchanged | The whole start at the turn plus a separate "mark wanted" at the ask |
| 11 | (executor) **The hold is a `Drawings` value** passed to new engine entries `transfer_start_beside` / `transfer_answer_beside`, written onto the plan as each step starts. The old entries pass `NoneWaiting` | No field on the engine and none that a forgotten reset could leave set; the engine's tests and `transfer_pass` keep their signatures | A transient field on `SyncEngine` set and cleared around each step |
| 12 | (executor) **A second ask for a picture told "not yet" goes out after the first's answer** (one after the other, not at once) | A drawing ignores a 404's wait today; answering it from that wait changes every drawing's reply, outside the Boundaries | Answer the waiting ask `BlobNotYetStored` from the 404's wait, with no GET |
| 13 | (executor) **D9 is in `tests/session.rs`** | `refuse_parked` is reached only through a session's sign-out | — |

## Held for the maintainer

None. No ADR is broken: ADR-0014 decides the transfer's order and a
drawing's place before it (§6, §8), not how many drawings go at once;
ADR-0032 is not touched (no status field moves, and the transfer still
ends `Completed` when it has nothing it may download).

**RFC010 does not change this plan.** A drawing's download is parked on
its own call beside the transfer (`calls.rs:220-234`), not one of the
transfer pass's turns, so whether a pass alternates (RFC010 a), keeps
uploads first (d) or anything between, the cap, the order and the
same-picture rule are the same. The hold (row 5) is one predicate that
makes "a download is owed" false while a drawing waits: under a, a pass
then takes an upload's turn; under d, nothing changes. `B165`'s plan
row 5 names this task as the place a shown picture's priority is
decided; the answer is rows 2 and 5: a shown picture never waits for
the transfer, and the transfer's downloads wait for it.

## Analysis

What happens at `58f8009c` when a screen draws pictures this device has
not got:

```yaml
mobile/lib/notes/pictures/blob_image.dart:50-54: each image key loads
  through core.attachmentBytes(hash). A card tile is ResizeImage over
  BlobImage at the box's width, the editor another width, the viewer
  BlobImage whole: three keys, three asks for one picture. ImageCache
  dedups only an equal key. No timeout on the Dart side
application/calls.rs:
  serve 132-156: AttachmentBytes -> bytes(), answered Now or Later
  bytes 220-234: account.attachment_bytes_start -> Answered, or Call
    { request, sent_at } parked as Waiting::Bytes { address, sent_at }
  take_call 185-198: the record call, the transfer call, then the
    first parked entry (BTreeMap by parked id, so oldest first) whose
    request is still held; no count
  take_parked_call 211-216: hands one parked command's call; used by
    take_call and by dispatch (161-180), the in-place path
  command_arrived 306-344: Bytes -> attachment_bytes_answered(address,
    sent_at, answer), deletion_learnt on BlobDeleted, restate
  refuse_parked 273-279: only from Session::closing; the account and
    its engine go with it
account/attachments.rs:220-235 attachment_bytes_start: held bytes or a
  deletion -> Answered; engine.download_start -> Call or PutOff
keepclone-sync transfer.rs:
  download_start 579-602: refuses a non-address; inside a stall's
    put-off answers unreachable with no request; marks the address in
    wanted_blobs (ask_again_at now, waited 0); makes the GET; sent_at
    is now
  download_answer 611-621 -> downloaded 798-844: stores bytes with
    sent_at, wait_longer(address, sent_at) on 404, put_off_stalled on
    a lost body; removes wanted and stalled entries on bytes or 410
  next_download 449-469: none before pulled_to_end; the queue is
    download_queue(by_recency) = wanted first, then the rest on a
    device that keeps every picture; owes_download per address
  owes_download 771-796: refused, put off, inside a 404's wait,
    deleted, or held -> not owed. Nothing reads a drawing's call
bindings/flutter/src/actor.rs:438-463 follow_the_calls: every call
  take_call hands is spawn_local'd at once; calls aborted only when no
  longer in calls_in_flight
```

So a list of N missing pictures puts N GETs on the link at once, plus
the transfer's one, which fetches a wanted picture first: often one a
tile already has out. Every one shares the link.

Arithmetic, not measured (389 KB is about 3.1 Mbit; 160 kbit/s alone
is about 20 s of payload; `B149` measured about 33 s for one transfer
download on such a link):

```yaml
today, after B166 (no whole-body bound): 19 tiles plus the transfer
  share the link; each finishes near 19 x 20 s, about 6 minutes, and
  the first only a little before the last
today, before B166: each tile gets about 8 kbit/s, has about 1 Mbit
  of 3.1 at 2 minutes, and is cut, thrown away and put off 4 minutes
with this task: two out, the transfer held; the first two tiles at
  about 40 s (60 s at B149's measured rate), then two more every
  40-60 s, the last asked first
```

What the tasks landing first add, assumed here and re-checked after the
rebase:

```yaml
F153 (branch feat/F153-sync-screen-says-what-is-missing, read at
  8f3c421d):
  calls.rs: try_picture_again (TryPictureAgain, served Now);
    command_arrived's Bytes arm pushes AttachmentsArrived { hashes:
    [address] } when the bytes landed, before the restate
  transfer.rs: Stall { wait, stalled_at } in stalled_blobs;
    put_off_stalled writes it; end_picture_wait(address);
    stall_put_off reads stall.wait
  account/attachments.rs: AttachmentsNotOnDevice, end_picture_wait,
    missing_attachments
  tests/application_transfer.rs: C1-C4 added
B166 (ready): put_off_stalled takes the call's sent_at and waits at
  least twice now - sent_at; a download's body has only a 30 s
  no-progress bound. ports.rs, http/native.rs, transfer.rs
  (put_off_stalled, the stall figures' docs, download_start's comment
  about "a picture bound of the link"), attachments.md's download
  paragraph and stall trap, sync.md's bounds trap
```

## Implementation Strategy

1. **The queue (`calls.rs`).** A drawing's ask that cannot be answered
   now is parked as today, but its download is not made yet: it waits
   in the parked set. `take_call`, after the record and transfer calls
   and the other parked commands (which keep going at once), hands out
   a drawing's download only while fewer than `2` are out, and picks
   the one asked last among those whose picture has no drawing's
   download out (rows 1, 2, 4). The figure is a named constant beside
   the module, with its reason in its doc.
2. **The turn (`calls.rs`, `account/attachments.rs`, `transfer.rs`).**
   At its turn the ask is started: the device is read again, and a
   picture that is here, answered deleted, or inside a stall's put-off
   is answered now without a request (the reply goes to
   `take_answers`, as any parked command's does); otherwise the GET is
   made and `sent_at` is the clock now (row 6). The ask itself, when
   parked, still marks the picture as wanted, so the doc's "asking also
   puts the address on what a pass fetches" stays true. The executor
   picks the split of `attachment_bytes_start` / `download_start` (one
   half at the ask, one at the turn, or the whole start at the turn
   plus a mark at the ask).
3. **The hold (`application/transfer.rs`, `account`, `transfer.rs`).**
   Before each transfer step (`transfer_start`, `transfer_answer`) the
   application says whether a drawing's ask is queued or out, read
   from its parked set; the engine's "next download" answers none
   while one is (row 5). The flag lives only for that step. Where
   `B165` has landed, the hold sits where every reader of "a download
   is owed" sees it.
4. **Docs**, listed under Files.

Rejected on the way:

- **The cap in the actor's spawn** (`actor.rs`): the browser's binding
  would need its own, and no core test could drive it.
- **A drawing's download routed through the transfer** (one call at a
  time, wanted first): it would wait behind the person's own uploads
  and the transfer's budget.
- **An engine-side count of drawings out**, raised at a start and
  lowered at an answer: a path that forgets to lower it stops every
  later transfer download for the life of the process. Row 5's flag is
  read fresh instead.
- **Joining a second ask to the first's call** (both answered from one
  answer): row 4 gets the same effect with the turn's re-read and no
  second kind of parked entry.

## Claims the tests must prove

The executor picks the mechanism and the mutation for each; each must
fail when what it guards is broken. Drawings are driven the binding's
way, `serve` then `take_call` and `arrived`, holding a call by not
polling it (as `application_transfer.rs` already does); `send` goes
through `dispatch`, which row 7 leaves uncapped.

```yaml
core (keepclone-core/tests/application_transfer.rs, beside
  a_drawing_of_a_stalled_picture_is_refused_offline_and_asks_once;
  TwoDevices, FakeServer, the manual clock):
  D1: with more asks for different missing pictures than the cap,
      take_call hands out exactly the cap's number of picture GETs and
      no more until one answers; every ask is answered with its bytes
      in the end. Red at the base.
  D2: when one answers, the next GET handed out is the ask made last
      among those waiting. Red at the base (the base hands out the
      oldest).
  D3: an ask waiting its turn whose picture landed meanwhile (another
      ask's download of it) is answered with those bytes, and no GET
      for it is ever sent. Red at the base.
  D4: two asks for the same picture never have two GETs out at once.
      Red at the base.
  D5: while an ask is queued or out, a transfer pass that owes
      downloads asks the server for no picture, and still sends an
      upload it owes; once every ask is answered, the next transfer
      downloads. Red at the base.
  D6: a drawing's download whose body stalls after waiting in the
      queue is put off from when it went out, not from the ask (with
      B166: a wait of the first figure, not twice the queue time); the
      drawing is refused offline as today.
  D7: while asks wait beyond the cap, a keystroke (an Edit) and a
      Status are answered Now.
  D8: every existing drawing test, through dispatch, passes unedited:
      a_drawing_of_a_stalled_picture_is_refused_offline_and_asks_once
      and the tests in tests/attachments.rs and application.rs that
      draw.
  D9: an account closed with asks queued answers each Refused
      NoAccount, as a parked command is today.
sync (keepclone-sync/tests/attachments.rs), only if the hold's
  predicate is an engine method a test can reach without the
  application:
  S1: with the hold on, a transfer pass downloads nothing and ends
      Completed; with it off, the same pass downloads as at the base.
binding: the actor's tests in core/bindings/flutter/src/actor.rs pass
  unedited (a stand-in, so they say nothing of the cap).
```

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/calls.rs:
  module doc (take_call's order and the cap); the constant; Parked /
    Waiting::Bytes (a queued ask has no request yet, or keeps the
    address only); take_call; bytes; the turn's start; command_arrived
    only if the turn's re-read needs it; take_parked_call (the turn's
    start, uncapped, row 7); a reader "a drawing is waiting" for the
    hold
core/crates/keepclone-core/src/application/transfer.rs:
  transfer and transfer_arrived hand the hold to the account
core/crates/keepclone-core/src/account/attachments.rs:
  attachment_bytes_start split (ask / turn), its doc; transfer_start
    and transfer_answer carry the hold, or a setter beside them
core/crates/keepclone-sync/src/transfer.rs:
  next_download (or the owed predicate B165 left) reads the hold;
  download_start split if the executor splits there; the module doc's
  download line and download_start's doc
core/crates/keepclone-sync/src/engine.rs:
  only if the step's flag needs a field on the engine
core/crates/keepclone-core/tests/application_transfer.rs: D1-D7, D9
core/crates/keepclone-sync/tests/attachments.rs: S1, if written
core/doc/architecture/attachments.md:
  "The facade's surface", attachment_bytes (one of 2 out at once, the
    last asked first, answered from the device at its turn)
  "The transfer runs beside the flush": the SD's download line and the
    download paragraph (nothing while a drawing waits); a heading
    stating "A drawing's downloads go two at a time, the last asked
    first", saying why (a shared link finishes nothing early; Keep's
    tiles are small copies, these are whole pictures), with a trap
    block binding calls.rs and transfer.rs
core/doc/architecture/bindings.md:
  "A parked command holds no thread while it waits": "Nothing here
    limits how many downloads are out at once ... belongs in the core"
    becomes where the limit is
core/doc/architecture/application-api.md:
  "Nor does it send any call" (about :2459-2480): take_call hands a
    drawing's download out only within the cap, the last asked first
```

No other file. Nothing under `mobile/`, `backend/`, `frontend/`,
`core/bindings` (no regeneration), `keepclone-storage`; no
`messages.rs`, no `Cargo.toml`, no migration, no ADR.

## Task Checklist

1. Once `F153` and `B166` have landed (and `B165`, if it has by then),
   rebase onto main and check the assumptions below; log any that
   broke.
2. D1, D2, D3, D4, D5 red at the base.
3. Strategy 1 and 2: the queue, the order, the turn; D1-D4, D6, D7,
   D9 green; D8 unedited and green.
4. Strategy 3: the hold; D5 (and S1) green.
5. Every existing test green, none edited without a line in
   `40-log.md` saying which claim it pinned and why it moved.
6. Docs as listed. Grep `core/doc`, `mobile/doc`, `doc/` and the
   comments under `core/crates` and `core/bindings` for "at once",
   "nothing limits", "as many downloads", "one parked call per ask"
   and "a limit, if" where they speak of a drawing's download, and fix
   what is false.
7. The product checks below; then the device check, in the lead's
   batch or the executor's own emulator run.

## Boundaries

- **No shell change.** `blob_image.dart`, `picture_arrivals.dart` and
  the tiles stay; the shell sees only later answers.
- **No message, binding or status change**: no `Command`, `Reply`,
  `CoreEvent` or `Status` field; no regeneration.
- **Every ask is answered.** No queued ask is dropped, merged away
  without a reply, or answered with a reply it would not have had
  today (bytes, `BlobNotYetStored`, `BlobDeleted`, offline,
  `BlobAddressMismatch`, `PictureUnreadable`).
- **The other parked commands are not capped or reordered**: the
  device list and a revocation go at once, as today.
- **The record pass and the transfer pass are not capped**: one each,
  as today; `take_call` still hands them first.
- **A download's handling stays**: `downloaded`, `wait_longer`,
  `put_off_stalled` and its figures (`B166`'s, `F153`'s),
  `end_picture_waits`, `end_picture_wait`, `download_queue`'s order,
  `owes_download`'s reasons.
- **The transfer's uploads, free, limits read, budget, order of
  uploads and downloads (`B165`'s) and `TRANSFER_BUDGET_MILLIS` stay.**
  The hold only makes "a download is owed" false.
- **No change to `RequestBounds`, the native adapter or the actor's
  spawn** (`B164`, `B166`).
- **Nothing the hold needs is stored**: no column, no field that
  outlives a step.
- ADR-0014 and ADR-0032 are not edited. If the executor finds a
  sentence of either false, it comes back to the lead.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test --no-fail-fast
```

`cargo test` from `core/` includes `core/bindings/flutter`'s actor
tests (a workspace member). Not run: the wasm build (no `cfg`, port or
storage change; the executor runs it if a change reaches one), the
mobile gates (nothing under `mobile/`), the binding's regeneration, the
backend suite, the live tests (no adapter change).

**Device check (an acceptance criterion).** On the emulator, after
reading `D048`:

```yaml
link: shape the interface `adb shell ip route get 10.0.2.2` names
  (wlan0 with Wi-Fi on, D048), not eth0 by habit; a download needs an
  ingress policer on that interface matching the stack's traffic, set
  under adb root, and removed afterwards; adb root drops the adb
  reverse list, which is laid again after adb unroot
rate: 160 kbit/s. With B166 landed no download is cut at 2 minutes,
  so the rate needs no stall; it needs only to be slow enough that 19
  pictures sharing it take minutes
data: a stack of the executor's own (backend/README.md), an account
  whose notes name about 19 pictures of about 389 KB that the emulator
  does not hold (a fresh join, as B149 seeded it from the host)
runs: the base build (main at this task's base) and this task's build,
  the same setup, the notes list on screen from the join
record: when the first tile fills after the join, for each build; and,
  if the executor can, how many picture GETs were out at once (the
  stack's access log)
expected: this task's first tile within 2 minutes, and before the
  base's; arithmetic, above
```

Assumptions about the tree, to check before the first edit (main
`58f8009c` plus `F153` and `B166` as described above):

- `Application.parked` is a `BTreeMap<u64, Parked>` keyed by an id from
  `next_ticket()`, which grows, so the largest id is the ask made last.
- `take_call` and `dispatch` (through `take_parked_call`) are the only
  ways a parked command's call leaves the application; the Flutter
  actor uses `take_call`, the wasm binding neither.
- `download_start` is reached only from `attachment_bytes_start`, and
  `attachment_bytes_start` only from `Application::bytes` and
  `Account::attachment_bytes`.
- `next_download` is the only place a transfer chooses a download,
  and `transfer_start` / `transfer_answer` the only entries a step
  runs through (after `B165`, its turn reads "a download is owed"
  through `next_download` or a predicate beside it; the hold goes
  where that reader sees it).
- `F153`'s `command_arrived` raises `AttachmentsArrived` for bytes a
  drawing landed; an ask answered from the device at its turn raises
  nothing new (the arrival was raised when the bytes landed).
- `B166`'s `put_off_stalled` reads the call's `sent_at`.
- No test outside `application_transfer.rs` and `tests/attachments.rs`
  depends on two drawings' GETs being out at once.

## Risks

- **A drawing's download out when the transfer's download of the same
  picture is out** is still a second GET: the hold stops the transfer
  starting one, not one already out. At most one per transfer step.
- **A screen that keeps asking holds the full copy.** A person
  scrolling a long list for minutes keeps asks queued, and the
  transfer downloads nothing meanwhile. Every ask is a picture the
  full copy wants too, so on a phone nothing is lost; the background
  order is by ask, not by note recency, while it lasts.
- **The tiles of one screen fill in reverse**: the last-built tile is
  the last asked, so it fills first. Cosmetic; row 2's alternative
  trades it for the scroll case.
- **One slow picture takes half the lanes.** A large picture on a slow
  link keeps one of the two out for its whole download (with `B166`,
  for as long as bytes keep arriving).
- **Two is chosen, not measured** (row 1). A fast link with a long
  round trip may fill a screen slower than today. What would show it:
  the device check at an unshaped link, or a person's report.
- **The device check may not reproduce `B169`'s figures** if the
  shaping or the picture size differ; the comparison with the base on
  the same setup is the evidence, not `B169`'s numbers.

## Shared with tasks in flight

```yaml
order assumed: F153, then B166, then B165, then B178 (the milestone's
  order). B178 rebases onto each one's landing hash before step 1,
  and before any step that edits a file it shares with it
F153 (in progress, branch feat/F153-sync-screen-says-what-is-missing,
  agent3's checkout; read at 8f3c421d):
  calls.rs: F153 adds try_picture_again and the arrival event in
    command_arrived's Bytes arm; B178 changes bytes, take_call,
    take_parked_call and Waiting::Bytes. Same file, adjacent code
  account/attachments.rs: F153 adds AttachmentsNotOnDevice,
    end_picture_wait, missing_attachments; B178 splits
    attachment_bytes_start
  transfer.rs: F153 Stall, put_off_stalled, end_picture_wait; B178
    next_download and download_start
  tests/application_transfer.rs: both add tests
  attachments.md, application-api.md: F153 the facade's surface, the
    stall trap, the status; B178 attachment_bytes' entry, the download
    paragraph, a new heading
B166 (ready; plan in its 30-plan.md): lands before B178
  transfer.rs: B166 put_off_stalled (sent_at) and download_start's
    comment; B178 download_start's split and next_download. D6 reads
    B166's put-off
  attachments.md: B166 the download paragraph and the stall trap;
    B178 the same download paragraph (one sentence on the hold)
  bindings.md / application-api.md: B166 touches neither
B165 (backlog, held by RFC010; plan in its 30-plan.md):
  transfer.rs: B165 TransferPlan, next_call, upload_step,
    after_upload, download_step; B178 next_download (or the owed
    predicate B165 reads). Different functions
  tests/application_transfer.rs, keepclone-sync/tests/attachments.rs:
    both add tests
  attachments.md: B165 the upload answers and the budget paragraph;
    B178 the download paragraph and a heading of its own
If B165 is still held when B178 starts: B178 lands after F153 and
  B166 only, and B165 rebases onto it. Nothing of B178 reads B165:
  the hold makes next_download answer none, which B165's turn then
  reads as no download owed (an upload's turn)
Not in flight, same file: B211, B214, B179, B189 (transfer.rs);
  B167 (a cut on leaving the app: a parked drawing is not cut, and
  stays so)
```
