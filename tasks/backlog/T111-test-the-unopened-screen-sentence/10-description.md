# Test what the list says when a screen over it could not be opened

# Abstract

When a route pushed over the notes list ends by throwing, the list says
"That screen could not be opened. Try again." No test anywhere says it,
so the sentence could go, change or be said twice without a test going
red. The two siblings beside it ("Your account could not be opened",
"Settings could not be opened") share the shape; the account one is
asserted in the auth slice's own test.

# Context

Found in `T071`'s review, 2026-09-27; `T071` routed every push over the
list through `_runCovered`, which is where the sentence lives.

```yaml
at b79caf1f:
  mobile/lib/notes/list/notes_list_screen.dart:283-286 _runCovered:
    _covered(route) answers false when the route threw
    (OpenNotesView.pausedDuring); then _say('That screen could not be
    opened. Try again.')
  :740, :746 the account and settings pushes say their own sentences
  tests: grep for the sentence over mobile/test finds nothing;
    mobile/test/auth/account_screen_test.dart:230 asserts
    'could not be opened' for the account's
```

Not `T063` (one spelling of shared widgets and sentences) nor `T083`
(fakes that answer what the core would not): nothing here is copied or
faked wrong, it is simply unasserted.

# Goal

A widget test drives a push over the list that throws and asserts the
sentence is said once, and the list is resumed under it.

# Acceptance Criteria

- A test in `mobile/test/notes/list/` makes a covered route throw (the
  sync surfaces' run, or a pushed screen whose build throws) and finds
  "That screen could not be opened. Try again." once; red with the
  `_say` line removed.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/list/notes_list_screen.dart:283-286` at b79caf1f
- no match for the sentence under `mobile/test/` at b79caf1f
- `T071`'s review, 2026-09-27
