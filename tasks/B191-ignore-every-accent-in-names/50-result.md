# B191 — result

## Commit

Committed on `fix/B191-fold-every-accent-the-old-client-folded`
(lead's permission), tip `743cc8b372e38c2d76aa4f747bf62e928bd7b811`,
one commit on 79e74218:

```text
fix(labels): sort and search names ignoring every accent the old client ignored

The fold behind the title order, the label order, a card's label
strip and the label search covered only Latin-1 and Latin Extended-A.
The old client's table also folded Vietnamese letters, accents typed as
marks of their own, ligatures, circled and full-width letters and a
no-break space, so "Hội An" filed after "Hz" and "#ha noi" did not
find "Hà Nội". The table is widened by hand from the Unicode names,
held letter by letter to the old client's answer; its three slips are
not followed. The sameness fold is untouched.

Closes B191
```

Steps the lead took over: `roady task start`, `roady task review`
(no roady status command run here), and the commit.

## Summary

`fold_name` in `name_order.rs` now drops U+0300–U+036F after
lower-casing, reads U+00A0 as a space, and `base_of` covers the old
client's whole lower-case table: Latin Extended-B, the IPA letters it
named, Latin Extended Additional, Extended-C and -D, ⓐ–ⓩ, ａ–ｚ and the
`f` ligatures. The slips (V2) are left out, the core's own extras (V3)
kept. No caller, signature, tie-break, dependency, message or stored
value changed. Where to look: the table in `name_order.rs`, and the
reference it is held to in `tests/support/old_client_fold.rs`.

## Acceptance Criteria

```yaml
AC1 "Hà Nội"/"ha noi", é/e+U+0301, ﬁle/file, ＡＢＣ/abc, ⓐ/a, nbsp/space:
  test: application_account a_search_ignores_what_the_old_client_ignored
    queries ha noi, café rio (precomposed), file, abc, "x y", qr find
    Hà Nội, Cafe+U+0301 Rio, ﬁle, ＡＢＣ, x+U+00A0+y, ⓠⓡ
  base: fails, left [[], [], [], [], [], []]
  é/e+U+0301 also: application a_cards_labels_put_a_name_typed_with_a_
    separate_accent_by_its_twin (base: [Café, Cafes, Cafe◌́])
AC2 every letter of the old lower-case table folds to its old base:
  tests: every_small_letter_the_old_client_folded_answers_to_its_base,
    every_capital_the_old_client_folded_answers_to_its_small_letters_base
    (one label per base, letters between bars, found by the base
    repeated once per letter only when each folds to exactly it)
  reference: tests/support/old_client_fold.rs, 420 small letters and 407
    capitals; a scratch script checked it against diacritic 0.1.6's map
    through the old client's fold: none missing, extra or misfiled
  base: fails; small groups fail for every base but oe, ss, th; capital
    groups for every base
AC3 the core's existing bases kept (Zürich, Straße, Ærø, Łódź, ſ, ð, ĸ,
    ŋ, ĳ):
  test: the_letters_the_core_folded_before_keep_their_base (Ærø, Łódź,
    ſ, ð, ĸ, ŋ, ĳ); Zürich and Straße by the existing
    a_search_ignores_case_accents_and_the_sharp_s,
    a_sharp_s_typed_finds_the_name_spelled_with_ss and READING_ORDER,
    all green
  slips: a_character_of_another_script_is_not_filed_under_a_latin_letter
    (ԉ, ߀ found by themselves, not by n or o)
  both pass on the base too, by design: they guard what must not move;
    mutation 4 shows they can fail
AC4 title order, label order, label strip, LabelsMatching follow, each
    through its command:
  title order: application the_title_sort_files_a_vietnamese_title_
    among_its_letters (ViewSort::Title): Hồ Chí Minh, Hoa, Hz;
    base: Hoa, Hz, Hồ Chí Minh
  label order: application_account the_label_list_files_a_vietnamese_
    name_among_its_letters (Command::Labels): Hoang, Hội An, Hz;
    base: Hoang, Hz, Hội An
  label strip: a_cards_labels_put_a_name_typed_with_a_separate_accent_
    by_its_twin (cards): Cafe◌́, Café, Cafes; base: Café, Cafes, Cafe◌́
  LabelsMatching: AC1 and AC2's tests
AC5 sameness unchanged: "Ha Noi" beside "Hà Nội":
  test: a_name_that_differs_only_by_its_accents_is_a_label_of_its_own
  diff: keepclone-document untouched (git diff --stat 79e74218 HEAD
    lists only the five files under Changes)
  mutation 5 shows the test fails when the sameness fold strips accents
AC6 docs say what the fold covers:
  name_order.rs module doc and base_of's split docs;
  core/doc/architecture/application-api.md, "The fold the title order
  and the label strip share"
AC7 gates:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 2020 passed, 0 failed, 63 ignored
    (base 79e74218: 2011 passed, 0 failed, 63 ignored; +9 new tests)
  cairn arch check: no findings
```

Mutations, each on the committed tip, run with
`cargo test -p keepclone-core --test <file> --no-fail-fast`, then
undone with `git restore` (empty `git diff --stat` after each):

```yaml
M1 name_order.rs back to 79e74218:
  account: 4 fail — a_search_ignores_what_the_old_client_ignored,
    the_label_list_files_a_vietnamese_name_among_its_letters, both
    per-letter tests
  application (same tests, before the change): 2 fail — the title
    order and the label strip
M2 drop only U+0300, not U+0300–036F:
  account: a_search_ignores_what_the_old_client_ignored (Cafe◌́ Rio not
    found), every_capital_… (group "i": İ lower-cases to i + U+0307)
  application: a_cards_labels_put_a_name_typed_with_a_separate_accent_
    by_its_twin
M3 ộ mis-keyed to "u":
  account: a_search_ignores_… (Hà Nội not found), both per-letter tests
    name group "o"
M4 U+00A0 arm removed, ð removed, ſ under l, ԉ under n (one run, each
    aimed at a different query):
  account: a_search_ignores_… ("x y" finds nothing),
    the_letters_the_core_folded_before_keep_their_base (|ſ| and |ð|
    not found), a_character_of_another_script_… (|n| finds |ԉ|)
M5 document crate's fold strips à and ộ (outside the boundary,
    temporary):
  account: a_name_that_differs_only_by_its_accents_is_a_label_of_its_own
    — Refused { LabelNameInUse { name: "Ha Noi", … } }
M6 full-width offset one place off:
  account: a_search_ignores_… (ＡＢＣ), both per-letter tests name all
    26 groups a–z
```

## Changes

```yaml
core/crates/keepclone-core/src/application/name_order.rs:
  fold_name drops U+0300–036F; base_of dispatches by block to
  latin_1_and_extended_a (today's table plus U+00A0),
  latin_extended_b_and_ipa, latin_extended_additional,
  alphabet_letter (ⓐ–ⓩ, ａ–ｚ by offset) and latin_elsewhere
  (Phonetic Extensions, ↄ, Extended-C and -D, ligatures); module doc
  says what is covered, the slips, the extras and why no crate
core/crates/keepclone-core/tests/support/old_client_fold.rs (new):
  the old client's fold per letter, small and capital, as test data
core/crates/keepclone-core/tests/application_account.rs:
  7 tests: label order, sameness, search, the two per-letter tests,
  the core's extras, the slips
core/crates/keepclone-core/tests/application.rs:
  2 tests: title order, a card's label strip
core/doc/architecture/application-api.md:
  the fold's coverage
```

## Tests

Gates as in AC7, all run in agent3 on the tip. No file under `mobile/`
changed, so no Flutter check ran (plan: not implied). No crate added,
so no `.so` or wasm measurement. No check by hand or on a device.

## Documentation

Updated: `name_order.rs` module and function docs, `application-api.md`
fold paragraph. Left alone: the trap "A label name is folded by the
document crate, never by `name_order`" (still true); the mobile docs
and Dart comments that say "case, accents and `ß` ignored by the
core's fold" (still true, and nothing under `mobile/` may change);
`frontend/` (read-only).

## Follow-up

None filed. V10 stays as the plan decided: "Café" typed precomposed and
decomposed are two labels to the document crate.

Tip after the rebase onto b7895fdc: 24386b0e (the same change; suites rerun green by the lead).
