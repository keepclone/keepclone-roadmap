# B165 plan

## Open to veto

Prepared under a lead at main `9f22fa4a`, with no maintainer in the
session, against main plus what `F153`, `B164` and `B166` add (below).
Each row is the default taken; the task follows it unless the
maintainer says otherwise. H1, below the table, was the maintainer's:
RFC010 answered it on 2026-10-10 with option a.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | **An upload that ends for the route or the server ends that pass's uploads, not the pass**: unreachable before its headers, a lost body, a 5xx, a 429. The pass goes on to its downloads | A `GET` can work where a `PUT` does not: an uplink too slow for the grown bound, a proxy or heap that fails large bodies. On a dead route the download fails too, at the cost of one more failed call per pass | End the pass, as today; or go on to the next upload as well (one failing picture would then cost every later one its bound too) |
| 2 | **Such a pass ends with that upload's outcome**, unless a later call ends it with its own. Downloads that landed are reported and raise `AttachmentsArrived` as each lands | ADR-0032, 2026-09-14: only a transfer that completes clears a transfer's failure, so a photo that never goes up never reads synced. The status reads exactly as at the base; how a cut upload reads is `B211`'s | `Completed` once a download landed: hides an upload that fails for good |
| 3 | **A 401 or a 426 on an upload ends the pass at once**, as today | Account states: every later call is refused the same way, and the cursor already records them | Treat them as row 1 |
| 4 | **The budget's figure (30 s), the 5 s interval, the download order and the uploads' order stay** | None of them causes the starvation; the order of turns does | A share of the budget for downloads (H1, option c) |
| 5 | **A drawing's own download is not touched** | It already goes out at once beside the transfer (`calls.rs:146-148`); the description's question whether a shown picture should jump the queue is closed by that | Route drawings through the transfer: slower, and `B178`'s question |
| 6 | **The turn is per call, not per byte or second** | Simple; pictures are capped by the server's limit; an upload waits at most one download, whatever that costs | Weigh by time spent: more state for no case seen |
| 7 | **No device gate.** The host tests prove every claim; one emulator run is offered for a later batch (Definition of done) | The change is the engine's order over the port; the adapter and the shell do not change. A shaped uplink is what D048 says is not yet reliable | Make the run a criterion |
| 8 | **`depends_on` gains `F153` and `B166`**; B165 lands after `F153`, `B164` and `B166`, the milestone's order | The third criterion reads `F153`'s list; `B166` shares `transfer.rs`, the tests and `attachments.md` | Land before `B166` (see "Shared with tasks in flight", "If the order with B166 is swapped") |
| 9 | **`ADR-0032` is not edited.** Its alternative "the core already uploads before it downloads" stays true under H1's option a, since a pass starts with an upload | Nothing it decided moves | — |

## Answered by the maintainer

**H1. May a pass take turns between uploads and downloads?** Yes, option
a (RFC010, accepted 2026-10-10). The reasoning it was put with stays
below. Fixing
the backlog moves ADR-0014 §8's sentence "downloaded ... behind anything
being uploaded and anything a drawing is waiting on". ADR-0014's
rationale holds preference claims (r13, "behind recent work"), and
`doc/adr/00-RULES.md` sends any change to such a record to the
maintainer.

What the person sees today (arithmetic from the bounds, not measured):
on a 100 kbit/s uplink a 1 MiB photo takes about 84 s, under its
2-minute bound, so it goes up; each pass sends one and has spent its
budget. Twenty such photos hold every download for about 28 minutes.
The laptop's picture in an open note is a grey box all that time, and
*Sync now* starts with the same uploads.

| | What changes | Gains | Costs |
| --- | --- | --- | --- |
| a (rec) | While both are owed, a pass takes turns: an upload, a download, an upload. It starts with an upload. The budget is checked after a download, and after an upload only when no download is owed, so a pass that owes both makes one of each | A download in every pass that owes one; every pass still starts with the only copy; no state across passes | A backlog of uploads takes longer while downloads are owed: at most one download between two uploads. A pass can run one upload plus one download past its budget |
| b | The turn carries across passes: a pass that ended on an upload starts the next with a download | The same bound | State on the engine across passes; a pass that starts with a download delays the only copy, and "each return to the app tries the uploads first" (`attachments.md`) stops being true |
| c | Uploads get the first half of the budget, downloads the rest | Familiar shape | On a slow link one upload spends the whole budget, so downloads still starve unless a download per pass is added too: a then, with two rules |
| d | Keep uploads first; build only row 1 | No ADR change | The 28 minutes above stay. The failing-upload case is fixed |

Recommendation: **a**, accepted. RFC010's cost review put it at about
a quarter to a third more of this task's work than d.

Proposed revision entry for ADR-0014 on a, the wording the maintainer's:

```text
- **<date>** — **Uploads and downloads take turns** (`B165`). §8 put
  every download behind anything being uploaded, so a device with a
  backlog of its own, or one upload that fails on every pass, brought
  down no picture another device stored: a grey box in the note, for
  minutes or for good. A transfer pass now starts with an upload and
  then alternates while both are owed; an upload that fails for the
  route or the server ends that pass's uploads and not its downloads.
  The only copy still goes first in every pass.
```

§8's sentence changes with it ("taking turns with anything being
uploaded, behind anything a drawing is waiting on"), and `revised:`
gains the date; `doc/adr/00-RULES.md` governs the edit.

## Analysis

What the transfer does at `9f22fa4a`:

```yaml
transfer.rs:
  284-315 transfer_start: free, owed_uploads (oldest first), by_recency;
          the limits read first once a session
  398-418 next_call: next_upload if any, else next_download, else end
          Completed
  449-469 next_download: none before pulled_to_end; the queue is
          download_queue(by_recency): wanted first, then the rest
  624-643 upload_step -> record_upload:
          Ended(any)  -> AfterUpload::Ended -> transfer_ended(that)
          BodyLost    -> AfterUpload::Ended(Unreachable)
          AccountFull -> storage read, then after_upload
          the rest    -> after_upload
  645-661 after_upload: budget spent -> end Completed; account Full ->
          uploads cleared; then next_call
  720-752 download_step: Ended(any) ends the pass; a stall or a 404
          goes on; budget spent -> end Completed; then next_call
  770-789 owes_download: refused, put off by a stall, inside a 404's
          wait, deleted, or held -> not owed
http.rs:185-213 blob_answer: BeforeHeaders -> Ended(Unreachable);
  AfterHeaders -> BodyLost; 426/401 -> Ended(UpgradeRequired /
  SignedOut) with the account state recorded; 429, 5xx (not 507) ->
  Ended(ServerUnavailable)
keepclone-core application/transfer.rs:110-145 after_step: each step's
  downloads raise AttachmentsArrived and restate the status; the end's
  outcome goes to record_transfer (sync.rs:129-141): any outcome but
  Completed is the transfer's failure, offline for Unreachable
application/calls.rs:146-148, 210-224: AttachmentBytes is parked on a
  call of its own, beside the transfer
application/sync.rs:277-281: the next transfer is due 5 s after the
  last one started, whatever it ended with
```

So with one upload owed that fails for the route or the server on every
pass, no download is ever made by a transfer; with a backlog of uploads
that each spend the budget, none is made until the last is up.

What the tasks landing first add, assumed here and re-checked after
the rebase:

```yaml
F153: transfer.rs gains Stall { wait, stalled_at } and
  end_picture_wait(address); put_off_stalled writes the stall's time;
  engine.rs blobs_not_on_device answers addresses, notes and stalls;
  RFC008's R1 adds a status list of addresses the account answered "not
  stored" (wanted_blobs entries with waited_millis above 0), which an
  address leaves when its bytes land, it is answered deleted, or no
  note names it. None of the functions this task changes
B164: RequestBounds::unacknowledged (30 s) set as TCP_USER_TIMEOUT: an
  upload on a dead pooled connection ends Unreachable before its
  headers after about 30 s, so it reaches row 1's case sooner. Touches
  ports.rs, native.rs, request_bounds.rs, sync.md: no file of this
  task's code
B166: a download's body has no whole bound, only a 30 s no-progress
  bound, so one download can last minutes; put_off_stalled takes the
  call's sent_at and waits at least twice the stall's cost. Touches
  put_off_stalled, the stall figures' docs and download_start's
  comment in transfer.rs; the stall trap and download paragraph in
  attachments.md; the bounds trap in sync.md
```

## Implementation Strategy

1. **The failing upload (rows 1-3).** In `upload_step`/`record_upload`,
   an `Ended(Unreachable | ServerUnavailable)` or a `BodyLost` no longer
   ends the pass: the plan keeps that outcome, its remaining uploads are
   cleared, and the pass goes on (budget, then `next_call`). Every place
   that ends the pass `Completed` (no call left, the budget) ends it
   with the kept outcome instead when there is one. A download that ends
   the pass ends it with its own outcome, as today. `Ended(SignedOut |
   UpgradeRequired)` ends the pass at once.
2. **The turns (H1 a).** The plan knows whose turn it is. `next_call`
   sends a download on a download's turn when one is owed, otherwise an
   upload, and the reverse on an upload's turn; a pass starts on an
   upload's turn. The budget is checked after each download, and after
   an upload only when no download is owed (the check in `after_upload`
   moves accordingly). The storage read after a 507 is part of its
   upload's turn. "A download is owed" asks what `next_download` asks,
   `Drawings` included (`B178`), without popping the queue: while a
   drawing waits, no download is owed, so the budget is checked after
   each upload as at the base.
3. **Docs**, listed under Files.

The executor picks the shapes (a field or an enum for the turn, where
the kept outcome lives); the rules above are the plan.

Rejected on the way: H1's b, c and d (above); a drawing's download
routed through the transfer (row 5); ending the pass on an upload's 5xx
or 429 to spare a loaded server (the large-`PUT` 5xx is the case that
never ends, and the cost is one call per pass).

## Claims the tests must prove

The executor picks the mechanism and the mutation for each; each must
fail when what it guards is broken.

```yaml
sync (keepclone-sync/tests/attachments.rs, FakeServer and the manual
clock; the fake gains a way to fail blob uploads alone):
  T1: a pass whose first upload is unreachable before its headers, and
      which owes a download, makes the download in that pass; the
      upload stays pending; the pass ends Unreachable. Red at the base.
  T2: the same with the upload answered 5xx, with 429, and with its
      body lost: the download is made; the pass ends with the upload's
      outcome (ServerUnavailable, Unreachable). Red at the base.
  T3: an upload answered 401 (and one answered 426) ends the pass at
      once: no download is asked for.
  T4: after a failed upload, a download that is itself unreachable
      ends the pass Unreachable and asks for nothing after it.
  T5: after a failed upload, the pass asks for no other upload; the
      next pass starts with the oldest owed upload again.
  T6: with more uploads owed than one budget carries (each spending
      it) and a download owed, the first pass makes one upload and then
      the download. Red at the base. (H1 a)
  T7: with uploads owed and downloads owed past several budgets, every
      pass's first blob call is an upload while one is owed, and every
      upload eventually goes. (H1 a)
  T9: while a drawing's own download waits beside the pass and a
      download is owed, a pass owing uploads past its budget ends at
      its budget and sends no download. Red when the owed check ignores
      Drawings.
  T8: a pass owing only uploads, or only downloads, moves what it moves
      at the base: a_transfer_owing_more_than_its_budget_moves_one_and_
      leaves_the_rest and a_download_backlog_past_the_budget_comes_down_
      over_several_passes pass unedited.
core (keepclone-core/tests/application_transfer.rs):
  C1: a transfer whose upload ends unreachable and whose download lands
      raises AttachmentsArrived naming that picture, reads offline as a
      failed transfer reads at the base, and a later transfer that
      completes clears it.
  C2: a picture a drawing was told "not stored", whose bytes then reach
      the account, lands and raises AttachmentsArrived in the first
      transfer after its wait ends, while this device owes more uploads
      than a budget carries and while its one upload fails on every
      pass. Red at the base. What the sync screen says of it meanwhile
      is B225's and is not asserted here.
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/transfer.rs:
  module doc (1-17: the order), TRANSFER_BUDGET_MILLIS's doc (what the
  budget bounds, "the next pass, which starts with the uploads"),
  TransferPlan (the turn, the kept outcome), next_call, upload_step,
  record_upload, after_upload, download_step and the docs of each
core/crates/keepclone-sync/src/http.rs:
  BlobExchange::BodyLost's doc ("An upload or a delete ends its pass as
  unreachable"): doc only
core/crates/keepclone-sync/tests/support/fake_server.rs:
  a way to answer blob uploads alone with a status, unreachable, or a
  lost body
core/crates/keepclone-sync/tests/attachments.rs: T1-T9
core/crates/keepclone-core/tests/application_transfer.rs: C1, C2 (and
  its support, if a fake hook is needed there)
core/doc/architecture/attachments.md:
  the upload answers (about :471-475, "the pass ends"); "A pass ends
  at its budget" (about :511-523: the order, the turns, the check);
  a heading stating "A failed upload ends the uploads, not the pass,
  and the pass keeps its failure", with a trap block binding
  transfer.rs and keepclone-core's application/sync.rs; the
  leave-the-app paragraph (about :555-559) if it stops being true
core/doc/architecture/sync.md:
  "An expired bound is Unreachable" (about :1334-1344): "An upload's
  lost body still ends the transfer as unreachable"
doc/adr/0014-attachments-as-content-addressed-blobs.md: §8's sentence,
  `revised:`, the revision entry
```

No other file. Nothing under `keepclone-core/src`, `core/bindings`,
`mobile/`, `backend/`, `keepclone-storage`; no `messages.rs`, no
`Cargo.toml`, no migration.

## Task Checklist

1. Rebase onto main (`F153`, `B164`, `B166` and `B178` have landed) and
   check the assumptions below; log any that broke. `B178` added
   `Drawings` to `TransferPlan` and `next_download`: re-read them
   before step 4.
2. The fake's upload failure; T1 and C2 (its failing-upload half) red
   at the base.
3. Strategy 1 (rows 1-3); T1-T5 and C1 green.
4. T6, T9 and C2's backlog half red; strategy 2; T6, T7, T9 green.
5. T8 and every existing test green, none edited without a line in
   `40-log.md` saying which claim it pinned and why it moved.
6. Docs as listed, ADR-0014 included. Grep `core/doc`, `doc/`,
   `mobile/doc` and the `keepclone-sync` comments for "uploads first",
   "then the downloads", "starts with the uploads", "the pass ends",
   "downloads left" and "behind anything being uploaded", and fix what
   is false.
7. The product checks below.

## Boundaries

- **Uploads are never dropped and keep their order**: oldest first,
  `owed_uploads`, `next_upload`, a pending row stays pending on every
  failure. Every pass starts with an upload while one is owed.
- **The status reads a failed upload as today** (row 2): no change to
  `record_transfer`, `is_offline`, `last_attempt_failed` or
  `application/sync.rs`. A cut upload reading offline is `B211`'s.
- **A download's handling stays**: `downloaded`, `owes_download`,
  `download_queue`, `wait_longer`, the stall's put-off and its figures
  (`B166`'s and `F153`'s), `end_picture_waits`, `end_picture_wait`.
- **`TRANSFER_BUDGET_MILLIS`, `FIRST_WAIT_MILLIS`, `LONGEST_WAIT_MILLIS`
  and `INTERVAL_MILLIS` keep their values.**
- **A drawing's download, the limits read, the free, the 507's storage
  read and the account-full rule stay** as they are.
- **The blob deletes stay in the record pass** (ADR-0014 §5, §7).
- **No change to `RequestBounds`, the native adapter or how many calls
  go at once** (`B164`, `B166`, `B178`).
- **No message, binding, migration or `Status` field**; nothing in
  `keepclone-core/src`.
- ADR-0014 is edited only on H1's answer a, and only §8's sentence,
  `revised:` and the entry. ADR-0032 is not edited (row 9); if the
  executor finds a sentence of it false, that comes back to the lead.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test --no-fail-fast
```

Not run: the wasm build (no file this task changes is compiled
differently for the browser; the executor runs it if a change reaches
`ports.rs` or a `cfg`), the mobile gates and the binding's regeneration
(nothing under `mobile/` or `core/bindings` changes), the backend
suite.

**Device.** Not required (row 7). Offered for the lead's next emulator
batch, after reading `D048` (the toolbox's `tc` step names `eth0`
while the app's traffic may go over `wlan0`: shape the interface
`ip route get 10.0.2.2` names, egress only, which slows uploads and
leaves downloads alone): ten photos of about 1 MiB attached on the
emulator offline, then online on an uplink shaped to about 100
kbit/s; a picture added from a second device to a note the emulator
had drawn while offline. Expected after the change: that picture's
tile fills within the first transfer after the uploads start; at the
base it fills after the last photo is up.

Assumptions about the tree, to check before the first edit (main
`9f22fa4a` plus `F153`, `B164` and `B166` as described above):

- `record_upload` and `upload_step` are the only places an upload's
  answer ends the pass, and `transfer_ended` is called with `Completed`
  only from `next_call`, `after_upload` and `download_step`.
- `TransferPlan` is built only in `transfer_start`.
- `F153`'s not-stored list is read off `wanted_blobs` (`waited_millis`
  above 0) and an address leaves it when `downloaded()` stores its
  bytes; C2 reads that list through the status or the engine as
  `F153` exposes it.
- `B166` left `next_call`, `upload_step`, `after_upload`,
  `download_step` and `TransferPlan` as they are here.
- `FakeServer` has no way yet to fail blob uploads alone; the existing
  ways (`set_unreachable`, `answer_every_request_with`) fail every call.
- No test in `keepclone-core/tests` pins that a failed upload ends the
  transfer before a download; if one does, step 5 applies.

## Risks

- **Offline, a pass makes one more failed call** (the download after
  the failed upload). Connect fails at once or within the connect
  bound; the pass is a little longer and reads offline as today.
- **A server answering 429 or 503 gets one more request per pass**
  (row 1). What would show it: a server log under load. The interval
  stays 5 s.
- **With `B166` landed, one download can last minutes**, and under H1 a
  an upload waits for it once per pass. Today an upload attached
  mid-download waits for the same download (one transfer in flight).
- **A backlog of uploads takes longer while downloads are owed** (H1
  a): at most one download between two uploads. The only copy stays on
  the phone that much longer; a lost phone in that window loses it.
- **One upload that fails on every pass still holds every later
  upload** (row 1's alternative). Not this task's goal; reported to the
  lead below.

## Shared with tasks in flight

```yaml
F153 (in progress, branch feat/F153-sync-screen-says-what-is-missing,
  tip d050130c plus R1-R6 to come). Lands before B165; rebase onto its
  landing hash before step 1:
  transfer.rs: F153 adds Stall and end_picture_wait and edits
    put_off_stalled, end_picture_waits, stall_put_off; B165 edits
    TransferPlan, next_call and the upload and download steps. Same
    file, different functions
  keepclone-sync/tests/attachments.rs: both add tests
  keepclone-core/tests/application_transfer.rs: both add tests; C2
    reads F153's not-stored list
  core/doc/architecture/attachments.md: F153 adds the facade's
    surface, a heading on a picture never stored, and the stall trap's
    last paragraph; B165 the upload answers and the budget paragraph
B164 (in review, branch fix/B164-picture-upload-hangs-after-network-
  change, tip 30c05f56). Lands before B165; rebase onto its landing
  hash before step 1:
  core/doc/architecture/sync.md: B164 rewrites the bounds trap's figure
    list and its "dead pooled connection" paragraph; B165 changes one
    sentence in "An expired bound is Unreachable". No code file shared
B166 (ready, plan in its 30-plan.md). Lands before B165 by the
  milestone's order; rebase onto its landing hash before step 1:
  transfer.rs: B166 put_off_stalled (sent_at, twice the cost), the
    stall figures' docs, download_start's comment; B165 the functions
    above
  keepclone-sync/tests/attachments.rs: both add tests
  attachments.md: B166 the download answers paragraph and the stall
    trap; B165 the upload answers, the budget paragraph, a new heading
  sync.md: B166 the bounds table and download sentences; B165 one
    upload sentence
If the order with B166 is swapped (B165 lands first):
  B165 rebases onto F153 and B164 only, and takes nothing of B166:
    its tests use the fake and the manual clock, not real sockets
  its docs say an upload waits "at most one download", never a
    download's 2 minutes, so they stay true after B166
  B166 then rebases onto B165; its Risk "A long download holds the one
    transfer in flight ... The transfer's order is B165's" is answered
    (an upload waits at most one download), and its executor words its
    attachments.md and sync.md paragraphs around B165's
Not in flight, same file: B211 (how a cut upload reads; B165 keeps
  today's reading), B214, B179, B189 (transfer.rs), B178 (how many
  downloads at once), B167 (a cut on leaving the app; B165 keeps "each
  pass starts with the uploads")
```

## Finding for the lead (not filed)

One upload that fails on every pass (a 5xx on a large body, a cut on a
slow uplink) also holds every upload behind it: the pass stops its
uploads at the first failure, and the next starts with the same oldest
one. A small photo attached after a large one that never goes up never
goes up either. Changing the uploads' order is outside this task's goal
(row 1's alternative); `B211` is the nearest task.
