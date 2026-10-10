# Plan - T060: walk the kit question and "could not be made"

Read at main `d212fdda` (T059 landed). Line numbers are left out on
purpose: search for the symbol.

## Open to veto

Prepared under a lead; the maintainer has not read these. Each is a
default; strike any.

```yaml
V1 one new scenario, through PhaseRoute (the open phase as the app
   draws it): the question is walked, "Show the kit" is tapped, the
   mint is refused with the poisoned text, "could not be made" is
   walked. Rejected: calling offerRecoveryKit from a stand-in button,
   as offer_recovery_kit_test does (reaches the dialogs, but not the
   way the app does, and the criterion says the phase opens).
V2 the existing open-phase scenarios keep kitSaved: true. Rejected:
   dropping it so the question shows in every list walk (each walk
   would first have to answer the question; two claims in one test).
V3 the answered-mint path (the kit dialog itself) is not walked here.
   It is the one place a secret is shown, already proven by "the kit
   dialog is the one place a secret is on screen", and from PhaseRoute
   it runs the real SecretCrossing, which needs the core library that
   fvm flutter test runs without. Rejected: a crossing parameter on
   PhaseRoute to reach it (a lib change for a claim already proven).
V4 the criterion "a refusal's text in either dialog" is sharpened in
   10-description.md: only "could not be made" has a refusal on its
   path; for the question the claim is that the walk reads its words
   while it is on screen. Rejected: keeping the wording (no refusal
   reaches the question, so no test could show it).
```

No signal: no ADR binds the test file (`cairn adr for`), nothing in
`lib/` changes, and no person using the app sees a difference.

## Analysis

```text
SD  the offer, as the app runs it
PhaseRoute._settle (move into open) ──▶ after the frame ──▶
  offerRecoveryKit ── settings read ── refused ──▶ asks nothing
                                    └─ kit saved ──▶ asks nothing
                                    └─ unsaved ──▶ _AskFirst
  "Show the kit" ──▶ recoveryKit() ── refused ──▶ _CouldNotBeMade
                                  └─ answered ──▶ kit dialog (secret)
```

- `_nothingShows` checks every `Text` and `SelectableText` in the tree
  for `_poison`; a dialog on the app's navigator is in that tree.
- `_core()` in the test file: `open` answers `Start` and `Phase` with
  open; `refusing` refuses every command left after the special cases,
  the settings read included; `kitSaved` sets `recoveryKitSaved`. No
  switch refuses the mint alone. `Command_RecoveryKit` is answered with
  `_Handle(_poison)` values today.
- A refused command reaches the offer as a thrown `CoreRefused`, whose
  `toString()` carries the `Failure` and so `_poison`
  (`lib/core/core_client.dart`). Interpolating the caught error into
  `_CouldNotBeMade` would show it.
- `offerRecoveryKit` is called from `_offerTheKit` in `main.dart`
  without a crossing, so it uses the real `SecretCrossing` (V3).
- `CoreHarness.pump` settles after the first frame, so the question is
  up when it returns.

## Implementation strategy

- Add a way for `_core()` to refuse the mint alone, with a `Failure`
  carrying `_poison`, while the settings read answers with the kit
  unsaved.
- One scenario as in V1. Before each `_nothingShows`, show the dialog
  under check is on screen (by its words), so the walk is not passing
  over nothing - the file already does this for the sort and the trash.
- Close "could not be made" at the end and walk once more: the list is
  back and nothing shows.
- Update the header comment of `_poison` ("What this file claims is
  what it walks") to name the question and "could not be made".

## Files to modify

```yaml
mobile/test/auth/no_secret_is_rendered_test.dart:
  the new scenario; a switch in _core() that refuses only the mint;
  the header comment
```

## Task checklist

1. Check the assumptions below against the tree.
2. Add the switch to `_core()` and the scenario.
3. Prove each claim (the executor picks how):
   - the question is on screen when the walk checks it
   - "could not be made" is on screen when the walk checks it
   - the walk fails when the caught refusal is put into "could not be
     made"'s text (a mutation in `lib/`, reverted)
   - the walk fails when `_poison` is put into the question's text (a
     mutation, reverted)
   - the other scenarios in the file are unchanged in what they walk
4. Update the header comment.
5. Run the product checks.

## Boundaries

- `mobile/lib/` does not change. `offer_recovery_kit.dart` (words,
  dialogs, the order "ask, then mint", the `stillOpen` and
  `isCurrentOf` checks) and `main.dart` (`_settle`, `_offerTheKit`) are
  T059's and stay as they are; mutations are probes, reverted.
- The existing scenarios keep `kitSaved: true` and their walks (V2).
- `_nothingShows` keeps what it checks: `Text` and `SelectableText`,
  not fields.
- `offer_recovery_kit_test.dart` and `phase_route_test.dart` are not
  touched: they prove when the question is asked, not what it shows.
- The kit dialog's own scenario ("the kit dialog is the one place a
  secret is on screen") stays as it is (V3).
- No new dependency, no new file, no shared fake changed
  (`test/support/` stays as it is).

## Definition of done

Product checks:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

No step needs a phone or the emulator.

Assumptions about the tree:

- Every open-phase scenario in the file passes `kitSaved: true` or
  `refusing: true`, and none calls `resetRecoveryKitOffer` (gone with
  T059).
- `_core()` has no switch that refuses `Command_RecoveryKit` alone.
- `_AskFirst` and `_CouldNotBeMade` have only const text.
- A refused `RecoveryKit` reaches `_mintAndShow`'s catch, which shows
  `_CouldNotBeMade` while `stillOpen()` holds.
- No doc lists what this file walks beyond its own header comment
  (`labels.md` names it for the label sheet only).

## Risks

- The question is asked after the first frame and only while the
  route is on top; if the scenario starts walking before it is up, the
  walk passes over nothing. The "on screen" checks in step 3 show it.
- `T061` (ready) changes how test fakes answer the per-note batch
  commands, and `_core()` here answers some of them. The second to
  land rebases; the two edits are in different branches of `_core()`.
