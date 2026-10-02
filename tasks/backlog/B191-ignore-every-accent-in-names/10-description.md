# Sort and search names ignoring every accent the old client ignored

# Abstract

The app ignores accents when it sorts notes by title, sorts labels and
searches labels, but only for the common European accented letters; the
old client also ignored Vietnamese letters, separately typed accent
marks, ligatures and full-width letters. So "Hà Nội" sorts apart from
"ha noi", "#ha noi" does not find the label "Hà Nội", and a name typed
with a separate accent mark differs from the same name typed with a
ready-made accented letter. The task chooses between widening the app's
own table and adding a Unicode library, which is the maintainer's to
accept.

# Context

Found in `B084`'s preparation, 2026-09-27 (its `30-plan.md`, the
old client's reading and V2: "its gap to the old client's `diacritic`
table filed as its own task"). `B084` keeps the fold as it stands on
purpose, because widening it moves the title and label order too.

```yaml
the person:
  a label "Hà Nội" and a note titled "Hà Nội": both fold to "ha nội"
    (ộ is U+1ED9, outside the table), so the order reads ộ by its code
    point, after every z, not as "o"; after B084,
    "#ha noi" does not list the label
  a name typed with a combining accent (e + U+0301) sorts and matches
    apart from the same name typed precomposed (é)
the core, at 5bd312a6:
  core/crates/keepclone-core/src/application/name_order.rs:39
    fold_name: lower-case, then base_of's table: ß -> ss, Latin-1
    Supplement and Latin Extended-A to their base letters; any other
    character is its own base
  callers: compare_names (labels.rs:293 the label order,
    application.rs:633 a card's label strip), views.rs:254 the title
    order's key (computed at read, nothing stored), and B084's
    LabelsMatching once it lands
the old client (frontend/, read-only):
  frontend/lib/core/util/name_order.dart foldName = removeDiacritics(
    lower-cased, ß -> ss), diacritic ^0.1.6 (frontend/pubspec.yaml:52)
  diacritic's table (B084's reading): combining marks U+0300-036F
    stripped; Latin Extended-B, Latin Extended Additional (Vietnamese),
    ligatures (ﬁ) and fullwidth forms mapped
  both fold alike: Zürich, Straße, Ærø, Łódź
Cargo.lock: no unicode-normalization
```

The fold is display: whether two labels are the same name is the
document crate's own fold, which keeps accents (`B076`), and this
task does not touch it.

## The choice this task makes

- **Widen the table**: Latin Extended-B, Latin Extended Additional,
  the ligatures and fullwidth forms written out, and combining marks
  dropped. No dependency, as `name_order.rs` says of its table today;
  a long table to get right.
- **`unicode-normalization`**: NFD, then drop the marks. Covers every
  decomposable accent, Vietnamese included, in a few lines; costs a
  crate and its tables in the phone's `.so` and the wasm build, and
  still needs the table for letters that do not decompose (ø, ł, æ,
  ß).

## Open questions

- Table or crate (above); a new dependency is the maintainer's to
  accept, with what it costs in both builds measured.
- Whether the order's tie-break (`compare_names` falls back to the
  lower-cased originals) needs anything for a decomposed and a
  precomposed name that now fold alike.

# Goal

Names fold as the old client folded them, for every surface that
orders or searches by the core's fold.

# Acceptance Criteria

- "Hà Nội" and "ha noi" fold alike; so do "é" typed precomposed and
  "e" + U+0301; "ﬁle" and "file"; fullwidth "ＡＢＣ" and "abc".
  Zürich, Straße, Ærø and Łódź still fold as today.
- The title order, the label order and a card's label strip follow,
  each pinned by a core test through the command that answers it;
  after `B084`, `LabelsMatching` finds "Hà Nội" for "ha noi".
- The document crate's sameness fold is unchanged.
- If a crate is added, what it adds to the release `.so` and the wasm
  build is in the result.
- `cargo clippy --all-targets -- -D warnings` and `cargo test` in
  `core/` are clean.

# Evidence

- `B084`'s `30-plan.md`: the reading of `diacritic` 0.1.6 against
  `fold_name`, Rejected ("Widening `fold_name` here"), V2
- `core/crates/keepclone-core/src/application/name_order.rs:1-80`,
  `views.rs:253-259`, `labels.rs:293`, `application.rs:633`, at
  5bd312a6
- `frontend/lib/core/util/name_order.dart`, `frontend/pubspec.yaml:52`
