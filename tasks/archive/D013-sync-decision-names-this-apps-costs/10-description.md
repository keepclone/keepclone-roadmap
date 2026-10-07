# Make the sync-status decision name the costs of this app's screens

# Abstract

The decision record on what the app says about sync (`ADR-0032`) argues
its accepted costs from screens of the old client, such as a Sync tile
on the account screen and a sign-out dialog counting unsent changes, and
retells what that client used to do. It also leaves unnamed two costs of
this app's sync icon: offline, it says "Your changes are saved on this
device." even when nothing was changed, and its count badge is error red
over a calm grey icon. A developer reading the record to change the sync
screens gets reasons that do not fit this app, so each cost is to be
named with its reason or filed as a change to the app.

# Context

## Narrowed on 2026-09-26

This task was filed (2026-09-22) as the whole of pointing the client
records at the shell: `ADR-0039` and `ADR-0032` bound `frontend/` paths
alone, so `cairn adr for` handed an agent working in `mobile/` neither
of the two decisions governing the editor and the sync surface
(`F114`'s and `F115`'s preparations found them), and a sweep over every
record binding `frontend/` was to follow.

`F117`'s preparation (2026-09-26, its plan's Fork 2, default A) takes
that half: in one edit it moves every `frontend/` bind of the 34
records in `doc/adr/` and of `P001` to its `mobile/` or `core/`
successor, `ADR-0032` and `ADR-0039` included, so the binds lines are
edited once and `cairn context` from `mobile/` names the records the
day `frontend/` leaves them. Its boundaries leave `ADR-0032`'s prose
to this task. What stays here is that prose alone.

`U018`'s preparation (2026-09-26) confirmed the gap from the other
side: `ADR-0032` binds no `mobile/` path (its `binds:` are
`frontend/lib/sync/**`, `frontend/doc/architecture/sync-status.md` and
`core/.../application/status.rs`, `doc/adr/0032-what-the-app-says-about-sync.md:117-123`
at d4517683), so `cairn context` on `mobile/lib/sync/*` never names it.
That bind is `F117`'s (Fork 2, default A: "`ADR-0032`'s to the shell's
sync surface"), not added here. Only if `F117` takes Fork 2's
alternative B (drop the `frontend/` binds, leave the `mobile/` ones to
`D013`) does it come back to this task.

The maintainer's ruling of 2026-09-23 (quoted in `F117`) still governs
the wording: a record states the target and why, not how and when
things were done, and says nothing about `frontend/` being frozen.

## The prose, at ebeff18

```yaml
doc/adr/0032-what-the-app-says-about-sync.md, "Cost accepted" (263-282):
  "A failed attempt is calm until the first window. It used to be amber
   at once." - history narration; the cost stands without it
  "The account screen is one tap further from the sync icon ... It kept
   a Sync tile and its own `Sync now` while this screen was being built;
   both came off ... The account screen still reads the pending count in
   its sign-out dialog" - screens of the old client; mobile/'s
   account_screen.dart shows no pending count (not read further)
```

Decided (preparation, 2026-10-07): `mobile/`'s sign-out dialog says
"Changes that have not reached the server yet are lost." every time,
with no count (`account_screen.dart:178-189`), so the "price of
signing out" sentence has a subject here. The old client counted and
warned only when something waited; that missing count is a mobile
finding, filed from this task, not an ADR sentence.

## Widened, 2026-09-27

`B148`'s preparation (its `30-plan.md`: the status table, D3, the
Risk "Red on a calm icon", and "Rejected on the way", which leaves
the offline headline to this task) found two costs the sync icon of
this shell carries that *Cost accepted* does not name:

```yaml
at 5bd312a6:
  the offline sentence said with nothing owed:
    mobile/lib/sync/sync_words.dart:273-275 _blockedSentence:
      isOffline -> "Offline. Your changes are saved on this device."
      whatever has_undelivered_work says; B148's table draws it for
      "offline, nothing owed" as for "offline, edit typed"
    so with nothing typed the headline, tooltip and semantics value
      promise changes that do not exist
    the old client said the same (frontend/lib/sync/presentation/
      sync_status_text.dart:196)
    ADR-0032, What the user sees: blocked | any | "Offline ..."
  the badge in error red over calm statuses:
    mobile/lib/sync/widgets/sync_status_action.dart:47-49: Badge with
      no backgroundColor, so Material's default, colorScheme.error
    the glyph's colour follows the loudness ladder (_colourFor, 98-105:
      calm onSurfaceVariant, warn tertiary, alarm error); the badge
      follows nothing, so offline with rows queued is a red number
      over a grey crossed-out cloud
    B148's option A adds a dot where no row is queued; its D3 keeps
      the default red and puts the colour to the maintainer from a
      picture - the dot makes the red more visible, not new
    ADR-0032: "the loudness ladder above decides only the colour"
      (of the glyph); the badge's colour is said nowhere
```

For each, preparation settles whether it is a cost *Cost accepted*
names, with its reason, or a behaviour to change, which is a mobile
task filed from here (the badge's colour is `B148`'s D3 if that task
is answered first; whichever lands second follows the other).

Decided:

- The badge's colour: the maintainer answered `B148`'s D3 on
  2026-10-06 — grey, for the dot and the number — so once `B148` lands
  the cost is gone and this task writes nothing about the badge.
- The offline sentence with nothing owed (preparation, 2026-10-07,
  open to veto in the plan): named as a cost, the app unchanged. The
  sentence promises what holds for anything done on the device; what
  waits is the badge's mark and the sync screen's outbound line.

# Goal

`ADR-0032`'s *Cost accepted* argues from the screens the shipping shell
has and narrates no earlier client, and every cost the shell's sync
icon carries is either named there or filed to be changed.

# Acceptance Criteria

- The *Cost accepted* bullets say what each cost is for `mobile/`'s
  sync screen, icon and account screen; no sentence describes a Sync
  tile, a `Sync now` on the account screen, or what an earlier client
  did.
- The offline sentence said with nothing owed is either a *Cost
  accepted* bullet with its reason or a filed mobile task; the result
  says which. The badge's red is gone with `B148`'s grey, so it is
  neither, and the result says so.
- A `## Revisions` line is added only if the reasoning changes;
  rewording, removed history, and naming a cost of a behaviour the
  record's table already decides add none.
- No `binds:` edit here (`F117`'s).
- `cairn adr check` is clean.

# Evidence

- `doc/adr/0032-what-the-app-says-about-sync.md:263-282` (at ebeff18)
- `F115`'s preparation: the prose names a Sync tile this shell has not
- `F117`'s `30-plan.md`, Fork 2 and the Boundaries ("`ADR-0032`'s prose
  is `D013`'s")
- `doc/adr/00-RULES.md`: a record is never changed in isolation
- `U018`'s `30-plan.md`, Analysis ("it binds no mobile path (F117/D013
  own that)")
- `B148`'s `30-plan.md`: the status table, D3, "Rejected on the way",
  and the Risk "Red on a calm icon", 2026-09-27;
  `mobile/lib/sync/sync_words.dart:273-275` and
  `mobile/lib/sync/widgets/sync_status_action.dart:47-49`, `:98-105`
  at 5bd312a6
