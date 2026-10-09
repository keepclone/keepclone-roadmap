# Result: T053

Branch `test/T053-what-a-typed-character-costs`, rebased onto
`d2f62a40` without conflicts, tip `4ce851e0` (review round 1 amended
in).

Run under a lead. The lead's brief took over: the branch and its base,
the commit (made here, with its permission), the status changes and
`roady task review`, filing any follow-up, and the store's commit.

## Commit

```text
test(sync): say what a typed character costs the account, and when a note outgrows a row

The measurement priced a character only in the stored form, on 200
characters. It now prices it in the four places it is paid for, by
four ways of typing, takes a day through a device and the fake
server, and types a day, a month and ninety days outright, because a
list's cost per character grows with the note.

Ninety days of 2,000 characters a day keep a journal's checkpoint at
51% of the server's row limit and a list's at 94%; neither follow-up
bar is met. sync.md carries the figures and the verdict.

Closes T053
```

## Summary

A measurement and a page; no product code changed. The figures:

```yaml
one character (2,000 through a device; 20,000 alone), document bytes:
  in sequence:        stored 2.22/2.18  state 1.03/1.01  checkpoint 2.31/2.22
  scattered:          stored 7.14/7.53  state 3.26/3.38  checkpoint 7.21/7.54
  a word, scattered:  stored 3.78/3.76  state 1.99/1.95  checkpoint 3.86/3.81
  typed, deleted:     stored 1.59/1.56  state 0.03/0.00  checkpoint 1.82/1.62
  sealed checkpoint:  3.07, 9.90, 5.46, 2.56 content_json characters
  deltas:             every delta row 941 characters (the padding floor),
                      27 a keystroke at 7/s; 21.6-24.5 a character measured
                      on the day, 42.3 typed then deleted
history share of the stored form: 45-55% for kept text, 86-98% typed
  then deleted; per-change overhead 1.1-2.1 B a change, 14-21% of the
  history; about 0 for scattered single characters
profile, 2,000 characters a day, sealed checkpoint / held at most /
uploaded at most (content_json characters):
  journal: day 7,085 / 28,340 / 116,241; month 180,483 / 721,932 /
           3,408,113; 90 days 535,469 (51%) / 2,141,876 / 10,214,595
  list:    day 11,864 / 47,456 / 121,020; month 317,016 / 1,268,064 /
           3,544,646; 90 days 983,299 (94%) / 3,933,196 / 10,662,425
  measured day: uploaded 88,630 (83,169 second run) and 90,933; held
           19,037 (22,806) and 32,197
after 90 days: stored 391,924 B (journal), 714,797 B (list), 25,715
  changes each
row limit reached after: journal 550,908 characters (275 days), list
  202,843 (101 days), scattered 102,097 (51 days, an upper bound),
  typed then deleted never
```

Verdict: bar A not met (list 94% at ninety days), bar B not met (3.9
million characters at most). Nothing filed by the executor; the lead
filed the near miss below as B224 (no milestone, v2.1 proposed).

## Acceptance Criteria

- **Cost of one character in four places, four patterns.** The arm's
  two pattern tables (`T053-run-c` output, quoted on the page under
  "One character, in four places"). On `b2bd3f89` the arm prints only
  the two 200-character lines: `type_through_a_device` does not exist
  there (`git show b2bd3f89:…/editor_write_cost.rs | grep -c` → 0).
- **History share and per-change overhead.** Columns `history`,
  `B/chng`, `of hist` in both tables; on the page under "What the
  history is made of".
- **Day, month, ninety days; held, uploaded, characters to the limit.**
  The arm's "one day", "the profile typed alone" and "characters typed
  before the checkpoint reaches the row limit" blocks; on the page under
  "A day, a month, ninety days" and the row-limit list.
- **Findings and verdict in `core/doc/architecture/sync.md`; follow-up
  filed if the bars call for one.** New section "Ninety days of typing
  keep a note under the row limit, and a list only just", after the
  horizon section, with a `trap:` block; `cairn context
  core/crates/keepclone-sync/src/pass.rs` now lists it (absent on the
  base: `git show b2bd3f89:core/doc/architecture/sync.md | grep -c
  "Ninety days of typing"` → 0, tip → 1). Neither bar is met, so
  nothing is filed; the page says so.
- **`cargo test` clean; the arm runs with its toolbox command.**
  `cargo test --no-fail-fast` after the rebase: 1777 passed, 0 failed,
  58 ignored, 101 suites. The toolbox command
  `cargo test --release -p keepclone-sync --test editor_write_cost --
  --ignored --nocapture --test-threads=1`: 5 passed, four full runs
  (377 s and 323 s under load, 199 s alone, 192 s after the rebase).

## Changes

- `core/crates/keepclone-sync/tests/editor_write_cost.rs`: the arm
  `what_a_typed_character_adds_to_the_stored_note` keeps its two lines
  and adds the row limit in document bytes, the four patterns through a
  device (2,000) and alone (20,000), the per-change overhead, the day on
  the fake server, the profile typed alone for 1, 30 and 90 days, and
  the characters to the row limit. Still `#[ignore]`d, asserts nothing.
- `core/doc/architecture/sync.md`: the new section, its tables, the
  bounds and the verdict.
- `doc/toolbox.md`: the `editor_write_cost` row says what the arm now
  prints, its run time, that its byte figures do not depend on load,
  and when the character's cost is due again.

## Tests

- `cd core && cargo fmt --check`: clean.
- `cd core && cargo clippy --all-targets -- -D warnings`: clean.
- `cd core && cargo test --no-fail-fast`: 1777 passed, 0 failed, after
  the rebase onto `d2f62a40`.
- The toolbox command, four times, the last after the rebase: all 5
  arms pass, with the same figures; the second run's figures match the
  first except the journal's device day (peer id).
- `cairn arch check` from the slot's root: no findings.

## Documentation

Updated: `sync.md` (new section), the toolbox row. Left alone on
purpose: `state-size.md` and ADR-0039 (D9 measures a checkpoint with no
history and stays true), `storage.md` (linked, not changed),
`keystroke_over_a_session.rs` (`T085`'s).

## Follow-up

Filed by the lead on 2026-10-10 as B224 ("A list edited every day stops
reaching the other devices after about three months, for good"), with no
milestone, proposing v2.1 and a design-sparring round first.

No bar was met, so nothing was filed. What the bars leave open, for the
lead to weigh:

```yaml
finding: a list typed at 2,000 characters a day reaches the row limit
         after about 101 days; the journal after about 275. Its rows
         are then refused content_too_large for good and the note stops
         reaching other devices
history share of the list's checkpoint at 90 days: 48% (under half)
lever, by the plan's row 10: copying a note grown large (ADR-0039,
         "Cost accepted"; not built), not compaction. The state alone
         reaches the limit at about 373,000 characters
context: Google Keep stops a note at about 20,000 characters; the
         Keep-like heavy note is "typed then deleted", which never
         reaches the limit
```

Numbers for neighbours: `T085` and `U017` — after ninety days of the
profile a note stores 392 KB (journal) or 715 KB (list), 25,715 changes.

## Noticed

- A delta row is 941 characters whatever is typed; at a pass every five
  seconds of typing, uploads are set by the padding floor (ADR-0041),
  not by the text. Not a bar, recorded on the page.
