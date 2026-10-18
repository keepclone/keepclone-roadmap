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

## Review

2026-10-18, reviewer, on tip 743cc8b3 (base 79e74218), in agent3.
Exit: **accept**. No findings, no signal.

```yaml
gates on the tip:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test: every binary ok, 0 failed
  cairn arch check: exit 0
mutations run (each undone with git restore; git status empty after):
  M1 name_order.rs at 79e74218:
    account: search, label list order, both per-letter tests red
    application: title order, label strip red
  M2 marks U+0300 only: account search, capitals test (İ) red;
    application label strip red
  M3 ộ under u: account search and both per-letter tests red;
    application green
  M4 no U+00A0 arm, ð removed, ſ under l, ԉ under n: search ("x y"),
    the_letters_the_core_folded_before_keep_their_base (ſ, ð),
    a_character_of_another_script_… (|n| finds |ԉ|) red
  M6 full-width offset one off: search and both per-letter tests red
  own: ḿ (no test names it) moved from m to n: only the two
    per-letter tests red, both naming group "m"
own sample through LabelsMatching (a probe test, removed): 27 items,
  each expected value taken from diacritic 0.1.6 emulated in Python:
  ầ ộ ữ ặ Ở, o+U+031B+U+0323, e+U+0302+U+0301, a+U+036F, a+U+1DC0
  (kept, outside the block), ﬃ ﬂ ǉ ꜳ ⓩ Ⓜ ｚ Ｍ, ０ (kept, V6),
  x+U+00A0+y, ẞ ɛ ² İ ǅ; slips ſ -> s, ԉ and ߀ kept and not found
  by l, n, o. Green on the tip; red on 79e74218 (M1 run)
fixture against the reference (Python, read-only over both files):
  old_client_fold.rs vs diacritic 0.1.6 through the old client's fold:
  small 420/420, capitals 407/407; none missing, extra or with
  another base
boundaries:
  git diff --stat 79e74218 HEAD: the five files of 50-result.md only;
  keepclone-document, callers, Cargo files, messages, bindings and
  mobile/ untouched; compare_names, name_contains, fold_name keep
  their signatures and the tie-break; nothing stored
```

On V9 and the fixture: the fixture is not independent of diacritic,
and it should not be. AC2 asks for the base the old client gave each
letter, so the reference has to be the old client's answer; written
from the Unicode names it would test the table against its own
source. It takes from diacritic only what V9 allows, the code points
to cover, and holds bases that the Unicode names also give: a crude
parse of the names agrees on 414 of 420 small letters, and the six
others are sharp s, thorn, alpha, barred o, half h and Visigothic z,
whose names give the same base. No diacritic source text is carried:
not its escapes, its order, its capital bases or its slips. V9 holds.

The three changed claims still prove the plan's: the "café rio"
query fails on the base where "cafe" could not; "Hội An" and
"Hồ Chí Minh" put the Vietnamese letter where it decides the order,
and both tests fail on the base; one label per base with letters
between bars only matches when every letter folds to exactly the
base, since no letter folds to or drops a bar, so the claim holds
per letter and a failure names the group.
- 2026-10-18 lead: review round 1 at 743cc8b3, exit accept, 0 findings, reviewer ran its own probes. Rebased without conflict onto a5250431 and again onto b7895fdc (mobile and backend changes only): tip 24386b0e; cargo fmt, clippy and cargo test --no-fail-fast (2020 passed, 0 failed, 63 ignored) rerun by the lead in agent3 at both tips.
