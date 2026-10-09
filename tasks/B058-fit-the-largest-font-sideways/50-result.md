# B058 — result

## Commit

Committed on `fix/B058-fit-the-largest-font-sideways`, tip `6e5328ee`
(three commits on `69dc4fa2`):

```
fix(auth): let the kit, the auth dialogs and the join form fit the largest font sideways
fix(auth): give the rename field room, and fit the last passphrase label
test(auth): focus each join field where it is drawn, sideways
```

Taken over by the lead's brief: the status changes (`roady task start`
was the lead's; no `roady task` command run here, nothing committed in
the store), the commit (made here, no message proposed), and
escalation (three signals to the lead, in place of the maintainer). The lead
decided all three; the decisions are in 40-log.md, open to the
maintainer's veto.

## Summary

At font scale 2.0, sideways:

- every auth `AlertDialog` left after T063 is `scrollable: true`: the
  kit and its could-not-open form, the kit offer's question and "could
  not be made", the rename dialog. Title and words scroll, buttons
  stay. The passphrase removal is `confirmStep` since T063 and needed
  nothing.
- "Recovery code or passphrase" is "Recovery code", helper "Your
  passphrase works here too. Leave empty when creating a new
  account."; "Current passphrase or recovery code" is "Current
  passphrase". `SecretField` lets its helper wrap (`helperMaxLines`).
- `largest_font_sideways_test.dart` holds each dialog and form at
  `TextScaler.linear(2.0)` on the test phone sideways, with Gboard's
  measured 686 px and the 63 px status bar, in Roboto.

The lead's three decisions:

- The rename dialog alone scrolls its buttons with its field (V1
  amended).
- "Repeat the new passphrase" is "Repeat passphrase" (V3 and the
  Boundary amended).
- A field moving into another field's place is accepted (criterion and
  V7 amended). Its eye may move too: a stray tap on it only focuses or
  reveals a field and sends nothing. No button that sends, saves or
  creates moves.

## Acceptance Criteria

| criterion | evidence | holds |
| --- | --- | --- |
| kit: words scroll, buttons on screen, every kit line reachable, both purposes | `the recovery kit … shown as newDevice / reminder, scrolls to its last line`: no overflow, the kit's last line inside the scroll area at its end, both buttons on screen. Base: overflowed by 221 / 333 px. `a drag that starts on the kit scrolls it`: passes; fails on the base | yes |
| rename, keyboard up: no overflow, field on screen, buttons reachable (V1 exception) | `shows its field, above the keyboard`: passes; fails on the previous fixed-button dialog; base overflows by 66 px. `reaches Save by scrolling`: passes. Device frames `B058-device-8` (field shown) and `-9` (Save after one scroll) | yes |
| other auth dialogs read to the last word, buttons on screen | four tests pass (could-not-open kit, offer question, "could not be made", passphrase removal). On the base the first three fail only because there is no scroll area: their words were already whole on this phone. The removal also passes on the base (T063) | yes |
| every label and helper whole, upright and sideways | join form and passphrase screen, both orientations: four tests pass. The base fails on "Recovery code or passphrase" and "Current passphrase or recovery code". "Repeat the new passphrase" failed at `335d7a8a`. Frames `B058-4`, `B058-8`, `B058-device-0` | yes |
| a widget test per screen and dialog at 2.0 sideways | `mobile/test/auth/largest_font_sideways_test.dart`: 22 tests, none skipped | yes |
| focusing a join-form field moves no control that acts into a field's old place; B063's tests unchanged | 9 cases: each field from the top or the end, with the keyboard already up or opening, plus the recovery field focused with the API key at the top. Each case scrolls by as little as brings the field's input line whole between the status bar and the keyboard, taps it there, checks the field has the focus, then checks no button outside a field is drawn where a field was before the tap. A sending `TextButton` put under the API key field turns the four API key cases red; without the scroll, 7 cases fail on the focus check (40-log.md, Review round 1). B063's two position tests pass with only the label string changed. The recovery field and its eye do rise into the API key's place (`B058-device-2`/`-3`): accepted | yes |
| analyze and test clean | below | yes |

## Changes

```yaml
mobile/lib/auth/recovery_kit_dialog.dart:  both AlertDialogs scrollable
mobile/lib/auth/offer_recovery_kit.dart:   _AskFirst, _CouldNotBeMade scrollable
mobile/lib/auth/devices_screen.dart:       _NameADevice scrollable, its buttons
                                           in the scroll with its field
mobile/lib/auth/connect_screen.dart:       label "Recovery code", the new helper
mobile/lib/auth/passphrase_screen.dart:    labels "Current passphrase",
                                           "Repeat passphrase"
mobile/lib/auth/widgets/secret_field.dart: helper wraps (helperMaxLines);
                                           doc says a label is one line
mobile/test/auth/largest_font_sideways_test.dart: new, the tests above
mobile/test/auth/connect_screen_test.dart, passphrase_screen_test.dart:
                                           the label strings in finders
mobile/doc/architecture/auth.md:           two traps (a dialog that does
                                           not scroll; a label is one line)
                                           and the column trap's sideways
                                           paragraph
```

## Tests

```yaml
fvm dart format .:    Formatted 234 files (0 changed)
fvm flutter analyze:  No issues found!
fvm flutter test:     01:21 +2021: All tests passed!  (none skipped), on 6e5328ee
cairn arch check:     no findings
base run of the new file (labels mapped to the old strings, run
                      at 1f9302b9, before the position cases focused
                      their field): 13 fail, 8 pass; the passes are
                      the passphrase removal and 7 of the 8
                      button-position cases
position cases at 6e5328ee: a sending button under the API key
                      field fails the four API key cases; without the
                      scroll into view, 7 fail on the focus check
by hand:              B058_sideways AVD (1080 x 2400, 420 dpi, Gboard
                      docked, system font 200 %, sideways), debug build
                      of the branch with the core cross-built: join form
                      labels whole, each field focused, kit offer and kit
                      read to the end, rename dialog with the keyboard.
                      One account was made on the shared stack at :8080
                      for it.
```

Frames: `artifacts-335d7a8/` — widget-test frames `B058-1` to `B058-8`
light and dark, the scratch test, and device frames `B058-device-*`.

## Documentation

`mobile/doc/architecture/auth.md`: "An `AlertDialog` that does not
scroll cuts its words at a large font" and "A field's label is one
line; the rest goes in the helper", both traps; the column trap says
what holds sideways and what does not. `SecretField`'s doc names the
one-line label.

## Follow-up

- The `B058_sideways` emulator is still in `~/.android/avd/`. The lead
  removes it.

# Noticed
- The kit frames (B058-1, B058-2) draw the kit as black boxes because the frames test loads no monospace font; the layout still reads (reviewer, nit).
- mobile/doc/architecture/auth.md line 248 is 107 characters where the page wraps at about 76 (reviewer, nit).

Tip after the lead's rebase onto aea760ac: `b3bf7035` (three commits, the same change as 6e5328ee).
