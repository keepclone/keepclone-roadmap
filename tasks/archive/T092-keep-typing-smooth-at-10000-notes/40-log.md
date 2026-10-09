- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V9 are the lead's defaults, not reviewed; V1 takes migration 0011 (whoever of T092 and U017 lands second takes the next number). No phone needed; lands before T093. The preparer notes V1 builds T095's fourth option for every sync step: T095 is re-read (task-update) once T092 lands.

## Execution, 2026-10-09 (executor under the lead)

### The lead's decisions (the lead's, not the executor's)

- V1 to V9 stand as written: step 0011, `reproject` re-projects only the
  notes it names with a full walk for a labels record, a moved picture
  standing, a first draw or a failure; no `PauseView`; 10,000 notes on
  the host; the three status answers as queries; no phone; T092 before
  T093.
- Measure first (plan step 2), and report anything over 2 ms that is
  not a walk of every note.
- No change to `messages.rs`, no binding regeneration, nothing under
  `mobile/`; `project` stays the full walk; the index's fill, savepoint
  and retry unchanged; the transfer's walks untouched; in
  `keystroke_over_a_session.rs` only `scale_arm` and its output.
- The wasm build and the browser check are run; the lead took over the
  status commands, the commit (on the task branch) and `roady task
  review`, which is not run here.

### Setup

Branch `fix/T092-keep-typing-smooth-at-10000-notes` cut from main's hash
7284e180 (T088's merge; B136 already in). T087 had not landed when the
work was committed; no rebase was needed. Step 0011 was still free.

### The plan's assumptions, checked at 7284e180

- `reproject` is the only place views are rebuilt after `OpenView`, four
  callers besides `write_and_follow`: held (record.rs, transfer.rs,
  sync.rs `pulled`, calls.rs; `open_view` the only other writer of
  cards). Line numbers moved by three (write_and_follow 246).
- A keystroke rewrites the open note's `document`; the labels record is
  a `sync_records` row: held (merge_edit saves the row; labels go
  through `write_records`). Which labels record is the account's is
  named by the settings record, so a settings write is treated like a
  labels write (any non-note record walks).
- `card_of`'s inputs are the note, the label names, the standing and
  the bounds; `admits` reads the clock: held.
- The latest step is 0010 and the browser check reads the latest step
  from the crate: held (`check.mjs` compares with `migratedTo`).
- `note_index_addresses` holds addresses only for notes with an entry;
  a tombstone normally loses its entry (delete_here deletes and
  inserts), but every query joins the held rows anyway: held.

### Step 2: measured first (release, host)

Baseline, `what_a_view_costs_at_scale` at 7284e180, load 1.15:

```yaml
N = 10,000  nothing owed / one picture owed (median of 5):
  second OpenView 45.2 / 40.6   Status 13.3 / 51.4
  SetPinned 141 / 183           steady Edit 107.2 / 145.9   decodes 0
N = 1,000:  steady Edit 8.3 / 10.7, Status 0.75 / 3.5
```

The split of a steady Edit at 10,000 (an uncommitted probe, load 2.9):

```yaml
write                 0.3-0.4 ms
reproject, two views  94-105 ms: per view notes() 31 ms, cards 6.3,
                      sort 0.4, moved_range 0.77, labels 0.2, standing 0.05
restate:
  account.status()    3.0-4.5 ms   # owes_edits: a scan of sync_records
  schedule            0.02 ms on a keystroke; 37 ms after a SetPinned
  not_on_device       12-16 ms     # a walk of every note: V4
  owed list           33-41 ms when a picture is owed: V4
  refused list        0.02 ms (no refused row)
a scan of sync_records for the index's misses: 6 ms (type-only: 2 ms)
```

Over 2 ms and not in the Analysis: `account.status()` (3-4.5 ms) is the
ledger's `owes_edits`, a SQL scan of `sync_records` the database answers
(the Goal allows it, the plan's Risks name it); not folded, kept as a
finding. The 37 ms schedule after a `SetPinned` is the trash's next
instant (`oldest_trash_stamp`, a walk of every note), which is on the
list command's and the tick's path, not the keystroke's: not folded,
filed as a finding (below). Nothing else over 2 ms.

### What changed in the design on the way

- The 6 ms miss scan ruled out finding the index's misses by scanning
  `sync_records`. The journal serves both readers instead: a view reads
  rows above its number; the status's queries read the rows whose note
  has no entry. A trim lets a row go only when every view has read it
  and its note has an entry or is not held, so every held note without
  an entry stays named (`changed_records.rs`, storage.md). Step 0011
  numbers the records the index missed when it ran.
- AUTOINCREMENT, and `sqlite_sequence` as the newest number, so a
  number is never handed out twice after a trim; a number below a
  view's (the tables cleared under it) sends the view back to a walk.
- `OpenView` lets rows go after its walk: before that, a `Status` right
  after the first view still read 10,000 numbered rows (12 ms).
- With no statistics, SQLite drove the misses query and the count's
  join from `sync_records`. The probe's 5.7 ms was the whole count
  (`not_on_device`: its misses query and its join) and its 3 ms the
  whole owed list (its misses query and its candidates); the probe did
  not split them by query. The reviewer's per-query runs (round 2) do:
  a plain JOIN in the count adds about 3 ms a keystroke, one in
  `misses` 3.5-6 ms. Both joins are `CROSS JOIN`, which keeps the few
  rows the outer loop: steady Edit went from 8.3 / 11.0 to 4.0 / 3.9 ms.
- The open notes are re-placed on every reprojection, from their
  sessions, as a walk reads them. No test fails without it (the refresh
  runs before the step's reprojection); it costs one note and keeps a
  card from depending on that order. Logged as a choice, not a fix.
- A card left in place is shared (`Arc<Placed>`, `Placed: Eq` by its
  card), so the positional diff compares it by address: 0.77 ms a view
  became a pointer scan.
- The picture test first passed with the standing check removed: the
  note was still open, and the open note is re-placed anyway. The note
  is now closed before the upload, and the mutation fails it.

### Files beyond the plan's list

- `account.rs`, `lib.rs` (core): export `NoteChanges`.
- `application/record.rs`: a doc comment said a reprojection walks
  every note.
- `keepclone-sync/src/lib.rs`: the module and its export.
- `keystroke_over_a_session.rs`: the doc line of
  `what_a_view_costs_at_scale` names the new row, beside `scale_arm`.
- `core/doc/slices/sync/sync.md`, `core/doc/architecture/sync.md`: the
  module and the table.

### Mutations (each run, each failing as named)

```yaml
a every view walks every note (follows = false):
    application_index a_keystroke_reads_no_closed_note: 3 rows decoded
b1 the trash's days not applied: the_trashs_days_passing_... fails
b2 a non-note record's write ignored: a_label_renamed_..._purged fails
b3 a moved picture standing ignored: a_picture_attached_and_uploaded
    fails (after closing the note before the upload, see above)
b4 a gone note not taken out: the pull test and the list-command test
c  a failed view keeps following from the newest number:
    a_view_whose_update_failed_... fails (the colour never shows)
d1 the count reads no miss apart: the_status_answers_... (2 against 3)
d2 the count's query drops the tombstone test: (4 against 3)
d3 the lists leave out the open note: the owed list lacks it
e  step 0011 numbers nothing: a_file_at_step_ten_... ([] against two)
f  a trim lets go of a miss: a_trim_keeps_what_the_index_misses_...
g  the journal's read needs a write: a_full_file_still_says_... fails
```

### Before and after, at 10,000 notes (release, host)

```yaml
steady Edit, nothing owed / one owed:
  7284e180   107.2 / 145.9 (load 1.15); 103.5 / 135.5 (load 1.3-2.3)
  50038e47     3.08 / 3.11 (load 2.1);    4.04 / 3.93 (load 2.2-4.1)
Status:      13.3-14.3 / 47-51  ->  2.0-2.9 / 2.2-2.4
SetPinned:   135-183           ->  34-43     (the trash walk is most of it)
SyncPass, the note open: 165 / 233 (load 1.3-2.3) -> 53-65 (load 2-4)
first sync, two views: 12.5 s, longest step 283 ms (load 1.4)
                    -> 7.7-8.1 s, 136 ms (load 2-5); no view 8.1 -> 7.4-8.5 s
```

A first run of the base's tick row at load 6.6 gave 234-266 ms and a
first `OpenView` of 2.8 s; it was run again at load 1.3 and those are the
figures kept. A record-pass run after the change at load 4-7 gave a
longest step of 567 ms; a probe run at load 2 showed every page's
reprojection at 15-60 ms (the page's 100 notes decoded once each, as
before) and a longest step of 136 ms.

Branch tip 50038e47. Gate: fmt and clippy clean; `cargo test
--no-fail-fast` 1601 passed, 57 ignored; the wasm build and the
Chromium check passed (schema 11); `cairn arch check` and `cairn adr
check` no findings; the three awk lines print nothing.
- 2026-10-09 lead: the executor's finding (the trash due time walks every note after a list command or a pass step) is filed as B210 (no milestone; v4 proposed, or v2.1 after T093 on the maintainer's word). T095 is re-read (task-update) once T092 lands.

## Review, round 1 (2026-10-09, reviewer under the lead, at 50038e47)

Exit: back, for doc text only. Every criterion is shown; the code holds.

```yaml
criteria:
  1 steady Edit under 16.7 ms:  yes. Tip 3.34 / 3.16 ms (load 5.7);
                                base 141.6 / 149.9 ms (load 2.6-2.9)
  2 three queries, pinned:      yes. M4 reddens the pinning test
  3 views equal a fresh one:    yes. M1, M2, M3, M7, M8 redden the named tests
  4 failed view whole again:    yes (read; mutation c not rerun)
  5 gate and docs:              gate yes; docs: finding 1
gate: fmt clean; clippy clean; cargo test --no-fail-fast 1601 passed,
  0 failed, 57 ignored; wasm build ok; Chromium check passed, migratedTo
  11, read from the crate; cairn arch check and adr check: no findings;
  the three awk lines print nothing; the three new test files 20 times:
  60 of 60 runs green
```

Mutations, the whole suite each, restored after each:

```yaml
M1 views always walk:            a_keystroke_reads_no_closed_note (3 vs 0)
M2 non-note write ignored:       a_label_renamed_trashed_and_purged_...
M3 gone notes kept:              the pull test, each_list_command_...,
                                 and two older application_index tests
                                 (a_note_deleted_for_good[_elsewhere]_...)
M4 count reads no miss:          the_status_answers_... (2 vs 3) and the
                                 older a_closed_note_is_counted_beside_...
M5 step 0011 seeds nothing:      a_file_at_step_ten_... ([] vs two)
M6 the read writes a row:        a_full_file_still_says_what_changed
                                 (DiskFull)
M7 moved standing ignored:       a_picture_attached_and_uploaded_... (at
                                 "the upload": the fixed test holds)
M8 no trash ageing:              the_trashs_days_passing_...
M9 (own) tombstone not numbered: only every_write_of_a_record_numbers_...;
                                 no production path tombstones in place
                                 (delete_here deletes and inserts)
```

Timing, release, host, ms (median of 5), 10,000 notes, nothing owed /
one owed:

```yaml
tip, load 5.7:   Edit 3.34 / 3.16  Status 1.95 / 2.10
                 SetPinned 40.2 / 34.6  SyncPass 57.9 / 51.0
base, load 2.7:  Edit 141.6 / 149.9  Status 13.7 / 49.8
                 SetPinned 139 / 182  SyncPass 184 / 248 (the tick arm
                 added to the base's scale_arm as an uncommitted probe)
first sync, two views / none: tip 7.2 s, 144 ms / 7.5 s, 119 ms (load
  1.9); base 12.7 s, 254 ms / 8.3 s, 144 ms (load 2.5). Two tip runs at
  load 2.5-5 gave a longest step near 500 ms, once with no view open; a
  per-step probe at load 1.9 found no step over 200 ms: load.
```

Findings:

1. Low, docs. History narration, which the maintainer's rule forbids
   before release: `application-api.md` 762 ("as every write did
   before"), 775-778 (the rows "at 7284e180, before a view followed the
   writes"), 1467-1468 ("Before, this was a second walk ... 40 ms"),
   1472 (the base figures in brackets), 1717-1718 ("when each step
   walked every note ... about a third"), 1727-1729 (the base rows).
   The base doc cited no base commit. The before-figures belong in
   50-result.md, where they already are.
2. Nit. The two `CROSS JOIN` comments (`changed_records.rs:150`,
   `blobs.rs:668`) say SQLite "may" walk `sync_records` but not what it
   did. `EXPLAIN QUERY PLAN` (sqlite3 3.37.2) shows the count's plain
   JOIN as `SCAN sync_records` and the CROSS JOIN as `SCAN
   note_index_addresses`; for `misses` both plans were the same there.
   The log's 5.7 and 3 ms are the evidence; one clause in each comment
   would let a reader check it.

The five steps beyond the plan's letter: all within the Boundaries.
The change table naming every miss puts a rule on future migration
steps; storage.md's trap and the module doc say it.
B183's trash walk is untouched (no trash file in the diff).
- 2026-10-09 lead: review round 1, exit back, 1 finding (low: history narration in application-api.md, six places) and 1 nit (the CROSS JOIN comments say "may" instead of what SQLite did), no signal; the reviewer ran every probe but one mutation (read instead). Named for the maintainer at the accept: the rule on future migration steps (a step that empties the note index must number every note in the change table), in storage.md's trap.

## Review round 1, answered (executor)

- Finding 1: removed "as every write did before", the 7284e180 rows
  under the cost table, "Before, this was a second walk ... 40 ms", the
  bracketed base figures in the Status table, "when each step walked
  every note ... about a third" and the 7284e180 rows under the
  first-sync table; "as a walk read it" became "by the rules a walk of
  every note would apply". The before figures stay in 50-result.md. A
  grep of the diff's added lines for before / no longer / now / used to /
  was found one more: step 0011's comment "are numbered now", reworded
  to "the step itself numbers"; every other hit is domain wording (a
  card before and after a diff, what was written).
- Nit 2: `blobs.rs` says a plain JOIN planned `SCAN sync_records`
  (EXPLAIN QUERY PLAN, sqlite3 3.37.2) and the count took 5.7 ms a
  keystroke at 10,000 with it; `changed_records.rs` says a plain JOIN
  chose the same order on 3.37.2 and the CROSS JOIN holds it whatever
  another SQLite picks.
- Commit 3485b48c (doc), branch tip 3485b48c. Only comments changed in
  `.rs`: fmt and clippy clean; `cairn adr check` and `cairn arch check`
  no findings; the three awk lines print nothing. Tests not rerun (no
  code changed).

## Review, round 2 (2026-10-09, reviewer under the lead, at 3485b48c)

Exit: back, for two comments. The narration finding is closed.

- Closed. `git diff 50038e47..3485b48c` changes only comments in the
  three `.rs` files and the six narration places in
  `application-api.md`. A grep of every added line of `7284e180..3485b48c`
  for before, no longer, now, used to, was, were, previously and instead
  finds only text about what the code does when it runs.
- Gate on the tip: fmt and clippy clean; `cairn arch check` and
  `cairn adr check` no findings; the three awk lines print nothing.
  I agree that a full `cargo test` and the browser check are not needed
  for comment-only changes.
- Finding (low): the two `CROSS JOIN` comments contradict a measurement
  with the SQLite the core bundles (libsqlite3-sys 0.38.2). I put each
  query back to a plain JOIN in turn (probe, restored) and ran
  `what_a_view_costs_at_scale` in release at load 6.6-7.3. At 10,000
  notes, steady Edit and Status (ms), nothing owed / one owed:

  ```yaml
  tip, both CROSS JOIN, round 1 (load 5.7): Edit 3.34 / 3.16
                                            Status 1.95 / 2.10
  count (blobs.rs) as plain JOIN:           Edit 6.27 / 6.23
                                            Status 4.56 / 4.74
  misses (changed_records.rs) as JOIN:      Edit 6.66 / 9.26
                                            Status 5.61 / 7.23
  ```

  - `blobs.rs:668-670` says the count took 5.7 ms with a plain JOIN. I
    measure about 3 ms. The log's "5.7 and 3 ms" lists the misses
    query first, so 5.7 is that query's figure.
  - `changed_records.rs:150-152` says a plain JOIN "also chose" this
    order. That holds on the sqlite3 3.37.2 CLI. With the bundled
    SQLite a plain JOIN adds 3.5-6 ms a keystroke, so it did not choose
    this order.

  Fix: give each comment its own figure, and say that the bundled
  SQLite picked the other order for `misses`.
- 2026-10-09 lead: review round 2, exit back, 1 finding (low: the two CROSS JOIN comments do not match the bundled SQLite; the reviewer measured each plain JOIN), narration closed.

## Review round 2, answered (executor)

- Both comments now carry the reviewer's figures with the bundled
  SQLite, which `cargo test --release` uses, and name no version.
  `blobs.rs`: "with a plain JOIN the bundled SQLite drove this join from
  sync_records, and a steady keystroke at 10,000 notes took about 3 ms
  more (6.3 against 3.3)". `changed_records.rs`: "with a plain JOIN the
  bundled SQLite picked the other order, from sync_records, and a steady
  keystroke at 10,000 notes took 6.7-9.3 ms against 3.3".
- The design entry above that quoted "5.7 and 3 ms" now says which
  query each figure belongs to: neither was a single query's.
- Commit b193caba (doc), branch tip b193caba. Comments only in `.rs`:
  fmt and clippy clean, `cairn arch check` no findings.
- 2026-10-09 lead: review round 3, exit accept, 0 findings. Rebased onto b1b0a395 (T087, document.md only; no shared file); full gate re-run by the lead, see below.
- 2026-10-09 lead: rebased twice (onto b1b0a395, then onto c5e83d16 after T100 landed); tip 4fcbb59f. Full gate by the lead on both: fmt clean, clippy clean, cargo test --no-fail-fast 1601 passed, 0 failed, 57 ignored, wasm build ok, browser check (chromium) passed, adr and arch checks clean (keepclone target).
