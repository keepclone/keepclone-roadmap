# B206 — plan

Prepared 2026-10-07 against main 88afcfd0 (main has moved to 99862a2d
since; `core/` is identical), under a lead. The loss is read from the
code, not reproduced: no build ran. The first test below is the
reproduction, red on the base. No message, wire or backend change.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **A table of waits**: step 0010 creates `blob_delete_waits (address, waits_on, PRIMARY KEY (address, waits_on))` with an index on `waits_on`, copies every `blob_deletes` row whose `waits_on` is set, and drops that column. `blob_deletes` goes back to meaning "this device owes the delete". | One address can wait on several notes; one column cannot say that. Every applied row asks by note, hence the index. Migration steps are never edited (`migrations.rs` header). | Keep `waits_on` and add a second table for the extra waits: two places saying one thing. |
| V2 | **A note deleted here records a wait for every address it names**, also one another note still names. The debt row is written as today: only when no other note names the address. | At step 1 of the loss, N1 is deleted while N2 names X; today nothing remembers that N1 named X, and N1 names nothing once deleted. | Record a wait only when another deleted note named it: not knowable, a deleted note keeps no document. |
| V3 | **A wait blocks every delete of its address**: `owed_deletes` is the debt rows with no wait, whatever queued them (a delete forever, an edit removing the picture, a pulled tombstone, the keep). | A note that comes back names the address whoever owed its delete; the tombstone and edit ways in are closed by the same rule. | Block only the debt the note's own delete queued: those two ways stay open. |
| V4 | **A note that comes back** (`row_applied`) **drops its waits and the debt rows of the addresses it waited on**, whether or not its returned version still names them — what `drop_deletes_waiting_on` does today. | No decode inside the apply transaction; mirrors B182. | Drop only what the returned version names: a decode per applied row. Cost of the default: an address the returned version no longer names, and some other act owed, stays on the account (an orphan, never a loss). |
| V5 | **The free counts a waited address as kept**, beside the debt rows (`kept_deletes`). | A wait means the note may come back naming these bytes; a pending picture's only copy must stay. | Count the debt rows only: holds today, but leans on V2 always writing a row. |
| V6 | **Where the claims are proven**: the keep's real window once, in `keepclone-core`'s two-device tests; every other claim at the sync engine's level (`keepclone-sync/tests`, seeding a second note with `attachments.rs`'s `also_name`); the one-write case as two `delete_record`s in one checked write. | The window needs a copy review, a per-record refusal and three passes; one test is evidence enough that it is reachable. The application's sweep trigger is B183's to change. | Every claim through the application: slower, and B183 rewrites the sweep's. |
| V7 | **ADR-0014 gains a new dated Revisions entry**; the 2026-10-07 one is not reworded. | `00-RULES.md`: the record changes with its reasoning; the earlier entry still holds for one note. | Extend the 2026-10-07 entry. |

## Analysis

The description's "The loss" holds at 88afcfd0; the trace in short:

```text
SD  phone B, N1 and N2 both naming X, today

 B  DeleteForever N1   checked.rs tombstone -> queue_deletes_of_note:
                       N2 names X -> nothing recorded; delete_here(N1)
 B  DeleteForever N2   N1 names nothing -> blob_deletes(X, waits_on N2)
 B  pass step 3        DELETE N1 -> 409 record_changed -> fetch owed
                       DELETE N2 -> 200 -> owe_deletes_waiting_on(N2)
                       second blob stage: DELETE /attachment/blobs/X
 server                X -> marker; PUT X answers 410 from now on
 B  pass step 5        fetch N1 -> applied as new, naming X
```

```yaml
callers_today:
  waiting:   checked.rs tombstone (Owed::OnceTheNoteIsDeleted)
  owed_now:  apply.rs apply_tombstone (Owed::Now), engine.rs remove
             picture (queue_delete), checked.rs copy_onto_note
  owe:       pass.rs record_delete_answered (taken), fetch.rs fetched
             (nothing came back), apply.rs apply_tombstone
  drop:      apply.rs row_applied (any row of the record applied)
  read:      blobs.rs owed_deletes (what is sent), kept_deletes (free)
the_window: description, "How two notes come to name one address"
```

## Implementation Strategy

1. **The waits as rows** (V1): step 0010; `blob_deletes` is the debt,
   `blob_delete_waits` what holds it back.
2. **Recording** (V2): `queue_deletes_of_note` with
   `OnceTheNoteIsDeleted` writes a wait for every address the leaving
   note names, and a debt row for those no other note names. `Owed::Now`
   is unchanged. `queue_delete` no longer clears a wait.
3. **Sending** (V3): `owed_deletes` answers debt rows with no wait.
4. **Answers**: owe (the note's delete taken, or the account deleted
   it) removes the note's waits only; a debt row whose last wait went is
   owed. Come back (V4) removes the note's waits and the debt rows of
   those addresses.
5. **The free** (V5) keeps a pending row whose address has a debt row
   or a wait.

Rejected on the way: re-uploading the bytes when the note comes back
(the marker refuses it); sealing the returned note's pictures again
under new addresses (a write on a fetch, and no bytes when the free has
run); ordering the keep's two rows copy-first (a per-record refusal
still splits them, and it closes only this way in); filtering the sent
deletes by what notes name (step 3 sends before step 5 fetches, and a
note owing its fetch names nothing).

## Files to Modify

```yaml
core/crates/keepclone-storage/src/migrations.rs: step 0010
core/crates/keepclone-storage/tests/storage.rs: the step-9 rewind and
  the LATEST_VERSION it pins move to step 10; the V1 migration claim
core/crates/keepclone-sync/src/blobs.rs: module doc, queue_delete,
  queue_delete_waiting_on, owed_deletes, kept_deletes,
  owe_deletes_waiting_on, drop_deletes_waiting_on, queue_deletes_of_note
  (names may follow the new meaning; one concept, one name)
core/crates/keepclone-sync/src/{pass,fetch,apply,checked}.rs: doc
  comments only, if a sentence names the old column; no behaviour change
core/crates/keepclone-sync/tests/: deletes.rs or attachments.rs, the
  sync-level claims
core/crates/keepclone-core/tests/: the keep-window claim, beside
  application_copies.rs's pair or in application_delete_race.rs
core/doc/architecture/sync.md: the storage table (blob_deletes row),
  the SC diagram's "waiting on it" lines, "A note's pictures wait for
  its delete"
core/doc/architecture/attachments.md: the table at "blob_deletes", the
  free in "The transfer runs beside the flush", the paragraph "A note
  deleted here owes its pictures' deletes"
core/doc/architecture/storage.md: the step list (0009 is missing from
  it too; add both)
doc/adr/0014-attachments-as-content-addressed-blobs.md: V7
```

## Task Checklist

1. Check the assumptions under Definition of done.
2. Write the keep-window test and the two-notes test (refused note
   deleted first); see both red on the base, and say so in the log.
3. Step 0010 and its storage test.
4. `blobs.rs` per the Strategy; the callers' docs.
5. The remaining claims below.
6. Docs and ADR-0014 (V7); `cairn adr check`, `cairn arch check`.
7. The checks under Definition of done.

## Claims the tests prove

Each is a claim; how to arrange it is the executor's.

```yaml
the_window (two devices, keepclone-core):
  - after A keeps the copy and only the note's row reaches the account,
    B holds the note and the copy both naming the copy's pictures
  - B deletes forever the note, then the copy; the note's delete is
    refused (a newer row from A), the copy's taken: after the passes
    and transfers, the note is in Notes on both devices, every address
    it names is stored on the account and not deleted, no DELETE of
    those addresses was sent, and neither device misses a picture.
    Red on the base.
two_notes_one_address (sync engine):
  - refused note deleted first, the other taken: no DELETE of X, X
    stored, the note back naming X. Red on the base.
  - refused note deleted second: the same. Green on the base; a guard.
  - both taken: one DELETE of X, sent only after the second is taken
  - both in one checked write, each of the two refused in turn: no
    DELETE of X
  - N1 deleted here, N2 then leaving by a pulled tombstone, and by an
    edit removing X, before N1's answer; N1 refused: no DELETE of X
  - N1 deleted here while N2 stays: N1 taken sends no DELETE of X, and
    leaves no wait behind (a later removal of X from N2 is sent)
  - a stop after the taken note's answer and before the refused one's
    fetch: the reopened device ends the same, no DELETE of X
  - a pending X (its only copy on this device): the free keeps its
    bytes while either note waits
storage:
  - a file at step 9 with one owed and one waiting row migrates to the
    owed row sent and the waiting one held until its note is answered
    (or the equivalent read of the two tables)
existing:
  - B182's deletes.rs, application_delete_race.rs, application_copies.rs
    and attachments tests stay green unchanged
```

## Boundaries

- **B182's states are untouched**: what a record's delete names, the
  answers' three outcomes, the fetch-back, the pass's step order and
  the second blob-delete stage stay as they are. Only what a picture's
  delete waits on changes.
- **B187's and B183's**: `delete_forever`, its gate and messages,
  `sweep_trash`, `sweep_window_days`, `trash_window_start`, Empty
  trash, and the sweep's trigger (`application/record.rs`) are not
  touched. B187 and B183 come after this in v2.1 and name
  `blobs.rs`/`blob_deletes.waits_on` as B206's; leave a sentence in the
  result naming the column's replacement for them. No new test drives
  the application's sweep trigger (V6).
- **B172's**: `not_on_device`, `deleted_not_held` and the status's
  picture count are not touched.
- **The keep is unchanged**: `account/copies.rs` and `copy_onto_note`
  keep their one transaction and their rows' order.
- **No wire, backend, message or shell change**: no new `Failure`, no
  generated binding, nothing under `mobile/` or `frontend/`.
- **ADR-0014's decisions and its 2026-10-07 entry stay as written**
  (V7); ADR-0013 is not edited.

## Definition of done

Product checks (`doc/toolbox.md`):

```text
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && wasm-pack build bindings/wasm --release --target web
node core/bindings/wasm/check/check.mjs --browser firefox
```

The last two because step 0010 runs on the browser's SQLite too; no
live check, since nothing on the wire changes.

Assumptions about the tree, checked before the first edit:

- `blob_deletes.waits_on` is read and written only in `blobs.rs`,
  `migrations.rs` and `keepclone-storage/tests/storage.rs`.
- A deleted-here note ends only through `record_delete_answered`,
  `fetched`, `apply_tombstone` and `row_applied`; every other path that
  forgets a record (a rejoin's verdict, a fork) goes through one of
  them or never meets a deleted-here note.
- `attachments.rs`'s `also_name` makes a second note name an existing
  address, and the fake server's `refuse_record` refuses one record's
  push while storing the rest.
- SQLite's `DROP COLUMN` runs on both targets (step 0006 uses it).

## Risks

- **A wait no answer clears** holds its address's delete for good: an
  orphan on the account and a pending copy kept. Shows as a wait row for
  a note not tombstoned here; the claim "N1 taken leaves no wait"
  guards the common path.
- **V4's orphan**: a returned version that dropped X, with another act
  owing X, leaves X on the account. Accepted as rare; say so in the
  result if a test meets it.
- **Not closed**: a third device holding the note's keep row unapplied
  (quarantined) applies the copy's tombstone and owes X. Out of scope;
  the device cannot read what a held row names. Name it under Noticed
  if the executor finds it reachable.
