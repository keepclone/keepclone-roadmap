# Log — B085

Branch `fix/B085-drop-beside-unranked-note`, cut from main at 818122d7
(F126's trash sweep already on it). Cargo target shared and warm, every
source touched before each build.

## Baseline (818122d7, before the first edit)

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1417 passed, 0 failed, 53 ignored
grep "and for a neighbour nobody has placed yet" notes.rs: one hit
  (rank_of's doc, :1065), as the plan expects before the change
grep "A MoveNote beside a note nobody has placed" application-api.md:
  no hit
```

## Red at the base

The eight tests (names carry `nobody_placed`) against 818122d7's code:
7 failed, and the 8th — a drop between two ranked notes ranks none of
the unranked — passed, which is today's behaviour; its red is its
mutation (M6 below). `ranking_the_notes_nobody_placed_moves_no_other_
note_in_any_view` was red at the base on its placement line, not on the
order line; the order line's red is M3.

## Mutations (each applied alone, the filter run, then restored)

```yaml
M1 rank_of reads an unplaced note as the end (today's reading):
  7 red — every claim but "ranks none on a ranked drop"
M2 Neighbour::ranked_above answers true for Unplaced (previous's rank
   handed on with no upper bound, today's far end):
  1 red — the ranked-previous / unplaced-next test
M3 the run sorted in reverse id order:
  6 red, the every-view test on its order assertion (:1673)
M4 archived notes left out of the run (the view's run):
  1 red — the hidden-note test
M5 the moved note left in the run:
  1 red — the unranked-moved-note test
M6 the run ranked on every move, in the ordinary arm:
  1 red — the ranked-drop test
```

The random-id tests ran 20 times after the fix: 20 x 9 passed.

## Notes

- `rustfmt` wanted a test signature at 80 columns and five statements
  re-wrapped; applied by hand, since the toolbox ships only
  `cargo fmt --check`.
- F126's seam: `sweep_trash` and `trash_window_start` sit above
  `Placing` in the same file and share nothing with it; the move's new
  scan ranks trashed unranked notes, which touches no trash stamp. A
  trashed note gets no conflict copy if another device purged it
  (ADR-0013: a note in this device's trash gets none), so ranking one
  cannot resurrect it.
- The pre-commit hook printed ten `cairn arch check` notices
  ("may_depend_on ... no import goes through any of its via") on
  slices this change does not touch; they predate the branch.

## Done gate

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1425 passed, 0 failed, 53 ignored (+8)
nobody_placed filter: 9 passed
porcelain over bindings, mobile, keepclone-document, application/: empty
grep rank_of's old sentence: nothing; grep the API paragraph: one line
```

Branch tip: 7ba1c850 (on 77a40c39, on 818122d7).

## Review round 1 (on 7ba1c850)

Fresh read-only reviewer, detached worktree, shared warm target, every
source touched before each build. Mutations and probes reverted with
`git checkout --`; the worktree is clean.

### Gate, repeated

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1425 passed, 0 failed, 53 ignored
nobody_placed filter, 20 runs: 20 x 9 passed
git diff --stat 818122d7..7ba1c850 -- core/bindings mobile
  core/crates/keepclone-document core/crates/keepclone-core/src/application
  account/fork.rs: empty
B077/B078 tests: no line removed from tests/application.rs
create_note, rank_above_every_note, manual_order, spread_tie,
  write_rank: untouched
lines over 80 columns in the diff: none
"now" / "used to" / "no longer" in the diff: none (one "now" in the
  first commit's body, which is a commit message)
```

### Dispatch (P = previous, N = next; E end, U unranked, R ranked)

```yaml
E,E: write_rank_between(None, None) -> "n". As before; not B085's
     case (the result's Follow-up names it)
E,U: place_among_unplaced, slot before N. Lands first in the section;
     an archived U with a smaller id stands before it once back (V3)
E,R: rank below N. As before; a section led by R shows no U
U,E: place, slot after P; below every rank, so last among the U and
     before every R in a view that shows both. Tested (pinned)
U,U: place, slot after P. Tested. A hidden U between P and N in id
     order follows the moved note: still between in the view
U,R: place, slot after P; the run is below every rank, N included,
     hidden lower ranks too. Right, but untested; a mutation sending
     it to write_rank_between(None, N) would also land it visibly
     right (without ranking the run), so no claim is lost
R,E: ranked_above(End) = true -> rank_between(P, None). As before
R,U: !ranked_above -> move_after(P) (B077). Tested; stale-view case
R,R ascending: ordinary; not ascending: move_after. As before
moved itself U: left out of the run and inserted at the slot on the U
     paths (tested); on R,R / R,E / E,R it takes one rank and the
     run stays unranked (right: those drops are not beside a U)
```

The guard `!upper.ranked_above(lower)` is the old `lower >= upper`
plus Unplaced as "does not ascend"; End still ascends. The run is
every note in `checked.notes()` but the moved one without a text rank
(archived and trashed included), sorted by id; the lowest rank is the
min over the others; `spread(None, lowest, n)` is ascending and
strictly below `lowest`. In Notes, Archive and a label view the run
keeps its id order and stays ahead of every ranked note, so on the
manual axis nothing but the moved note changes place. Everything runs
inside the one `checked_write` closure (read by code; see M11).

### Mutations (each alone, application + application_checked run)

| # | Mutation | Red |
|---|---|---|
| M1 | rank_of reads Unplaced as End | 7 nobody_placed tests (as logged) |
| M2 | ranked_above(Unplaced) = true | a_drop_after_a_ranked_note_before_one_nobody_placed_lands_after_it |
| M3 | run in reverse id order | 6 (as logged) |
| M4 | archived U left out of the run | a_hidden_note_nobody_placed_keeps_its_place_between_its_neighbours |
| M5 | moved note left in the run | a_note_nobody_placed_dropped_among_others_lands_where_it_was_dropped |
| M6 | run ranked on every move | a_drop_between_ranked_notes_ranks_none_nobody_placed |
| M7 | run ranked above the lowest (`spread(lowest, None, n)`) | 6: between, before-first, after-last, hidden, unranked-moved, every-view |
| M8 | moved placed before `previous` (slot = found) | 5: between, after-last, hidden, unranked-moved, every-view |
| M9 | run of one (only the moved note ranked below lowest) | 5: before-first, between, hidden, unranked-moved, every-view |
| M10 | trashed U left out of the run | **nothing** (100 + 8 green) |
| M11 | probe in one checked_write, placement in a second | **nothing** (keepclone-core, 667 green) |

M11 is structural: the harness applies a parked page only when a call
is polled, never between two transactions of one command, so no test
here can see the split; B078's probe has the same exposure. The code
does hold the run's read and writes in the move's one closure.

### Probes (throwaway tests, reverted)

```yaml
last edited sort (clock advanced between notes and the drop):
  every ranked note of the run jumps to the top of Notes, sorted
  LastEdited newest first; before [moved, high, low, u, u, u], after
  [u, u, u and moved first, then high, low]. Red on "others keep their
  order"
lowest rank "" (a foreign rank): Done, but the run is spread g/n/u
  across the ranked notes: a U that stood before `low` now stands
  after it. At the base the same drop minted "n" for the moved note
  alone and moved nothing else
lowest rank "B" on an archived note elsewhere: Refused Internal
  ("next \"B\": a rank is written in 'a' to 'z' alone"); at the base
  the same drop answered Done
open U in an editor (V5): the drop answers Done; Undo on that note
  answers Edited { changed: true, can_undo: false, can_redo: true }
  and the note leaves the run for the front of the list (it is
  unranked again and leads)
```

### Defects

1. **The run moves in the Last edited sort**
   (`notes.rs:1105` `write_rank` → `stamp_commits_at(now)`; claims at
   `notes.rs:730`, `:953`, `application-api.md:179-180`). A rank
   write is a Loro change stamped now, and `updated_at` is the newest
   change's stamp (D8), so every note of the run, archived and
   trashed included, reads as edited at the drop. Scenario: sort
   Notes by last edited; drop a note between two unranked notes; every
   unranked note in the account jumps to the top, and each card's
   "edited" time says now. The Goal ("no other note changes place
   against another in any view") and the three sentences claiming it
   are false for that sort; the tests look at the manual sort only.
   B077's twins have the same property on a smaller scale (Findings).
2. **"Archived and trashed included" is half tested**
   (`place_among_unplaced`'s run; M10 survives). No test holds a
   trashed unranked note, so leaving trashed notes out, which would
   let a restored one come back ahead of the run, goes green.
3. **B085 widens what a foreign lowest rank breaks**
   (`notes.rs:970`). The plan's boundary says a move beside such a
   rank "keeps answering as today"; the run reads the account's
   lowest rank, so a foreign rank on any note, hidden ones included,
   changes the drop beside an unranked note: Internal instead of Done
   for a rank outside the alphabet or ending in `a`, and for `""` the
   run is scattered among the ranked notes (every other note can
   move). The result's Follow-up understates `""` ("ranking the run
   above a note the view sorts first"). B188's to fix; its record
   should carry this.

### Doc nits

- `notes.rs:738-740`: the moved-into sentence was not re-wrapped
  ("... a twin / or one nobody placed, is ranked in its session /
  inside the closure;"): a 47-column line mid-paragraph.
- `application-api.md:169-170`: "comes only from a record this build
  did not write" leaves out the other source the description names:
  `create_note` / a conflict copy minted beside a foreign lowest rank
  is this build's record and carries no rank.
- The docs name V5's session write but not its consequence (probe
  above): the open note gains an undo step its editor did not take,
  and undoing it sends that card to the front. V5 accepted this as
  B077 did for twins; stated here so it is a known cost, not a find.

### Verdict

`accept after fixes`, smallest first:

1. Re-wrap `notes.rs:738-740`; widen the API page's "comes only from"
   sentence (doc nits).
2. Put a trashed unranked note in
   `a_hidden_note_nobody_placed_keeps_its_place_between_its_neighbours`
   (or a sibling): trashed between two neighbours, restored after the
   drop, standing between them. M10 must go red.
3. Defect 1, a decision for the lead (a rank write is an edit today,
   for every move):
   - A (default): scope the three claims to the manual order and name
     the cost on the API page (every ranked note reads as edited at
     the drop; the Last edited sort brings the run to the top); file
     the question of whether a rank write should advance `updated_at`
     as its own task, B077's twins and every ordinary move included.
   - B: write the run's ranks at each note's own `updated_at` stamp so
     no view moves; a new rule about stamps, wider than B085, and the
     session path shares one stamp for the whole editor.
   Recommendation A: B needs its own decision (D8), and whether Keep
   counts a reorder as an edit is not established here.
4. Defect 3: no code; correct the result's Follow-up line on `""` and
   add the widening to B188.

### Findings to file

- A rank write advances `updated_at` (D8): every MoveNote, B077's
  twins and B085's run read as edits in the Last edited sort and in
  the edited time a note shows. Decide whether a placement is an
  edit.
- MoveNote's one-transaction claim (ADR-0038 r8) has no test that can
  fail: `application_checked.rs` lands a parked page only before or
  after a command, so splitting the probe from the placement (M11)
  stays green. B078's and B085's claims both rest on reading the code.

## Round 2 (on fa80cfa2)

The lead's decision on defect 1 is option A: the stamp rule stays; the
claims are scoped to the manual order and the cost is named on the API
page. Whether a placement is an edit is the lead's to file.

```yaml
doc nits:
  move_note's transaction paragraph re-wrapped (with B078's short
    line after it); the API page names both sources of an unranked
    note: a record this build did not write, and a note or conflict
    copy minted beside a lowest rank it cannot mint below
defect 1 (option A):
  move_note's doc, place_among_unplaced's doc and the API paragraph
    say "in the manual order"; the API page adds that a placement
    counts as an edit, for the run as for re-ranked twins, and brings
    every note ranked to the top of the Last edited sort
defect 2:
  the hidden-note test holds four unranked notes: an archived and a
  trashed one between the two neighbours by id, unarchived and
  restored after the drop, both standing between them. M10 (a note
  carrying a trash stamp skipped in unplaced_run) turns it red
  (application.rs:1712); restored
defect 3:
  no code; 50-result.md's Follow-up says what a foreign lowest rank
  now does to a drop beside an unranked note, and that B188 carries it
```

Rebased onto 4f4693cf by rebuilding the two commits there
(cherry-pick, the fixes folded in with `cherry-pick -n` and
`--amend`): cbad7420 (fix, code and tests) and fa80cfa2 (doc, the only
`Closes B085`). The branch was pointed at the new tip; the temporary
commits are left unreferenced.

```yaml
every Rust source touched before each build
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1425 passed, 0 failed, 53 ignored
nobody_placed filter, 20 runs: 20 x 9 passed
git diff 4f4693cf..HEAD over bindings, mobile, keepclone-document,
  application/: empty
```

Branch tip: fa80cfa2 (on cbad7420, on 4f4693cf).

## Review round 2 (on fa80cfa2)

Same reviewer, detached worktree at fa80cfa2, main-checkout target,
every Rust source touched before each build; read
`git diff 7ba1c850..fa80cfa2 -- core`.

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1425 passed, 0 failed, 53 ignored
nobody_placed filter, 20 runs: 20 x 9 passed
git diff --stat 4f4693cf..fa80cfa2 over bindings, mobile,
  keepclone-document, application/: empty
M10 (a trashed unranked note skipped in unplaced_run):
  a_hidden_note_nobody_placed_keeps_its_place_between_its_neighbours
  red, nothing else; restored, worktree clean
```

Truth of the option-A text:

- `move_note`'s doc (notes.rs:730-735), `place_among_unplaced`'s doc
  and the API paragraph scope "keeps its place" to the manual order:
  true (a `""` lowest rank aside, which the result's Follow-up and
  B188 carry). The stamp rule is untouched: no code change in `write_rank`.
- The cost sentences are true: a rank write stamps the change now, so
  every ranked note reads as edited at the drop. "brings every note
  ranked to the top" holds for the newest-first direction only; with
  oldest first it is the bottom. Nit, not blocking.
- The sources sentence is true: `rank_above_every_note` answers
  `None` on a lowest rank `rank_between` refuses.
- No narration words. The result's Follow-up now states the foreign
  lowest rank truthfully.

Defect:

- **Two API page lines are over 80 columns**, both new in this round:
  `application-api.md:172` (111 columns, "order stands it before
  every ranked note, by id. It is no bound: minting against nothing
  lands the moved note") and `:186` (110, "note ranked to the top, and
  each reads as edited at the drop. A ranked previous before an
  unplaced next does"). The paragraph was edited without re-wrapping.
  Nothing in the gate checks the markdown width.

Verdict: `accept after fixes`: re-wrap the paragraph at
`application-api.md:168-188` to 80 columns (optionally "to the top of
the newest-first Last edited sort"). Doc-only; no re-review of the
code is needed.

Accepted by the lead after re-wrapping application-api.md:168-188 to 80 columns and saying "its newest end" for the Last edited sort (the reviewer nit); amended into the doc commit; the tip at accept is the sha `roady task accept` records.
