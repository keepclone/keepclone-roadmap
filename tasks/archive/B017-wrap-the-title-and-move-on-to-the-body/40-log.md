# Execution log — B017

## 2026-08-16 — agent — started

Cut `fix/B017-wrap-the-title-and-move-on-to-the-body`. From this branch's
HEAD rather than from `main`: the preparation commit for this task is here
and `main` is one behind it, so branching from `main` would have left the
plan behind.

Status `ready` → `in-progress`. Dependencies: none (`depends_on: []`).

The plan was re-read against the code before touching anything and its
findings still hold at the pinned versions. Next: `_Header`'s four
properties and the handoff.

## 2026-08-16 — agent — implemented, and the suite is green

`_Header` took the four properties and an `onMoveToBody`; the handoff is
`_handOffToTheBody`, one private top-level function in the screen file.
Nine widget tests in a new group, `fvm flutter analyze` clean, 930 tests
pass. The 13 `debug builds` warnings in the run are pre-existing — the same
count with the change stashed.

Nothing in the plan turned out wrong. Two things it did not say:

* **The formatter reflowed the test file's `check(...)` chains.** Cosmetic,
  and left as the formatter wants them.
* **The golden path check depended on the title being one line tall.**
  `body_tap_point` measures the title field and taps half its height below
  it, and `step_edit` read that from a tree dumped *before* the title was
  typed. With a wrapping title that point can land inside the title itself.
  `TITLE_TEXT` is `GpTitle`, so nothing breaks today, but the assumption is
  now conditional rather than structural — so the dump moved to after the
  title is typed and the docstring says why. The check was **not run**: it
  clears the app's data as its first step, and the emulator holds notes that
  are not this task's to delete.

Next: the device check.

## 2026-08-16 — agent — device check on the Android emulator

Built and installed the debug APK on `emulator-5554` (Android 16, API 36),
against the backend already running on `:8080`. Five things checked on a
real note, each from a screenshot:

1. **The IME draws `→|`**, the next arrow — not a checkmark, not a return
   key. So `TextInputType.text` did keep Android's multi-line flag off the
   field, which was the plan's main open risk.
2. **Pressing it moved the caret into the body with the keyboard still up**,
   and the keyboard's own action key became the body's return arrow. Typing
   `X` landed `frstX`: after the body's text, not before it.
3. **A hardware Enter does the same.** `input keyevent 66` into the title
   inserted no line break and handed off; the next character typed landed at
   the end of the body. This is the check the plan wanted done on a desktop
   build; Android's key event goes through the same engine-side path, so it
   answers the same question one platform earlier.
4. **A long title wrapped over three lines** and pushed the body down, with
   no horizontal scrolling.
5. **On a 30-line note the handoff scrolled to the bottom**, landing on the
   last line with the caret above the strip. The estimated-extent risk in the
   plan did not bite: one jump reached the true bottom.

**Not checked: Linux desktop and web.** This machine has no input-injection
tool (`xdotool`/`ydotool` are absent) and installing one is not this task's
to do, so the desktop app could be built but not driven. What that leaves
unverified is one thing: whether the GTK and browser text input plugins turn
Enter into `performAction` the way Android's does. Recorded in
`50-result.md` as the one open check.

The emulator was left as it was found: the typed lines undone, the test
title deleted, the note back to an empty title and a body of `frst`.

Status `in-progress` → `review`.
