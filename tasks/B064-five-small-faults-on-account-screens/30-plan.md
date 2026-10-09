# B064 plan: five small faults on the connect and account screens

All five are still in the tree at `3d04d23a`; none was fixed by a later
task, and none is larger than small. The work is in `mobile/lib/auth`,
its tests and `mobile/doc/architecture/auth.md`.

## Open to veto

Defaults taken in preparation, under a lead, without the maintainer.

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | **Enter moves to the next field on every secret field that has one after it**: on the passphrase screen "Current" → "New" → "Repeat" (the last keeps Enter = save); on the connect screen "API key" → "Recovery code" (fold-in) | One cause (`SecretField` has no next action), one fix, files the task already edits. Android's own `EditText` picks "Next" by itself when another field follows, so every Android form, Google's sign-in included, behaves this way | Only "New" → "Repeat", as the criterion names; the other two stay a keyboard that closes |
| V2 | `SecretField` **names the field Enter moves to** (a `FocusNode`), rather than taking Flutter's `TextInputAction.next` default | Flutter's default for "next" is `focusNode.nextFocus()` (`widgets/editable_text.dart:3784-3785` in the pinned SDK), which walks reading order; the field's own reveal toggle is a focusable `IconButton` beside it, so the walk is expected to land on the eye and close the keyboard. The executor's test shows which | `TextInputAction.next` alone, if the test shows the walk reaches the next field; or take the eye out of traversal (a hardware keyboard's Tab could no longer reach it) |
| V3 | **The rename hint is `Enter device name`** | Keep's own text fields hint with an instruction: the label sheet says "Enter label name", the label list "Create new label". The dialog renames any device in the list, so this phone's model would be wrong on another device's row; the server keeps no model | This phone's model on its own row only (a platform call or `device_info_plus`, a new dependency, for one hint); no hint at all |
| V4 | **Any edit of the address clears the sentence under the form**, whatever said it — a test, a join refusal, "Enter a full address", or "Your account was made…" | The form and every answer it showed are gone the moment the address changes (`_addressChanged`'s own doc: "A changed address invalidates everything the old one answered"); Google's sign-in takes its "Couldn't find your Google Account" away as soon as the email is edited. The made account is not lost: its key stays in hand (`_keyOfTheNewAccount`) and "Join the account just created" is offered again once the server answers | Keep the "Your account was made…" sentence through an edit |
| V5 | **The caution wears a struck-through padlock (`Icons.no_encryption_outlined`) in `colorScheme.error`** | The icon says the sentence's first words ("This address is not encrypted"), the colour says caution; Firefox marks a page that is not encrypted with a struck padlock, Chrome with a red "Not secure". Today's tertiary renders green in this amber-seeded scheme. Scheme colours only (`mobile/CLAUDE.md`, Theming): there is no warning role, and a hard-coded amber is a bug in one brightness. **Shown to the maintainer rendered before it ships** (criterion; Risks) | B: the open padlock in `error`; D: a warning triangle in `error` (Chrome's shape); E: a triangle in `onSurfaceVariant` (neutral, reads as information) |
| V6 | **Before the create question opens, the focused field gives up its focus**, at the call site in `connect_screen.dart`, not in `confirmStep` | The question is about making an account, not about a field; native Android leaves the keyboard as it was when a dialog closes. In `confirmStep` it would also change the notes-side questions `T063` routes through it (the editor's delete, a label's delete), where going back to the field being typed in is right | Inside `confirmStep`, for every question (`T063`'s shared file after it lands) |
| V7 | **Fold-in: the same for "Remove the passphrase?"** on the passphrase screen | Same fault: the keyboard comes back over the form after Cancel; same file as V1, one line beside it | Leave it; file it |

## Analysis

At `3d04d23a`, all under `mobile/lib/auth/`:

```yaml
1. passphrase_screen.dart _form:
   254-259  SecretField "Current passphrase or recovery code" (hasOne)
   262-267  SecretField "New passphrase" - no onSubmitted
   269-274  SecretField "Repeat the new passphrase", onSubmitted: _save
   widgets/secret_field.dart 13-65: TextField with no textInputAction
     and no focusNode; onSubmitted calls widget.onSubmitted. A single
     line field's default action is done: Enter closes the keyboard
   connect_screen.dart _joinForm 340-345: "API key", no onSubmitted
     (V1's fold-in); 347-354 the recovery field, onSubmitted: _connect
2. devices_screen.dart _NameADevice.build: 274
     InputDecoration(hintText: 'Pixel 8'). The dialog is opened by
     _rename (78-89) from every _DeviceTile's onTap, this device's and
     the others'
3. connect_screen.dart _addressChanged 86-92: clears _server and
   _keysAreMissing, not _said. _said is set by _testConnection
   (_typeAnAddress, refusalSentence, _wentWrong), _connect, _refused
   and _stopWith, and drawn under the form at 317-325
4. connect_screen.dart _CleartextCaution 434-458:
   443  Icon(Icons.lock_open_outlined, color: colorScheme.tertiary);
   AppTheme (lib/app_theme.dart) seeds both brightnesses from amber,
   whose tertiary is green
5. connect_screen.dart _askForANewAccount 169-185: confirmStep with
   the focus where it was. On Cancel the dialog's route pops and the
   screen's route takes its focus back, restoring the field that had
   it, which opens the keyboard (B063's 50-result.md, Follow-up 1,
   step 4 on emulator-5554)
   passphrase_screen.dart _remove 124-155: the same, through its own
   AlertDialog today and through confirmStep after T063 (its V9)
Flutter, pinned SDK (mobile/.fvmrc):
   editable_text.dart 3780-3788: with no onEditingComplete, "done"
     unfocuses, "next" calls focusNode.nextFocus()
   focus_manager.dart 927-935: unfocus() with the default disposition
     (scope) clears the enclosing scope's focus history, so nothing is
     left for a later restore to return to
```

## Implementation Strategy

```yaml
1, V1, V2:
  SecretField gains two optional parameters: its own focusNode, and
  the node Enter moves to. With the second set, the field's keyboard
  action is "next" and Enter puts the focus on that node; without it,
  the field is as today (done, onSubmitted). Names: the executor's,
  one concept one name
  passphrase screen: FocusNodes for New and Repeat, disposed with the
  State; Current -> New (when shown), New -> Repeat
  connect screen: a FocusNode for the recovery field; API key -> it
2, V3:
  the hint's words only
3, V4:
  _addressChanged also sets _said to null. _keyOfTheNewAccount is
  left alone
4, V5:
  the icon and the colour token only; the sentence and its layout stay
5, V6, V7:
  the focused field is unfocused before the question is pushed, so the
  route has no field to give focus back to. In connect_screen.dart
  inside _askForANewAccount after _asking is set; in
  passphrase_screen.dart before _remove's question
```

Rejected on the way: the device's model as the hint (V3); a
`confirmStep` parameter for focus (V6, the other way, as a flag every
caller must think about); making the reveal toggle skip traversal (V2).

A caution: `FocusScope.of(context).unfocus()` unfocuses the route's
scope node, and focus_manager.dart's clear then hits the scope *above*
it, which may leave the field in the route's own history to be
restored. Unfocusing the focused node itself is what clears the right
history. The test decides; this is a note, not the method.

## Files to Modify

```yaml
mobile/lib/auth/widgets/secret_field.dart:  the two parameters (1);
  its doc says what Enter does with and without the next node
mobile/lib/auth/passphrase_screen.dart:  the focus nodes and the
  three fields (1, V1); unfocus before "Remove the passphrase?" (V7)
mobile/lib/auth/connect_screen.dart:  the recovery field's node and
  the API key's next (V1); _addressChanged (3); _CleartextCaution's
  icon (4); _askForANewAccount (5)
mobile/lib/auth/devices_screen.dart:  _NameADevice's hint (2)
mobile/test/auth/passphrase_screen_test.dart:  Enter moves on (1, V1);
  Cancel on remove leaves the keyboard shut (V7)
mobile/test/auth/connect_screen_test.dart:  Enter in API key moves on
  (V1); an edit clears the sentence (3); Cancel leaves the keyboard
  shut (5)
mobile/test/auth/secret_field_test.dart:  only if the parameters need
  a claim the screens' tests do not make
mobile/doc/architecture/auth.md:  "Making an account asks first" says
  Cancel leaves the keyboard shut; a trap section for the focus a
  dialog gives back (binds connect_screen.dart and
  passphrase_screen.dart); and, if the test shows the eye takes
  "next", a trap for it bound to secret_field.dart
```

## Task Checklist

1. Check the assumptions below; a broken one is a line in `40-log.md`.
2. Render V5's candidates for the maintainer (Risks: the rendering).
   The default ships unless the lead brings back another pick.
3. `SecretField`'s parameters; the passphrase and connect fields.
   Claims: Enter in each non-last field puts the focus in the next
   field and the keyboard stays open; Enter in the last still does
   what it did (save, connect).
4. The rename hint. Claim: an emptied rename field shows the new
   hint, on this device's row and another's.
5. `_addressChanged`. Claims: after a failed test, one edit of the
   address removes the sentence; the key of a just-made account
   survives an edit (the existing "is joined again with the key it
   already holds" stays green).
6. The caution's icon and colour.
7. The unfocus before both questions. Claims: after Cancel no text
   field has focus and no keyboard is asked for; Yes still sends
   exactly what it sent (B063's tests stay green).
8. `auth.md`: the sentence and the trap(s).
9. Product checks, below.

## Boundaries

- **`confirmStep` is not touched** (`widgets/confirm_step.dart`, or
  `lib/shared/confirm_step.dart` after `T063`): V6.
- **`_keyOfTheNewAccount` and `_asking` keep their behaviour.** An
  address edit must not drop the key of a made account: that is the
  second account `B063` exists to prevent.
- **`SecretField`'s pinned properties stay** (`auth.md`, "Every
  property of a secret field is pinned by hand"): no default comes
  back, `autofillHints` stays empty.
- **No word changes** beyond the hint (V3). The caution's sentence,
  the labels and the helpers are as the tree has them (`B058` owns
  the labels and helpers).
- **No layout change**: the column, the caution's `Row`, the dialog's
  shape (`B058` makes the rename dialog scrollable; `B061` the
  screens' bodies).
- **No new dependency**, no platform call.
- **Out:** the rename dialog's title "Name this device", shown on
  every row (Risks); the address field's Enter, which already tests
  the connection.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

`mobile/tool/golden_path_check.py` closes the keyboard and taps
"Create a new account instead" by its label; nothing it taps changes.
A device walk of the five is the lead's call.

Assumptions about the tree, for the executor to check:

- `SecretField` is used only by `connect_screen.dart` and
  `passphrase_screen.dart`.
- `_said` is the only sentence the connect screen draws under the
  form, and `_addressChanged` is the address field's only
  `onChanged`.
- `'Pixel 8'` in `mobile/lib` is only the rename hint; in
  `devices_screen_test.dart` it is a fixture's device name, not the
  hint.
- No test finds the caution by `Icons.lock_open_outlined`.
- `T063` has landed: `confirmStep` is `lib/shared/confirm_step.dart`
  and `_remove` asks through it. If not, V7's line goes before the
  inline `showDialog`.
- `B058` has landed: the recovery field's label is "Recovery code"
  and the passphrase screen's first label "Current passphrase". Tests
  find the fields by the labels the tree has.

## Shared with tasks in flight

```yaml
T063 (in progress): one shared question, panel and sentences
  connect_screen.dart - T063 changes confirmStep's import; B064 adds
    a line in _askForANewAccount. Near, not the same lines
  passphrase_screen.dart - T063 rewrites _remove onto confirmStep (V9)
    and _CouldNotRead; B064 adds the unfocus at _remove's top (V7)
  mobile/doc/architecture/auth.md - T063 the paragraph naming
    confirm_step.dart (184); B064 the sentence above it and a new
    trap section
  order: T063 first
B058 (ready): the largest font sideways
  secret_field.dart - B058 the helper's wrap and the doc; B064 two
    parameters in the same constructor and TextField
  passphrase_screen.dart - B058 the first field's label; B064 the
    same SecretField call (its next node)
  connect_screen.dart - B058 the recovery field's label and helper;
    B064 the same call (its node) and the API key's
  devices_screen.dart - B058 _NameADevice scrollable; B064 its hint,
    three lines below
  connect_screen_test.dart, passphrase_screen_test.dart - B058's
    finders by label
  auth.md - B058 adds trap sections; B064 others
  order: B058 first; B064's hunks are each one parameter or one line
    on top of it
B061 (ready): only the body: lines of passphrase_screen.dart and
  devices_screen.dart; nothing in common. Any order
B062 (being prepared): devices_screen.dart _DeviceTile and
  _ApiKeyTile; nothing in common. Any order
B059 (prepared): recovery_kit_dialog.dart; it keeps off
  secret_field.dart. Nothing in common
```

## Risks

- **The rendering (V5).** The criterion asks for the maintainer to
  see the caution before it is chosen. The scratch test that draws
  candidates A-E (today, B, C, D, E of V5) under the address field in
  both brightnesses with the real `AppTheme` is in the lead's report
  as `B064-caution_test.dart`; it is never committed. A different
  pick is a one-token change in step 6.
- **`next` reaches the eye (V2).** If Flutter's walk lands on the
  reveal toggle, a plain `TextInputAction.next` passes a test that
  only checks the keyboard action, and closes the keyboard on a
  phone. Shown by a test that checks which field has the focus after
  Enter.
- **Unfocus on the wrong node (V6).** The keyboard comes back after
  Cancel on the device while a test that only checks the dialog is
  gone passes. Shown by a test that checks focus and the test text
  input's visibility after Cancel, with a field focused before the
  tap.
- **The rename title.** "Name this device" is the title on every
  row, and on this screen "This device" means the phone in hand. Not
  this task (Boundaries); one line under Noticed in the result.
