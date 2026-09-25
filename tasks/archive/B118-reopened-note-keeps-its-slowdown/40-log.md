# Log — B118

## Baseline

Branch `fix/B118-reopened-note-keeps-its-slowdown`, cut from `main` at
26eabe0 (B117 landed there).

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test:                                 all green; keystroke_over_a_session
                                            2 passed, 4 ignored
```

The first `cargo test` compiled after `LoroDocument::for_editing` had
been added as an uncalled method (the prototype of step 2); nothing
called it, so the counts are the branch point's.

## Step 1: the split

`where_a_reopened_session_spends_a_keystroke` (new, ignored) in
`keystroke_over_a_session.rs`: B109's 200-line note on Loro, 1,650
keystrokes, each through merge_edit's steps (the session's op, the
delta since the kept copy, its import, the kept copy's whole-snapshot
export) and then the reads a `Note` makes, timed apart. Every 400
keystrokes the session and the kept copy are rebuilt from the row as
the arm says; the kept copy's rebuild is timed into the first keystroke
after, where the product pays it. Also printed: how many pieces Loro
holds the body text in (`LoroText::iter`, one call per piece), as
`LoroDocument::body_pieces`.

Release, load 2.8-3.5 (i7-9750H), median µs of a 50-keystroke window:

```text
                        typed,     reopened by   reopened for  for editing,
                        never      from_local    editing       kept copy too
                        reopened   (today)       (prototype)
session insert_text
  N=0 -> 1600           157->171   162->635      161->160      158->160
  slope us/ks           0.009      0.299         -0.000        0.002
export_delta slope      -0.001     0.000         -0.001        -0.001
kept.import slope       0.002      0.001         0.001         0.001
kept.export_local       77->239    59->234       59->233       57->140
  slope                 0.097      0.109         0.108         0.053
read lines (to_delta)   39->42     40->188       40->39        39->39
  slope                 0.002      0.092         -0.000        0.000
read newline_keys slope 0.002      0.026         -0.007        -0.006
read updated_at         0.4->0.5 in every arm (flat)
read title, meta, sets  3.9->4.1 in every arm (flat)
anchor (HoldCaret)      1.8->2.2 in every arm (flat)
body pieces, session    11 -> 12   11 -> 1611    11 -> 4       11 -> 4
body pieces, kept copy  11 -> 1611 11 -> 1611    11 -> 1611    11 -> 5
reopen us (N=400..1600) -          758 1489      1063 1850     1120 1492
                                   2286 3089     2775 3951     1479 1682
first keystroke after   -          1242 2142     1186 1839     1366 1589
                                   3123 4020     2644 3530     1848 2078
```

The same for the note compacted past the horizon at the start (a
shallow row), reopened every 400:

```text
                        from_local   for editing   for editing, kept too
session insert_text     0.321        0.002         0.006   slope us/ks
kept.export_local       0.152        0.137         0.074
read lines              0.099        0.001         0.001
read newline_keys       0.031        -0.000        0.001
body pieces, session    11 -> 1611   11 -> 11      11 -> 11
body pieces, kept copy  11 -> 1611   11 -> 1611    11 -> 12
reopen us               776 1489     1433 2518     1423 1896
                        2172 3403    3765 5179     2530 3090
first keystroke after   1255 2190    1147 1933     1747 2281
                        3105 5652    2721 3480     2876 3514
```

### The term

**None of H1a, H1b or H1c as the plan worded them: the body text's
state is held in one piece per keystroke.** The steps that grow in the
reopened session are the session's own op (0.30 µs/ks) and the reads
that walk the body text (`to_delta` 0.09, the newline keys 0.03).
`export_delta` (the change blocks, H1a) and `updated_at` (the DAG, H1b)
are flat in every arm. So it is the state (H1c's family), and the
piece count says how: a kept copy decoded from a snapshot takes each
keystroke's imported delta in as a piece of its own and never merges
it, so the row it writes encodes one span per keystroke, and a
session decoded from that row holds 1,611 pieces at N = 1600 where the
same history typed here holds 12. The session's op pays for it because
`writable_body` reads the whole body (`to_string`) on every edit.

Taking the row's changes in as updates (the prototype) holds the body
in 4 pieces and every step of the session is flat. The pieces also
explain arm A's residual (B109's "the row's size"): the kept copy
fragments in every arm, typed or reopened, and its whole-snapshot
export walks the pieces (0.097-0.109 µs/ks); with the kept copy opened
for editing it holds 5 pieces and the export's slope halves to 0.053,
the part that is the row's size.

```yaml
S1: not hit. The session's op and the body reads grow in the
    snapshot-decoded form and are flat in the typed form.
S2: not hit. The prototype of the editing form is flat on every step.
S4: see below; not hit with the kept copy opened for editing too.
kept-copy rule (V4): kept.export_local grows 0.109 us/ks in the
    snapshot-decoded form (0.053 in the editing form). Over 0.05, so
    the kept copy takes the editing form.
```

### A dead end in the shallow row, and the fix

The plan's recipe for a compacted row, `export(state_only(root))` of
the decoded row, cost 5.5 ms at 1,200 keystrokes held and grew
superlinearly (1.0, 2.4, 5.9, 7.8 ms at 400..1600, a scratch test):
Loro's state-only export checks the document out to the root and back
again, and each way walks every change since the root through the
fragmented state. Checking the decoded document out to its root first
(it is thrown away) and then exporting the state there costs 1.5 +
0.1 ms at 1,200. With that, the compacted row's reopen is 3765 us at
N = 1200 against 2172 today when only the session is opened for
editing, and 2530 when the kept copy is too (whose row the next reopen
decodes then holds 12 pieces, not 1,211). The export of the updates
since the root and their import are 0.09 and 0.25 ms at 1,200.

S4 at N = 1200, release, on Loro:

```text
                        today   editing form (session and kept copy)
reopen, full row        2286    1479   0.65x
first keystroke after   3123    1848   0.59x
reopen, compacted row   2172    2530   1.16x
first keystroke after   3105    2876   0.93x
```

## The measurement before the fix (facade and account)

`what_a_keystroke_costs_over_a_session` with the new arm H (a note
compacted past the horizon at the start, closed and reopened every
400) and `what_the_account_alone_costs_over_a_session` with arms that
close and reopen, release, load 2.7-3.9:

```text
facade           Edit slope  ratio  Note read       reopen us
A fresh          0.042       1.01   201.9 -> 197.0  -
C reopen/400     0.632       1.16   201.8 -> 382.6  935 1875 2568 3145
D shallow start  0.013       1.01   300.8 -> 288.2  -
H shallow+reopen 0.797       1.26   292.3 -> 478.6  1528 2279 3491 3915
G no view        0.157       1.11   200.7 -> 198.8  -
account          edit_note          note            close+open us
fresh            0.169 1.71         118 -> 121      -
fresh, reopen    0.590 3.29         119 -> 365      969 1791 2509 3708
shallow          0.181 1.46         247 -> 251      -
shallow, reopen  0.742 2.79         248 -> 487      1684 2662 3513 7253
first edit after reopen, fresh:   1451 2507 3550 4904
first edit after reopen, shallow: 2228 3657 4781 9804
```

## Deviations from the plan

- **The term is named more precisely than H1a/b/c** (above): the body
  text's pieces. The shape the plan chose removes it unchanged.
- **The shallow row's root state is exported after a checkout to the
  root**, not by `state_only(root)` alone (the dead end above). Same
  bytes, same root; one checkout instead of two.
- **`create_note` keeps its new document as it is.** It holds a session
  over a document it just typed, not over a stored row, so
  `open_session` is split into `open_session` (a stored row, through
  `for_editing`, fallible) and `hold_session` (the document as given).
  Passing a new note through `for_editing` would have moved its undo
  stack past the note's first registers, a behaviour change the plan
  did not ask for.
- **The reset path keeps its reset until the session opens**:
  `refresh_open_note` removes the note from `unapplied_resets` only
  after `open_session` succeeded, so a reset whose note fails to open
  for editing is retried by the next refresh, which is the "passed
  over" rule the plan names.
- **`for_editing` refuses a row whose updates would park as pending**
  (`Refused`), so a shallow row can never open silently empty (S3's
  "not silently").
- **`LoroDocument::body_pieces`** is a new inherent reader: the figure
  T2 pins and the split prints.

## Tests and their mutations

```yaml
T1 a_reopened_note_types_as_fast_as_one_never_closed (keystroke_over_a_session.rs)
   debug, branch point's behaviour (session and kept copy decoded by
     from_local): never closed 9635 us, reopened 18587 us, ratio 1.93 -
     red; the run took 39 s
   debug, only open_session back to the lazy decode (the plan's
     mutation): ratio 1.36 - red; 37 s
   debug, the fix: ratio 0.72, 30 s
   over 20 s in debug, so #[ignore]d under V5's rule; it asserts when
   the measurement row runs it (release: 749 vs 628 us, ratio 0.84)
T2 a_note_opened_for_editing_holds_its_text_as_typing_left_it,
   typing_into_a_note_opened_for_editing_adds_no_piece_a_keystroke
   (keepclone-document tests/reopened_for_editing.rs)
   mutation, for_editing importing the row as a snapshot again: both
     red ("opened for editing: 302 pieces, typed: 7"; "302 pieces grew
     to 304")
T3 a_reopened_note_merges_an_edit_written_before_the_reopen (account_sync.rs)
   mutation, for_editing cutting at the frontier (option a): red, the
     laptop reads "milk and eggs", the phone's "oat " refused
T4 a_compacted_note_opened_for_editing_refuses_a_delta_from_behind_its_root
   (new, BehindCheckpoint, as the decoded row); the existing BehindCut,
   fork and horizon tests pass unchanged
T5 a_compacted_note_opened_for_editing_keeps_its_value_version_and_root,
   ..._merges_a_delta_from_inside_the_horizon
   mutation, the updates imported without the root state: all four
     compacted tests red (Refused "the changes do not reach the note's
     root")
T6 a_checklist_opened_for_editing_undoes_only_what_its_session_wrote,
   a_compacted_checklist_opened_for_editing_undoes_only_its_session
   mutation, the undo manager installed before the last import: the
     full-row test red (the undo took back the whole checklist); the
     compacted one stays green under it, its only update being the root
     change the state already holds
T7 every edit/close/restart test passes unchanged
```

B117's counts: `a_tick_decodes_an_open_note_many_devices_wrote_not_at_all`
and the tick guard pass unchanged; `for_editing` decodes nothing (it
works from the document `NoteRowDecodes::note` already counted), and
the tick still decodes 6 rows (N = 1) and 120 (N = 20) per tick, early
and late.

## The measurement after the fix

The whole row, release: load 3.8 -> 6.8 over its first minutes (arm A
moved 10%), then the application arms twice more. Run 3 (load 2.9 ->
2.4, arm A within 3% of the run before the fix) is the one read:

```text
facade, run 3     Edit slope  ratio  Note read      close+open us
A fresh           0.109       1.04   199 -> 200     -
C reopen/400      0.097       1.02   211 -> 209     1310 1553 1838 2005
D shallow start   0.202       1.07   300 -> 311     -
H shallow+reopen  0.271       1.07   299 -> 303     3474 3853 4750 5454
G no view         0.084       1.06   200 -> 198     -
C in runs 1, 2:   0.440 1.15 (A: -0.108, loaded);  -0.011 1.01
H in runs 1, 2:  -0.038 0.98;                        0.110 1.03
account (run 1)   edit_note   ratio  note           close+open us
fresh             -0.007      0.90   174 -> 121     -
fresh, reopen     0.081       1.32   121 -> 126     1273 1446 1715 1902
shallow           0.122       1.58   230 -> 237     -
shallow, reopen   0.103       1.34   237 -> 235     3524 4199 4888 5632
first edit after reopen, fresh:   1473 1665 2050 2277
first edit after reopen, shallow: 4199 4970 5597 6269
```

Against the target:

```yaml
arm C:  Edit slope 0.097 <= 0.2, ratio 1.02 <= 1.06, Note read 0.99
        <= 1.1. Met (and in run 2; run 1 was loaded)
arm H:  Note read 1.01 met in every run. Edit met in runs 1 and 2,
        missed in run 3 (0.271, 1.07) by what arm D shows in the same
        run without any reopen (0.202, 1.07; 0.209, 1.06 in run 1). The
        term in the way is the compacted note's per-keystroke shallow
        export (the plan's F3, filed as T085), not the reopen. No stop
        rule reaches it
reopen, N = 1200:  C 1838 us against 2568 before (0.72x); H 4750
        against 3491 (1.36x); both within 2x (S4)
first Edit after it (account), N = 1200: fresh 2050 against 3550
        (0.58x), compacted 5597 against 4781 (1.17x)
```

The compacted reopen is dearer than before at N = 0 (3474 against
1528): its two imports and the checkout to the root cost more than a
lazy decode of a short history, and grow more slowly. Memory was not
measured; the kept copy and the session each hold a parsed history of
one note.

## Review round 2

Rebased onto 4c15ab2 (B133, mobile only): no conflict.

### A correction to step 1: imports fragment in any form

F2 as asked ("merge N edits into an open record, assert the copy's
pieces small") cannot pass: the kept copy held 301 pieces after 300
merged keystrokes, decoded twice, taken in for editing once. **Loro
keeps every imported delta as a piece of its own whatever form the
document holds**; only a document that typed its text, or took its
whole history in by one import, holds a run as one piece. Step 1's
split did not show it because its marks (N = 400, 800, ...) fall on the
reopens, so the kept copy was read just after it had been rebuilt.

What that changes:

- The session is unaffected: it types, and it is opened for editing.
- The kept copy still grows a piece per keystroke within a session.
  Opened for editing, it starts each session from few pieces, so the
  row carries the pieces of the current session only instead of every
  session's; that is the halved `kept.export_local` slope step 1
  measured (0.109 -> 0.053 with a rebuild every 400), and it is what
  keeps the next reopen's decode short. Arm A's residual (the copy's
  export, 0.097 µs/ks with no reopen) is this within-session growth:
  T085's term, not this task's.
- The trap, `for_editing`'s and `held_as`'s docs and `sync.md` said the
  fragmentation belonged to the snapshot-decoded form; they now say
  what is true.

### The findings

```yaml
F1 account/notes.rs #[cfg(test)]
   a_note_opened_over_a_row_written_keystroke_by_keystroke_holds_few_pieces:
   300 writes while the note is closed (a fragmented row, as a pass's
   imports leave it), open, the session's pieces <= 20 and its note the
   stored one. Mutation, open_session back to the lazy decode: red,
   "the session holds 301 pieces"
F2 engine.rs tests
   the_copy_of_a_note_opened_over_a_fragmented_row_holds_few_pieces:
   the row fragmented while closed, open, one keystroke, the copy's
   pieces <= 20. Mutation, held_as a no-op: red, "302 pieces".
   the_copy_grows_a_piece_a_keystroke_within_a_session pins the
   correction above (> 300 pieces in the copy, <= 20 in the typed note)
F3 checklist_row(true) ticks line 3 on day 60, inside the horizon, so
   the compacted row imports twice. Mutation, the undo manager
   installed between the two imports (and not after): both T6 tests red
F4 merge_edit decodes as before and calls held_as only after the
   applied check, and only on a document it decoded (decoded_here);
   take, keep and the early return unchanged. Counted:
   KeptDocuments::opened_for_editing, and
   a_write_that_applies_nothing_builds_no_editing_form. Mutation,
   held_as back before the import: red (left 1, right 0)
F5 taken off, not documented: for_editing takes the watch off the
   decoded document before the checkout and puts it on the document it
   answers; the sink is shared as before.
   a_watched_compacted_note_opened_for_editing_reports_only_what_follows.
   Mutation, the watch left on: red, the checkout reported as
   [Retain(5), Delete(310)]
```

### The gate, round 2

`cargo fmt --check`: clean. `cargo clippy --all-targets -- -D
warnings`: `Finished`, no warning. `cargo test`: all green; against the
branch point's baseline:

```text
keepclone-core lib         16 -> 17   (F1)
account_sync               19 -> 20   (T3)
keystroke_over_a_session   2 passed, 4 ignored -> 2 passed, 6 ignored
reopened_for_editing       new, 8     (T2, T4-T6, F5)
keepclone-sync lib         4 -> 7     (F2 x2, F4)
every other binary         unchanged
```

```text
grep -n for_editing account/notes.rs   581: self.hold_session(note_id, stored.for_editing()?);
git diff --stat 4c15ab2 -- messages.rs bindings keepclone-storage mobile frontend   (empty)
git diff --stat 4c15ab2 -- horizon.rs compact.rs document.rs                        (empty)
grep -rn compact_change_store core/crates                                            (nothing)
cairn context loro/document.rs   lists "A note reopened for editing takes its history in as updates"
```

The release row, once (load 5.9 at the start, 2.8 at the end; arm A
5462 -> 5607, within 3% of round 1's run 3):

```text
facade            Edit slope  ratio  Note read      close+open us
A fresh           0.113       1.03   202 -> 197     -
C reopen/400      0.015       1.00   203 -> 205     1228 1518 1687 1837
D shallow start   0.123       1.04   294 -> 285     -
H shallow+reopen  0.084       1.03   293 -> 296     4136 3885 4472 5195
G no view         0.031       1.03   206 -> 196     -
account           edit_note          note           close+open us
fresh             0.114 1.48         123 -> 121     -
fresh, reopen     0.062 1.27         122 -> 122     1191 1421 1579 1787
shallow           0.150 1.52         213 -> 206     -
shallow, reopen   0.098 1.35         217 -> 215     3365 3810 4500 5121
first edit after reopen, fresh:   1548 1792 2010 2179
first edit after reopen, shallow: 3682 4278 5075 5595
T1 (release): never closed 667 us, reopened 609 us, ratio 0.91
tick: 6 rows (N = 1), 120 (N = 20) decoded per tick, early and late
```

Against the target, this run: C 0.015 <= 0.2, 1.00 <= 1.06, Note read
1.01 <= 1.1; H 0.084, 1.03, 1.01: both met. Reopen at N = 1200: C 1687
(2568 before), H 4472 (3491 before, 1.28x), both within S4's 2x. The
Loro split repeats round 1's figures (session edit 0.292 -> 0.001
µs/ks, lines 0.090 -> 0.000).
