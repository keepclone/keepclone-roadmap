# B191 — plan

## Open to veto

Prepared under a lead with no maintainer in the session; each row is a
default taken, not a question put.

| # | Default | Why | The other choice |
| --- | --- | --- | --- |
| V1 | Widen `base_of`'s hand table; add no crate | NFD covers only decomposable accents; the ligatures, ⓐ and ａ need NFKD, which folds far more than the old client (², ½, ㎏); ø ł æ ß need the table anyway; `name_order.rs` already chose a written-out table | `unicode-normalization` NFD + the table; a crate and its tables in the `.so` and wasm builds |
| V2 | Follow the old client's lower-case table, minus its slips: ſ stays `s` (it sits in diacritic's `l` list), Cyrillic ԉ (U+0509) and NKo digit zero (U+07C0) are not mapped | the slips are bugs in a third-party table, not something a person relied on; mapping a Cyrillic letter to `n` would file it among Latin names | copy the table exactly, slips included |
| V3 | Keep the folds the core has and the old client lacked: ð→d, ĸ→k, ŋ→n, ĳ→ij | they are right, and dropping one moves an order that is correct today | drop them for strict parity |
| V4 | Drop only the combining marks U+0300–U+036F, as the old client did | that block is every mark Latin and Vietnamese use; parity is the goal | also drop U+1AB0–1AFF, U+1DC0–1DFF, U+20D0–20FF, U+FE20–FE2F |
| V5 | A no-break space (U+00A0) folds to a space | the old client did (`replacement_map.dart:58`); a pasted name then answers a typed one | leave it, since it is not an accent |
| V6 | Full-width letters only (ａ–ｚ), not full-width digits or punctuation | the old client mapped letters only | fold ０–９ too |
| V7 | The tie-break in `compare_names` is unchanged | a decomposed and a precomposed name still differ as lower-cased originals, so the order stays total and the same each time | normalise the originals before the tie-break |
| V8 | The table stays in `name_order.rs`, split by Unicode block into a few table functions if one grows past reading | one file for one fold; no slice-registry edit | a sibling module file, with a line in `core/doc/slices/application/application.md` |
| V9 | The table is written from the Unicode character names (each name says its base letter); diacritic's list says only which code points to cover | no third-party source is copied into the core | copy diacritic's entries, with its BSD notice |
| V10 | Not filed: "Café" typed precomposed and decomposed stay two labels that look alike, because the document crate's sameness fold keeps accents and does not normalise | sameness is `B076`'s rule and outside this task; a decomposed name arrives only by paste or import on Android | file it with `--milestone none` |

## Analysis

```yaml
the fold today (488d77c4):
  core/crates/keepclone-core/src/application/name_order.rs
    fold_name :52   chars().flat_map(char::to_lowercase), then base_of
    base_of   :68   a match over Latin-1 Supplement and Latin Extended-A;
                    ß -> ss, æ -> ae, œ -> oe, þ -> th, ĳ -> ij
    compare_names :33  fold, then lower-cased originals
    name_contains :43  fold contains fold
  no #[cfg(test)] module; the fold is tested through the commands
callers, none edited:
  labels.rs:56    LabelsMatching       name_contains
  labels.rs:317   Labels' order        compare_names
  application.rs:962  a card's label strip  compare_names
  views.rs:376    the Title order's key fold_name, computed at read
the old client (frontend/, read-only):
  frontend/lib/core/util/name_order.dart:80-81
    removeDiacritics(name.toLowerCase().replaceAll('ß', 'ss'))
  ~/.pub-cache/hosted/pub.dev/diacritic-0.1.6/lib/src/replacement_map.dart
    :27-54   per UTF-16 unit: U+0300-036F dropped (:32), then a
             one-unit or a multi-unit replacement, else kept
    :58      U+00A0 -> ' '
    :59-121  the upper-case half; it never applies directly, since the
             input is lower-cased first
    :122-190 the lower-case half: the effective table
    slips    :155 ſ in the "l" list; :159 U+0509; :163 U+07C0;
             :174 ß in the "s" list (pre-empted by name_order.dart's ss)
existing tests that pin today's fold:
  tests/application.rs:589-626   READING_ORDER, the card's label strip
  tests/application_account.rs:949-1002  LabelsMatching
docs that state the fold's coverage:
  name_order.rs module doc :25-27 and base_of's doc :66-67
  core/doc/architecture/application-api.md:546-552 ("a hand table of
    the Latin-1 Supplement and Latin Extended-A")
```

**Google Keep** orders labels alphabetically through the device's
collator. Under a Unicode collator, "é" and "e" + ◌́ compare equal and
ộ files with the o's. This app's fold is its stand-in for that collator,
and its reference is the old client (`name_order.rs` module doc).

**Nothing is stored.** The title order's key is computed at read, so
widening the fold needs no migration and moves every order at once.

## Implementation Strategy

1. Drop U+0300–U+036F in `fold_name`, after lower-casing. This alone
   makes a decomposed "é" fold like a precomposed one, and decomposed
   Vietnamese with it.
2. Map U+00A0 to a space.
3. Widen `base_of` to the old client's lower-case table: Latin Extended-B,
   -C, -D, Latin Extended Additional, the IPA letters it lists, ⓐ–ⓩ,
   ａ–ｚ, ﬀ ﬁ ﬂ ﬃ ﬄ and the digraphs (ǆ, ǉ, ǌ, ꜳ, ...). ⓐ–ⓩ and ａ–ｚ are
   contiguous, so an offset from the block's start may stand in for 52
   arms.
4. Leave V2's slips out and keep V3's extras.
5. Fix the three docs that say the fold covers Latin-1 and Extended-A.

Rejected:

- `unicode-normalization` (V1).
- Reusing the document crate's fold or adding normalisation to it: it
  decides sameness (trap "A label name is folded by the document crate,
  never by `name_order`").
- Storing a folded title: nothing needs it, and it would need a
  migration whenever the table moves.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/name_order.rs:
  fold_name drops the marks and maps U+00A0; base_of's table widened;
  the module doc and base_of's doc say what is covered and why the
  slips are left out
core/crates/keepclone-core/tests/application.rs:
  the title order and a card's label strip under the widened fold
core/crates/keepclone-core/tests/application_account.rs:
  the label order and LabelsMatching under the widened fold; sameness
  unchanged
core/doc/architecture/application-api.md:
  :546-552, the fold's coverage
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the tests for the claims below; watch the new ones fail.
3. Widen the fold (strategy 1-4).
4. Fix the docs (strategy 5).
5. Run the Definition of done's checks.

Claims the tests prove:

- "Hà Nội" files among the h's in the label order, and a note titled
  "Hà Nội" among the h's in the Title order.
- `LabelsMatching` with "ha noi" finds "Hà Nội"; with "cafe" it finds a
  label typed "Cafe" + U+0301; "file" finds "ﬁle"; "abc" finds
  "ＡＢＣ"; "a b" finds "a" + U+00A0 + "b".
- A card's label strip puts a decomposed name beside its precomposed
  twin.
- Every lower-case letter of the old client's table folds to the base
  the old client gave it, V2's slips aside; each upper-case letter of
  that table folds like its lower-case one (Rust's lower-casing reaches
  the same letter Dart's did).
- Every letter the core folds today keeps its base: the existing
  `READING_ORDER` and `LabelsMatching` tests stay green, and ſ, ð, ĸ, ŋ,
  ĳ fold as today.
- "Ha Noi" can be created beside "Hà Nội": the sameness fold did not
  move.

## Boundaries

- **The sameness fold is not touched**: `keepclone-document`'s
  `account/labels.rs` `fold` (:442), `find_by_name`, `answering_to`,
  `LabelNameInUse` and their callers in `application/labels.rs`.
- **The callers are not edited**: `labels.rs:56`, `labels.rs:317`,
  `application.rs:962`, `views.rs:375-381`. `compare_names`,
  `name_contains` and `fold_name` keep their signatures and the
  tie-break (V7).
- **No dependency**: `core/Cargo.toml`, the crate manifests and
  `core/Cargo.lock` do not change (V1).
- **No message or binding change**: `messages.rs`, `bindings/` and the
  generated Dart stay as they are; nothing under `mobile/` changes.
- **Nothing stored**: no column, no meta row, no migration; the fold
  stays computed at read.
- **Not a collator**: no locale rule (Swedish ä after z stays wrong, as
  the module doc says); no Greek, Cyrillic or other script beyond what
  the old client folded.
- **`frontend/` is read, never edited.**

## Definition of done

Product checks the paths imply (`doc/toolbox.md`, `core/CLAUDE.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Not implied: no file under `mobile/` changes, so `fvm dart format .`,
`fvm flutter analyze` and `fvm flutter test` are not part of this task;
run them only if the diff reaches `mobile/`. No crate is added, so no
`.so` or wasm size measurement.

Assumptions about the tree:

- `fold_name`, `compare_names` and `name_contains` are called only from
  the four sites in Analysis.
- `name_order.rs` has no test module; the fold is pinned only through
  `tests/application.rs` and `tests/application_account.rs`.
- No existing test asserts an order or a match for a character outside
  today's table.
- `~/.pub-cache/hosted/pub.dev/diacritic-0.1.6/lib/src/replacement_map.dart`
  exists and is the version `frontend/pubspec.lock` pins (its sha256 at
  :272).
- `core/Cargo.lock` has no `unicode-normalization`.

## Risks

- **A mis-keyed code point** in a long hand table. The per-letter claim
  against the old client's table is what shows it.
- **Rust and Dart lower-case a letter differently** (a newer letter in
  U+A7xx, or İ, which Rust lower-cases to i + U+0307). The upper-case
  claim shows the first; dropping U+0307 makes İ fold to "i", as the old
  client did, which is intended.
- **Decomposed non-Latin letters fold, precomposed ones do not** (V4): a
  decomposed й folds to и, a precomposed й stays й. The old client did
  the same; NFD would fix it and is V1's other choice.
- **The 20-line function rule** against a table: a match that is only
  data reads as one; split by block if it does not (V8).
- **`B235` is in progress** on renaming labels and may touch
  `tests/application_account.rs`; a merge conflict there is textual.
