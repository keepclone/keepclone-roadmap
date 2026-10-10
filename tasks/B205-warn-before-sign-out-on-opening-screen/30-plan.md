# Plan — B205

## Open to veto

| # | Default taken | Rejected alternative |
|---|---|---|
| 1 | One shared question, `confirmSignOut`, in `mobile/lib/auth/widgets/confirm_sign_out.dart`, asked by both ways out, with the account screen's words unchanged | A second copy of the words in `opening_screen.dart`: the two drift, and `B204` has to change both. Or words written for the opening screen (its "stops syncing at once" is odd where nothing was syncing): two texts for one loss, for a sentence that is still true |
| 2 | The opening screen always warns; it reads nothing first | Read what waits and warn only then: the core refuses every status read while the account is not open (`AccountNotOpen`, `session.rs` `out_of_phase`), so it needs a core message change; whether and how to count is `B204`'s |
| 3 | After a confirmed sign-out the opening screen says nothing new, as today; the route moves to the connect screen | Add the account screen's snackbar ("This device is signed out. …"): the two ways out would end alike, but it is not what this task's loss is about. One line under "Noticed" if the executor sees it matter |

No signal for the lead: the task closes a data loss and changes no
decision.

## Analysis

At `f7f7c30f`:

```yaml
mobile/lib/auth/opening_screen.dart:
  45-63    _open: sets _busy and clears _said; B040 rewrites it
  65-73    _stopWith(sentence): _busy off, _said set; null draws
           "Opening your account…" and hides both buttons
  75-86    _signOut: _busy on, core.signOut(), no question, no guard
           against a second tap
  110-118  Try again and Sign out, both disabled while _busy
mobile/lib/auth/account_screen.dart:
  171-213  _signOut: returns if _busy, sets _busy, then confirmStep
           (178-189), then core.signOut(), a snackbar, popUntil
mobile/lib/shared/confirm_step.dart:
  confirmStep(context, title, message, action) -> Future<bool>;
  Cancel, the barrier and back all answer false
mobile/lib/notes/editor/widgets/confirm_trash.dart,
mobile/lib/notes/labels/widgets/confirm_label_delete.dart:
  the existing shape for one named question over confirmStep
mobile/test/auth/opening_screen_test.dart:
  61-73    'signing out from a failed open takes the device off' taps
           Sign out and expects Command.signOut at once
mobile/test/auth/account_screen_test.dart:
  401-432  'signing out' group: the question, two taps ask once,
           confirmed signs out
```

Cancelling must not go through `_stopWith`: `_stopWith(null)` clears the
reason and draws "Opening your account…" with no buttons, which would
strand the person.

## Implementation Strategy

1. Move the account screen's `confirmStep` call, words unchanged, into
   `confirmSignOut(BuildContext context)` in
   `mobile/lib/auth/widgets/confirm_sign_out.dart`. Its doc comment
   says both ways out ask it, and that the count is `B204`'s.
2. The account screen's `_signOut` calls it in the same place. Nothing
   else there changes.
3. The opening screen's `_signOut`: return if `_busy`; set `_busy`
   before the first `await` (the "One pop, ever" shape in `auth.md`);
   ask `confirmSignOut`; after it, re-check `mounted`; on no, turn
   `_busy` off and keep `_said`; on yes, run today's body unchanged.

## Files to Modify

```yaml
mobile/lib/auth/widgets/confirm_sign_out.dart:  new; the one question
mobile/lib/auth/account_screen.dart:            the call site only
mobile/lib/auth/opening_screen.dart:            _signOut and its doc
                                                comment only
mobile/test/auth/opening_screen_test.dart:      the claims below; the
                                                test at 61-73 answers
                                                the question
mobile/doc/architecture/auth.md:
  403      the row: Sign out asks the account screen's question first
  427-428  "One pop, ever": the same guard is on both sign-outs
mobile/doc/slices/auth/auth.md:
  the widgets/ line names the sign-out question both ways out ask
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Steps 1-3, with a widget test per claim, through the fake core:
   - on a failed open, `Sign out` shows the question, with
     "Changes that have not reached the server yet are lost." and
     `Sign out and delete`, and no `SignOut` has been sent;
   - cancelled, no `SignOut` is ever sent, and the reason, `Try again`
     and `Sign out` are shown and enabled;
   - confirmed, exactly one `SignOut` is sent;
   - two quick taps on `Sign out` show one question;
   - the account screen's `signing out` tests pass unchanged.
3. Docs above, and the doc comment on the opening screen's `_signOut`.
4. Frames for the maintainer's veto, from a throwaway widget test (not
   committed): the question over the opening screen after a failed
   open, in light, dark and at font scale 2. Write them into
   `artifacts-<tip>/` in the task directory (`<tip>` is the branch
   tip's short hash), with a `.gitignore` there, and say in the result
   how to make them again.
5. The product checks below.

## Boundaries

- **In `opening_screen.dart`, only `_signOut` and its doc comment
  change.** `_open`, `_stopWith`, `initState` and `build` stay as they
  are: `B040` rewrites `_open` and the buttons' drawing on top of this
  task, and its rebase should only meet `_signOut`.
- **The question's words do not change**, on either screen. Counting,
  and warning only when something waits, are `B204`'s.
- **No core change and no new command.** The opening screen sends no
  read before asking (row 2).
- **In `account_screen.dart`, only the `confirmStep` call moves.** The
  `_busy` guard and its order, the snackbars and `popUntil` stay.
- `mobile/lib/shared/confirm_step.dart` is not changed.
- No snackbar or new sentence after signing out from the opening
  screen (row 3).
- `frontend/` is not read for this.

## Definition of done

Product checks (`doc/toolbox.md`; `cairn arch check` is cairn's own,
for the new file's slice):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No phone or emulator step: until `B040` lands, `Sign out` after a
refused `Open` always fails on a device, and a failed open cannot be
produced on demand. Widget tests carry the claims; the frames carry the
look.

Assumptions about the tree at `f7f7c30f`:

- `opening_screen.dart` has no question in front of `core.signOut()`,
  and nothing outside `mobile/test/auth/opening_screen_test.dart` taps
  its `Sign out` (`no_secret_is_rendered_test.dart` pumps the screen
  and taps nothing; `phase_route_test.dart:336` is the account
  screen's).
- The account screen's sign-out words appear in no doc, so moving them
  changes no page but those listed.
- `mobile/lib/auth/widgets/` may reach `shared` (`cairn context` on the
  slice says `may reach shared mobile/lib/shared/**`).

## Risks

- **The second tap.** If `_busy` is set after the first `await`, two
  taps stack two questions; the two-taps test shows it.
- **A cancel that clears the reason.** Routing the no through
  `_stopWith(null)` hides both buttons; the cancelled test shows it.
- **`B040`'s rebase.** It edits the same `auth.md` row (403). Keep this
  task's edit to the `Sign out` words in that row, so the conflict is
  one line.
