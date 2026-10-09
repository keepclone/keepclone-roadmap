# Plan — T050

Written against `main` at f3c63e77.

Words used below:

- **refusal**: `Reply::Refused { failure }`, the core's answer when it
  will not do a command.
- **note-scoped variant**: a `Failure` that carries a `note_id`
  (`NoSuchNote`, `NoteNotOpen`, `NoteInTrash`).
- **the list's mapping**: `refusal()` in
  `core/crates/keepclone-core/src/application.rs:1074-1089`. It maps
  `AccountError` to `Offline`, `ServerUnavailable`, `UpgradeRequired`,
  `SignedOut`, `AccountFull`, and `Internal` for the rest. It has no
  note-scoped arm.

## Open to veto

Closed by the preparer under a lead. Each stands unless the maintainer
says otherwise.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| V1 | The filed defect (`AttachmentBytes` with `note_id: ""`) is fixed on main. Close, trim or widen? | Widen: T050 takes the one empty note id left (`CreateNote`, `application/notes.rs:28`) and keeps its unmet test for `AttachmentBytes` | T031 fixed the code in d79394cd but did not add the test this task asked for. `CreateNote` is the same defect and the Goal already covers it. A second task would cost more than the two-line change |
| V2 | How `CreateNote` stops carrying the empty id | Map its `create_note` failure through the list's mapping, not `notes::refused(error, "")` | A real id is not in reach: `Account::create_note` mints it and returns none when it fails. A `NoSuchNote` from reading another note while ranking becomes `Internal`, which is what a defect is |
| V3 | Do the messages or the binding change? | No. `messages.rs` is not touched; the Flutter binding is not regenerated; `mobile/` is not touched | No variant is added or removed. Mobile's new-note path already says "That note could not be made" for every refusal but `AccountFull` and `SignedOut` |
| V4 | The title | "Stop any refusal carrying an empty note id". The directory slug stays | The attachment half is done; the old title names only it |
| V5 | A `trap:` block | None | The original criterion asked for one only if the empty-id branch was kept. Both branches are gone |
| V6 | Evidence for `CreateNote` | Shown at the code, not by a test: its error arm calls a mapping with no note-scoped arm, and a search finds no empty string passed as a note id under `application/` | No public command makes `create_note` fail with `NoSuchNote`; it takes an account and engine that disagree about which notes are open. A fault seam in `src` for one test is not worth it |
| V7 | `BlobAddressMismatch` through `AttachmentBytes` | Not pinned here; one line under "Noticed" in the result | The sync crate's tests pin the detection (`keepclone-sync/tests/attachments.rs`). The mapping is one arm. It is not a note-id question |
| V8 | Docs | No change expected. The executor checks that `core/doc/architecture/application-api.md` (the `CreateNote` line, the `Failure` paragraph, the `AttachmentBytes` section) stays true | Nothing a doc states about these refusals changes |

No row changes an ADR.

## Boundaries

- Do not touch `bytes_reply`, `picture_failure` or `editor_failure` in
  `application/editor.rs`: T031 settled the picture read's mapping.
- Do not touch `messages.rs`, `core/bindings/`, or anything under
  `mobile/`. A change there forces a regeneration this task must not
  cause.
- Do not change `Account::create_note` or `rank_above_every_note`
  (`account/notes.rs`). The fix is in how the application maps the
  error, not in what the account returns.
- `notes::refused` keeps its signature and its other callers
  (`notes.rs:32`, `:129`, `:152`, `:162`, `rows.rs:115`, `:136`): each
  passes a real id.
- No new seam in `src` to make a test reach a failure. A helper under
  `core/crates/keepclone-core/tests/support/` is allowed.

## Definition of done

Product checks, from `doc/toolbox.md`:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Assumptions about the tree at f3c63e77, to check before the first edit:

- `notes::refused(error, "")` is called only at `application/notes.rs:28`.
- `bytes_reply` has three callers (`application/calls.rs:306`, `:330`,
  `:513`); all reach `picture_failure`.
- No test asserts the shape of a `CreateNote` refusal.
- No test drives `Command::AttachmentBytes` to `PictureUnreadable`.
  `a_hash_the_account_does_not_hold_is_its_own_refusal`
  (`tests/application_editor.rs:1745`) already pins the missing
  picture.

## Phases

### Phase 1 — `CreateNote` names no note it does not have

- `application/notes.rs:28`: the `create_note` failure goes through
  the list's mapping. The `close_note` failure on the next line keeps
  `refused(error, &note_id)`.
- Claim to show: no call under `core/crates/keepclone-core/src/application`
  passes an empty string as a note id. Show it with a check that finds
  `notes.rs:28` on f3c63e77 and nothing after.

### Phase 2 — pin the picture whose bytes do not open

- One test beside `a_hash_the_account_does_not_hold_is_its_own_refusal`.
- Claim to prove: `AttachmentBytes` for an address whose bytes this
  device holds or downloads, but cannot open under the account's keys,
  answers `Refused { PictureUnreadable }`.
- The executor picks how the bytes get there and the mutation that
  shows the test can fail.

### Phase 3 — checks and result

- Run the three product checks.
- Read the three places in `application-api.md` named in V8.
- `50-result.md` names V7 under "Noticed".

## Risks

- Making bytes that are stored but do not open may need a test helper.
  Two candidates: write the blob row of a file-backed device directly
  (`TwoDevices::shell_over_a_file`), or have the fake server answer
  bytes that hash to the asked address but were sealed under other
  keys. If neither works without a `src` seam, log it and stop on
  phase 2; do not add the seam.
