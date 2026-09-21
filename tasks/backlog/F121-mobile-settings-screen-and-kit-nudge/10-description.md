# Give mobile/ the settings screen, and a standing nudge to save the recovery kit

# Abstract

Mobile/ has no settings screen, and nothing keeps reminding a person who has not saved the recovery kit.

# Context

Split from `F112` on 2026-09-21. Settings are typed all the way down in the core (`application-api.md`), in an account half and a device half: the trash window with `TrashDueUnder`'s warning, the snapshot cadence, `OutOfRange`. `F111` left the standing nudge for whoever draws the open phase: a row off `settings.account.recoveryKitSaved`, beside the one-shot offer `F112` makes once per process.

A shell unit: Dart only, in `mobile/`, against `F110`'s fakes, with no
rule state in Dart (`F100`, "Leading a set of these tasks").

# Goal

A person can change what the account and this device let them change, and is reminded to save the recovery kit until they have.

# Acceptance Criteria

- The settings screen is widget-tested over `FakeCoreClient`; `OutOfRange` and the trash-window warning are the core's verdicts, drawn and not re-decided.
- The standing kit row shows while `recoveryKitSaved` is false and opens `F111`'s dialog; it needs no `notes -> auth` edge that the registry does not already allow.
- Per-device preferences that the core holds are read from it; none is kept in a Dart-side store.
- The drawer's settings tile is filled. No new message crosses the bridge.
- `cd mobile && fvm flutter analyze` is clean and `cd mobile && fvm flutter test`
  is green with no core library present; `cairn arch check` names nothing
  under `mobile/`.

# Evidence

- `F112`'s `30-plan.md`, the split and the seams it leaves
- `frontend/lib`, the presentation being ported, read-only
- `core/doc/architecture/application-api.md`
