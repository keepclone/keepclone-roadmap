# B149 plan

## Open to veto

Prepared under a lead at `4fcbb59f`, with no maintainer in the
session. Each row is the default taken; the task follows it unless the
maintainer says otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | A stalled download in a transfer pass is an answer about that picture: the pass goes on to its next download, and ends `Completed` when nothing is left or the budget is spent | `B144` already reads a stall as "about this address" and puts only it off; the transfer's `Completed` is what the status reads as neither offline nor failed (`application/sync.rs:129-140`); a link that really dropped shows on the next call or the record pass 5 s later | End the pass `Completed` at once after the stall. In production the same, since a stall spends 2 min against a 30 s budget; it differs only when a body is cut off fast |
| 2 | No new outcome, field or message. The picture's mark is the stall's put-off `B144` built (`stalled_blobs`), and nothing new is carried on `TransferOutcome`, `TransferMoved` or `Status` | Nothing in this task reads a new field; what the status says about a stalled picture (which notes, when last tried) is `F153`'s open question, and adding it here would choose for `F153` | A `stalled` list on `TransferOutcome` and `TransferMoved`, beside `rejected` |
| 3 | A stalled upload stays `Unreachable`: an upload cut by its bound before any status, and a lost answer body after a `PUT`'s status, both unchanged; a lost body on a `DELETE` too | An upload cut before its status has no proof the server answered: the core cannot tell it from a dead route. A lost body after a `PUT`'s status is rare and leaves the row owed. The slow upload that reads offline is a finding to file (below), not this task | Treat a `PUT`'s lost body as "the server answered" too (row owed, not offline) |
| 4 | Until `F153` lands, a device online with pictures stalled reads "Everything is synced" with "N pictures are not on this device yet" under it, where today it reads "Offline" | The headline rule over missing pictures is `F153`'s, whose words wait on a rendering for the maintainer; `F153` depends on this task; nothing has shipped. ADR-0032's `built_note` already names the headline as unbuilt | Keep `B149` off `main` until `F153` is ready, and land them together |
| 5 | A drawing's own download (`AttachmentBytes`) of a stalled picture answers as today: refused `Offline` to the tile, and inside the put-off the same without a request | What the tile says about a stalled picture, and its retry glyph, are `F153`'s; the drawing's answer never reached the status, so it is not part of the false headline | Give the drawing a new refusal for a stall now (a message change) |
| 6 | ADR-0032's `built_note` and its `doc/adr/README.md` row lose the clause "a stall still reads as offline (B149)"; no other word of the ADR moves | That clause records what was not built; `B114` edited the same note the same way. The decision itself is unchanged | Leave the ADR to `F153` and have it rewrite the note once |
| 7 | The application-level tests go in `keepclone-core/tests/application_transfer.rs`, beside the stall helper there (`:616-657`), not in `application_sync.rs` | `B099` moves five tests and adds two in `application_sync.rs:2167-2430`, where the transfer's offline test also sits; a separate file keeps the rebase clean | Beside `a_transfer_that_cannot_reach_the_server_reads_offline` in `application_sync.rs` |

## Held for the maintainer

None. No ADR decision changes (row 6 is the `built_note` only). The
question "is a stall offline" was answered by the maintainer on
2026-10-06 (`U022`). Row 4 is the one closest to a signal: for the
time between this task and `F153`, the app trades one false headline
("Offline") for another ("Everything is synced") over missing
pictures. It is pre-release and undone by `F153`, so it is defaulted.

## Analysis

What happens today, at `4fcbb59f`:

```yaml
native adapter: a blob GET's body phase has the picture bound (2 min);
  past it the call is Unreachable::AfterHeaders (ports.rs:151-158)
http.rs:192: AfterHeaders on a blob call -> BlobExchange::BodyLost
transfer.rs:770-813 downloaded(): BodyLost -> put_off_stalled(address)
  and Downloaded::Ended(PassOutcome::Unreachable)
transfer.rs:700-724 download_step(): Downloaded::Ended -> the pass ends
  with that outcome, before the budget check and the next download
application/transfer.rs:158-168 ended(): record_transfer(Unreachable)
application/sync.rs:95-106: last_attempt_failed and is_offline are
  either slot's; Unreachable is both (status.rs:368-374)
status.rs:65-70: health Blocked; sync_words.dart:278 says "Offline.
  Your changes are saved on this device."
```

`downloaded()` serves two callers:

```yaml
transfer pass:  download_step (transfer.rs:707)
drawing:        download_answer (transfer.rs:591-598), from
                Account::attachment_bytes_answered
                (account/attachments.rs:244-256), whose opened()
                (:278-299) turns Downloaded::Ended into
                AccountError::Unreachable -> Failure::Offline
                (application.rs:1022). It never reaches SyncState:
                calls.rs:326-333 replies to the tile and records no ending
drawing put-off: download_start (transfer.rs:568-574) answers
                Downloaded::Ended(Unreachable) without a request
```

So the false headline comes from the transfer pass alone. The other
`BodyLost` readers are the upload (`record_upload`, `transfer.rs:658-660`)
and the blob delete (`blob_delete_answered`, `:524-528`); both stay.

What `B144` built and this task keeps: the put-off (`stalled_blobs`,
4 min doubling to 1 h, counted after the call, apart from
`wanted_blobs`, honoured by a drawing), and *Sync now* ending it
(`end_picture_waits`, `U022`).

After the change the transfer ends `Completed`, so
`record_transfer(Completed, false)` writes `Finished(Completed)` into
the transfer's slot: not failed, not offline. The record pass's slot
is untouched, so a record pass that found the server unreachable keeps
the device offline. No application code needs to change for that.

On the device (`B169`'s batch) "Last synced just now" says the record
pass reached the server, so the transfer's slot is the likely source.
That is inferred from the screen, not traced; the device check below
is what confirms it.

## Implementation Strategy

1. In the transfer pass, a download answered `BodyLost` puts the
   address off, as now, and the pass treats it like a download that
   came back "not yet": the budget check, then the next owed download,
   or `Completed`. The shape is the executor's: a new
   `Downloaded::Stalled` variant that `download_step` steps past and
   `opened()` maps to the same `AccountError::Unreachable` as today,
   or a check in `download_step` before `downloaded()`'s answer is
   read. Whichever: the drawing's answers do not change (row 5).
2. The doc comments that say a stall ends the pass unreachable say what
   it ends as now (`Downloaded`'s, `downloaded()`'s arm, the `B144`
   comment at `:799-801`).
3. Tests for the claims below; `B144`'s stall tests keep their claims,
   adjusted where "the pass ends `Unreachable`" or "the next pass
   starts on another" was a consequence of the old ending.
4. Docs, listed under Files.

Rejected on the way:

- **A new `PassOutcome` such as `Stalled`.** It crosses the message
  (`messages.rs` `PassOutcome`), so it would take the message slot and
  regenerate the bindings, to say on the pass what the 2026-10-06
  revision says belongs on the picture.
- **Reclassifying `AfterHeaders` in `http.rs`.** A record call's lost
  body ends a record pass, and a `PUT`'s and a `DELETE`'s keep their
  meaning; the change belongs to the one reader that knows the failure
  is the picture's.
- **A status field naming stalled pictures.** `F153`'s (row 2).

## Claims the tests must prove

The executor picks the mechanism and the mutation for each.

```yaml
sync (keepclone-sync/tests/attachments.rs):
  S1: a transfer pass whose only owed download stalls after its headers
      ends Completed, downloads nothing, and leaves the picture owed;
      a pass inside the put-off does not ask for it. Red at the base.
  S2: with two owed downloads and the first stalling, a pass with budget
      left goes on to the second in the same pass; a stall that spends
      the budget ends the pass Completed and the next pass starts on
      the second (B144's claim, on the new ending).
  S3: B144's other stall claims hold unchanged: not asked again within
      the put-off, put off longer on a second stall, counted from after
      the call, a drawing inside the put-off asks nothing, back in
      recency order when the put-off ends, Sync now ends the wait.
core (keepclone-core/tests/application_transfer.rs):
  C1: after a record pass that completed, a TransferPass whose only
      download stalls finishes with outcome Completed, and the status
      read after it says is_offline false, last_attempt_failed false,
      health Healthy. Red at the base.
  C2: after a record pass that ended Unreachable, the same stalled
      transfer leaves is_offline true: the record pass's ending stands.
  C3: after a transfer that ended Unreachable, a transfer whose
      download stalls clears that transfer's own offline: the server
      answered.
  C4: a drawing's AttachmentBytes for a picture whose body stalls is
      refused Offline, as at the base, and asked again inside the
      put-off it is refused the same with no request sent.
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/transfer.rs:
  downloaded()'s BodyLost arm and download_step(); the docs on
  Downloaded and TransferOutcome's `ended` where they name a stall
core/crates/keepclone-core/src/account/attachments.rs:
  only if Downloaded gains a variant: opened() maps it to the refusal
  it gives today
core/crates/keepclone-sync/tests/attachments.rs:
  S1, S2; B144's stall tests at about :1006-1240 adjusted (S3)
core/crates/keepclone-core/tests/application_transfer.rs:
  C1-C4, beside the stall helper at about :616-657
core/doc/architecture/attachments.md:
  the download answers paragraph (about :466-472: "ends the pass as
  unreachable"), and the stall trap (about :595-646) where it says
  what the stall costs the pass
core/doc/architecture/sync.md:
  the bounds trap's "An expired bound is `Unreachable`" paragraph
  (about :1324-1332) and "How a status is classified" (about :303:
  "a body cut off"): a blob download's lost body is the picture's
core/doc/architecture/application-api.md:
  the "transfer ends" table (about :1368-1385): a row for a download
  that stalled, failed no, offline no
core/crates/keepclone-core/src/application/sync.rs:
  doc comment of record_transfer only, if it lists what does not fail
  a transfer; no code
doc/adr/0032-what-the-app-says-about-sync.md:
  built_note only: drop "a stall still reads as offline (B149)"
doc/adr/README.md:
  ADR-0032's row: the same clause
```

No other file. Nothing under `core/bindings`, `mobile/`, `backend/`,
`keepclone-storage`, and no `messages.rs`.

## Task Checklist

1. Rebase onto `B099` once it has landed (it is ready and goes first),
   then check the assumptions below against the tree; log any that
   broke.
2. Write S1 and C1 and see them red on the base.
3. Change the transfer's reading of a stalled download; S1, C1 green.
4. Adjust `B144`'s stall tests (S2, S3); each still fails when the
   put-off is removed.
5. Write C2-C4.
6. Fix the docs listed; grep `core/doc`, `doc/`, `mobile/doc` and the
   `keepclone-sync` comments for any other sentence that says a stalled
   or cut-off download ends the pass or reads offline.
7. Run the core gates.
8. The emulator check (Definition of done) and its result under
   "## Device check" in `50-result.md`.

## Boundaries

- **`http.rs`, `ports.rs`, `http/native.rs` do not change.**
  `AfterHeaders` stays `BodyLost` on a blob call and an `Unreachable`
  ending on a record call.
- **The upload and the delete keep their `BodyLost` handling**
  (`record_upload`, `blob_delete_answered`): row 3.
- **The put-off is `B144`'s and stays as it is**: `put_off_stalled`,
  `stall_put_off`, `FIRST_STALL_WAIT_MILLIS`,
  `LONGEST_STALL_WAIT_MILLIS`, `end_picture_waits`. Re-sizing it is
  `B166`'s.
- **The drawing's answers do not change**: `download_start`'s put-off
  answer and what `opened()` refuses (row 5). The tile's words and
  retry are `F153`'s.
- **The status rules do not change**: `health_of`, `attempt_failed`,
  `went_offline`, `SyncState::is_offline` reading either slot, and
  `record_transfer`'s rule for rejected uploads.
- **No message, binding, migration or `Status` field**, and no new
  field on `TransferOutcome` or `TransferMoved` (row 2).
- `TRANSFER_BUDGET_MILLIS` and the order of the transfer stay.
- **Stay out of `B099`'s parts**: `storage_answered`, the 507 row of
  `attachments.md`, the refused-transfer paragraph of
  `application-api.md`, and the refused-transfer tests in
  `application_sync.rs` and `attachments.rs:623-652`.
- Not `note_index.rs` (`T093`), and not `application-api.md`'s cost
  table (`T093`).
- ADR-0032's prose, rationale and revisions stay as written (row 6).

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

The emulator check, the acceptance criterion's reproduction of `B169`'s
batch, through the rows "`cd core && cargo ndk -t arm64-v8a -t x86_64
-o <jniLibs> build --release -p keepclone-flutter`", "`cd mobile &&
fvm flutter build apk --debug`", "The shell on the emulator, against
the packed release library" and "Driving the emulator by hand", with a
stack of its own (`WEB_PORT=… docker compose -p <project> up --build
-d`). The link is shaped as `B169`'s result says: `eth0` with `tc`
under `adb root`, since `adb emu network speed` does not throttle this
emulator. A fresh join owing many pictures; the sync screen read over
the first minutes, every 15-20 s, as `B169-5-count-over-time.txt` was.

Not run: the mobile gates and the binding's regeneration, since no
file under `mobile/` or `core/bindings/` changes; the wasm build,
since no port or adapter changes.

**Device.** The emulator is needed and enough: `B169` reproduced the
headline there. No phone is needed, and the task can finish without
one. No widget test: the shell gains no sentence or mark.

Assumptions about the tree at `4fcbb59f`, to check before the first
edit:

- `BlobExchange::BodyLost` on a `GET` is read only in `downloaded()`
  (`transfer.rs:802`), which `download_step` and `download_answer`
  share.
- `Downloaded` is matched outside `keepclone-sync` only in
  `account/attachments.rs` (`opened`, and the put-off in
  `attachment_bytes_start`).
- A drawing's download records no ending in `SyncState`
  (`calls.rs:326-333`).
- `record_transfer(Completed, false)` reads neither failed nor offline
  (`application/sync.rs:129-140`, `status.rs:368-374`).
- Both test crates' fake servers offer `stall_body_of`,
  `on_each_stall` and `unstall_blobs`; neither can lose the body of a
  `PUT` or a `DELETE`.
- `B144`'s stall tests are at `attachments.rs:1006-1240` and
  `application_transfer.rs:616-657`, and only
  `a_download_whose_body_stalls_is_put_off_and_the_next_pass_starts_on_another`
  asserts the `Unreachable` ending.

## Risks

- **The device still reads "Offline", or "The last sync failed".** On
  a saturated link the record pass's own calls (10 s to the headers,
  20 s for the body) may time out too, and that ending is the record
  pass's, outside this task. What would show it: the emulator check.
  The shell logs no pass outcome, so an uncommitted probe in
  `sync_clock.dart` logging each `PassFinished` names which pass ended
  how. Recorded in `40-log.md` and reported as a finding for
  `B178`/`B166`; the scope does not widen.
- **A body cut by a real loss of network now reads as a stall.** The
  picture is put off 4 min and the transfer says nothing of the route;
  the pass's next call, or the record pass within 5 s, says offline.
  That is the intended reading, not a defect; what would show it going
  wrong is an emulator with its network cut mid-download that reads
  online past the next record pass.
- **The drawing's answer moves with a shared `downloaded()`.** What
  would show it: C4 red, or a change in `opened()`'s refusal.
- **A `B144` test passes for the wrong reason after its adjustment.**
  Each must still fail when the put-off is removed (`B144`'s
  mutations, its `40-log.md`).
- **The interim headline** (row 4): "Everything is synced" over
  missing pictures until `F153`.

## Shared with other tasks

```yaml
B099 (ready, lands first; B149 rebases onto it):
  transfer.rs: B099 at most a comment (Out::StorageRead,
    TransferMoved's doc); B149 the download stall. B099's plan bars it
    from put_off_stalled and BodyLost
  attachments.md: B099 the 507 row (about :437); B149 the download
    paragraph (about :466) and the stall trap
  sync.md: both edit "How a status is classified" (about :295-306):
    B099 the storage-read exception, B149 the "body cut off" clause.
    B149 also edits the bounds trap
  application-api.md: B099 the refused-transfer paragraph; B149 the
    "transfer ends" table, which B099 may also touch for its local
    fault row
  tests: attachments.rs (B099 :623-652, B149 :1006-1240) and
    application_sync.rs (B099's section; B149 stays out, row 7)
  both decide which transfer endings fail: B099 keeps a local fault
    failed and not offline; B149 makes a stall neither
T093 (in progress): application-api.md's cost table; note_index.rs.
  B149 touches neither
T101 (in progress): a core test only; application_sync.rs possibly.
  B149 adds nothing there
F153 (backlog, depends on B149): everything said about a missing
  picture - the headline and glyph over missing pictures, the reason
  line, the notes listed, what the status carries about a stalled
  picture (which, when last tried), the tile's retry glyph and its
  refusal for a stall, the busy button
B172 (backlog): the count of pictures not on device; B149 leaves
  attachments_not_on_device alone
B166, B178 (backlog): why a download stalls on a slow link (the fixed
  body bound, how many downloads go at once). Independent: they make
  stalls rarer; B149 makes one said truly
```

## Finding to file (the lead's call)

A picture upload that runs past its bound before the server's status
(a slow link under the 16 KiB/s floor, or a saturated one) ends
`Unreachable`, so the device reads "Offline" while notes sync. Same
symptom as this task, for uploads; the core cannot tell it from a dead
route without a progress signal (`B164`'s no-progress bound would give
one). Not filed by this preparation.
