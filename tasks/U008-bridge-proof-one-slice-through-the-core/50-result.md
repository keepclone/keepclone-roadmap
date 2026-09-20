# Result

# Commit

Five commits on `doc/U008-bridge-proof-one-slice-through-the-core`, cut
from `agent1`. **Only the last one is meant to land**; the four below it
are the throwaway spike and stay on the branch.

The returning commit is `7f86920`, already written, and cherry-picks
cleanly onto `agent1`:

```text
doc(frontend): say what working over the bridge costs, measured

One slice of the app was driven through flutter_rust_bridge to answer
what the cut note asserts: typed models survive, streams and cubits
survive, a Rust change costs a rebuild and a restart, and a refactor
across the line is a compiler loop rather than an IDE gesture. The
keystroke round trip and the iteration loop are numbers now, freezed is
decided on two readings of one event, and the application API is drawn
as commands in and one event enum out for F100 unit 2 and U010.

The generator's whole-crate expansion is true of the shipped binding
today, so it is a trap on bindings.md rather than a paragraph here.

Closes U008
```

The footer is not on the commit as written; add `Closes U008` when it is
taken, or leave it — the task is referenced by id in the body either way.

# Summary

A throwaway slice was built to answer four things the cut note asserts
rather than measures: whether typed models survive the crossing, whether
streams and `flutter_bloc` survive it, what a context switch costs per
change, and what a refactor across the boundary looks like.

All four are answered with real code and measured numbers, and the
deliverable is one design note. Two of the spike's own design choices
turned out to be corrections the real API needs — an event has to carry
an origin, and a view has to be closable — and one plan assumption was
wrong in a way worth recording as a trap: the generator expands the
whole crate, not the module `rust_input` names.

The slice runs. A list is drawn from a windowed projection, a note is
opened, text is typed, and a second device's edit lands in the open note
with no reopen — proven in Rust (`cargo test`) and over the real library
with no widgets (`tool/measure/slice_over_bridge_test.dart`), and shown
in the app on the Linux runner.

## The numbers

```yaml
keystroke, µs per operation, release .so, median of 5 [range]:
  asynchronous, the generator's default:  787  [739 – 995]
  the same call, #[frb(sync)]:            522  [469 – 638]
  the same operation, inside Rust:        348  [322 – 388]
keystroke, debug .so:
  asynchronous:                          4991 [4475 – 6326]
  #[frb(sync)]:                          4715 [4269 – 6976]
  inside Rust:                           3795 [3354 – 4866]
an empty call, µs, release, 500 calls:
  asynchronous:                           129.3
  #[frb(sync)]:                            12.1
  asynchronous + the actor's channel:     158.0
  #[frb(sync)] + the actor's channel:      24.7
iteration, median of 3 over a real edit:
  Dart only, hot reload:                    0.26 s
  Rust not api.rs: cargo build              2.7 s  + relaunch 5.8 s
  api.rs: generate, no freezed:            14.9 s
  api.rs: generate, freezed, warm:         20.5 s
  api.rs: generate, freezed, first run:      83 s
  hot restart (does not reload the .so):    0.51 s
library:
  debug:    193 MB
  release: 10.7 MB
```

## The verdicts

```yaml
frb_sync:  do not take it. 12 µs against 130 µs, both far inside a
           16 667 µs frame; the blocking path's risk is unbounded and
           its saving is not worth having.
freezed:   take it, in the shell package. The trap on bindings.md stands
           for keepclone_core, which is a different package answering a
           different question.
runtime:   the actor thread owns a current-thread tokio runtime with
           enable_all; proven against a real NativeHttp request.
linux/:    do not keep a runner in the shell's tree. It buys 2.5 s over
           a device (U007's 11 s) and every piece of evidence here came
           from `fvm flutter test`, which needs no runner.
ADR-0038:  r4 stands. No revision needed.
```

# Changes

## Returning to `main` — commit `7f86920`

| Path | What it now does |
|---|---|
| `doc/design-notes/2026-09-20-working-over-the-bridge.md` | New. The write-up: the three changes walked file by file with real excerpts, every number above, the five questions answered, the `freezed` comparison on two written call sites, the proposed application API, the amended `F100` criteria, and where the cost is real |
| `doc/design-notes/00-RULES.md` | One index entry for it |
| `core/doc/architecture/bindings.md` | One trap: the generator expands the whole crate, so a macro anywhere in it can stop generation with a message naming no file — true of the shipped binding today, bound to `core/bindings/flutter/**` |

## Staying on the branch — the spike

| Path | What it is |
|---|---|
| `core/Cargo.toml` | One `members` line for `spike/bridge` |
| `core/spike/bridge/` | The throwaway crate: `api.rs` (the messages and DTOs), `actor.rs` (the thread, the runtime, the command channel), `devices.rs` (two accounts over one fake server, the projection, five tests) |
| `frontend/spike_bridge/` | The Flutter app: `core_client.dart` (the hand-written interface), `bridge_core_client.dart` (the adapter), `core_bindings.dart` (the one file naming the generated output), two cubits, two screens, a Linux runner, three widget tests over a hand-written fake, `two_readings.dart` plus its test, and `tool/measure/` |

Nothing under `core/crates/**`, `core/bindings/**`, `frontend/lib/**`,
`frontend/test/**` or `frontend/packages/**` was edited. No ADR was
written or revised. `mobile/` was not created. No trap binds a path under
`core/spike/**` or `frontend/spike_bridge/**`. The machine-wide compose
stack was not touched.

# Tests

Baseline on a clean tree before the first edit is in `40-log.md`.

## The done gate, on the branch

```text
cd core && cargo fmt --check                            clean
cd core && cargo clippy --all-targets -- -D warnings    clean
cd core && cargo test                     492 passed, 0 failed, 20 ignored
                                          (baseline 487; the spike adds 5)
cd core && cargo build -p keepclone-bridge-spike        ok
cd frontend/spike_bridge && fvm flutter analyze         No issues found!
cd frontend/spike_bridge && fvm flutter test            6 passed
```

## The narrow lines

```text
the widget tests name no generated binding                     0  (0)
exactly one hand-written Dart file names the generated output  1  (1)
  → frontend/spike_bridge/lib/core_bindings.dart
the shipped binding regenerates to itself                      0  (0)
the spike's own pair regenerates to itself                     0  (0)
flutter_rust_bridge = "=2.13.0"        core/spike/bridge/Cargo.toml:27
flutter_rust_bridge: 2.13.0            frontend/spike_bridge/pubspec.yaml:14
flutter_rust_bridge_codegen --version  2.13.0
no facade or shipped-binding edit                              0  (0)
```

## On the returning commit

```text
cairn adr check                                          no findings
cairn arch check                          10 findings (unused) — the same
                                          notices the baseline had
grep -c working-over-the-bridge doc/design-notes/00-RULES.md        1
grep -c '^trap:' doc/design-notes/*-working-over-the-bridge.md      0
files outside the write-up in the commit                            0
```

The plan's last line is written `main...HEAD`; it is run here as
`git diff --name-only 7f86920^ 7f86920`, because the branch by design
carries the spike and the plan says that block is run on the commit
prepared for `main`. See `40-log.md`.

## By hand, against the real library

```sh
cd core && cargo build -p keepclone-bridge-spike --release
cd frontend/spike_bridge && KEEPCLONE_CORE_LIB=… \
  fvm flutter test tool/measure/slice_over_bridge_test.dart   # 3 passed
cd frontend/spike_bridge && fvm flutter run -d linux          # the app runs
```

The rename experiment behind the note's claim was run and reverted:
renaming `CardDto::preview` to `snippet` in `api.rs`, regenerating, and
running `fvm flutter analyze` named three Dart call sites with file and
line. The output is quoted in the note.

No failures to report. Nothing was summarised away.

# Documentation

Updated: the design note, its index row, and one trap on
`core/doc/architecture/bindings.md`.

Deliberately left alone: `doc/adr/**` (the gate's), `F100`'s description
(the gate's), `doc/toolbox.md` (every command the spike ran that has no
row there is a command against throwaway paths, and `doc/toolbox.md`
covers this repository's shipped toolchain), and the trap on
`bindings.md` about `freezed`, which stands for the package it is written
about — the note proposes `freezed` for the *shell*, which is a different
package.

Two toolchain commands were needed that have no row in `doc/toolbox.md`,
both against the spike's own paths and both in the form the `cairn guard
bash` hook accepts:

```sh
cd frontend && fvm flutter create --platforms=linux \
  --project-name spike_bridge --org org.keepclone spike_bridge
cd frontend/spike_bridge && fvm flutter run -d linux
```

The guard's rule is about `fvm`, not about the toolbox: it refuses `fvm`
outside `frontend/` and refuses bare `flutter`/`dart` anywhere. Both
lines run from inside `frontend/`, so both pass unchanged. `fvm flutter
test tool/measure` needed nothing special either. If a `linux/` runner
were ever kept, `fvm flutter run -d linux` would need a toolbox row; the
note recommends not keeping one.

# Follow-up

Handed to `F100`'s gate, with the evidence in the note:

- the application API as messages, for unit 2 to build, with `close_view`
  and an `origin` on every event — both corrections the spike found
- `freezed` in the shell package; the `bindings.md` trap unchanged
- the asynchronous default; `#[frb(sync)]` refused
- `F100`'s dependency-based criteria confirmed, with one amendment: the
  check is "exactly one Dart file names the generated output directory",
  not "one slice imports the package"
- ADR-0038 r4 stands; an optional clarification is offered if the gate is
  revising it anyway

Uncovered and not done:

- whether `flutter_rust_bridge` carries `std::ops::Range`, which decides
  the shape of `Operation` in unit 2. The spike wrote `from`/`to` pairs
  without finding out.
- back-pressure on the event stream during a large pull; the spike has
  none and a thousand events in one pass is untested
- a view's lifetime across a hot restart, and who closes one
- the error type the real API answers with; the spike has one struct with
  a message
- how two devices are driven in a test of the real API, once
  `type_on_second_device` goes away with the spike
- `edit_note` writes the whole document to storage on every operation,
  which is 348 µs of the 787 µs keystroke. That is the core's number, not
  the bridge's, and it is unit 2's to look at.
- unit 4 is a serial point for the project's life, not only during the
  port: the committed generated halves are 5 500 lines across two
  languages and merge badly. Worth saying in `F100` rather than
  rediscovering.
