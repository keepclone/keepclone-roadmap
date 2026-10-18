# Test what the list says when a screen over it could not be opened

# Abstract

When a screen opened over the notes list fails, the list says "That
screen could not be opened. Try again.", and no test checks it. The
sentence could go, change or be said twice with every test green.

# Context

Found in `T071`'s review, 2026-09-27; `T071` routed every push over the
list through `_runCovered`, which is where the sentence lives.

```yaml
at b7895fdc:
  mobile/lib/notes/list/notes_list_screen.dart:
    343-346 _runCovered: _covered(route) answers false when the route
      threw; then _say('That screen could not be opened. Try again.')
    332-336 _pushAndDrainOnReturn: the list's own pushes (a card's tap,
      the +, the labels screen, a returned note) go through _runCovered
    898, 909, 1018: the sync surfaces are handed _runCovered too
    810-811, 816-817: the account and settings say their own sentences
  mobile/lib/notes/list/open_notes_view.dart:292-303 pausedDuring:
    catches what the route threw, logs it SEVERE with its stack trace,
    resumes the view in a finally, answers false
  tests: grep for the sentence over mobile/test finds nothing.
    Closest: notes_list_selection_test.dart, group 'the destinations',
    T062's account and settings tests (1242-1313), which make the
    injected onAccount / onSettings throw
```

Decided while preparing (defaults, open to veto in `30-plan.md`):

- **A screen fails to open because the push throws.** The list calls
  `Navigator.of(context).push(...)`; the test hosts the list under a
  navigator whose `push` throws. A pushed screen whose build throws
  does not reach the sentence: `push` returns before the screen is
  built, and a build error never rejects its future.
- **The route is a card's tap.** One line says the sentence for every
  caller of `_runCovered`; the sync surfaces reach the same line.

Not `T063` (one spelling of shared widgets and sentences) nor `T083`
(fakes that answer what the core would not): nothing here is copied or
faked wrong, it is simply unasserted.

# Goal

A widget test opens a screen over the list that cannot be opened, and
shows what the person sees and what the developer gets: the sentence,
once; the list still drawing changes; the throw in the log.

# Acceptance Criteria

- When a screen over the list cannot be opened, the list shows "That
  screen could not be opened. Try again." in one snack bar, and nothing
  else is said for that failure.
- After that failure the list still draws a change made elsewhere.
- The failure leaves one `SEVERE` log record carrying what was thrown
  and its stack trace, and no note text.
- Each of these is held by a widget test in `mobile/test/notes/list/`
  that fails when what it guards is taken out of the code.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/list/notes_list_screen.dart:343-346` at b7895fdc
- no match for the sentence under `mobile/test/` at b7895fdc
- `T071`'s review, 2026-09-27
- `NavigatorState.push` in the Flutter `mobile/.fvmrc` pins: adds the
  route and returns `route.popped`; the route's page is built later
