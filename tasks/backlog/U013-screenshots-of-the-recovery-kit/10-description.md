# Decide whether the recovery kit may be screenshotted

# Abstract

The revealed recovery kit can be screenshotted and shows in the Recents
thumbnail, and nobody has decided whether that is wanted: `F111`'s
by-hand check 5 was never run, and `FLAG_SECURE` is set nowhere.

# Context

```yaml
mobile/lib/auth/recovery_kit_dialog.dart:32,202
  showDialog, and the kit rendered as SelectableText in the clear
mobile/ frontend/ android/
  grep FLAG_SECURE - no match anywhere in the repository
F111 30-plan.md:23 (veto 12)
  "No FLAG_SECURE, no screenshot blocking on the kit dialog"
F111 30-plan.md:552-553 (by-hand check 5)
  "Reveal the kit; press Overview; take a screenshot. Both are allowed
  today - confirm that is wanted." The verdict column is empty: the
  check needed a handset the executor did not have
```

`FLAG_SECURE` on the window blocks screenshots, blanks the Recents
thumbnail and stops screen recording and casting. Against it: the kit
is `SelectableText`, so a long press copies the plaintext regardless,
and a person who cannot screenshot will photograph the screen with
another phone — which is worse. For it: a screenshot lands in a gallery
that syncs to somebody else's cloud, which is exactly what the kit
exists to avoid.

`ADR-0020` decides what the kit is; it says nothing about how the
screen showing it behaves.

# Goal

It is decided whether the app refuses screenshots while account secrets
are on screen, the decision is written where the shell will read it,
and the by-hand check has a verdict.

# Acceptance Criteria

- Check 5 is run on a handset: reveal the kit, open Overview, take a
  screenshot, and record what each does today.
- The decision is taken and recorded — a revision to `ADR-0020` or a
  record of its own — naming which surfaces it covers: the kit dialog,
  the passphrase screens, anything else showing a secret.
- If the answer is yes, a task follows for the platform channel; this
  one does not implement it.
- The reasoning names the copy action and the other-phone-camera
  argument rather than stopping at "screenshots are bad".

# Evidence

- `F111`'s `30-plan.md:23` (veto 12) and `:552-553` (check 5), and its
  `50-result.md` by-hand table, where the verdict is blank
- `mobile/lib/auth/recovery_kit_dialog.dart:32`, `:202`
- `doc/recovery.md` — what the kit is for
- `ADR-0020` — the key hierarchy the kit unlocks
