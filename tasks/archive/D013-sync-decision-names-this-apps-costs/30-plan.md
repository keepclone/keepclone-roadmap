# Plan — D013: ADR-0032's costs, for this app's screens

Read at main 37bf1931, with `B148` in progress. One file changes:
`doc/adr/0032-what-the-app-says-about-sync.md`, its *Cost accepted*
section only. The maintainer placed this task in v2.1, which is what an
edit to the record needs; the edit stays inside the sentences quoted
below.

## Assumptions (check before the first edit)

1. **This task starts from main after `B148` has landed.** At the base,
   ADR-0032 has a Revisions entry naming task `B148` ("The badge marks
   work owed, and counts it where rows hold it"), §1 says the badge
   "marks it and counts it where rows are queued", and
   `mobile/lib/sync/widgets/sync_status_action.dart` gives the `Badge`
   a calm colour from the scheme (B148's D3: grey), not the default
   `colorScheme.error`. If `B148` has not landed, do not start: tell the
   lead.
2. *Cost accepted* reads as quoted under Analysis (lines 317-340 at
   37bf1931; B148 adds lines above it, so the numbers move).
3. `mobile/lib/sync/sync_words.dart` `_blockedSentence` still returns
   "Offline. Your changes are saved on this device." whatever
   `hasUndeliveredWork` says (B148's boundaries leave it).
4. `mobile/lib/auth/account_screen.dart` has no sync row, and its
   sign-out dialog says "Changes that have not reached the server yet
   are lost." with no count and no read of the status.

## Open to veto

| # | Default | Why | Alternative |
| --- | --- | --- | --- |
| V1 | The offline sentence said with nothing owed becomes a *Cost accepted* bullet; the app does not change | The sentence is a promise about the device ("what you do here is kept"), true before the first edit as after it. What waits is said by B148's badge mark and by the sync screen's outbound line. The cost is real for a screen reader: the semantics value carries the sentence and not the mark (B148's D4) | File a mobile task to split the offline sentence on `has_undelivered_work` (a new row in the table, and a revision) |
| V2 | The badge's red over a calm glyph gets no bullet and no task | B148's D3 (maintainer, 2026-10-06) makes the badge grey, so the cost no longer exists; the badge belongs to B148's entry | If the base shows the badge still in `error`, write nothing about it and say so in the result |
| V3 | No Revisions entry and no `revised:` date | Nothing the record decides changes: the offline sentence is already the table's `blocked / any` row, and the rest removes history. Maintainer rule (2026-09-23, 2026-10-07): an entry is written when the decision or its reasoning changes, not for rewording or removed status prose | A short entry naming the offline cost |
| V4 | The account-screen bullet keeps its reason (the same facts on two pages is §2's defect one layer up) and says what this app's sign-out dialog says, without saying whether it counts | Holds whether or not a count is added later; a record states the target, not the build state | Say it counts nothing (true today, false once the finding below is built) |
| V5 | The sign-out dialog's missing count is filed as a mobile task, `--milestone none`, its abstract saying it belongs in v2.1 | The old client counted unsent changes there and warned only when there were some; `F111`'s veto 6 left the count to `F115`, which did not add it; a person signing out cannot tell whether anything is lost | Fold it into this task (it is code, outside a docs task) |

## Analysis (37bf1931)

```yaml
ADR-0032 Cost accepted, lines 317-340:
  bullet 1 (319-323): "**A failed attempt is calm until the first
    window.** It used to be amber at once. The retry is five seconds
    away and a transient refusal that clears on the next tick is not
    worth a warning, so it now escalates on the same clock as being
    offline. The screen says it immediately, and the glyph says sync is
    not happening." — true of mobile ("The last sync failed. Trying
    again shortly.", cloud_off); history in two places
  bullet 2 (324-326) the one-second floor: true, unchanged
  bullet 3 (327-329) downloading rarely seen: true, unchanged
  bullet 4 (330-336): "**The account screen is one tap further from the
    sync icon**, and it no longer answers any of this itself. It kept a
    Sync tile and its own `Sync now` while this screen was being built;
    both came off once the screen was there, because the same facts on
    two pages, refreshed on two schedules, is the defect §2 exists to
    prevent one layer up. The account screen still reads the pending
    count in its sign-out dialog, which is not a report of sync but the
    price of signing out." — the old client's screens and history
  bullet 5 (337-340) a picture keeps the icon off the check: true
    (picturesWaitingHeading), unchanged
mobile:
  the sync icon opens SyncScreen (sync_status_action.dart:78); the
    account screen is reached from the list's drawer (main.dart:216-220)
    and has no sync row (account_screen.dart:236-297)
  sign-out dialog (account_screen.dart:178-189): "Changes that have not
    reached the server yet are lost." always, no count
  _blockedSentence (sync_words.dart:271-277): one offline sentence
  outboundImpact (78-84): "Changes made here have not reached the
    server yet." / "Nothing is waiting to go out." on the sync screen
frontend (read only): _SignOutDialog counted unsynced changes and
  warned only when > 0 (auth/presentation/account_screen.dart:260-310)
ADR-0032 edges: depends_on ADR-0024, ADR-0028; nothing refines or
  depends on it (`cairn adr graph`). The costs are not reasoning either
  rests on, so no other record changes
other v2.1 tasks editing ADR-0032: B148 (in progress), B114, B149,
  F153 (built_note)
```

## Implementation Strategy

Edit three bullets of *Cost accepted* and add one. Each sentence below
is the claim the executor writes; the wording is theirs, in the
record's voice, 80 columns.

```yaml
bullet 1: delete "It used to be amber at once." and the word "now" in
  "so it now escalates". Nothing else.
bullet 4, replaced whole. It must say:
  - the account screen answers none of this: sync is said on the page
    the icon opens, and on no other
  - why (kept from today's bullet): the same facts on two pages,
    refreshed on two schedules, is the defect §2 exists to prevent one
    layer up
  - the sign-out dialog says that changes not on the server yet are
    lost; that is the price of signing out, not a report of sync
  - no Sync tile, no `Sync now` on the account screen, no "kept",
    "came off", "still", "no longer", "one tap further" (V4)
new bullet, after bullet 1 (it is the other blocked-state cost). It
  must say:
  - offline is one sentence, "Offline. Your changes are saved on this
    device.", whether or not anything waits, on the headline, the
    tooltip and the semantics value alike
  - why: it states what holds for anything done on the device, before
    the first edit as after it; whether something waits is the badge's
    mark and the sync screen's outbound line
  - the cost: someone who changed nothing reads of changes, and a
    screen reader hears the sentence without the mark
```

Rejected on the way: a Revisions entry (V3); a bullet on the badge's
colour (V2, B148's); rewriting §6's account-screen narration (outside
*Cost accepted*, see Boundaries).

## Files to Modify

```yaml
doc/adr/0032-what-the-app-says-about-sync.md: Cost accepted only
```

## Task Checklist

1. Check the four assumptions; a broken one is a line in `40-log.md`,
   and assumption 1 broken stops the task.
2. Search the board for a task on the sign-out dialog's count; if none,
   file it through `task-create` (V5), written for the person signing
   out.
3. Edit bullet 1, bullet 4 and add the offline bullet.
4. Grep the section for "used to", "no longer", "still", "now",
   "kept", "Sync tile", "earlier", "old client", `frontend/`.
5. Run the checks below.

## Boundaries

- **`B148`'s work is not touched**: not §1's badge clause, not the
  "Work owed" note under the table, not `B148`'s Revisions entry, not
  the `alternatives:` entry it adds. This task starts after it lands
  and writes nothing about the badge.
- Nothing outside *Cost accepted*: not the frontmatter (`revised:`,
  `built`, `built_note` — `B114`, `B149` and `F153` edit that one —
  `rationale`, `alternatives`, `binds`, edges), not §1-§7, not the
  table, not the Revisions entries, not *Relations*. §6's sentence
  "The app bar icon led to the account screen … It now opens a sync
  screen" narrates too, and is left: it is §6's argument, not a cost,
  and this task does not widen into the decided part of the record.
- Bullets 2, 3 and 5 are not reworded.
- No other ADR, no architecture page (no behaviour changes, so
  `mobile/doc/architecture/sync.md` stays true), no code, no
  `frontend/`.

## Definition of done

Checks the paths imply (one ADR edited, no code, so no toolchain row in
`doc/toolbox.md` applies):

```sh
cairn adr check
cairn arch check
cairn context mobile/lib/sync/sync_words.dart
cairn adr graph ADR-0032
```

## Risks

- **B148 lands differently from its plan** — another colour with a
  reason, or a revision that names the offline sentence. Assumption 1
  catches it; the result says what was found and nothing about the
  badge is written.
- **The new bullet reads as a new decision.** It must name what the
  table already decides and its cost, not add a rule; if it needs a
  new rule, that is V1's alternative and comes back to the lead.
- **A narration word survives** in the rewritten bullets; step 4's grep
  is what finds it.
