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
- 2026-10-09 lead: the executor reported two signals. (1) "Against the plan's denominator (export + import) the read is 11-13