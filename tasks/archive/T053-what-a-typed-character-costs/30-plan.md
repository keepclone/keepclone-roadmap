# Plan: T053 - what a typed character costs the account

Prepared on `main` at `2654b76c`. A measurement task: test code and docs
change, product code does not.

## Open to veto

Each row is a default taken in preparation. The maintainer may overturn
any of them before execution.

| # | Question | Default | Why |
|---|---|---|---|
| 1 | Which arm runs it | Extend `what_a_typed_character_adds_to_the_stored_note` in `core/crates/keepclone-sync/tests/editor_write_cost.rs` | The numbers came from it and its toolbox row already names the question. `keystroke_over_a_session.rs` is `T085`'s and measures time. The `state_size` example is ADR-0039's gate evidence and replays one fixed history. |
| 2 | Edit patterns | In sequence at one caret; scattered one character at a random caret (kept, so the old figures compare); a word of six characters at a random caret; typed then backspaced | The first two are the existing figures. A word at a time is what editing a list looks like. Deleted text stays in history until the horizon. |
| 3 | The four places a character costs | Stored form = `export_local()`. State alone = `export_checkpoint()` (no history). Checkpoint sync sends = `export_checkpoint_at(now - 90 days)`. Deltas = the rows a pass seals, padded | Each is a product call already; nothing new is exported. |
| 4 | How "history" is split | History = stored form minus state alone. Per-change overhead = the same characters committed one change per second against all in one change, divided by the change count | Loro's binary format is not decoded field by field: that would test Loro's internals, not this product. |
| 5 | Typing profile | 2,000 characters a day (about 300 words) into one note at seven a second: in sequence (a journal) and a word at a time at scattered places (a list) | A heavy but real use of one Keep note. Per-character figures let the doc restate any other profile. |
| 6 | Day, month, ninety days | One day driven through the engine and the fake server, with a pass every five seconds of typing. Month and ninety days computed from per-character figures, after checking they stay flat between 2,000 and 20,000 typed characters | Ninety days typed keystroke by keystroke costs minutes per run and adds nothing a flat slope does not. |
| 7 | Account bytes | What the fake server stores for the note after its retention (three checkpoints plus the tail), counted the way the backend counts `content_bytes` | ADR-0035's figure is that sum; the fake server already models the retention. |
| 8 | Bar A: file a bug in v2.1 | Ninety days of either profile makes a note's checkpoint reach the row limit (1,048,576 characters of `content_json`) | The note would stop syncing to other devices. That loses the person's edits elsewhere, so it is filed in the working milestone. |
| 9 | Bar B: file a task, `--milestone none` | Ninety days of either profile makes one note hold more than 10 MiB on the server | 1% of the 1 GB the backend's configuration shows as its example limit; no deployment sets a real one (ADR-0035 default is unlimited). |
| 10 | What a filed follow-up proposes | History more than half of the checkpoint: a compaction or a different cut policy. Otherwise: copying a note grown large (ADR-0039, not built) | The split says which lever can move the number. |
| 11 | Where the result goes | A new section in `core/doc/architecture/sync.md` after "A note keeps history back to the horizon, and no further"; the `editor_write_cost` row in `doc/toolbox.md` updated | The cost is decided by checkpoints, retention and padding, which that page describes. `state-size.md` stays as it is: it is ADR-0039's evidence for another measure. |

## Analysis

- `editor_write_cost.rs:390-452`: the arm prints `export_local()` length
  before and after 200 characters; `Grown::per_character` divides.
- `loro/document.rs:752-784`: `export_checkpoint()` is a shallow snapshot
  at the newest change; `export_checkpoint_at(h)` cuts at the newest
  causally closed changes older than `h`, so a note younger than ninety
  days sends every change; `export_local()` is the full snapshot.
- `loro/document.rs:306-316`: `set_change_merge_interval(0)` merges a
  peer's changes only within the same second.
- `keepclone-sync/src/engine.rs:95-107`: `TailAsLargeAsCheckpoint`.
  `seal.rs:317-318` seals a checkpoint with `export_checkpoint_at`.
- `keepclone-sync/src/compact.rs`: compaction cuts at the horizon only.
- `tests/support/fake_server.rs`: keeps three checkpoints (`:61`),
  compacts on a checkpoint push; `rows_of(record_id)` is public.
- `backend/.../sync/dto/SyncDtos.kt:57`: `SNAPSHOT_CONTENT_MAX_LENGTH`.
- First estimate, unproven: ninety days of the scattered figure
  (180,000 x 9.23 B) is above the row limit; the sequential one
  (180,000 x 2.67 B) is below it. Phase 3 replaces this.

## Phases

1. **Check the assumptions** below against the tree. A broken one is a
   line in `40-log.md`.
2. **Per character, by pattern** (rows 2-4). The arm prints, per
   pattern, the bytes one character adds in the four places, the
   history share, the change count and the per-change overhead. Claims
   to establish: the four figures for the in-sequence and scattered
   patterns reproduce `T024`'s stored-form numbers within the run-to-run
   spread `state-size.md` reports; the figures are flat between 2,000
   and 20,000 typed characters, or the doc says where they are not.
3. **The profile** (rows 5-7). One day through `Device` passes against
   the fake server: bytes uploaded, bytes the server holds for the note,
   checkpoints sealed. Then month and ninety days by arithmetic, the
   arithmetic written out on the page. Also: after how many typed
   characters, per pattern, a checkpoint reaches the row limit; and the
   stored form's size and change count after ninety days (for `T085`
   and `U017`).
4. **Write it down** (row 11). The sync.md section states the claim in
   its heading, gives the table and the arithmetic, and the verdict
   against bars A and B. The toolbox row says what the arm now prints.
5. **File what the bars call for** (rows 8-10) with `cairn:task-create`,
   written for the person using the app; or say on the page that
   neither bar was met.

## Boundaries

- Change only `editor_write_cost.rs`, the test support under
  `core/crates/keepclone-sync/tests/support/` if an accessor is needed,
  `core/doc/architecture/sync.md` and the `editor_write_cost` row of
  `doc/toolbox.md`.
- No file under any `src/`: the horizon (`HORIZON_MILLIS`), the
  checkpoint policy, the retention count, the padding and the Loro
  configuration stay as they are. Changing one is the follow-up's job.
- Not `core/crates/keepclone-core/tests/keystroke_over_a_session.rs`:
  `T085` is ready and works there.
- Not the `state_size` example, `state-size.md` or any ADR: D9 measures
  a different thing and stays true.
- The arm stays `#[ignore]`d and prints; it asserts nothing.
- Keep the existing two printed lines (in sequence, scattered at
  random) so later runs compare with `T024`'s.

## Definition of done

Product checks:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test --release -p keepclone-sync \
    --test editor_write_cost -- --ignored --nocapture --test-threads=1
```

Assumptions about the tree:

- The device's stored form is `export_local()` on every write, and the
  checkpoint a pass seals is `export_checkpoint_at(now - 90 days)`.
- A held caret writes nothing into the document.
- The fake server compacts as the backend does: three checkpoints kept,
  deltas at or below the checkpoint's position deleted.
- `content_json` is the sealed envelope as text, and `content_bytes` is
  its length; so the row limit and the account figure are both in
  characters of that text, not in padded plaintext bytes.
- `Device::pass` pulls before it seals, so a checkpoint can be sealed in
  the day run.
- No page in the repository yet carries the 2.67 and 9.23 figures.

## Risks

- **Peer ids encode at different lengths**, so bytes move a little run
  to run (`state-size.md`: about 1%). Shown by printing two runs and
  reading the spread before quoting a figure.
- **A day run that types faster than passes run** puts more than five
  seconds of typing in one delta and understates padding. Shown by the
  count of delta rows against seconds typed.
- **A per-character figure that is not flat** makes the ninety-day
  arithmetic wrong. Shown by the 2,000 against 20,000 comparison in
  phase 2; if it is not flat, measure ninety days directly.
- **Bar A met** means a filed bug in v2.1 the lead must place. The bar
  is a filing, not a fix inside this task.
