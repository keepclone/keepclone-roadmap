# Make the architecture check catch a test that crosses its slice's boundary

# Abstract

The architecture check (`cairn arch check`) enforces which parts of the
mobile app, its slices, may use which, but it reads no import under
`mobile/test/`, although each slice owns its tests. So a test can use a
slice its own may not depend on and the check stays clean; one does
today, the editor's `note_purged_elsewhere_test.dart`, which imports the
sync slice. The check is cairn's, so half of this is a cairn item; the
other half settles that crossing here.

# Context

Found in `T071`'s review, 2026-09-27; checked on main at b79caf1f.

```yaml
the crossing, at b79caf1f:
  mobile/test/notes/editor/note_purged_elsewhere_test.dart:9-17
    package:keepclone/sync/copy_review_screen.dart
    package:keepclone/sync/copy_words.dart
    package:keepclone/sync/sync_running.dart
    package:keepclone/sync/widgets/sync_banners.dart
    ../../sync/covering_run.dart, fake_timers.dart, status_fixture.dart
  mobile/doc/slices/editor/meta.yml:
    owns mobile/lib/notes/editor/** and mobile/test/notes/editor/**
    may_depend_on: core, colour, labels, pictures - no sync
  mobile/doc/slices/sync/meta.yml: owns mobile/test/sync/**
the check:
  cairn arch check at b79caf1f: 10 notices (unused edges), no finding
  for the crossing above
```

So a slice's `owns:` claims its tests while the check that gives the
claim its meaning does not look at them. A test is where a slice's
reach is least watched: a fixture borrowed from another slice's tests
is the cheapest import to write, and nothing then says the slice
boundary was crossed.

Two halves, which may land apart:

- **cairn**: read the imports of files under a slice's `owns:` that are
  tests (`mobile/test/**`), or say in its docs why it does not. The
  change lives in the cairn repository; this task names it so the
  friction retro and cairn's own board can take it.
- **keepclone**: once the check sees tests, the existing crossing is a
  finding. Either the purged-note test moves to where its imports are
  allowed (it drives the sync banners over the editor: the `app`
  slice, or `sync`'s tests), or the editor gains a declared test-only
  edge, or the shared test pieces move under `mobile/test/support/`
  (`core`'s, which every slice reaches).

## Open questions

- Should a test be held to the slice's `may_depend_on` exactly, or may
  a slice's tests reach what its production code may not (a looser
  test edge)? The registry format has no such distinction today.
- Where the purged-note test belongs once the check can see it.

# Goal

A test importing a slice its own slice may not reach is a finding of
`cairn arch check`, and the check is clean on this repository without
an exception written for it.

# Acceptance Criteria

- `cairn arch check` reports an import under `mobile/test/` that
  crosses to a slice the owning slice has no edge to (a cairn test
  covers it).
- `note_purged_elsewhere_test.dart`'s crossing is resolved, and
  `cairn arch check` from the repository root reports no finding.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/test/notes/editor/note_purged_elsewhere_test.dart:9-17` and
  `mobile/doc/slices/editor/meta.yml` at b79caf1f
- `cairn arch check` at b79caf1f: clean of it
- `T071`'s review, 2026-09-27 (`T071`'s `50-result.md` lists the file
  among its changes)
