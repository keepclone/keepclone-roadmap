# Tidy what the F106 and F107 reviews noted

# Abstract

The `F106` and `F107` reviews left a list of small wrongs — over-long
lines, a drifted diagram, docs prescribing what the tree does not have,
comments describing the wrong language, and three code shapes that are
misleading rather than broken.

# Context

None of these was worth holding a review for, and none is worth a task
of its own. Together they are one pass. Nothing here is behavioural
unless the entry says so.

```yaml
style and docs:
  CLAUDE.md:25 runs to 93 columns, against this repository's 80
  core/doc/architecture.md:44 — the diagram's columns no longer line up
    after the package path under mobile/ changed length
  mobile/android/app/build.gradle.kts — lines 6, 41, 43, 45, 46 and 47
    run over 80 columns
  mobile/doc/architecture.md:14 links ../doc/slices/README.md where
    slices/README.md, beside it, is what the row describes
  mobile/.metadata lists ios/Runner.xcodeproj/project.pbxproj in a tree
    that has no ios/ directory
  mobile/CLAUDE.md prescribes package:logging (line 123) and a themeMode
    following the device (line 153); the tree has neither yet
  core/crates/keepclone-core/src/application/name_order.rs:36 — the
    comment explaining why ß is expanded before the table describes the
    Dart table, not the Rust one beneath it
  core/doc/architecture/application-api.md:234 says views reproject "in
    id order"; the key is a String, so view-10 precedes view-2
mislabelled, harmless:
  core/bindings/flutter/src/android.rs:45 types the JNI second parameter
    as JClass on a method that is not static — JObject is what arrives
code shapes:
  Card derives Default and nothing constructs one
  checklist_preview continues rather than breaks after a truncation
  apply_to_note's open-session branch writes unconditionally
  Failure::Internal's not_a_write formats a Command into a String; a
    Command can carry note text, so it must stay ids-only
behavioural, small:
  a pinned note in the trash still carries pinned: true on its card
    while pinned_count is 0
  nothing fails if a trashed note past the retention window turns up in
    a view — it holds by construction, and construction is not a test
```

`Failure::Internal` is the one entry with a reason beyond tidiness:
`ADR-0001` is the property everything here rests on, and a failure
string that can carry note text is the wrong shape to leave standing
even when today's commands do not reach it.

## Open question

Whether the two behavioural entries belong in this pass or want tasks of
their own once someone has looked at them. The trash card's `pinned`
flag in particular may be a projection decision rather than a slip.

# Goal

The list is empty: each entry is either fixed, or has a written reason
why it stands.

# Acceptance Criteria

- Every entry above is either fixed or answered in one line saying why
  it stays; none is left silently.
- The two behavioural entries each gain a test that fails without the
  fix — the trash card's `pinned` flag, and a trashed note past the
  retention window appearing in a view.
- `not_a_write` formats ids only, with a test that a command carrying
  note text cannot put that text into a failure string.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean; `cd mobile && fvm flutter
  analyze` is clean.

# Evidence

- `F106`'s `50-result.md` and `40-log.md` — the build-chain review
- `F107`'s `50-result.md` — the application API review
- `core/doc/architecture/application-api.md` — the page the "in id
  order" claim and the projection shapes are on
- `mobile/doc/architecture/android-build.md` — the page the Gradle file
  is documented on
- `ADR-0001` — why the failure string must stay ids-only
