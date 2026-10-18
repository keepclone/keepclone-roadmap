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

Found in `T071`'s review, 2026-09-27; checked again on main at 90cdd41f.

```yaml
the crossing, at 90cdd41f:
  mobile/test/notes/editor/note_purged_elsewhere_test.dart:7-19
    package:keepclone/sync/{copy_review_screen, copy_words, sync_running,
      sync_screen}.dart, sync/widgets/{run_covered, sync_banners,
      sync_status_action}.dart
    ../../sync/{covering_run, fake_timers, status_fixture}.dart
  mobile/doc/slices/editor/meta.yml:
    owns mobile/lib/notes/editor/** and mobile/test/notes/editor/**
    may_depend_on: core, colour, labels, pictures, shared - no sync
  mobile/doc/slices/sync/meta.yml: owns mobile/test/sync/**
the check:
  cairn arch check at 90cdd41f: no findings
```

**The silence is a written rule, not an oversight.** This repository's
slice schema says, since the registries were introduced (e3a37aaa):
"`may_depend_on` governs the source roots and not the test roots". The
reason given: a test constructs the collaborators of what it exercises,
and making each construction a port would fill the registry with
fixtures. The same rule is on these pages:

```yaml
doc/architecture/slices/schema.yml:   registries.description,
                                      may_depend_on, imports
doc/architecture/slices/README.md:    "What the rule does not cover"
backend/doc/slices/README.md:         "The test root is owned but not
                                      governed"
backend/doc/slices/test-support/test-support.md:
                                      the slice exists because of it
cairn doc/reference/arch.md:          "What it still cannot see",
                                      "The test roots"
cairn bin/cairn_lib/arch/imports.py:  _registry_crossings, _source_files,
                                      _in_sources read source roots only
```

So the task as filed reverses a recorded rule, and the fix is not in
this repository's slice data alone: no field of the schema turns test
scanning on, and cairn resolves an import only to a file under a source
root.

**What the check would report if it held tests to the production
edges**, measured at 90cdd41f by a read-only probe that treated each
registry's test roots as source roots:

```yaml
total: 183 import findings in 75 files, no other finding
mobile:
  into core's test/support/ (fake_core_client, withholding_core,
    core_harness, golden_path): 96 - the core edge's via is lib/core/**
  test into another slice's test fixtures: 18
    sync/status_fixture.dart from app, editor, list, pictures
    editor/note_fixture.dart from core and list
    pictures/picture_fixture.dart from editor and list
  test into another slice's production code: 21
    editor -> sync (the purged-note test), auth -> app/settings/labels,
    colour -> app, list -> app/editor/sync, pictures -> sync,
    tool/measure (core) -> editor
backend:
  every slice's tests -> test-support: 39; the slice exists to be
    reached by tests and no edge to it is written, by design
  test-support -> server: 2
  the documented reach-throughs, sync -> auth (4 lines) and
    auth -> account (1), and account -> attachment (2)
```

## Open questions

- **Should tests be governed at all, and against what?** This reverses
  the written rule above and needs a cairn change, so it is the
  maintainer's call, not a default. The options are in `30-plan.md`
  under "The signal". Until it is answered nothing here is executable.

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
- The slice schema and the pages that state the test-root exemption say
  what the rule for tests is now, and why.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/test/notes/editor/note_purged_elsewhere_test.dart:7-19` and
  `mobile/doc/slices/editor/meta.yml` at 90cdd41f
- `cairn arch check` at 90cdd41f: no findings
- `doc/architecture/slices/schema.yml`, `registries.description`: the
  exemption and its reason, since e3a37aaa
- the probe above: test roots read as source roots, 183 findings
- `T071`'s review, 2026-09-27 (`T071`'s `50-result.md` lists the file
  among its changes)

## Cancelled 2026-10-18

The maintainer chose RFC026 a: the slice registry says what production
code may reach, so tests stay outside `may_depend_on`, for the reason
`doc/architecture/slices/schema.yml` gives.
