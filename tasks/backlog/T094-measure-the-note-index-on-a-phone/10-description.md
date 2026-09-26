# Measure a keystroke and the note index's cold fill at 1,000 notes on a phone

# Abstract

Every number `T027` took for its note index is a host number. At 1,000
notes the host keeps a keystroke inside a frame (9-10.5 ms) and fills
the index in 140-150 ms; a phone is slower by a factor nobody has
measured for this path. Whether version 1 is smooth at 1,000 notes, and
whether `T092` and `T093` have to come before it, rests on that factor.

# Context

## What is known (T027 at 54c2b35, release, host)

```yaml
N = 1,000:  steady Edit 9.0 | 10.5 ms (nothing | one picture owed)
            first OpenView (the cold fill) 140.3-151.5 ms
            second OpenView 3.3-4.0 ms
N = 10,000: steady Edit 114-151 ms; cold fill 1.5-1.6 s  -> T092, T093
test:       what_a_view_costs_at_scale (core, --ignored, --release)
```

`U017` estimates a phone at 3-5x the host for a decode. At 3x a
keystroke at 1,000 is about 30 ms, two frames; at 5x the cold fill
is most of a second.

## Routes (not decided)

```yaml
test_binary_over_adb:
  cross-compile the core's scale measurement for arm64 (the NDK the
  packed library already uses) and run it on the phone with adb shell;
  measures the core alone, the same arms as the host
measuring_shell:
  the shell over the packed release library, driven against an account
  of 1,000 notes, timing Edit and the first OpenView from Dart; measures
  the bridge too, needs a way to make 1,000 notes on the device
```

## What the answer decides (proposed thresholds, open to veto)

```yaml
steady_edit_at_1000 > 16.7 ms on the phone:  T092 moves into v2.0
cold_fill_at_1000 > 1 s on the phone:        T093 moves into v2.0
otherwise:                                   both stay in v2.1
```

## Placement: v2.0, before F117

Cheap next to the work it decides, and it has to be answered before
version 1 is called done; the maintainer's phone is already needed for
`F117`'s phone steps.

## Neighbours

- `T027` (review): what is measured; a dependency.
- `T092`, `T093` (v2.1): what this decides.
- `F117`: the phone steps; the two could share a session.
- `U017`: the host-to-phone factor guessed there.

## Open questions

- Which route; the phone (the maintainer's, a mid-range Android).
- The thresholds above.

# Goal

The steady keystroke and the cold fill at 1,000 notes are known on a
phone with the release library, written down beside the host figures,
and `T092` and `T093` are placed by them.

# Acceptance Criteria

- Both figures at 1,000 notes, nothing owed and one picture owed, taken
  on a named phone from a release build, median of at least 5, in the
  result and in `core/doc/architecture/application-api.md` beside the
  host figures.
- The route has a row in `doc/toolbox.md`, so the measurement can be
  taken again.
- `T092` and `T093` are re-placed (or confirmed in v2.1) with the
  figure that decided it.

# Evidence

- `T027`'s `40-log.md` (the release measurement at 54c2b35) and
  `50-result.md` Follow-up
- `U017`'s host-to-phone estimate
- The lead's note from `T027`'s review, 2026-09-26
