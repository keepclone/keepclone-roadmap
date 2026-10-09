# Log

- 2026-10-09 lead: prepared with no signal, readied. Launched after T063 lands: T063 folds the passphrase removal and the kit offer questions into its shared dialog on the same lines B058's V5 touches; the executor checks V5 against the tree after T063. The preparer's rename-dialog-under-keyboard check is left to the executor (plan V7).

## Execution, 2026-10-09 (executor under the lead)

Branch `fix/B058-fit-the-largest-font-sideways` from `b2d52235`, tip
`335d7a8a`, one commit.

### Assumptions, checked against `b2d52235`

```yaml
seven AlertDialogs, only confirm_step scrollable:
  broken by T063. Five are left in the slice: the kit and the
  could-not-open kit (recovery_kit_dialog.dart), _AskFirst and
  _CouldNotBeMade (offer_recovery_kit.dart), _NameADevice. The
  passphrase removal is confirmStep now (lib/shared/confirm_step.dart,
  scrollable). V5 still covers the could-not-open kit, the offer's two
  and the passphrase label; the removal needed nothing.
SecretField used by connect and passphrase only:  held
the two long labels, once each in lib, only in the two test files,
  none in mobile/tool:  held
_aPhone, _openTheKeyboard, _positions:  held
textScaleFactorTestValue reaches the screens through CoreHarness:  held
the kit reached from the account and devices screens:  held; the new
  test opens it through showRecoveryKitDialog directly instead
```

### The keyboard and the test phone

Gboard docked sideways, measured on a separate AVD (`B058_sideways`,
1080 x 2400 at 420 dpi, `hw.keyboard=no`; the shared emulator-5554
was in use by another session and was not touched): the IME inset is
**686 px** (`dumpsys window`: ime frame `[0,394][2400,1080]`), and the
status bar 63 px. That leaves 150 dp between them on the test phone,
126 dp below the status bar. Both numbers are in the test.

### The test font cuts every label

The test font draws every glyph one em wide, about twice Roboto. At
2.0 it cuts even "Server address", so "is this label whole" cannot be
asked of it. `largest_font_sideways_test.dart` loads Roboto from the
pinned Flutter (`$FLUTTER_ROOT/bin/cache/artifacts/material_fonts`;
`flutter test` sets `FLUTTER_ROOT`). No change outside the test file.

### Plan corrections

- The sideways position test went into `largest_font_sideways_test.dart`
  instead of beside B063's in `connect_screen_test.dart`: it needs the
  same Roboto, phone, keyboard and status bar as the rest, and one
  copy of the measured numbers. B063's tests are untouched apart from
  the label string.
- The helper wraps through `helperMaxLines: 8`. Flutter's `helper:`
  widget would wrap freely but gets no helper style
  (`input_decorator.dart` `_buildHelper`), so the style would have to
  be rebuilt by hand.

### Signal 1, V7: focusing the recovery field lifts it into the API key's place

Sideways at 2.0 with Gboard up, only one field fits above the
keyboard, and the reveal puts the focused field at the top of what is
left. With the API key field at the top and the keyboard closed, a tap
on the recovery field lifts it, eye and all, into the place the API
key field was drawn: device frames `B058-device-2-*` and
`B058-device-3-*`, the eye at `[1625,137][1751,263]` in both. The
buttons never move onto a field (the test holds that for each field,
from the top and the end, keyboard up and opening).

Tried the plan's fix, the space under the API key field: 24 dp still
overlaps, 32 dp cures the from-the-end case and not the API-key-at-
the-top one, so the space cannot cure it. Reverted. The two cases are
in the test, skipped with the reason. Options for the lead: accept the
field's own move (a tap that was meant for the API key lands in the
recovery field or reveals it; nothing is sent); or a fix outside V7
(turn off the reveal's scroll for these fields, a sideways layout).

### Signal 2: the rename field has no room beside the keyboard

With the buttons fixed (V1), the dialog gets 150 dp minus 48 dp of
inset padding, the buttons take most of that, and the title and field
get 30 dp in the test and 16 px on the emulator
(`B058-device-7-rename-keyboard-up.png`: only Cancel and Save show).
No overflow, both buttons on screen; the field cannot be seen. This
is the plan's Risk 2 on the measured keyboard. The field part of the
criterion is in the test, skipped. Options: V1's other way for this
dialog (the buttons scroll with the field), or a full-screen dialog
sideways.

### Signal 3: "Repeat the new passphrase" is cut at 2.0, upright and sideways

Frame `B058-8-passphrase-fields-light.png`. The criterion asks for
every label of the passphrase screen whole; the Boundaries allow only
the two labels and the one helper to change. Measured with Roboto at
2.0: "Repeat passphrase" and "Confirm passphrase" fit both ways;
"Repeat the passphrase" and "New passphrase again" do not. The
passphrase-screen label test is skipped; unskipped, it fails on
"Repeat the new passphrase" only, after passing "Current passphrase"
and "New passphrase". Recommendation: "Repeat passphrase", one line,
then drop the skip.

### Finding on the base

The could-not-open kit, the offer's question and "could not be made"
are whole at 2.0 on this phone before the change too (their tests fail
on the base only for want of a scroll view). They are scrollable now
for a shorter screen or a larger font.

### Frames

`artifacts-335d7a8/` in this task's directory, drawn from `335d7a8a`:
`B058-1` to `B058-8`, light and dark, by `B058-frames_test.dart`
beside them (Roboto and MaterialIcons from the pinned Flutter; run from
`mobile/test/`, then moved out). Device frames from the `B058_sideways`
AVD at system font 200 %: `B058-device-0` (join form, keyboard down),
`-1` (API key focused), `-2` (API key at the top, keyboard down), `-3`
(recovery focused), `-7` (rename, keyboard up). The device frames of
the kit are left out: they show a live key of an account on the shared
stack.

- 2026-10-09 lead: the executor stopped at tip 335d7a8a with three signals (plan V7 and Risk 2). Lead's decisions, not reviewed, open to veto: (1) sideways with the keyboard up, tapping the recovery field lifts it, eye included, into the API key field's place: accepted, because a stray tap there only focuses or reveals a field and sends nothing; the criterion reads "no control that acts moves"; (2) the rename dialog sideways with the keyboard up leaves no room for its field under fixed buttons: that one dialog scrolls its buttons with the field (V1's other way), so the field is seen first and Save is reached by scrolling or the keyboard's action; (3) "Repeat the new passphrase" is cut at 2.0: the Boundary is widened to that one label, which becomes "Repeat passphrase", and the skip is dropped. No RFC: no rule, no data, a look inside a bug fix. The executor made a second emulator B058_sideways and one account on the shared stack for its device check.

## Round 2, the lead's decisions on Signals 1 to 3

Second commit `1f9302b9` on the branch.

- Signal 1: kept as it is. The position tests now check that no
  control that acts (a `ButtonStyleButton` outside a field) lands in a
  field's old place. A field's eye is left out. The two skipped cases
  pass. The criterion and V7 now say "no control that acts".
- Signal 2: the rename dialog's buttons are an `OverflowBar` inside
  its scrolling content. On the emulator the field is revealed as
  Gboard opens and the title scrolls off (`B058-device-8`). Save is one
  scroll away (`B058-device-9`). In a widget test, one jump to the full
  inset left the field unrevealed. When the inset grows over 40 frames,
  as Android animates it, the field ends inside the scroll area, as on
  the device. The test opens the keyboard that way. On the previous
  dialog, "shows its field" fails.
- Signal 3: "Repeat passphrase", in the screen and in every finder in
  `passphrase_screen_test.dart`. The label test is unskipped and
  passes both ways.
- Frames `B058-9-rename-*` (light, dark) were added to
  `artifacts-335d7a8/`, drawn from the tree of `1f9302b9`, with the
  scratch test updated beside them. Device frames `B058-device-8` and
  `-9` were added too.

- 2026-10-09 lead: round-2 executor tip 1f9302b9 over b2d52235; rebased onto 69dc4fa2 (main after T030) with no conflict, tip 8180d51d (two commits); reviewed at 8180d51d. The frames under artifacts-335d7a8/ were drawn before the rebase.

- 2026-10-09 lead, review round 1: exit back, 2 blocking findings (two old labels in passphrase_screen_test.dart lines 248 and 250 brought in by the lead's rebase, so the suite is red; the sideways position test taps fields off screen with warnIfMissed false and never focuses the API key), 2 non-blocking, no RFC; the reviewer ran every probe but a device. The lead fixed the rename criterion's wording in the description (finding 3) and hands round 2 to a fresh executor, the first one's context being spent.
