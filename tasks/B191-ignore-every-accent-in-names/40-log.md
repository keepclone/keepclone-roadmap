- 2026-10-18 lead: prepared under a lead; ready, no signal. Waits for a core slot (agent2 holds B235, agent3 holds T106).
- 2026-10-18 lead: executor starts in agent3 from 79e74218.

## Execution

Branch `fix/B191-fold-every-accent-the-old-client-folded`, cut from
79e74218 (main) in agent3. The lead took over `roady task start` and
`roady task review`; no roady status command was run here.

Assumptions in `30-plan.md`, checked against 79e74218:

```yaml
callers are the four sites:  held. grep for fold_name|compare_names|
  name_contains in core/crates: labels.rs:56, labels.rs:317,
  application.rs:962, views.rs:376, and name_order.rs itself
name_order.rs has no test module:  held (no cfg(test) in it)
no test asserts a character outside today's table:  held. grep -P for
  U+0180 and above in keepclone-core/tests finds only dashes and an
  ellipsis in comments and a "…" in a preview test
diacritic 0.1.6 in the pub cache is the pinned one:  held.
  ~/.pub-cache/hosted-hashes/pub.dev/diacritic-0.1.6.sha256 is
  12981945…147876, the sha256 at frontend/pubspec.lock:272
Cargo.lock has no unicode-normalization:  held (only unicode-ident and
  unicode-xid)
```

How the table was written (V9). A scratch script read diacritic's
`replacement_map.dart` only for which code points to cover, emulated
the old client's fold on each (lower-case, `ß` -> `ss`, drop
U+0300-036F, the map), and derived each small letter's base from its
Unicode character name (Python's `unicodedata`). For all 420 non-ASCII
small letters and the no-break space the name and the old client
agree; the only
disagreements are six capitals whose names the parser read as "D WITH
SMALL LETTER Z" and the like, and the core never looks a capital up —
it lower-cases first. The Latin-1 and Extended-A arms the names give
are exactly today's table, less V3's extras and `ſ`, so that function
only gains U+00A0.

The test's reference lists are the old client's fold of each
character, grouped by result: the claim is parity with the old client,
so the reference is the old client's answer and the table is checked
against it, not against itself. The same script checked the lists in
`tests/support/old_client_fold.rs` against diacritic's map: 420 small
letters and 407 capitals, none missing, none extra, none with another
base.

Where the plan's claims changed, and why:

```yaml
"LabelsMatching with 'cafe' finds 'Cafe' + U+0301":
  that passes on the base too ("café" contains "cafe"), so it
  could not fail. Replaced by: a precomposed "café rio" finds the label
  typed "Cafe" + U+0301 + " Rio", which fails on the base
"'Hà Nội' files among the h's" (label order and title order):
  ộ only matters after "ha n", so no natural neighbour shows it. The
  order tests use "Hội An" (labels: Hoang, Hội An, Hz) and
  "Hồ Chí Minh" (titles: Hồ Chí Minh, Hoa, Hz); on the base both file
  after "Hz". "Hà Nội" is still the search test's and the sameness
  test's name
the per-letter claim:
  first written as one label per letter (420 creates); that test alone
  took 12.4 s, since each create rewrites the labels record. Now one
  label per base, its letters between bars ("|à|á|…|"), found by
  "|a|a|…|" only when every letter folds to exactly "a"; the account
  test binary went from 17.7 s to 3.1 s. A failure names the base
  group, not the letter
```

Every mutation in the result was made on the committed tip, run, and
undone with `git restore`; `git diff --stat` was empty after each
undo.

Branch tip: 743cc8b372e38c2d76aa4f747bf62e928bd7b811, one commit on
79e74218. No signal for the lead.
