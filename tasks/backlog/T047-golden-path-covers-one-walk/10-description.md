# Walk sync, trash, labels and a checklist in the golden path too

# Abstract

The golden-path fixture holds ten steps of opening a view and typing a
note, so the replaying fake throws `UnimplementedError` the moment a
test drives a sync pass, a transfer, or anything to do with trash or
labels — and its one note never shows checkboxes, so the Dart decoder
for the checklist rows has only ever read empty arrays.

# Context

```yaml
core/crates/keepclone-core/fixtures/golden-path.json
  openView, viewCount, createNote, openNote, edit(title), edit(body),
  note, viewWindow, closeNote, closeView - and nothing else
core/crates/keepclone-core/tests/golden_path.rs:53-89,113-116
  the_golden_path_is_what_a_real_session_answers reads the fixture and
  asserts a real session answers it
mobile/test/support/golden_path.dart:22-23,100-182
  the fixture's path, and
  _unknown -> UnimplementedError('$kind.$tag is in the fixture and not
  here'); the switches implement only the tags the fixture uses
```

The fixture is what makes `FakeCoreClient` honest: it replays answers a
real `Session` gave, so a widget test cannot be green against a shape
the core does not produce. That guarantee covers one walk. A test that
wants a held row, a horizon copy, a picture arriving, a note in the
trash or a label filter has nothing to replay and must hand-write the
answers — which is exactly the honesty the fixture exists to provide.

The checklist is the same gap from the other side: the tags exist,
but the walk never reaches the values that matter. `F122` (its V8)
chose not to add a `showCheckboxes` step because it re-cuts every later
step's expected reply, so the fixture's `noteRead` carries
`uncheckedRows: []` and `checkedRows: []`
(`golden-path.json:152-153`) and `_checklistRow` in
`golden_path.dart:233-237` has never decoded a row — a wrong key name
there would pass. `F114` (on `main` at f91e505) added no such step.

`F115`, `F116`, `F118` and `F120` each meet this, and each is planned
around it rather than through it. `F117` moves the golden-path checker
into `mobile/`.

# Goal

The walks the shells actually test against are in the fixture, recorded
from a real session.

# Acceptance Criteria

- The fixture gains at least a sync pass, a trash walk, a label walk
  and a checklist walk (`showCheckboxes`, then a row checked, so both
  `uncheckedRows` and `checkedRows` cross non-empty), each recorded
  from a real `Session` and asserted by `golden_path.rs`.
- `mobile/test/support/golden_path.dart` replays every tag the fixture
  holds, and its `UnimplementedError` names a tag that is genuinely
  absent rather than one nobody wired up.
- A widget test drives one of the new walks through `FakeCoreClient`.
- `cd core && cargo test` and `cd mobile && fvm flutter test` are
  clean.

# Evidence

- `F115`'s preparation — no sync variant, so the replaying fake cannot
  drive a sync path
- `F120`'s preparation — no trash or label steps
- `F122`'s `30-plan.md` V8 — no `showCheckboxes` step, and why
- `core/crates/keepclone-core/tests/golden_path.rs:53-89`
- `mobile/test/support/golden_path.dart:100`
- `F117` — which moves the golden-path checker to `mobile/`
