# T112 log

- 2026-10-18 lead: prepared under a lead. The preparer's signals: V1 overrode the maintainer's rename under a same-bytes rule the lead had put in the brief; the lead withdraws that rule (nothing has shipped), so the rename stands and V2 is moot. The plan revises ADR-0039, ADR-0015 and ADR-0033; a record changes only on the maintainer's word, so RFC025 (maintainer required) blocks T112 and U023. Stays in backlog.
- 2026-10-18 task-update: RFC025 accepted e. The colour stays `Option<String>` (64-byte limit on a shell's write, no `#RRGGBB` check in the core), the rename to `copy_of`/`copy_cause` is made, ADR-0040 is revised and ADR-0033 is not. Description, criteria and title follow; the plan carries an RFC025 block for re-preparation. ai_confidence 4 → 3 (definition changed). Status stays backlog. The colour rules move to the core in a task of their own.
- 2026-10-18 task-prepare (re-preparation under the lead): plan rewritten for RFC025 e against 89a03e26; the RFC025 block is folded in and gone. Line references re-checked; T109 has landed since the first preparation, so bytes are stable and the plan's baseline may use them. Three changes beyond RFC025: the first plan's `loro` dev-dependency in keepclone-sync is dropped, because the sync slice (`core/doc/slices/sync/sync.md:57-60`) says `loro` is named nowhere there; the hold tests build a broken note from `LoroDocument::blank` instead (V4). Skips now compare typed values everywhere (V1), since the same-bytes rule they served is withdrawn. The colour limit sits at the facade's SetColour and answers `Internal`, so a copy, a pull and "keep the copy's content" are never limited (V6). Description: H1 matches the title, "the Keep mine copy" in the criteria is the two copies fork.rs makes, the logging wording follows V2, and the rename grep excludes dated design notes (00-RULES). ai_confidence 3 → 4.
- 2026-10-18 lead: read the veto table, Boundaries and Definition of done; no override. V2 (the hold row stands for ADR-0015's "logged as an error", no new log line) is kept because the existing malformed-payload hold in apply.rs writes no log line either; the lead's reading, not reviewed. Set ready; waits for a core slot after B239 and B237, and rebases onto their landings (shared files).

## Execution (under the v2.1 lead, checkout agent2, base b7fe18d6)

Re-checked against b7fe18d6 before the first edit (B237, B239, B240 landed after the plan's 89a03e26):

```yaml
line references:
  held:    model.rs MetaKey/MetaValue/Note; document.rs meta, note(),
           is_trashed, rank, set_meta, remove_meta; session.rs 82-84,
           398-408, 463-473; editor/text.rs; editor/content.rs;
           account/notes.rs (B240 touched attachments.rs only, so every
           notes.rs line holds); apply.rs import 570-640; fork.rs 58-95,
           175-206, 280-319; checked.rs 168-177; views.rs 230-248,
           338, 399-415; application.rs 559-586
  moved:   loro/document.rs meta_map 324, meta_value 450, meta() 504,
           set_meta 568 (B240 added put_back_to and rebuilt_until, +51
           lines); tests/hide_untick_paste_in_one_read.rs test doubles
           at 178 and 270 (+3); tests/support/two_devices.rs SetMeta at
           538 (+7). No design change
assumptions:
  MetaKey outside tests: held; nothing under core/bindings or mobile
  pulled note stored only by apply.rs import and fork.rs behind_horizon:
    held. B239's uncut_document and rebuild::on_cut are account records
    only (a note's BehindCut goes to NoteBehindHorizon; uncut_document
    is None for a note); fetch.rs and compact.rs store flags or this
    device's own documents
  retry_quarantine goes back through open_and_import -> import: held
  rank_between(None, Some(r)) refuses no valid r: held (rank.rs)
  NoteOperation::SetMeta built in two_devices.rs:538 and
    live_convergence.rs:167, matched in view_log.rs:404: held
  rust_input is crate::api, keepclone-core::application::messages: held
  sync_words.dart words malformed-payload (:335, :354): held
base tests: cargo test --no-fail-fast at b7fe18d6: 2105 passed, 0
  failed, 64 ignored
```

- Baseline (checklist step 2) is committed first, as tests run on the unchanged tree: `keepclone-core/src/account/notes.rs` tests (create_note; pin, archive, colour set and clear, stored and open; an unpin and un-archive of a never-pinned note; trash and restore, stored and open; a move between ranked notes and between twins) and `keepclone-document/tests/register_writes.rs` (a new note; show and hide checkboxes; both copy causes; keep the copy's content, setting and clearing). Each compares `operations_since` lines with literals captured at b7fe18d6. Found while capturing: a new note's `\n`, `created_at` and `rank` land in one Loro change (same second, merge interval 0), not two. The twins test ranks both twins to the same value first, so their history is the same whatever order their random ids sort in.
- A difference the plan does not list: "keep the copy's content" from a copy that holds no `pinned` onto a note that is pinned. At b7fe18d6 it deletes the `pinned` register; with typed fields the copy reads `pinned: false`, which cannot tell "absent" from "stored false", so the write stores `Bool(false)`. Same reading for `archived` and `show_checkboxes`. It follows from V1 and the typed model; it is named by a test.
- V10 in detail: `LoroDocument::new(peer, at, rank)` writes `created_at` and `rank` in a commit **outside undo** (`commit_outside_undo`), after the undo stack exists. The plan said "in one commit, as create_note does today"; at b7fe18d6 that commit was an ordinary one, so the account's session after `create_note` held one undo step that took the rank and the creation date away again. Outside undo, a new note has nothing to undo, as every other caller of `new` already assumed, and no undo can leave a note broken. The operations are the same (the baseline test passes unchanged: one change, ops #0-#2; an origin is never exported). The facade closes a note it creates, so no shell saw that step.
- Names chosen (the plan left them to the executor): `FieldWrite` (`Pinned`, `Archived`, `ShowCheckboxes`, `Colour`, `Rank`, `CreatedAt`, `TrashedAt`, `Copy`); `BrokenNote { field: NoteField, rule: BrokenRule }`, reaching callers as `DocumentError::Broken`, with `From<BrokenNote>` for `SyncError` (as `LocalDocument`) and `AccountError` (as `Record`); `Document::check`; `NoteOperation::WriteField { write }`; `Account::write_note_field` (was `set_note_meta`) and `Account::note_trashed_at` (was `note_meta`, which only ever read the trash stamp); `CheckedWrite::read_note(note_id, read)` (was `note_meta(key)`): the sync crate hands the caller's read through and names no field. `rank_before_all(&str)` became `Rank::before_all(&Rank)`; `rank_between(&str)` stays for checklist lines. `Session::plaintext` and `Session::is_empty` read no field, so they stay infallible.
- `Body::read` now answers `Result` (it reads `show_checkboxes`), so ~40 editor call sites gained a `?`. Mechanical.
- Tests removed because the case they drove cannot be built any more (every stored note has a valid rank and creation date): `application.rs`'s eight "nobody placed" move tests and their helpers (B085's run, B188), `application_checked.rs`'s "beside a note nobody placed" transaction count, `note_index.rs`'s "a note never edited" (a note always holds its creating change), `copy.rs`'s "a copy without a rank" and "rank_before_all refuses". `application.rs`'s "a note nobody placed leads the manual order" kept its other claim, renamed "a new note leads the manual order".
- `tests/text_changes.rs` asserted that an import moving both texts reports the body before the title. With the `meta` map in every note from its first change, Loro emits the title's event first. Nothing reads that order (`view_log.rs` filters each field), so the two tests now compare the fields as a set and pick each delta by field; every delta assertion stays.
- The fixtures under `tests/hide_untick_paste_in_one_read/` were written again by the test's own "no file writes one" path. A script compared them with the old ones, masking only `Key(Some(N))` and `parent: Some(N)` and the field write's spelling: 29 files, 25 lines changed, 0 beyond those. The key numbers moved because a key is minted from a `\n`'s id and a new note now holds two more operations before the body text.
- `core/doc/architecture/document.md` keeps the heading "Title, registers, sets": `mobile/doc/architecture/editor.md:533` cites it, and `mobile/**` is out of bounds.
- Hold claims checked by mutation: with `breaks_its_types()` turned off in `apply.rs`, `a_pulled_note_that_breaks_its_types_is_held_and_never_stored` fails (nothing held); with `reset.check()` taken out of `fork.rs`, `a_broken_checkpoint_of_a_note_behind_the_horizon_is_held_and_forks_nothing` fails (nothing held). Both restored.
- Rebased onto 4574eefc (F156) at the lead's request: no conflicts; nothing under the generator's inputs (`application/messages.rs`, `api.rs`, `core/bindings`, `mobile`) changed. New tip `13e9b9c3` (commits `112fb4ca`, `883912d0`, `13e9b9c3`). Gate rerun there: fmt and clippy clean, `cargo test --no-fail-fast` 2164 passed / 0 failed / 64 ignored, the three awk lines empty, wasm build and clippy clean, `cairn adr check` and `cairn arch check` no findings; the random-id tests (`account::notes::tests` five times; `application_act_on_notes`, `application_checked`, `application_copies` and the sync `holds`, `notes` twice) 268 passed, 0 failed. Live suites and the playground not rerun: nothing conflicted.
- 2026-10-19 lead: review round 1, exit back, 1 finding (mobile/tool/golden_path_check.py:1366-1497 reads note_index JSON through the removed meta map, so db_not_pinned and db_not_trashed fail; V8's 'nothing else reads those entries' missed it); no RFC; the reviewer ran every probe. The lead widens the plan's mobile/** boundary for that one script: it reads the core's JSON, which this task changes, and the fix is a key rename; the lead's decision, logged. The reviewer also confirms a later good version of a held broken note stays held behind the broken row (ADR-0024's chain rule), as the plan says; the lead's brief expected otherwise and was wrong. Two nits noted: write_note_field accepts a Rank write outside write_rank (unused); a BrokenNote's field is dropped at records.rs:96 so the hold says only malformed-payload (V2).

## Answer to review round 1

- Finding: `mobile/tool/golden_path_check.py` read the note index JSON through `note["meta"][...]`, which `Note`'s JSON no longer has, so its pin, rank and trash checks would fail on every device run. Fixed under the lead's widening of `mobile/**` for this script: it reads `pinned`, `rank` and `trashed_at` (checked against `model.rs`: no serde attributes on `Note`, `Rank` serialises as its string, `trashed_at` a number or null, `pinned` always present); `meta_value` replaced by `note_fields` for failure messages; both docstrings name the keys. Not run on a device (the emulator is held by another task). Checked by `py_compile` and a scratch unit driving `check_content`/`check_trashed` over typed-JSON entries (4 cases right; the unfixed script fails all 4). V8's note in the result now names this reader. Folded into the doc commit with `--amend`; new tip `53de9053`. Gate: fmt and clippy clean, `cargo test --no-fail-fast` 2164 / 0 / 64, `cairn arch check` no findings.
- 2026-10-19 lead: re-check round 2 at 53de9053, exit accept, 0 findings. For the maintainer at the accept: the ADR-0039 (r23, 'The note's fields'), ADR-0015 and ADR-0040 revisions named in 50-result.md; the golden path script's new reads wait for the next device batch. Accepted by the lead.
