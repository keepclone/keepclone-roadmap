# Log — B205

## Execution, 2026-10-10

Branch `fix/B205-warn-before-sign-out-on-opening-screen`, cut from
`f7f7c30f`. Under a lead: the lead runs `roady task start` / `review`
and the store commit; this session committed in keepclone with the
maintainer's permission passed on by the lead.

### The plan's assumptions, checked against the tree

```yaml
no question before core.signOut() on the opening screen, and only
opening_screen_test taps its Sign out:
  held. grep "'Sign out'" over mobile/test and mobile/tool:
  no_secret_is_rendered_test.dart:128 and phase_route_test.dart:336
  tap the account screen's; confirm_step_test.dart builds its own
  dialog
the account screen's sign-out words appear in no doc:
  held. grep "Changes that have not reached" and "Sign out and delete"
  finds account_screen.dart and two tests, no page
lib/auth/widgets may reach shared:
  held. cairn context: "may reach shared mobile/lib/shared/**";
  cairn arch check: no findings
```

### The two-taps test could not fail on a missing guard

With the `_busy` guard removed from the opening screen's `_signOut`,
the test that taps `Sign out` twice before a frame still saw one
question. The navigator absorbs every pointer from the moment it
pushes a route until its next frame (`NavigatorState`, an
`AbsorbPointer` it flips on push), so the second pointer never reaches
the button. A press that is not a pointer, TalkBack's
`SemanticsAction.tap`, does get through: a second test sends one in
the same frame, and without the guard it found two questions. Both
tests are kept: the pointer one is the criterion as a person meets it
and fails on the base; the TalkBack one is what fails without the
guard. `auth.md`'s "One pop, ever" now says this, and its `trap:`
block names both screens.

### Frames

Drawn from a throwaway test at `08c7fcf7` into `artifacts-08c7fcf7/`
(ignored by the task's `.gitignore`); the test was deleted after the
run. At font scale 2 the words scroll and the buttons stay below.

### Boundary note

`opening_screen.dart` also gains one import line for
`confirm_sign_out.dart`, outside `_signOut`; there is no other way to
reach the function. `B040`'s rebase meets that line and `_signOut`.
