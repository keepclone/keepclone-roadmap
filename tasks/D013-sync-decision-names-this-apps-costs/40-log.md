# Log — D013

## Assumptions, at 6107205a

```yaml
1 B148 landed: held. ADR-0032 has the 2026-10-07 Revisions entry
  (task B148), §1 says the badge "marks it and counts it where rows
  are queued", and sync_status_action.dart:147-148 gives the Badge
  backgroundColor onSurfaceVariant, textColor surface (grey, B148 D3)
2 Cost accepted as quoted: held, at lines 326-350
3 _blockedSentence: held, sync_words.dart:271-277 returns "Offline.
  Your changes are saved on this device." whatever hasUndeliveredWork
  says
4 account screen: held, no sync row (its doc comment, 19-22, says so);
  sign-out dialog (178-189) says "Changes that have not reached the
  server yet are lost." with no count and no status read
```

## The filed task and its milestone

V5 says the abstract places it in v2.1. The lead's brief put the rule
as "v2.1 if signing out can lose unsent changes without a word, else
later". The dialog warns every time, so nothing is lost without a word:
B204's abstract says it belongs after v2.1. Its `milestone` is left
empty; `roady task place B204 --milestone none` is the lead's, with the
commit. No duplicate on the board: `roady roadmap search` for "sign
out" and "signing out", and a grep of the task files for "sign-out
dialog", found only done or archived tasks (F111 veto 6 is the origin).

## Wording beyond the plan

The plan's bullet-4 claim "sync is said on the page the icon opens, and
on no other" overclaims: the icon's tooltip and a note's picture tile
say sync too. The bullet says "Sync is said by the icon and on the page
it opens, not on the account screen" instead.
