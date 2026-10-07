# B182 — plan

Prepared 2026-10-07 against `main` at 37bf1931, under a lead; the
maintainer was away. Every product question was answered on 2026-09-29
(`10-description.md`, "Decided"); what is below closes the
implementation forks with defaults.

## Held for the maintainer

Nothing blocks execution. Worth the maintainer's eye: the drafted
ADR-0013 revision reads r4 (a user-owned preference) as about a delete
the account accepted, which is how the 2026-09-29 "no notice" answer
sits beside it.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | `DELETE /sync/records/{recordId}?applied_seq=<n>`, required; missing, not a number or negative is 400 `applied_seq_invalid`. | No body on a `DELETE` (RFC 9110 gives one no meaning, and a proxy that drops it would turn every delete into a 400). Required at floor 1, as `kind` was, because no build without it shipped (`versioning.md`). | A JSON body: keeps the number out of a proxy's access log, at the cost above. |
| V2 | Refused: **409 `{"error":"record_changed"}`**, nothing dropped. Accepted and already deleted keep today's 200 `{"purged_count": n}`. | 409 is already a refusal the core reads (`http.rs` `REFUSED`); one code, read by the core, not the status alone. | A 200 carrying a flag: a refusal that reads as success to anything else. |
| V3 | The seq the delete names is the **newest row of the record this device applied, capped below the lowest row of it held in the quarantine or waiting on history**, computed in the transaction that deletes. | The tombstone forgets held and waiting rows (`store::forget_record`), so the cap has to be taken then. A waiting row below an applied one may be the restore. | The newest applied seq alone: a waiting restore below it is purged. |
| V4 | **An ack of this device's own rows raises the named seq** of a note deleted while those rows were in flight, only when the ack is contiguous with the cursor and the seq was not capped (V3). | Otherwise a Delete forever tapped while that note's own push is out (its trashing, often) is refused by its own rows and the note comes back once; `record_steps.rs` `a_note_deleted_while_its_rows_are_pushed_is_gone_after_the_next_pass` would turn red against the AC. Contiguous means no other device's row landed in between. | Never raise: simpler; the note reappears in the trash once in that window. |
| V5 | **[fetch owed] is the row kept `tombstoned` with `refetch_due` set**; the fetch's answer forgets the row and applies what came back as for a record this device never held, in one transaction. | `refetch_due` already means "owes a fetch of its rows" and step 5 already sends it; a tombstoned row is skipped by every `tombstoned = 0` reader, so no empty live document appears anywhere. Rows the fetch brings that will not open are held as for a new note (B187's case). | A state column, or a live row with an empty document: every reader of `sync_records` would have to learn about it. |
| V6 | **A row pulled for a note in [deleted here] or [fetch owed] is dropped**: not imported, not held, not counted. | The `DELETE`'s answer decides: accepted, the account agreed; refused, the fetch brings every row. Its seq is never applied, so the server still refuses. | Import it into a blank document so a refusal may skip the fetch: saves one call in a rare case, and brings in the waiting-row edge cases. |
| V7 | **A note's picture deletes wait on its record delete**: `blob_deletes` gains the record id they wait on; step 2 sends only rows waiting on nothing; accepted, already deleted, or a fetch that finds the note deleted makes them owed; a row of the note applying drops them — at the fetch, or later when a held row is released, since a fetch whose rows are all held brings no note back yet. The free counts every row as owed, so a pending picture keeps its only copy throughout. | The description's fold-in; the free's existing rule ("a pending row is kept while a delete is owed") then covers every gap until the note is back, where dropping early would free the only copy. | A table of its own: one more table for one column. |
| V8 | **The note a fetch brings back counts as received**: `PassMoved::received` and `received_records`, as a pulled row would. | AC: nothing distinguishes it from a restore arriving by sync — the activity count and the purged-label strip (`labels.rs` `strip_purged_after_pull`) included. | Count nothing, as the fork's refetch does today. |
| V9 | **The exit flush gets no delete stage.** | Its window is for edits; the state is stored and the next pass sends it. | Send deletes on exit: a longer exit for a call that can wait. |
| V10 | **Any other refusal of the `DELETE`** (400, 413, 422, a 409 without the code) keeps today's answer: the record is forgotten. | Only an id the server never stored gets one; the core mints valid ids. | Fetch back on any refusal: a malformed id would then fail every pass at the fetch. |
| V11 | **The fake server's purge answers as the backend's**: the conditional, live rows only, a tombstone and a seq only when a row was deleted. That is `T081`'s change. | The retry claim ("already deleted") cannot be tested on today's fake, which deletes its old tombstone and counts it. Name `T081` in the result; its status is the lead's. | Leave `T081` alone and mirror only the conditional. |
| V12 | **One live case** in `live_convergence.rs`: a delete refused over a restore, the note back on both devices. | The core reading the real backend's 409 body is the one thing no fake proves. | Backend integration tests and the fake only. |
| V13 | **ADR-0013 and ADR-0014 gain revisions too** (text below), beside ADR-0018's. | `00-RULES.md`: never change a record in isolation. ADR-0013 says the `DELETE` drops every row; ADR-0014 §5 says a note leaving the device owes its pictures' deletes at once. Both stop being true. | ADR-0018 only, leaving two records describing the old behaviour. |
| V14 | **Account records take the same states**: `account_records.rs` `delete_from_account` tombstones through the same function. | The server cannot tell a labels record from a note, and a write to the losing record since this device merged it is exactly what the refusal saves; step 6 merges it again after the fetch. | An unconditional path for account records: a second way to delete. |

## Analysis

What happens today, at 37bf1931:

```yaml
entering the delete, one transaction:
  keepclone-core/src/account/notes.rs:783 delete_forever, :825 sweep_trash
    -> CheckedWrite::delete_record -> checked.rs:80 Writing::tombstone:
       queue_deletes_of_note (owed at once), forget_record, then the
       row saved again tombstoned WITH its document
  account_records.rs:191 delete_from_account: its own tombstone row,
    RecordRow::new (no document)
the send (Sync pass only; ExitFlush has no delete stage, pass.rs:312):
  pass.rs:310 start_blob_deletes (step 2) -> :453 start_record_deletes
  (step 3): every tombstoned id, DELETE each with no body
  :478 record_delete_answered: Answered or Refused -> forget_record
the answer classes: http.rs:117 record_answer_of; Exchange::Refused
  carries the status only
the server: SyncService.kt:418 purgeRecord - lock, deleteRecordVersions
  (live rows), 0 -> 200 purged_count 0, else replaceTombstone at nextSeq
pulled rows for a tombstoned record: apply.rs:117 apply_pulled imports
  them into the tombstoned row's kept document; nothing reads them
no seq is stored per record anywhere (storage migrations 0002-0008)
the fake: fake_server.rs:1233 purge - drops every row of the id, the
  old tombstone included, always writes a new one, counts all
```

What has to be true afterwards is the description's SC; each box is
stored per note, and each arrow is one transaction that reads the
row first:

```text
SC  a note's way out, as stored

 live ──Delete forever / sweep / a merged account record──▶ [deleted here]
   sync_records: tombstoned=1, document empty, the named seq (V3);
   blob_deletes rows waiting on it (V7); outbox, held, waiting gone
 [deleted here] ──DELETE answered──
   200 (any count) ──▶ [gone]: row forgotten; its waiting picture
                       deletes owed now
   409 record_changed ──▶ [fetch owed]: refetch_due=1, still tombstoned
 [fetch owed] ──records:fetch answered──
   rows of it ──▶ forgotten, then applied as for a new record: the
                  note as the account has it; picture rows dropped
                  once a row of it applies (V7)
   a tombstone, or nothing ──▶ [gone]; picture deletes owed now
 either state ──a tombstone pulled──▶ [gone], as above
```

```text
SD  the race, closed (milk in the phone's trash, restored on the laptop)

 phone                               server                 laptop
  | Delete forever: [deleted here],     |                       |
  |   named seq 40                      |<-- restore, seq 45 ---|
  | step 3: DELETE ?applied_seq=40 ---->| live row 45 > 40      |
  |<-- 409 record_changed --------------| nothing dropped       |
  |   [fetch owed]                      |                       |
  | step 4: pull; row 45 dropped (V6)   |                       |
  | step 5: records:fetch milk -------->|                       |
  |<-- checkpoint + deltas -------------|                       |
  |   forget, apply: milk restored, its pictures named again    |
```

The seq a device has applied is the new fact. It has to be safe in
one direction only: **the named seq must never pass a row of the
record that is not in this device's document**, or the server
accepts a delete over it. Too low is safe — a needless refusal and a
fetch. The paths that put a row into a document, and so raise it:
a pulled row imported (`apply.rs` `open_and_import` → `Read::Applied`),
a waiting row imported later (`import_waiting`), a held row released
(`retry_quarantine`), a fetched row (`fetch.rs` `fetched`), a pulled
row carrying this device's own change id (`retire` from
`apply_pulled`), an own row the pull skips by its seq
(`own_sequences`), and a contiguous ack (`push.rs`, the echo rule). An
ack that is not contiguous raises nothing: another device's row may
sit below it unpulled. A fork reset (`fork.rs` `behind_horizon`) and a
rebuild on a cut (`rebuild.rs`) replace the document, so they reset it
to nothing and the refetch raises it again. A row the pull drops for a
note in [deleted here] (V6) raises nothing, and nor does the skip of
an own row of such a note — a dropped row may sit below it.

`fork.rs:117` `deleted_elsewhere` argues a device's own delete "owes
nothing by construction" because the pass sends before it pulls. The
argument now rests on the state: a [deleted here] row has no outbox,
no `due_at`, an empty document, and refuses writes — whatever order
the steps ran in. The behaviour does not change; the comment does.

## Implementation Strategy

1. **Backend.** `purgeRecord` takes `appliedSeq`, and under the
   account lock it first asks whether the record holds a live row
   (`deleted = false`) above it; if so it throws a refusal mapped to
   409 `record_changed`, and otherwise does exactly what it does now.
   The tombstone row is never "a newer row". The value is compared and
   dropped: not stored, not logged (ADR-0012, `doc/security.md`). The
   storage ceiling is not asked (ADR-0035). A 400 `applied_seq_invalid`
   is mapped in `ApiExceptionHandler` in the `{"error": ...}` shape.
2. **Storage.** Migration step 0009 adds the record's applied seq to
   `sync_records` and the waited-on record id to `blob_deletes`. No
   earlier step is edited; no data is migrated.
3. **Entering [deleted here]** is one function both tombstone writers
   call (`checked.rs` `Writing::tombstone`, `account_records.rs`
   `delete_from_account`): it computes the named seq (V3), queues the
   note's picture deletes as waiting (V7), forgets the rest, and saves
   the row tombstoned with an empty document. Data leaves the device
   here, not on the server's answer.
4. **The applied seq** is raised on every path listed in the
   Analysis, and reset by the two that replace a document.
5. **The send.** Step 3 reads `(id, named seq)` for every row in
   [deleted here] (not [fetch owed]) and sends the parameter. The
   answer, in its own transaction that re-reads the row: still in
   [deleted here] → 200 to [gone], `record_changed` to [fetch owed]; any
   other state → nothing. The core reads the code from the 409's body
   (`http.rs`), not the status alone (V2, V10).
6. **The fetch-back** rides step 5: `records_to_refetch` already
   returns it. In the fetch's one transaction, each [fetch owed] id is
   forgotten before the rows are applied; its waiting picture deletes
   are made owed if the answer held nothing of it or its tombstone, and
   are otherwise left until a row of it applies (V7). Its records count as received
   (V8). A fetch cut off leaves the state for the next pass.
7. **The pull** drops a row of a note in either state (V6); a
   tombstone row still ends it (`apply_tombstone`), and then makes its
   waiting picture deletes owed.
8. **The fake server** mirrors steps 1's rules (V11).

Rejected on the way: a delete stage after the pull and keeping the
document until the answer (both the maintainer's, 2026-09-29); a state
column (V5).

## Files to Modify

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/:
  SyncController.kt:      the query parameter; KDoc of the refusal
  SyncService.kt:         purgeRecord's check before the delete
  SnapshotsRepository.kt: "a live row of the record above n", reading
                          seq and deleted only
  dto/SyncDtos.kt:        RECORD_CHANGED, APPLIED_SEQ_INVALID
backend/src/main/kotlin/com/keepclone/backend/config/ApiExceptionHandler.kt:
                          the 409 and the 400
backend/src/test/.../support/ApiTestClient.kt: purgeRecord takes the
  seq, and its callers follow; sync/SyncApiTest.kt: the new claims
backend/tool/smoke_test.py: its DELETEs carry the seq; one check of the
  refusal (backend/CLAUDE.md: a new guarantee gets one)
core/crates/keepclone-storage/src/migrations.rs: step 0009
core/crates/keepclone-sync/src/:
  store.rs:   the column, its meaning in the header, the delete
              stage's read, the [fetch owed] read
  checked.rs: Writing::tombstone through the one function
  account_records.rs: delete_from_account through it
  blobs.rs:   waiting deletes: queue, owed, promote, drop; the free
              reads every row
  transfer.rs: start_blob_deletes (step 2) sends only what is owed
  apply.rs:   the raises; the drop for both states; apply_tombstone
              promotes; retire takes the seq
  push.rs:    the contiguous ack raises (and V4)
  pass.rs:    the parameter; record_delete_answered's three outcomes;
              the module doc's step 3
  fetch.rs:   forget-then-apply for [fetch owed]; received counting
  http.rs:    the refusal's code readable by the delete step
  wire.rs:    the parameter's and the code's names
  fork.rs:    behind_horizon resets the seq; deleted_elsewhere's
              comment re-derived
  rebuild.rs: on_cut resets the seq
  engine.rs:  delete_record's doc
core/crates/keepclone-core/src/account/notes.rs: delete_forever's doc
  ("an edit reaching a purged note comes back as a copy" is no longer
  how a restore is answered), and sweep_trash's
core/crates/keepclone-sync/tests/support/fake_server.rs: V11
core tests (two_devices support), and live_convergence.rs: V12
docs: see Task Checklist, step 9
```

## Task Checklist

1. Check the assumptions below; a broken one is a log line.
2. Backend, test first. Claims: a `DELETE` with no live row above its
   seq deletes and tombstones as now; one with a live row above it is
   409 `record_changed` and every row is still there; the tombstone
   alone is not a newer row (a retry after acceptance is 200, count 0,
   no second tombstone, no seq spent); a missing or negative seq is
   400 `applied_seq_invalid`; a sibling device's push between the
   deleting device's pull and its delete is what gets refused
   (backend/CLAUDE.md, the sibling path); the ceiling is never asked.
3. The fake server, to the same claims (V11).
4. Migration 0009 and `store.rs`.
5. The applied seq on every path in the Analysis. Claim: the named
   seq never passes a row of the record this device does not hold in
   its document — including a waiting row below an applied one (V3)
   and a row dropped while deleted (V6).
6. [deleted here], the send and its answer, the fetch-back, the
   picture deletes (Strategy 3, 5, 6, 7).
7. Core tests — the claims, not the steps:
   - each AC two-device case: `DeleteForever` and the sweep, each
     with the delete owed across an exit flush; the note back on the
     account and both devices, restored, with its pictures — a picture
     whose only copy was on the deleting device included;
   - the returning note is indistinguishable from a restore pulled:
     same views, no fork notice, counted as received;
   - a held newer row: the server refuses (B187's purge), and nothing
     more is asserted about what A then shows (Boundaries);
   - an unraced delete, a retry answered as already deleted, and a
     fetch that finds a tombstone or nothing each end as gone, with no
     second call and no error;
   - a Delete forever while that note's own rows are in flight is
     accepted when the ack is contiguous (V4) and refused when another
     device's row landed between;
   - stopped and reopened in [deleted here], with the DELETE out, in
     [fetch owed], and with the fetch out: each ends as the
     uninterrupted run does;
   - a pulled row for a note in either state changes nothing on the
     device until the answer;
   - a merged account record's delete takes the same path (V14);
   - every existing delete-forever, sweep, purge and attachment test
     stays green; one that relied on the fake's old tombstone is named
     in the result.
8. The live case (V12).
9. Docs, in the same pass:
   - `doc/architecture/wire-contract.md`: a heading stating the claim
     (a delete is the one write refused over a newer row), the
     parameter, the codes, the retry; `deletion.md` "Purging";
     `sync-loop.md` step 2; `history.md`'s table row; `doc/security.md`
     "How far behind a writer was" (used, never stored);
     `versioning.md` (required at floor 1); `backend/doc/architecture/api.md`
     and `backend/doc/slices/sync/sync.md`;
   - `core/doc/architecture/sync.md`: "The tables" (step 0009), "The
     pass" step 3 and 5, and on that page a heading stating the claim,
     with a `trap:` block binding `pass.rs`, `checked.rs`, `apply.rs`,
     `fetch.rs` and `blobs.rs`: **a note's delete is stored state, not
     a step of the pass**, and why its pictures wait; the "A tombstone
     forgets an owed edit" section's last paragraph (`forget_record`'s
     other caller);
   - `core/doc/architecture/attachments.md`: the deletes paragraph and
     the pending-row rule; `application-api.md`'s trash paragraph;
   - `doc/toolbox.md`: the `live_*` row's prose names the new case;
   - the three ADR revisions below, `revised:` dates added; then
     `cairn adr check`.
10. The Definition of done's checks; the result lists V1-V14 as taken
    or changed.

**ADR text, drafted for the executor — apply it, do not re-argue
it.** Dated the day it is applied.

ADR-0018, `## Revisions`, newest first:

> **A record's delete names the `seq` its device applied, and is
> refused over a newer row** (`B182`). `DELETE /sync/records/{recordId}`
> carries `applied_seq`, the newest row of the record its device holds
> with nothing unread below it, and is refused `record_changed` while
> the record has a live row above it; the device then fetches the
> record back. It is the one write that names a position, and the
> reasoning in "Why uniform append-only" does not reach it: every other
> write merges, so a stale one converges and refusing it would detect a
> conflict the merge resolves; a delete merges nothing and destroys
> every row, so a stale one destroys a change its device never saw — a
> restore made on another device. The server compares sequence numbers
> it already holds and reads nothing of the record (ADR-0001); the
> number is used by the call and stored nowhere (ADR-0012). No push
> names a `seq` it supersedes (ADR-0027).

ADR-0013, `## Revisions`, newest first:

> **A purge is refused over a change its device has not applied**
> (`B182`). A device deletes a note from itself at once — a Delete
> forever, or the trash's sweep — and sends the `DELETE` with a later
> pass; a restore another device pushes in between would be among the
> rows it drops, with no copy anywhere. The `DELETE` now names the newest
> row its device applied and the server refuses it while the record
> holds a newer one; the device fetches the note back as the account
> has it, and says nothing (the maintainer, 2026-09-29). The account
> never accepted that delete, so nothing it accepted is undone: r4's
> "silently undoing a delete" is about a delete the account took. A
> notice was weighed: one after a tapped Delete forever and not after
> the sweep is behaviour a person cannot predict, one after both is
> noise, and what it would explain is two people disagreeing. A
> retried `DELETE` answered as already deleted ends the note, and so
> does a fetch that finds the account deleted it.

ADR-0014, `## Revisions`, newest first:

> **A note deleted here owes its pictures' deletes once its record's
> delete is accepted** (`B182`), not when it leaves the device: the
> server may refuse that delete, and the note has to come back with
> its pictures. Until then the deletes are kept and not sent, and a
> picture whose only copy is here keeps its bytes (§8's free counts a
> kept delete as owed). A note whose tombstone is pulled owes them at
> once, as before: the account has already taken that delete. §5's
> order — deletes before anything else sent — holds for every delete
> that is owed.

## Boundaries

- **B187 owns what this device does and says about a row it holds.**
  Do not gate `delete_forever` or the sweep on the quarantine, add a
  refusal reply, or change what the trash shows for a held note.
  `sweep_trash`'s existing `is_quarantined` skip (F126) stays exactly
  as it is. What a refused delete over a held row leaves here — the
  rows back in the quarantine, the note absent until they apply — is
  accepted and is B187's to change; no test pins it.
- **B183 owns the window and when emptying happens.** Do not touch
  `trash_window_days`, `sweep_window_days`, `SetTrashWindowDays`,
  `TrashDueUnder`, the schedule (`schedule_over`), or where the sweep
  runs (`application/record.rs`, a completed pass's end). Nothing here
  may assume a tombstone follows a pull: B183 will tombstone offline,
  and its two-device criterion rides these states unchanged.
- **No shell change.** `mobile/` and both bindings are untouched: no
  notice, no copy change in `confirm_delete_forever.dart`, no event.
- **The push path is untouched**: no seq on a push (ADR-0027), the
  `record_deleted` refusal and its pull (`push.rs`, wire contract)
  unchanged.
- **The server stores and logs nothing new**: no column, no log line
  carrying `applied_seq`; `snapshots:purge`, the ceiling (ADR-0035)
  and tombstone collection are untouched.
- **`fork.rs` `deleted_elsewhere` keeps its behaviour**; only its
  argument is re-derived. No copy is made for a note deleted here.
- **No retry loop**: a refused delete is never re-sent as is; it
  becomes a fetch. The exit flush sends no delete (V9).
- **Migrations**: one new step; 0001-0008 are not edited.
- **ADR-0013's rationale entries, ADR-0016's endpoint table and
  ADR-0027** are not edited; the three revisions above are the ADR
  change.
- **One commit for backend and core.** A backend that requires the
  seq before the core sends it answers 400, which today's core reads
  as "never stored" and forgets the note locally.

## Definition of done

The product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd backend && ./gradlew test          # needs a Docker daemon
WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up --build -d
cd backend && python3 tool/smoke_test.py --base-url <api> --web-url <web>
cd core && KEEPCLONE_SERVER_URL=<api> cargo test -p keepclone-core \
    --test live_sync --test live_convergence --test live_account \
    --test live_session --test live_attachments -- --ignored
docker compose -p <project> down -v
cairn adr check
```

The stack is the executor's own (`backend/README.md`, "A stack of
your own"), never the shared one on `:8080`. No Flutter or wasm check:
nothing under `mobile/` or `bindings/` changes.

Assumptions about the tree, to check before the first edit:

- No `sync_records` column holds a seq (migrations 0002-0008), and
  0 is never one (`accounts.last_seq` starts at 0, `nextSeq` returns
  it incremented).
- `store::forget_record`'s callers are `checked.rs` `tombstone`,
  `apply.rs` `apply_tombstone`, `pass.rs` `record_delete_answered`
  and `account_records.rs` `delete_from_account`.
- `checked.rs:80` saves the tombstoned row with its document; the
  account-record tombstone does not.
- `blobs::owed_deletes` is read by `transfer.rs` `start_blob_deletes`
  (step 2) and by `blobs.rs` `free_unnamed`.
- `Exchange::Refused` carries the status only; `fetch.rs` `fetched`
  does not extend `received_records`.
- `fake_server.rs` `purge` always writes a tombstone and counts it.
- The exit flush has no delete stage (`pass.rs:312-317`).
- `ApiTestClient.purgeRecord` is the one helper every backend test
  deletes through.

## Risks

- **A raise placed where it is not safe** passes a row the document
  lacks, and a restore is purged with no copy — the bug this task
  exists for. What shows it: a two-device test where the restore
  lands between an own ack and the delete (V4), and one with a
  waiting row below an applied one (V3).
- **A raise missed** makes a delete refused needlessly: the note comes
  back once and a second delete takes it. Safe; shows as an unraced
  delete test refused.
- **A lost ack before a delete** is refused the same way; rare.
- **A picture whose removal was sent before a refused delete** is gone
  from the note that comes back (410, drawn as deleted): ADR-0014 owes
  a removal's delete at the edit, before the edit is pushed. Existing
  behaviour, not widened here.
- **A trashed note another device keeps writing to** (the label
  strip) is refused and fetched each pass until the writes stop.
- **B163** (a server restored from an older backup) makes every seq
  comparison unreliable, this one included; not this task's.
- **An empty document on a row not tombstoned** never arises here
  (V5); a path that produces one is a log line and a stop.

Noticed, for the result: `backend/CLAUDE.md` and ADR-0035 §4 name a
`records:purge` endpoint that does not exist; the call is
`DELETE /sync/records/{recordId}`.
