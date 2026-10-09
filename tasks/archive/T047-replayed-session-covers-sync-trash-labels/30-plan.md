# Plan: T047

Prepared 2026-10-09 against main `464892b1`, the maintainer away. Every
row below is a default, open to veto. Start after `B043` and `B044` are
on main, and rebase onto them first.

Words used below:

- **walk**: one recorded file - a list of steps, each a command, the
  reply and the events a real `Session` gave.
- **arrangement**: something another device of the same account does
  between two steps, done by Rust code in `golden_path.rs`, never a
  step of the file.

## Open to veto

| # | Question | Default | Why |
| --- | --- | --- | --- |
| V1 | One file or several? | One file per walk, in `core/crates/keepclone-core/fixtures/golden-path/<walk>.json`; today's file becomes `typing.json` unchanged | A step added to one file changes every later step's recorded reply and command id (`F122` V8); a walk per file keeps that inside one walk, and a test reads only the walk it needs |
| V2 | Which walks? | `typing` (today's), `sync`, `pictures`, `trash`, `labels`, `checklist`; contents as in the Acceptance Criteria | The screens built since filing; a held row, a horizon copy and delete-forever are not recorded (each needs its own server set-up; a later walk can add one) |
| V3 | How is another device expressed? | An arrangement named on the step it comes before (e.g. `"before": "anotherDeviceWritesANote"`); `golden_path.rs` runs it on a second device of the account; the Dart side ignores the field | A second device's command as a step would put picture bytes and the joining secret in the file, and would shift the shell's command ids |
| V4 | Which session records? | The Rust replay, as today: a real `Session`, the in-process `FakeServer`, `ManualClock`; `cd core && cargo test` | No running stack and no device. The real core on the host (`tool/measure`) needs a built library and a backend; nothing here needs either |
| V5 | Is the file generated? | No. Written by hand, proven by the replay; the replay's failure prints what the core answered, which is how a step is filled in | A generator makes the file whatever the core says; the hand-written claim is what a reviewer reads |
| V6 | How does a widget test pick answers? | Two ways: `FakeCoreClient.replaying(<walk>)` in strict order, as today; and one recorded reply taken by a short `name` the file gives that step | A real screen sends commands in its own order (`F112` V12); a lookup lets a screen test draw real values without that order |
| V7 | How is a stale recording found? | Rust: every file in the directory is replayed and its holes checked, as `typing` is today. Dart: one test decodes every step of every walk | A new walk cannot be skipped by either side, and a tag the decoder lacks fails `fvm flutter test` at once |
| V8 | Which screen test draws a recording? | The checklist editor, on the recorded checklist note | Checklist rows were the gap the task was filed for; the walk is the only place a parent and a context row come from the core |
| V9 | `B043`'s `MarksOn`? | Recorded in `typing`: a bold toggle over the typed word, then `MarksOn`; the decoder learns both tags. The V8 test answers `MarksOn`, since the editor sends it while the format strip is shown | `B043` added no step (its V10) |
| V10 | `B044`? | Adds nothing to a walk. Rebase onto it; this task does not edit `note_editor_screen.dart` | It moves the label picker only |
| V11 | Migrate the hand-built fakes to recordings? | No. Existing tests and `note_fixture.dart`, `status_fixture.dart`, `picture_fixture.dart` stay | Forty-two files; `T083` owns making those fakes refuse what the core refuses |

## Boundaries

- No change under `core/crates/*/src/`, `core/bindings/`, `mobile/lib/`
  or `mobile/packages/keepclone_core/`. A walk that needs one is a
  finding for the lead, not a line added here.
- No existing test and none of the three hand-built fixtures above
  changes, except where the moved file or `replaying`'s signature
  forces it. The V8 test is added beside them. `frontend/` is not
  touched.
- No secret and no encoded bytes in any walk: the `no_step_carries_a_secret`
  test applies to every file, and `AttachPicture`, `AttachmentBytes`
  and `Bytes` never appear as steps.
- The `typing` walk keeps its ten steps' replies, apart from what V9
  adds after them.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- `fixtures/golden-path.json` is read only by `tests/golden_path.rs` and
  `mobile/test/support/golden_path.dart`, and named in
  `mobile/doc/slices/core/core.md`, `doc/toolbox.md` (the `cargo test`
  row), `core/doc/architecture/bindings.md` and the doc comments of
  those two files and `fake_core_client.dart`.
- `FakeCoreClient.replaying` is called only from
  `mobile/test/core/golden_path_test.dart`.
- `tests/support/two_devices.rs` and `tests/session.rs` already show how
  a second device joins one `FakeServer` account (the recovery code from
  the first device's secure store); `golden_path.rs` can reuse that.
- `MarksOn` is on main (`B043`); if not, V9 waits and the log says so.

## Phases

1. **Several walks.** Move the file to `typing.json` in the new
   directory; the Rust replay and the Dart reader take a walk by name.
   Claim: every file in the directory is replayed, each on an account
   of its own, with its own holes.
2. **Arrangements.** `golden_path.rs` opens a second device of the same
   account before step 1 and runs the arrangement a step names before
   dispatching it. Claims: an unknown arrangement name fails; the
   shell's steps are numbered 1..n without the arrangements, so an
   `Origin::Local` in an event equals the id `FakeCoreClient` gives the
   same command.
3. **The five new walks**, each written, run, corrected from the
   replay's output. Claims per walk, from the core's answer: `sync` -
   another device's note reaches the window, and its later edit raises
   `noteChanged` with a remote origin in the open note; `pictures` -
   a transfer pass raises `attachmentsArrived` naming the picture's
   hash; `trash` - the trashed note leaves the notes view, appears in
   the trash view with `trashedAt` set, and comes back on restore;
   `labels` - the label appears on the card, filters the view, and a
   rename raises `labelsChanged`; `checklist` - the note read holds an
   unchecked row with a parent and a checked context row carrying its
   line's id.
4. **The Dart side.** The decoder learns every tag the walks hold; a
   step's `name` is a lookup. Claims: every step of every walk decodes;
   a lookup of an unknown name fails naming it; the probe still replays
   `typing` in order.
5. **`MarksOn`** (V9) in `typing`, with the decoder's two tags.
6. **The screen test** (V8). Claim: the editor, answered with the
   recorded checklist note, draws the indented row under its parent and
   the greyed parent above the ticked row.
7. **Docs.** The pages in the first assumption say there are walks, one
   per file, what an arrangement is and how a test takes one reply.

## Risks

- The second device's pass may need the clock moved past the sealing
  delay before it pushes; the replay's output shows it as a missing
  `viewChanged`.
- A checklist row id is made up by the core, so it is a hole; the
  context row and its line's unchecked row carry the same id, so they
  share one hole, or the replay binds two values and fails.
- A `Status` reply carries times from `ManualClock`; a walk that reads
  one depends on where the clock stands, which an arrangement may move.
