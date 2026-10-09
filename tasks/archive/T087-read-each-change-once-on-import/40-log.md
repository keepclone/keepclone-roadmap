- 2026-10-09 lead: readied after reading the veto table, Boundaries and Definition of done. V1 to V6 are the lead's defaults, not reviewed; the measurement decides the outcome by V1's rule. Core only, host measurement; rebases onto B147 and B136.

## Execution (executor, under the lead)

Lead's decisions, as given in the brief: V1 to V6 stand as written
(measure first; the 10% rule picks the outcome; V2's
`Document::merge_from` if a path crosses; V3 the pull keeps the cut
check; V4 the probe is a throwaway in the document crate's tests,
deleted after, recipe here; V5 maps keep `import`; V6 the arrived edit
shares the keystroke's decision). No message, binding, wire, schema,
migration or ADR change; `apply.rs`, `store.rs`, `seal.rs`, `pass.rs`,
`checked.rs` not edited; `keystroke_over_a_session.rs` read, not
edited; the model gate's three awk lines print nothing. Whatever
outcome the measurement picks is the task's result.

Branch `refactor/T087-read-each-change-once-on-import`, cut from main's
hash 743eb61b (B136's merge), not from `main` by name.

### Assumptions (Definition of done), at 743eb61b

- `decode_import_blob_meta` only in `horizon.rs` and `map_record.rs`
  and their unit tests: **held** (grep over `core/crates`,
  `core/bindings`).
- `Document` implemented by `LoroDocument` and `Recording` only:
  **held**.
- The non-blank `import` callers are the four of the Analysis plus
  `Session::import`: **held**. The other callers import into a blank
  document (`fork.rs:66` a `LoroDocument::blank`, `opened_over`) or a
  map (`map_record.rs`). Line numbers moved: `merge_edit`'s export
  and import are `engine.rs:1269-1270` (was 1242-1243), the refresh's
  `notes.rs:546-548`, the pull `apply.rs:563` (was 506),
  `Document::import` `loro/document.rs:794-811`, `for_editing`'s
  second import `:184-193` (unchanged).
- `export_delta` is `ExportMode::updates(since)` only: **held**
  (`loro/document.rs:749-755`).
- `refresh_open_note` reads `stored` from `engine.read_note`
  (`Option<LoroDocument>`) and imports
  `stored.export_delta(session version)`: **held**.
- `keepclone-core` has no `loro` dependency: **held** (only
  `keepclone-document/Cargo.toml` names it).
- B136 landed (`Kept::keep_unchanged` in `merge_edit`'s `!applied`
  branch); B147 and B137 landed. Nothing in them changes a path this
  task measures.

### Baseline

- `cargo test --no-fail-fast` at 743eb61b: 96 binaries, 1587 passed,
  0 failed, 55 ignored (scratchpad `T087-base-test.txt`).
- The model gate's three awk lines: each printed nothing.

### The probe (V4): recipe

`core/crates/keepclone-document/tests/T087-probe.rs`, run in release
with `cargo test --release -p keepclone-document --test T087-probe --
--ignored --nocapture --test-threads=1`, then deleted, never committed.

- The note: `keystroke_over_a_session.rs`'s 200 lines typed in a
  session on peer 11 at START = 1_700_000_000; for the shallow arm,
  `compact_to(START + 100)`. The session and the kept copy are
  `from_local(row).for_editing()`, as `open_session` and `held_as`
  hold them now.
- 1,650 keystrokes at one caret, stamped START + 200 + index / 7. Each
  keystroke's delta since the kept copy is imported into it.
- In the 50 keystrokes after each mark (0, 400, 800, 1,200, 1,600),
  per keystroke, each read timed just before its operation:
  - keystroke: `decode_import_blob_meta(delta, true)`, then
    `kept.import(delta)`;
  - reopen (shallow arm): the row's updates since its shallow root (a
    `LoroDoc::from_snapshot` of the row, `ExportMode::updates(shallow_
    since_vv)`), their read, then `from_local(row).for_editing()`;
  - a second device (peer 12, the row at the mark, opened for editing)
    types one character at offset 5; its delta since the kept copy is
    the pulled row;
  - pull: its read, then its import into `from_local(row)`;
  - the kept copy imports it (the stored note); arrived edit:
    `kept.export_delta(session version)` timed, its read, then
    `Session::import`, stamped as the refresh stamps.
- Median of the 50 per mark.
- Two variants, run once each: `T087_NO_REMOTE` skipped the second
  device (the reopen and the keystroke alone); `t087_probe_untyped_
  session` took the arrived edit 50 times into a session nobody typed
  in, at N = 0, the stored note decoded from the row the pull wrote
  (`read_note`'s `from_local`) and timed.

### Figures

Load (`uptime`, 1-minute) 0.7-1.4 for every run; the host was quiet
(the base `cargo test` had ended). Scratchpad files `T087-probe-1.txt`,
`-2.txt`, `-no-remote.txt`, `-untyped.txt`, `-untyped-2.txt`,
`T087-keystroke-base.txt`.

```text
probe, µs, median of 50     N=0     400     800    1200    1600
run 1, fresh (load 1.15)
  keystroke, kept.import    38.6    39.6    41.8    43.2    44.7
    meta of the delta       13.3    18.1    19.0    19.5    19.9
  arrived, stored export    15.5    15.4    15.7    16.2    16.3
  arrived, session.import  419.6   897.5  1373.3  1829.7  2314.8
    meta of the arrived     12.8    12.8    13.0    13.2    13.3
  pull, held.import        306.4   835.0  1375.4  1903.8  2444.4
    meta of the pulled      12.9    12.8    13.4    13.9    14.1
run 1, shallow
  reopen, for_editing     1374.8  3388.8  5850.3  8331.8 10892.4
    meta of its updates     34.8    79.7   131.0   179.3   225.5
  keystroke, kept.import   144.3   357.4   544.9   762.6   959.3
    meta of the delta       17.0    17.9    18.5    18.9    19.8
  arrived, stored export    14.3    14.7    15.0    15.5    15.8
  arrived, session.import  411.3   882.5  1352.5  1842.5  2356.0
    meta of the arrived     11.9    12.7    13.0    12.9    13.2
  pull, held.import        240.5   843.5  1373.5  1938.3  2562.9
    meta of the pulled      13.3    13.0    13.6    13.9    14.0
run 2 (load 0.84): within 16% of run 1 on every cell, the widest at
  N=0 (shallow reopen 1587.6, shallow pull 271.3)
no second device (load 0.95)
  fresh keystroke import    25.8    23.5    24.3    24.2    25.0
    meta of the delta       12.4    14.7    15.3    15.1    15.3
  shallow reopen           410.5  1365.7  2429.5  3988.4  5376.0
    meta of its updates     14.3    27.2    40.2    52.9    64.6
  shallow keystroke import  24.1    25.2    25.3    26.0    25.3
    meta of the delta       12.2    16.3    16.4    16.7    16.6
untyped session, N=0 (load 0.77 / 0.74)
  fresh:   export 11.7 import 72.7 meta 9.9; rerun with read_note's
           decode 95.5, export 13.2, import 76.7, meta 12.0
  shallow: export 10.4 import 73.2 meta 9.4; rerun with the decode
           315.5, export 14.9, import 80.0, meta 12.4
toolbox row keystroke_over_a_session, release (load 0.71 at start,
1.36 at end), steady Edit, µs:
  A fresh          842.7   939.7  1023.0  1022.4  1066.7
  D shallow start 1114.1  1276.1  1334.3  1415.1  1420.0
```

### Shares and the outcome V1 picks

Largest share over the marks, per path, with the plan's denominators:

| path | the read | denominator | share |
| --- | --- | --- | --- |
| compacted reopen, alone | 14-65 | for_editing whole 410-5,376 | 1.2-3.5% |
| compacted reopen, second device's edits in the row | 35-226 | 1,375-10,892 | 2.1-2.5% |
| keystroke | 12-21 | steady Edit, A 843-1,067, D 1,114-1,420 | 1.3-2.0% |
| arrived edit, typed session | 12-14 | export + Session::import 419-2,372 | 0.6-3.1% |
| pull | 13-15 | the held note's import 240-2,567 | 0.5-5.5% |

None reaches 10%: **outcome 1** (accept), no code change. Every share
is far from the threshold, so the risk "a share near 10% flips
between runs" did not arise for the paths the plan measures; the two
runs agree within 16%, and every share stays below 6% in both.

**Signal, not decided by me: the arrived edit into a session nobody
typed in.** The plan measures the arrived edit inside the typing
session. A note open only to be read (B136's AC2 case) pays a cheaper
`Session::import` (no `lines()` before and after), so the read's share
of the plan's denominator (export + import) is 11.2-13.3% at N = 0,
measured twice. V1's own words are "what the person waits for on that
path", and that refresh always decodes the row first (`read_note`,
`engine.rs` `read` -> `NoteRowDecodes::record`, a `from_local`,
because the pull just wrote the row), then writes the note back
through `merge_edit` (a second read, a decode or a kept copy, an
export and a SQLite write). With the decode alone the share is
3.0-6.5%. I took outcome 1 by V1's words and wrote both figures into
the trap; if the plan's denominator line was meant literally, this
case crosses and V6 would carry outcome 3 for the keystroke too.

### Noticed in the probe (not this task's question)

- On the shallow arm, with a second device's edits imported into the
  kept copy at each step, the keystroke's `kept.import` grew from 144
  to 959 µs over 1,600 keystrokes; without them it stayed at 24-26
  µs, and the toolbox row's arms (no second device) are flat at 34-40
  µs. The read is flat at 17-20 µs, so this is the import's own cost.
  The probe's copy took the other device's changes directly, which
  the engine does not do (a pull rewrites the row and the next merge
  decodes it); whether the app pays it was not checked.
- `Session::import` of an arrived edit grows from 0.4 to 2.3 ms over
  1,600 keystrokes typed in the session, on both arms. It is paid once
  per arrival, not per keystroke.

### Change

`core/doc/architecture/document.md`, the trap "Loro's blob metadata is
a decode of the blob": the paragraph "A document holding history still
reads the metadata..." is replaced by a claim, the four paths, the
table of figures and why each read stands, placed after T084's table
(the "Blank" paragraph stays where it follows the blank-document
argument). The trap now binds `loro/document.rs`, `engine.rs` and
`account/notes.rs` too, the files holding the three paths that keep
the read; `cairn context engine.rs` lists it now and did not on the
base. No Rust change; the probe is deleted.

### Gate

At tip 1eb085b6 (one commit, `Closes T087`): `cargo fmt --check`
clean, `cargo clippy --all-targets -- -D warnings` clean, `cargo test
--no-fail-fast` 96 binaries, 1587 passed, 0 failed, 55 ignored (as the
base; the tick guard passed in the full run, at load up to 11.7),
`cairn adr check` and `cairn arch check` no findings, the model gate's
three awk lines nothing. The commit hook's checks printed no findings.
- 2026-10-09 lead: the executor reported two signals. (1) "Against the plan's denominator (export + import) the read is 11-13 percent ... Counting just that decode, the share is 3.0-6.5 percent": the lead's call under V1, no signal present: what the person waits for on an arrived edit is the whole refresh, decode included, so outcome 1 (documentation only) stands. (2) a compacted note's kept copy fed another device's edits directly slows per keystroke in the probe; the executor says the engine does not feed a pull in that way: the reviewer judges whether any engine path reaches it, and it is filed only if one does.

## Review round 1 (reviewer, under the lead)

Detached at 1eb085b6 in a worktree of my own; base 743eb61b.
`git diff 743eb61b..1eb085b6 --stat`: `core/doc/architecture/document.md`
alone, 48+ 5-. No Rust file, no Cargo.lock.

### The probe, again (throwaway, deleted after)

`keepclone-document/tests/t087_review_probe.rs`, release,
`--test-threads=1`, the executor's recipe: the 200-line note on peer
11, compacted at START + 100 for the shallow arm, session and kept copy
opened for editing, 1,650 keystrokes, median of 50 per mark; a second
device (peer 12, opened at the mark) types one character per keystroke
in each window. Runs 1, 3 and 4 at load 6.6, 4.6 and 2.5; run 2 at
9.7 discarded as load. Run 4 (load 2.5), µs, N = 0 / 1,600:

```text
                              fresh            shallow
keystroke read (no remote)    10.8 / 15.1      16.5 / 16.0
keystroke read (remote)       13.8 / 21.4      18.2 / 21.3
arrived export + import       455 / 2,402      467 / 2,489
  read of the arrived         13.2 / 14.2      12.8 / 14.3
pull, held.import             313 / 2,475      253 / 2,733
  read of the pulled          13.5 / 14.8      14.0 / 15.5
kept.import, remote fed in    40 / 48          146 / 999
```

Runs 1 and 3 within 20% of run 4 on every cell but run 1's last arm
at N >= 1,200 (doubled; load).

Toolbox row, `what_a_keystroke_costs_over_a_session` alone, release
(load 4.3 to 3.1): steady Edit A 1,006-1,145, D 1,123-1,332. The
executor's A 843-1,067, D 1,114-1,420: within the row's ±30% band.

Shares on my figures: keystroke 1.1-2.1%; arrived edit, typed session,
0.6-2.9%; pull 0.5-5.5%. V1 picks outcome 1 on every path measured.

### The arrived edit into a note nobody typed in

`refresh_open_note` (notes.rs:530-554) is one unit: `read_note`
(a counted `from_local` of the row), the export, `Session::import`,
then `engine.write_note`, whose `merge_edit` (engine.rs:1237-1289)
finds the kept copy stale (the pull rewrote the row), decodes the row
again, imports the session's delta (a second metadata read) and, in
either branch, opens that decode for editing (`held_as` or
`keep_unchanged`). The probe timed that whole sequence, 50 arrivals
into an untyped session: fresh 498-504 µs, shallow 1,162-1,810 µs, the
read of the arrived 15-21 µs: 1.4-3.0%. So the whole refresh is what
the person waits for, and the lead's call stands on figures.

### A compacted note's kept copy fed another device's edits

Reproduced: fed directly, its keystroke import grows 146 to 999 µs.
No engine path does that. The pull imports into its own decode of the
row (`apply.rs:557-563`), never the kept copy; the copy then no longer
matches the row, so the next `merge_edit` (the refresh's `write_note`,
or a keystroke) rebuilds it as `for_editing` of the row, the other
device's changes inside its updates since the root. Probe of that
path: an arrival every 33 keystrokes, the other device one tick behind
(concurrent with this device's last tick of typing), the rebuild as
above: the shallow kept copy's keystroke import is 33-35 µs over 0-1,600
keystrokes, against 33-34 µs with no other device. Not filed.

### Gate at 1eb085b6, probe deleted

`cargo fmt --check` clean; `cargo clippy --all-targets -- -D warnings`
clean; `cargo test --no-fail-fast` 96 binaries, 1587 passed, 0 failed,
55 ignored (load up to 11.7); the model gate's three awk lines print
nothing; `cairn adr check`, `cairn arch check` no findings;
`cairn context` lists the trap for `loro/document.rs`, `engine.rs` and
`account/notes.rs`. Outputs: scratchpad, `T087-review-*`.

Exit: accept, with the nits in the report to the lead.
- 2026-10-09 lead: review round 1, exit accept with 2 nits (the arrived-edit row read two ways; the garbled lead line, repaired). The lead edited the trap: the row now quotes the whole refresh (the reviewer's 498-1,810 us, 1.4-3.0 percent) and a paragraph says the rebuild keeps a compacted copy fast (the reviewer's probe). Round 2 checks those lines. Signal 2 is not filed: no engine path feeds a pull into the kept copy.

## Review round 2 (reviewer, under the lead)

Detached at 8304c292. `git range-diff 743eb61b..1eb085b6
7284e180..f5d6354c`: the executor's commit unchanged (`=`).
`git diff 7284e180..8304c292 --stat`: `document.md` alone, 55+ 5-.

The lead's commit, read against round 1's figures and the code:

- The new paragraph (document.md:2091-2097) holds: the pull imports
  into its own decode (`apply.rs:557-563`); the next `merge_edit`
  opens the row for editing (`held_as`, or `keep_unchanged` with a
  decode); fed directly 146-999 µs, rebuilt 33-35 µs. It is under the
  trap's heading, before the next one. No history narration.
- Row 2073: the whole refresh 498-1,810 µs is mine. Its share should
  read 1.1-3.0%, not 1.4-3.0%: round 1's run 3 paired a 20.5 µs read
  with the 1,810 µs refresh (1.1%). The 1.4% was my own slip in the
  round-1 report. The read's "9-21" joins the executor's 9-12 (read
  against export + import) with my 14-21. Both nits.
- No line over 80 in the trap but 2018 (91), which is on the base.

On the tip: `cairn adr check`, `cairn arch check` no findings; the
model gate's three awk lines print nothing; `cairn context
core/crates/keepclone-sync/src/engine.rs` lists "Loro's blob metadata
is a decode of the blob". No `cargo test`: no `.rs` file differs from
round 1, where the gate ran clean.

Exit: accept.
- 2026-10-09 lead: review round 2, exit accept with 1 nit (the row's figures: 14-21 us, 1.1-3.0 percent); the lead corrected the row in its own commit, round 3 checks it.

## Review round 3 (reviewer, under the lead)

Detached at b1b0a395; its parent is f5d6354c, the executor's commit,
unchanged. `git diff f5d6354c..b1b0a395`: the table row and the two
paragraphs of round 2, nothing else. Row 2073 now reads 14-21 µs of
498-1,810 µs, 1.1-3.0%: the reads (14.2-20.5 µs) and the refreshes
(498-1,810 µs) of round 1's runs 3 and 4; run 1's 474 µs, at load
6.6, is left out, which changes no share.
The share column starts at character 66 on every row (awk `index`).
`cairn adr check`: no findings.

Exit: accept.
- 2026-10-09 lead: review round 3, exit accept, 0 findings. Tip b1b0a395 on 7284e180 (current main); the gate at 1eb085b6 (1587 passed, 0 failed, 55 ignored) covers it, no .rs file changed since.
