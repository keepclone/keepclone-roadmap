# Result — D013

## Commit

Committed by this session on `doc/D013-sync-decision-names-this-apps-costs`
at 3299e844 (rebased by the lead onto main abdcf19c as 484bc7cb), from base 6107205a, with the lead's passed-on permission:

```text
doc(adr): name the sync costs of this app's screens, not an old one's

ADR-0032's Cost accepted argued from a Sync tile and a counting
sign-out dialog this app does not have, and retold what an earlier
client did. It also left unnamed that offline says "Your changes are
saved on this device." when nothing was changed.

The bullets now say what the account screen and its sign-out dialog
do here, drop the history, and name the offline sentence as a cost
with its reason. No revision: nothing the record decides changes.

Closes D013
```

## Summary

ADR-0032's *Cost accepted* argues from this app's screens. Bullet 1
loses "It used to be amber at once." and "now". The account-screen
bullet is rewritten: the account screen says nothing of sync, for §2's
reason, and its sign-out dialog says unsent changes are lost, which is
the price of signing out. A new bullet names the one offline sentence,
said whether or not anything waits, with its reason and its cost.

## Acceptance Criteria

```yaml
AC1 bullets fit mobile/, no history:
  evidence: grep -i -w for "used to", "no longer", "still", "now",
    "kept", "Sync tile", "earlier", "old client", "frontend/",
    "came off", "one tap further" over the section; and the section
    joined into one line, for wrapped phrases
  showed: 6 hits on the base section (6107205a), none on the branch
AC2 offline sentence / badge:
  offline sentence: a Cost accepted bullet with its reason (V1), the
    app unchanged
  badge red: neither bullet nor task; sync_status_action.dart:147-148
    at the base gives the Badge onSurfaceVariant (B148's grey), so the
    cost is gone (V2)
AC3 Revisions: none added, revised: untouched (V3); git diff 6107205a
  shows changes in the Cost accepted section alone
AC4 no binds: edit: same diff, frontmatter untouched
AC5 cairn adr check: "no findings"
```

Every line the change writes is at most 80 columns: `awk 'length > 80'`
finds nothing past line 320; the long lines left are the base's.

## Changes

- `doc/adr/0032-what-the-app-says-about-sync.md` — *Cost accepted*:
  bullet 1 without history, a new offline bullet after it, the
  account-screen bullet rewritten. Bullets 2, 3 and 5 unchanged.

## Tests

```yaml
cairn adr check: no findings
cairn arch check: no findings
cairn context mobile/lib/sync/sync_words.dart: binds ADR-0032
cairn adr graph ADR-0032: depends_on ADR-0024, ADR-0028; nothing
  refines or depends on it, so no other record changes
```

No toolchain row applies: one ADR, no code.

## Documentation

Only ADR-0032's *Cost accepted*. Left alone, by the Boundaries: §6's
"It now opens a sync screen" narration, the frontmatter, B148's badge
clause, note, alternative and Revisions entry. No architecture page:
no behaviour changes.

## Follow-up

- `B204` (filed, `--milestone none` still to be placed by the lead):
  say how many changes signing out would lose, and only when there are
  some. Its abstract places the count after v2.1, since the account
  screen's dialog warns every time.
- `B205` (filed, placed in v2.1 after `B176`): signing out from the
  opening screen after a failed open asks nothing and throws away
  changes not on the server without a word. It loses data, so it comes
  before `B204`.

## Under a lead

The lead set `in-progress`, took over `roady task review` and the
store commit, and passed on permission to commit the branch.
