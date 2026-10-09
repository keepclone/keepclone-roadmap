- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V8 are the lead's defaults, not reviewed; V1 follows the maintainer's decision of 2026-10-03 as the description records it. Core only, host only; lands before T085, which rebases onto it.

## Execution, 2026-10-09

Lead's decisions, logged as the lead's: V1 to V8 stand as written;
existing bounds, windows, setups and `#[ignore]` reasons unchanged; no
production code committed; `application_sync.rs`, `account_sync.rs` and
`engine.rs` read or mutated-and-reverted only (B136 edits
`application_sync.rs` and `engine.rs`). No ADR, message, binding,
migration or mobile change. The lead ran `roady task ready` and `start`,
cut the branch base (main `eb990918`, B137's merge on `31194dff`), owns
`roady task review`, and gave commit permission for the task branch.

Assumptions, checked at `eb990918` before the first edit (B137 touched
bindings only):

- `Instant` timing compared in a non-ignored test: held; only the two
  guards in `keystroke_over_a_session.rs`.
- `note_rows_decoded` counts every note-row decode: held
  (`NoteRowDecodes::note`, `engine.rs:185-203`).
- A keystroke restates the status, which runs the count: held
  (`status.rs:121`); and the count bypass below turned the keystroke
  pin red, which only that path can do.
- The open note is never in the index: held (`storage.md:310`).
- The guards' helpers stay used by the ignored guards: held; ignored
  tests compile, clippy clean.
- The pages under Analysis are the only ones describing the two
  guards: held (grep of the guard names and "run in every cargo test"
  over `*.md`, `*.rs`, `*.yml` found `doc/toolbox.md` and the test file;
  `application-api.md` names "the guard").

Mutations (each reverted, `git status` empty after), pins run with
`--no-fail-fast` over `application_index`, `application_sync` and
`account_sync`, at load 3.4-13:

| Bypass | Red | Green |
| --- | --- | --- |
| count: `attachments_not_on_device`'s walker `kept: None` (engine.rs) | `a_steady_keystroke_decodes_no_note_row` (2 vs 0), both application tick pins (6, 5), two picture pins | `account_sync` tick pin (its tick runs no count) |
| transfer walk: `transfer_start`'s walker `kept: None` (transfer.rs) | all three tick pins (`[1, 1]`, 1, 1) | the keystroke pin |
| seal: `Sealer::kept_copy_of` answers `None` (seal.rs) | all three tick pins (`[1, 1]`, 1, 1) | the keystroke pin |
| refresh: `kept_note_is_current` answers false (engine.rs) | all three tick pins (`[8, 8]`, 14, 15) | the keystroke pin |

Every claim has a pin that goes red, so step 3 wrote no new test (V2).
The count guard runs at the account and its pin through the
application; the account has no count pin of its own, but the count
is one engine call either way, and the pin reaches it.

V4's example reason string runs to 100 characters on its line; the one
used, "a ratio of timings a busy host breaks: doc/toolbox.md runs it",
keeps the attribute under 80. V6's sentence went into the `cargo test`
row with the keystroke measurement added to its ignored list; V7's
advice and a guard-to-pin table into the keystroke row.

Gates on the commit `56c0539d` (load beside each):

- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`:
  clean.
- `cargo test --no-fail-fast`: 1579 passed, 0 failed, 57 ignored
  (main 1581 / 55: the two guards moved over). Load 17.7 mid-run.
- `cairn adr check`, `cairn arch check`: no findings. T115's three awk
  lines: empty.

Guards in release:

| Run | Load (uptime, 1 min) | Reopen (<= 1.3) | Tick (<= 2.0) | Count (<= 2.0) |
| --- | --- | --- | --- | --- |
| three by name | 12.2 before, 20.4 after | 0.89 | 2.43 -> 1.53 ms, 0.63 | 59 -> 66 us, 1.12 |
| the whole row | 11.6 after (13-14 over 5 and 15 min) | 0.45 | 1.23 -> 2.56 ms, **2.08, failed** | 135 -> 78 us, 0.58 |
| tick alone, rerun | 10.3 before, 9.5 after | — | 1.02 -> 1.15 ms, 1.13 | — |

The tick guard failed once in the full row and passed alone right
after. The same row's tick measurements decode 0 note rows late in the
session (`what_a_tick_costs_while_typing`,
`what_a_keystroke_and_a_tick_cost_as_notes_grow`), and the three decode
pins are green, so this is the load failure the task moves out of the
gate, now met where V7's advice applies. Not loosened (Risks). In
release a tick of the guard's setup is about 1 ms and each window five
ticks, so one stall of a millisecond decides the ratio.

## Review round 1, 2026-10-09

Reviewer, fresh context, own worktree at `56c0539d` (base `eb990918`).
Outputs in the reviewer's scratchpad, prefixed `T088-review-`.

```yaml
diff: three files; two #[ignore] attributes, comments, the two toolbox
  rows, two application-api.md passages. Bounds, WINDOW, MARKS,
  STROKES, STROKES_PER_TICK, setups, the reopen guard (1.3, its reason)
  unchanged. No production code; application_sync.rs, account_sync.rs,
  engine.rs, request_bounds.rs untouched. No line over 80 columns.
gate (load 10.0 before, 13.9 after):
  cargo test --no-fail-fast: 1579 passed, 0 failed, 57 ignored
  fmt --check, clippy --all-targets -D warnings: clean
  cairn adr check, cairn arch check: no findings; T115 awk lines: empty
guards by name, release, --ignored (load 10.9 before, 9.1 after):
  tick: 1.15 -> 1.18 ms, ratio 1.03, passed
  count: 60 -> 62 us, ratio 1.03, passed
mutations, pins over application_index, application_sync, account_sync:
  count walk kept None (engine.rs): a_steady_keystroke_decodes_no_note_row
    2 vs 0; also both application tick pins and two picture pins
  transfer walk kept None (transfer.rs): all three tick pins, [1,1], 1, 1
  kept_copy_of answers None (seal.rs): all three tick pins, [1,1], 1, 1
  kept_note_is_current answers false (engine.rs): all three, [8,8], 14, 15
  each reverted; git status empty after
the guards under the same mutations (load 7-21):
  count guard, release, count walk kept None: 13.83x, red
  tick guard, transfer walk kept None: release 1.39 (green), debug 1.12
    (green)
  tick guard, kept_note_is_current false: release 1.20 (green), debug
    1.25 (green)
```

Finding (low): `doc/toolbox.md:330` says a test "that counts the note
rows decoded" holds each guard's claim. The reopen guard's pin,
`reopened_for_editing.rs`, counts pieces a keystroke adds, not note
rows decoded. The module comment's "counts work rather than time" is
true for all three.

Signal: the tick guard did not go red, in release or in debug, with
the open note decoded once or eight times a tick. It fails on a busy
host and passes the regression it names; the decode pins are what
hold the claim. Cost that grows without a decode (the row read and the
byte compare against the kept copy, the store's export) is held by no
ordinary test; the plan's Risks accept it.

Exit: back for the one phrase, and the signal to the lead.
- 2026-10-09 lead: review round 1, exit back, 1 finding (low, one phrase in the toolbox row; fixed by the lead) and 1 signal (the measurement row's tick guard passes when every tick decodes the open note: filed, see below), no probe refused. Rebased onto 743eb61b (B136; no shared file); round 2 re-checks the rebased tip.
- 2026-10-09 lead: the rebase onto 743eb61b conflicted in application-api.md (B136 and T088 both extended the decode-count paragraph); the lead kept both sentences in one paragraph. Tip 9446ff21; round 2 checks the merged paragraph and re-runs the gate.
- 2026-10-09 lead: the reviewer's signal is filed as T116 (no milestone; v4 proposed).

## Review round 2, 2026-10-09

Reviewer, same worktree, detached at `9446ff21` (base `743eb61b`).
Outputs in the reviewer's scratchpad, prefixed `T088-review-r2-`.

```yaml
round-1 finding: closed. doc/toolbox.md:330 reads "a test that counts
  work rather than time"; true for all three rows of the table.
diff 743eb61b..9446ff21: the same three files, 67+/18-.
task commit: git range-diff eb990918..56c0539d 743eb61b..e29d5ae6
  differs only in application-api.md's merged hunk; the test file and
  toolbox hunks are unchanged.
gate (load 16.0 before, 11.4 after):
  cargo test --no-fail-fast: 1585 passed, 0 failed, 57 ignored
  fmt --check, clippy --all-targets -D warnings: clean
  cairn adr check, cairn arch check: no findings; the three awk lines:
  empty
the merged paragraph, application-api.md:1592-1601, each mutation
  over application_index, application_sync, account_sync, reverted:
  transfer walk kept None: T088's three tick pins red, and B136's
    read-only and pulled-note tests; the colour test green
  kept_copy_of answers None: T088's three tick pins red; all three of
    B136's tests green
  kept_note_is_current false: as the transfer walk
```

Finding (low): `core/doc/architecture/application-api.md:1599-1601`.
After the merge, "Those run in every `cargo test`, and each fails
when the seal, the refresh or the transfer's walk decodes the open
note" covers B136's three tests too. The colour test fails under none
of the three bypasses. The read-only and pulled-note tests fail under
the refresh and the transfer's walk, not the seal, since they type
nothing. The sentence is true of the three tick pins T088 named. It
reads as one paragraph and narrates no history.

Noticed: the lead's commit `9446ff21` has the subject "doc: ..." with
no scope; the format asks for `<type>(<scope>)`.

Exit: back for the one sentence.
- 2026-10-09 lead: review round 2, exit back, 1 finding (low: the merged paragraph's "Those" covered B136's tests too; fixed by the lead, and the doc commit given its scope). Tip 9446ff21 -> see round 3.

## Review round 3, 2026-10-09

Reviewer, same worktree, detached at `5fc77a98`.

```yaml
git diff e29d5ae6..5fc77a98: the toolbox phrase and the one sentence
  in application-api.md:1599-1601; nothing else
git diff 9446ff21..5fc77a98: application-api.md only, 3+/3-
cairn adr check, cairn arch check: no findings
cargo fmt --check: clean
cargo test: not run again; no .rs file changed since 9446ff21, where
  it gave 1585 passed, 0 failed, 57 ignored
commit: scope and body present; e29d5ae6 unchanged
```

Finding (low): `core/doc/architecture/application-api.md:1599`, "The
three tick tests", reads two ways. The paragraph names five ticks:
three in `application_sync.rs` (the tick that moves nothing, the
note open only to be read, the note a pull reached), one in
`application_index.rs`, one in `account_sync.rs`. Read as the three
in `application_sync.rs`, the sentence is false. In round 2, the
read-only and pulled-note tests stayed green with the seal
bypassed. It is true only for the tick that moves nothing in each of
the three files. One wording that says so: "A tick that moves nothing,
in each of the three files, fails when the seal, the refresh or the
transfer's walk decodes the open note; all of them run in every
`cargo test`."

Exit: back for that sentence. Nothing else is open.
- 2026-10-09 lead: review round 3, exit back, 1 finding (low: "the three tick tests" was ambiguous; the lead took the reviewer's wording, amended in the same doc commit). Round 4 checks the sentence.

## Review round 4, 2026-10-09

Reviewer, same worktree, detached at `7284e180`.

```yaml
git diff e29d5ae6..7284e180: the toolbox phrase and the sentence in
  application-api.md:1599-1601; nothing else. e29d5ae6 unchanged.
the sentence: true of the tick that moves nothing in application_sync,
  application_index and account_sync (round 1 and round 2 mutations);
  every line under 80 columns
cairn adr check, cairn arch check: no findings
cargo test: not run; no .rs change since 9446ff21 (1585 passed,
  0 failed, 57 ignored)
```

Exit: accept. No finding open.
- 2026-10-09 lead: review round 4, exit accept, 0 findings. Tip 7284e180 on 743eb61b (current main); the gate at 9446ff21 (1585 passed, 0 failed, 57 ignored) covers it, no .rs file changed since.
