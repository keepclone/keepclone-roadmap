# B092 plan: announce what a refused transfer moved

## Analysis (at `eade356`)

- `SyncEngine::transfer_pass` (`keepclone-sync/src/transfer.rs:110`)
  gathers each step's `Moved` and `?`s every storage call; an `Err`
  drops the lists although `blobs::confirm`, `mark_too_large` and
  `store_downloaded` committed per address.
- `Account::transfer_pass` (`account/attachments.rs:180`) `?`s before
  `mark_open_notes_naming`; `Application::transfer`
  (`application/sync.rs:254`) returns `Refused` with no events.
- Wire `Err` mid-pass: a 507 whose storage read is answered unclassified
  (`push.rs:203` → `exchange` → `UnexpectedStatus`); no fake knob does
  that yet. A download is followed by an `Err` only on a SQLite fault.
- Precedent: `pass_moved` (`engine.rs:302`), read after any answer.

## Strategy (default, open to veto)

Engine: a `TransferMoved { uploaded, refused, downloaded }` record on
the engine, cleared as `transfer_pass` starts (before `stopped()`),
appended where each address commits (replacing `Moved`'s lists), read
through `last_transfer_moved()`; `TransferOutcome`'s three lists are
copied from it, so the two cannot disagree. Account (B089's shape): run
the engine, mark the open notes from the record however it answered,
then return the engine's answer; `last_transfer_moved()` beside
`last_pass_moved()`. Application: the `Err` arm replies `Refused` and
raises `transferred(record.downloaded)` (views, notes, arrivals,
status); no `report`, as a refused record pass. No message change.

Rejected: `Err(TransferFailed { error, moved })`: a new error type at
every caller, and the lists riding `AccountError` up. The core diffing
blob rows: two reads per pass, blind to downloads, a 410 read as an
upload.

## Open to veto

| fork | default |
|---|---|
| where the moved list survives an `Err` | engine record, as `pass_moved` |
| refused transfer raises | `transferred()`: views, notes, arrivals, status |
| activity on a refused transfer | none; only a finished pass earns it |
| download-then-`Err` | by construction; no storage-fault seam for tests |
| fake server | gains a storage-read status knob, test support only |

## Files

- sync: `src/transfer.rs` (the record), `engine.rs` (field, carried in
  the rebuild at `:376`, accessor), `lib.rs`; `tests/attachments.rs`;
  `tests/support/fake_server.rs` (the storage-read knob).
- core: `account/attachments.rs`, `account.rs` (record as `PassMoved`),
  `application/sync.rs` (`Err` arm), `tests/application_sync.rs`.
- docs: `attachments.md` (`transfer_pass()`), `application-api.md`
  ("The events": a refused transfer beside the refused pass).

## Checklist

- [ ] Baseline: gate green; the tests below written and seen red.
- [ ] Engine record: cleared at start, appended per commit, outcome from it.
- [ ] Account marks from it on both answers; `Err` arm: `transferred()`.
- [ ] Both docs say it; the gate; each mutation below turns a test red.

## Load-bearing tests (red first; mutation to repeat)

| claim | mutation |
|---|---|
| stored then 507 + unclassified read: `Refused`; `NoteChanged{Remote}` for the stored picture's note only, views before, status after; it reads `Delivered` | restore the `?` before the marks in `Account::transfer_pass` |
| 413 then 507 + unclassified read: the refused note announced, reads `TooLarge` | mark only `uploaded` on the `Err` path |
| fails before anything moved: no `ViewChanged`, `NoteChanged` or `AttachmentsArrived` | mark every open note on `Err` |
| a refused transfer after one that moved does not re-announce it | drop the clear at the start |
| engine: a pass that downloads one and ends at the next names it in the record | fill the record only at the end |
| the reply is `Refused`; no activity entered | answer `TransferFinished`; call `report` on `Err` |

## Boundaries

- Core only, the files above. Not `http.rs`, `push.rs` (`read_storage`
  keeps its `?`), `messages.rs`, `bindings/`, `mobile/`.
- Unchanged: which statuses are `Ok` or `Err`; the Ok path's events and
  `report`; `mark_open_notes_naming`'s body; `retry_refused_blobs`
  (T048, back in the backlog, may remove it); 410 still marks no note.

## Definition of done

Shared target, beside the slot; touch the edited sources first:

```sh
cd core && touch crates/keepclone-sync/src/transfer.rs \
  crates/keepclone-core/src/account/attachments.rs \
  crates/keepclone-core/src/application/sync.rs
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo fmt --check
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo clippy --all-targets -- -D warnings
cd core && CARGO_TARGET_DIR={keepclone}/keepclone/core/target cargo test
git status --porcelain core/bindings/flutter mobile/packages   # nothing
```

## Risks

- The download claim has no red test; a reviewer reads that the record
  is appended where `store_downloaded` commits, not at the return.
- T048 (backlog, re-scoped) may remove the retry from `transfer.rs`:
  whichever lands second rebases.
