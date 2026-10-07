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

Lead, review round 1: exit back, 2 findings (a 93-column line in ADR-0032; B204 abstract gives a false placement reason, and the opening screen Sign out after a failed Open wipes unsent changes with no dialog, which needs a task of its own in v2.1 because it loses data), no RFC; the reviewer ran its own probes.

## Review round 1

```yaml
finding 1, 93-column line: my rewrap of the account-screen bullet left
  "exists to prevent one layer up. Its sign-out dialog says ..." on one
  line. Rewrapped to 80, same words; commit amended, tip 3299e844.
  awk 'length > 80' now finds nothing past line 320 (the long lines
  left are the base's frontmatter line 15 and the table). cairn adr
  check: no findings
finding 2, B204's placement reason: true. opening_screen.dart:73-84
  calls core.signOut() with no confirmation, from the Sign out under
  any failure to open (113-116), and auth.md:205-208 says the core
  then empties the tables. B204's abstract now says the account
  screen's dialog warns every time, so the count goes after v2.1, and
  names the opening-screen path as B205's, in v2.1.
  B205 filed ("Warn before signing out from the opening screen throws
  away changes not on the server"); no duplicate: roadmap status and
  search for "opening screen" and "without a word" found B040 (recover
  a failed open, no sign-out), B176 (a database that will not open,
  no session) and B184 (the screen's layout), none of them this.
  Placed with roady task place B205 --milestone v2.1 --after B176,
  next to the other opening-screen task; place commits 00-meta.yml and
  the milestone's order itself (store 8b695a5), so only B205's
  10-description.md and B204's two files are left uncommitted
```

Lead, review round 2: exit accept, 0 findings, no RFC; the reviewer ran its own probes. Rebased onto main abdcf19c (clean, docs only vs mobile only): tip 484bc7cb; cairn adr check re-run by the lead.
