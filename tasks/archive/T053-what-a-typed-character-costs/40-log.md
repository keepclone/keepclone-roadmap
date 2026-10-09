# Log: T053

## Preparation (2026-10-09, on main at 2654b76c)

- The old criteria asked for a split into "op log, ids, container
  overhead". Loro's snapshot format is not split field by field from
  outside the crate. The criteria now split by what the product can
  export (stored form, state alone, checkpoint at the horizon) and by
  commit pattern (one change per second against one change). Veto row 4.
- The cost on the account is set less by Loro than by three policies:
  the ninety-day horizon (nothing younger is ever cut), the server's
  three kept checkpoints, and the 512-byte padding floor on every delta.
  The task now measures through them, not only `export_local()`.
- Found while reading: a note's checkpoint is one row, and the server
  refuses a row over 1,048,576 characters for good. ADR-0039's "a note
  grown large is copied" is not built. A first estimate puts ninety
  days of scattered typing above that limit, which is why bar A files
  in v2.1.
- No deployment sets an account limit (ADR-0035 default is unlimited);
  the 1 GB in the backend's configuration is an example comment. Bar B
  is measured against it for want of a real one. Veto row 9.

## Execution (2026-10-09, branch test/T053-what-a-typed-character-costs
from b2bd3f89)

Run under a lead: the status changes, `roady task review`, filing a
follow-up and the store's commit are the lead's.

Assumptions, checked against the tree at b2bd3f89:

- Stored form is `export_local()` on every write: held
  (`sync.md` "A record's local bytes must keep its history";
  `records.rs` `to_local`). The checkpoint a pass seals is
  `export_checkpoint_at(self.horizon)` (`seal.rs:318`), the horizon
  `(now - HORIZON_MILLIS) / 1000` seconds (`seal.rs:208`): held.
- A held caret writes nothing into the document: held.
  `application/editor.rs` `hold_caret` stores an anchor in `editors`,
  "no part of the document".
- The fake server compacts as the backend does: held. Three kept
  (`fake_server.rs:61`, `SyncProperties.checkpointsKept = 3`), deltas at
  or below the position dropped, one kept for `cuts_history`.
- `content_bytes` is `octet_length(content_json)` (V3 migration), and the
  envelope is JSON with base64url data, all ASCII, so characters and
  bytes are one number: held.
- `Device::pass` pulls (step 4) before it seals (step 8): held.
- No page carries 2.67 or 9.23: held (`git grep` over doc, core,
  backend, mobile finds none).
- The change count is not readable from the sync crate's tests (Loro is
  named only in the document crate's manifest, and a manifest change is
  outside the Boundaries). It is counted by construction instead: Loro
  merges a peer's consecutive commits stamped in the same second
  (`loro-internal` `Change::can_merge_right`, interval 0), and every
  keystroke is committed by its write.

What changed from the plan, and why:

- Row 6 said month and ninety days by arithmetic once the slope is flat
  between 2,000 and 20,000. The first run did that through a device at
  20,000 for all four patterns: 13 minutes, and the list's arithmetic
  put its ninety-day checkpoint at 917,763 characters. Typed outright it
  is 983,299: the list's stored cost rises from 3.76 to 3.97 B a
  character between 20,000 and 180,000, so the plan's own fallback
  ("measure ninety days directly") applies, and with the list at 94% of
  the row limit the 7% matters for bar A.
- Typing ninety days through the editor took over fifteen minutes per
  pattern: the editor reads the whole body on every keystroke, and the
  note is one 180,000-character line. The arm now types into the
  document alone with `Document::insert_text`/`delete_text` and a
  commit per keystroke, which is what the editor writes for a
  character that is not a line break (`editor.rs` `insert_pieces`
  inserts the text plainly and sets no mark when there is none). Check:
  the journal's ninety days through the editor stored 391,957 B, alone
  391,924 B, and both sealed 535,469 characters. The device stays at
  2,000 characters (the day), where the deltas and the server are
  measured; the whole toolbox run is now 3 to 6 minutes.
- The "typed then deleted" pattern first left the last partial word
  standing (3,998 keystrokes); it now backspaces it too.
- Uploads and server bytes for a month and ninety days are bounds, not
  runs: the device cannot type ninety days in a test run, and every
  delta is the same 941-character floor, so the bound is exact enough
  to judge bar B by a factor of 2.7.
- Per-change overhead for scattered single characters came out at
  -0.2 and 0.3 B a change: merging those keystrokes into one change
  saves nothing, because each scattered character is its own operation.
  Recorded on the page rather than smoothed.

Spread: two full toolbox runs differ only in the journal's device day
(uploaded 88,630 and 83,169; held 19,037 and 22,806; 12 and 11
checkpoints), where the peer id's length moves when a checkpoint falls
due. Every row typed alone is identical between runs (fixed peer).

Branch tip: 8a107f3f.

Rebased onto main `d2f62a40` without conflicts; new tip `82f34e03`.
fmt, clippy, `cargo test` (1777 passed) and the arm (same figures)
rerun.

## Review (2026-10-10, fresh reviewer, detached at 82f34e03)

Exit: back, for one line on the page. Everything else holds.

- Rerun of the toolbox command (182 s): every figure on sync.md and in
  50-result.md matches, the journal's device day included (88,630 /
  19,037 / 12 checkpoints). Only change: typed then deleted stores
  1.58 B a character through a device against 1.59 on the page (peer id).
- Scratch probe, reverted: 20,000 characters per pattern through the
  editor's `Session` and through `typed_alone`, same peer and stamps.
  State and sealed checkpoint are identical for all four patterns; the
  stored form differs by 12 to 97 bytes. The deviation holds.
- Paper check: the row limit is `SNAPSHOT_CONTENT_MAX_LENGTH`
  (`SyncDtos.kt:57`, ADR-0012's 1 MiB ceiling), checked as
  `contentJson.length` (`SyncService.kt:641`). The arm seals through the
  product's `header::frame` and `seal_record`, with Padmé padding, at the
  horizon `seal.rs` uses. The envelope is ASCII, so the counts agree.
- Finding 1 (back): sync.md:665 names the arm but not the date or the
  Loro version. `state-size.md:3-7` carries both. The toolbox row says
  the figures are due again when the CRDT version changes, and without
  the version on the page a reader cannot tell whether they are.
- Finding 2 (nit, not blocking): sync.md:744. "held at most: 4 x" is
  short by up to one delta: `TailAsLargeAsCheckpoint` seals at
  `deltas_bytes >= checkpoint_bytes`, so the tail can pass the newest
  checkpoint by up to 941 characters. This does not change the bar B
  verdict.
- Checks: fmt clean; clippy clean; `cargo test --no-fail-fast` 1777
  passed, 0 failed, 58 ignored, 101 suites; `cairn arch check` no
  findings; `cairn context core/crates/keepclone-sync/src/pass.rs`
  lists the trap. The diff touches only the test arm, sync.md and
  toolbox.md.

- 2026-10-10 lead: the executor's signal (a list typed at the profile's rate stops syncing for good after about 101 days; ADR-0039's copy of a grown note is not built) is filed as B224 with no milestone, proposing v2.1 and a design-sparring round first; not an RFC, since the mechanism needs sparring before options can be put to the maintainer.

- 2026-10-10 lead: review round 1 at 82f34e03, exit back, 1 blocking one-line finding (the page gives no date and no CRDT version for the figures) and 1 minor (the "4 times the checkpoint" bound is short by up to one delta), no RFC; the reviewer ran the arm itself and every figure matched. Round 2 to the same executor; the version is named by where it is pinned (Cargo.lock), not by number, per the rule that no machine version goes into a doc.

## Review round 1

- No date or CRDT version for the figures: changed. The section now
  says they were taken on 2026-10-10 and hold for the Loro version
  `core/Cargo.lock` pins.
- The "held at most" bound was short by up to one delta: changed. It now
  reads 4 x the sealed checkpoint plus one delta (941 characters), since
  the tail seals at `deltas_bytes >= checkpoint_bytes`. The column
  leaves that delta out, and bar B's verdict does not change.
- The 1.58 against 1.59 B for typed then deleted: the page already said
  device rows move by the peer id. It now gives that pair as the example.
- Amended into the one commit; new tip `4ce851e0`. fmt and clippy are
  clean, `cargo test --no-fail-fast` 1777 passed, 0 failed, and
  `cairn arch check` has no findings.

## Review round 2 (2026-10-10, same reviewer, detached at 4ce851e0)

Exit: accept.

- `git diff 82f34e03..4ce851e0` changes only three passages of sync.md:
  the date and the Loro version taken from `core/Cargo.lock`; the
  "held at most" bound plus one delta; and the 1.58 against 1.59 example.
  `git diff --stat d2f62a40..4ce851e0` still lists only the test arm,
  sync.md and toolbox.md.
- Finding 1 is closed: the page now gives the date and points to the
  lock for the version.
- Finding 2 is closed: the "plus one delta" sentence matches
  `engine.rs:105` (`deltas_bytes >= size`). The tail stays below the
  newest checkpoint until the delta that crosses it, so it passes that
  checkpoint by less than one 941-character delta. The column prints
  4 x sealed, as the page says.
- Checks: fmt clean; clippy clean; `cargo test --no-fail-fast` 1777
  passed, 0 failed, 58 ignored, 101 suites; `cairn arch check` no
  findings. The arm was not rerun, because it did not change.

- 2026-10-10 lead: review round 2 at 4ce851e0, exit accept, 0 findings, no RFC; the reviewer ran the arm itself in round 1 and every figure matched. Reviewed in slot agent3 detached at the tip. Accepted at 4ce851e0; main at d2f62a40, no rebase needed. The near miss is B224 (no milestone, v2.1 proposed, sparring first).
