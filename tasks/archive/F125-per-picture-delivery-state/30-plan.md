# Plan — F125

Prepared without the maintainer on 2026-09-23 at `d9e5509`. Every fork
is closed with a default, and each default is listed below as open to
veto. A message change regenerates the bindings, so this task **runs
alone** in the runs-alone slot.

## Open to veto

| # | Choice | Default | Why |
|---|---|---|---|
| V1 | Where the state rides | A field **on `CardAttachment`**: `delivery: Delivery`, a plain enum in `messages.rs` | The web client (`F099`) consumes it unchanged, since it is plain data in the wasm-clean vocabulary. `reproject`'s card diff then reports a delivery change as `ViewChanged` for free. Rejected: a separate query command (a round trip per tile), and a hash-to-state map beside `attachments` (two lists that have to agree) |
| V2 | Names | `enum Delivery { Delivered, Owed, TooLarge }`; field `delivery` | These are the old client's `UploadState` without `waitingForSpace`. `Owed` avoids `Pending`, because `BlobState::Pending` includes refused rows, and one name must not carry two concepts. `Delivered` covers "no row here" (another device's picture) and `DeletedOnAccount`, because this device owes nothing for either |
| V3 | "Waiting for space" | **No fourth variant.** A shell joins `Owed` with `Status.account_state == Full`, as the card's marker slot already joins account-level facts (`application-api.md`) | A variant would flip every open note on every account-state change, which means `NoteChanged` from the sync pass as well. The old client's only difference for this case was a semantics label and a viewer caption |
| V4 | What the arrival event names | `CoreEvent::AttachmentsArrived { hashes: Vec<String> }`, **one per pass**, raised only when the pass downloaded something. No note id | A tile is keyed on the hash (`F116` D8), and the same hash is drawn on a card, in an editor and in a viewer. A download changes no `Note` answer, so a `NoteChanged` for it would redraw an editor that did not move. One per pass follows the "never one per record" rule |
| V5 | How an upload or a 413 reaches an open editor | The account adds open notes that name a moved address to `changed_open_notes`, and `transfer()` calls `changed_notes(Remote)` | This reuses the existing sink and the existing event order. The `Note` answer really moved (its `delivery`), so `NoteChanged` is the true event |
| V6 | Event order | views, open notes, **arrivals**, status | Follows `application-api.md`'s fixed order: what moved first, the summary last |
| V7 | `U012`: what a refused picture looks like | Taken from `ADR-0032` r2026-09-14: on the tile, in its viewer and on the sync screen, off the health axis. The core adds `Status.notes_with_pictures_too_large: Vec<String>` (empty when none). The words are the shell's | See `10-description.md` "Decided here". The one fork that remains is whether the status field lands here or in a later task. Here, because it is the same message change and saves a second runs-alone regeneration. Veto: drop phase 4, and file the field with the sync-screen follow-up |
| V8 | `TransferOutcome` (sync crate) | Carries **addresses**: `uploaded`, `refused` and `downloaded` become `Vec<String>`; `freed` stays a count. The facade's `Transfer` reply keeps its `u32` counts, taken from `len()` | One fact, one place: a count beside a list can disagree |
| V9 | Wire and live tests | **The wire is not touched.** No HTTP request or answer changes, so `live_sync` and `live_attachments` are not in the gate | Only the engine's report of what it did changes |

## Analysis

- `CardAttachment` is built twice, in `application/cards.rs:39` and in
  `application/editor.rs:703`, both purely from `AttachmentRef`. Neither
  function can see a blob row.
- `blobs.rs` has what is needed. `BlobRow { state, too_large }`,
  `pending()` filters `too_large = 0`, and `all_rows()` is private. A
  row absent from the table is a picture this device never sealed.
- `SyncEngine::transfer_pass` counts through `Moved.count`.
  `upload()`'s match knows each address's fate (`Answered` → confirm,
  `TooLarge` → mark). `fetch_blob` returns `Downloaded::Bytes` per
  address.
- `Application::transfer` (sync.rs:238) raises `reproject` and
  `restate` only. `changed_notes` (application.rs:263) drains
  `Account::take_changed_open_notes`.
- `Status` is assembled in `application/status.rs:~100`, where
  `notes_waiting_for_room` is the precedent for a list of ids.
- `addresses_notes_name` decodes every note. It is too expensive for
  `restate`, which runs once per writing command (`T040`).
- Mobile: `sync_running.dart:91` switches with `default`, so a new
  event variant raises no analyzer error. `CardAttachment(...)` is
  constructed in `mobile/test/support/golden_path.dart:286` and in
  `mobile/test/notes/list/note_card_metrics_test.dart:80,94`, which is
  where the new required field lands. `golden-path.json` carries only
  `"attachments": []`, so the fixture does not move.

## Task Checklist

1. **Baseline.** Run the whole gate below before the first edit and
   keep its output.
2. **Sync crate.**
   - [ ] `TransferOutcome` names the addresses it uploaded, refused and
     downloaded (V8). Adjust `tests/attachments.rs`'s helper.
   - [ ] One read of every pending row, refused ones included, for the
     delivery lookup: one query, not one per attachment.
3. **Account (`keepclone-core/src/account`).**
   - [ ] The delivery lookup is exposed as a plain value, and the facade
     crate maps it to `Delivery`.
   - [ ] `transfer_pass` marks the open notes that name an uploaded or a
     refused address as changed (V5).
4. **Vocabulary and facade.**
   - [ ] `Delivery` and the `CardAttachment.delivery` field;
     `CoreEvent::AttachmentsArrived { hashes }`;
     `Status.notes_with_pictures_too_large` (V7).
   - [ ] Both `attachment_of` conversions take the lookup, which is read
     once per projection and once per `Note` answer. Fold the two into
     one function, since they are character-identical today.
   - [ ] `transfer()` raises views, then `changed_notes(Remote)`, then
     arrivals, then status (V6).
   - [ ] Status: the too-large note ids are computed only when a refused
     row exists (a cheap `EXISTS`). Otherwise they are empty and cost
     no note decode.
5. **Tests.** Write each test in the list below, and see it red first
   against the stated mutation.
6. **Bindings.** Regenerate; fix the two Dart test files' constructors
   (`delivery:` argument, plus the fixture decoder's reading of it).
   Nothing in `mobile/lib/` changes.
7. **Docs.** Update `core/doc/architecture/application-api.md`: the
   card fields block (`attachments.delivery`), "The events" (the new
   event and its order), and the status fields (the too-large list,
   with `ADR-0032` named). Update `core/doc/architecture/attachments.md`
   to say where the `too_large` mark surfaces.
8. **Gate.** Run the gate below.

## Load-bearing tests

Each test is named for the behaviour, and each is seen **red first**
against the mutation beside it. Put them in
`keepclone-core/tests/application_editor.rs` or `application_sync.rs`
over the two-device fixture, driven through `dispatch`. Refusals use
`FakeServer::set_max_blob_bytes`.

| Test (behaviour) | Mutation that must turn it red |
|---|---|
| a picture attached here reads owed on its card and in its note | `attachment_of` always answers `Delivered` |
| a picture the account stored reads delivered, and the pass raised the card's `ViewChanged` and the open note's `NoteChanged { Remote }` | skip marking open notes in `transfer_pass` (V5) |
| a picture the server refused as too large reads too large, and its note is on the status while health stays as it was | the lookup ignores `too_large` / the status list is always empty |
| a picture another device added, not yet downloaded, reads delivered | a row absent from the table maps to `Owed` |
| a cleared too-large mark reads owed on the next answer (account level, `tests/attachments.rs`, through `retry_refused_attachments`) | the lookup is cached per open note |
| a pass that downloads one picture raises one `AttachmentsArrived` naming exactly that hash, after `NoteChanged` and before `StatusChanged` | emit the event with every named hash, or after `StatusChanged` |
| a pass that downloads nothing raises no arrivals event | emit `AttachmentsArrived { hashes: [] }` unconditionally |
| sync crate: the outcome names the address a 413 refused and the one it stored | record the refused address in `uploaded` |

The existing tests that assert `Transfer.downloaded` and
`attachments_not_on_device` must stay green untouched. That is the
"counts still move" criterion.

## Boundaries

- **No shell UI.** `mobile/lib/**` is not edited. The only Dart edits
  are the two test files that construct `CardAttachment`, and the
  generated half. The tile, the badge, the viewer caption and the
  sync-screen card belong to `F116` and to the follow-up.
- **No wording in the core.** No sentence, label or string for a
  person is added under `core/`.
- **No `Command` for the retry.** `T048` owns it. Do not add a caller of
  `retry_refused_attachments` outside tests.
- **`Health`, `Severity`, `Loudness`, `Remedy` and `has_undelivered_work`
  do not change for a refused picture** (`ADR-0032`).
- **`blobs::pending()` keeps its `too_large = 0` filter.** The upload
  queue must still skip refused rows; the lookup is a separate read.
- **The wire is untouched.** Nothing in `http.rs`, `wire.rs` or the
  request each transfer step sends changes.
- **`core/bindings/flutter/src/api.rs` is not hand-edited.** The
  vocabulary reaches Dart through `rust_input`.
- **`frontend/` is read-only.**
- `F116`'s files and plan are not touched.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
cd core && cargo fmt --check                               # clean
cd core && cargo clippy --all-targets -- -D warnings       # clean
cd core && cargo test                                      # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l   # 0 on the second run
cd mobile && fvm dart format .                             # no rewrites
cd mobile && fvm flutter analyze                           # no issues
cd mobile && fvm flutter test                              # all green
cd mobile && fvm flutter test tool/measure    # the real core, regenerated

# the new names exist in the vocabulary, and in the generated Dart
grep -c "AttachmentsArrived\|enum Delivery\|notes_with_pictures_too_large" \
  core/crates/keepclone-core/src/application/messages.rs   # >= 3
grep -rln "AttachmentsArrived" mobile/packages/keepclone_core/lib \
  | wc -l                                                  # >= 1
# no shell edited beyond the two test files
git diff --stat -- mobile/lib | tail -1                    # empty
# no person-facing wording in the core
grep -rniE "too large to upload|not uploaded yet|too large for this" \
  core/crates                                              # nothing
```

`live_sync` and `live_attachments` are **not** in the gate. The wire is
not touched (V9).

## Risks

| Risk | What would show it |
|---|---|
| The lookup read per projection slows reprojection | `T040`'s measure, or `application_view` tests timing out. It is one read of the pending rows (the blob table has no index on `state`; the rows are few), and never one per attachment. "Once per projection" is a cost claim no test here can observe; it rests on the code |
| The status's too-large list decodes every note on each `restate` | A slow keystroke path. The `EXISTS` guard is the answer. It is a cost claim no test here can observe (nothing counts decodes on this path), so it rests on the code and on `T040`'s measure, not on a test |
| The card diff now changes on every upload, which means more `ViewChanged` | Intended: the card's mark moved. Still at most one per view per pass |
| The regenerated Dart renames something outside this change | The second-run `wc -l` is not 0, or `flutter analyze` flags `lib/`. Stop and report; do not patch `mobile/lib` |
| `T048` later clears marks and raises nothing | Out of scope. `T048`'s command must reproject and raise `changed_notes`; say so in its log when it runs |
