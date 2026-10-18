# Sort and search names ignoring every accent the old client ignored

# Abstract

The app ignores accents when it sorts notes by title, sorts labels and
searches labels, but only for the common European accented letters; the
old client also ignored Vietnamese letters, separately typed accent
marks, ligatures and full-width letters. So "Hà Nội" sorts after every
"z" instead of among the h's, "#ha noi" does not find the label
"Hà Nội", and a name typed with a separate accent mark (e + ◌́) sorts
and searches apart from the same name typed with a ready-made "é".

# Context

Found in `B084`'s preparation, 2026-09-27 (its `30-plan.md`, V2:
"its gap to the old client's `diacritic` table filed as its own task").
`B084` kept the fold as it stood on purpose, because widening it moves
the title and label order too. `B084` is done: `LabelsMatching` exists
and searches by the same fold.

```yaml
the person:
  a label "Hà Nội" and a note titled "Hà Nội": both fold to "ha nội"
    (ộ is U+1ED9, outside the table), so the order reads ộ by its code
    point, after every z, not as "o"; "#ha noi" does not list the label
  a name typed with a combining accent (e + U+0301) sorts and matches
    apart from the same name typed precomposed (é)
the core, at 488d77c4:
  core/crates/keepclone-core/src/application/name_order.rs
    fold_name (:52): lower-case each char, then base_of (:68): ß -> ss,
    Latin-1 Supplement and Latin Extended-A to their base letters; any
    other character is its own base
  callers: compare_names in labels.rs:317 (the label order) and
    application.rs:962 (a card's label strip); name_contains in
    labels.rs:56 (LabelsMatching); fold_name in views.rs:376 (the title
    order's key, computed at read, nothing stored)
the old client (frontend/, read-only):
  frontend/lib/core/util/name_order.dart:80-81
    foldName = removeDiacritics(name.toLowerCase().replaceAll('ß','ss'))
  diacritic 0.1.6 (frontend/pubspec.yaml:52, pubspec.lock:268-274),
    lib/src/replacement_map.dart in the pub cache:
    :32-34   combining marks U+0300-U+036F dropped
    :58      no-break space U+00A0 -> space
    :122-190 the lower-case table, which is the one that applies, since
             the input is lower-cased first: Latin-1, Latin Extended-A,
             -B, -C (U+2C6x), -D (U+A7xx), Latin Extended Additional
             (U+1Exx, Vietnamese), some IPA letters (ɐ ɑ ɛ ɔ ...),
             circled letters ⓐ-ⓩ, full-width ａ-ｚ, ligatures ﬀ ﬁ ﬂ ﬃ ﬄ,
             digraphs ǆ ǉ ǌ ꜳ ...
    its slips, not followed here:
      :155 ſ (U+017F) in the "l" list; the core keeps ſ -> s
      :159 Cyrillic ԉ (U+0509) -> n; :163 NKo digit zero (U+07C0) -> o
  letters the core folds and the old client did not: ð, ĸ, ŋ, ĳ; kept
Cargo.lock: no unicode-normalization
```

The fold is display: whether two labels are the same name is the
document crate's own fold, which keeps accents (`B076`), and this
task does not touch it.

Decided (by default, open to veto in `30-plan.md`):

- **The table is widened by hand; no crate.** `unicode-normalization`
  (NFD, drop marks) covers only decomposable accents: the ligatures,
  circled and full-width letters need NFKD, which also folds far more
  than the old client did (², ½), and ø, ł, æ, ß still need the table.
  `name_order.rs` already writes its table out rather than pulling in a
  dependency.
- **The tie-break needs nothing.** A decomposed and a precomposed name
  that fold alike still differ as lower-cased originals, so
  `compare_names` stays total and the order stays the same each time.

# Goal

Names fold as the old client folded them, for every surface that
orders or searches by the core's fold.

# Acceptance Criteria

- "Hà Nội" and "ha noi" fold alike; so do "é" typed precomposed and
  "e" + U+0301; "ﬁle" and "file"; full-width "ＡＢＣ" and "abc"; "ⓐ" and
  "a"; a no-break space and a space.
- Every letter of the old client's lower-case table folds to the base
  the old client gave it, except the slips named in Context.
- Every letter the core folds today keeps its base: Zürich, Straße,
  Ærø, Łódź, ſ, ð, ĸ, ŋ, ĳ.
- The title order, the label order, a card's label strip and
  `LabelsMatching` follow, each pinned by a core test through the
  command that answers it.
- The document crate's sameness fold is unchanged: "Hà Nội" and
  "Ha Noi" are still two labels.
- The docs that describe the fold say what it now covers.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` in `core/` are clean.

# Evidence

- `B084`'s `30-plan.md`: the reading of `diacritic` 0.1.6 against
  `fold_name`, Rejected ("Widening `fold_name` here"), V2
- `core/crates/keepclone-core/src/application/name_order.rs:52-99`,
  `views.rs:375-381`, `labels.rs:56`, `labels.rs:317`,
  `application.rs:962`, at 488d77c4
- `frontend/lib/core/util/name_order.dart:80-81`,
  `frontend/pubspec.yaml:52`; `diacritic-0.1.6/lib/src/replacement_map.dart`
  in the pub cache (`~/.pub-cache/hosted/pub.dev/`)
