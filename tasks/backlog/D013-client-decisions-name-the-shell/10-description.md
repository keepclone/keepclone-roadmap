# Say in ADR-0032 what its costs are on the screens this shell has

# Abstract

`ADR-0032`'s *Cost accepted* argues from screens the shipping shell does
not have: an account screen that "kept a Sync tile and its own
`Sync now`" while the sync screen was being built, and a sign-out
dialog that "still reads the pending count". It also narrates what the
old client used to do ("It used to be amber at once"). The record's
binds move to `mobile/` in `F117`; its prose is this task's.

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

## Open questions

- What `mobile/`'s sign-out says about unsent work, if anything, and
  so whether the "price of signing out" sentence has a subject in this
  shell (it may be a finding for a mobile task instead).

# Goal

`ADR-0032`'s *Cost accepted* argues from the screens the shipping shell
has and narrates no earlier client.

# Acceptance Criteria

- The *Cost accepted* bullets say what each cost is for `mobile/`'s
  sync screen, icon and account screen; no sentence describes a Sync
  tile, a `Sync now` on the account screen, or what an earlier client
  did.
- A `## Revisions` line is added only if the reasoning changes (a cost
  that no longer exists, or a new one); rewording alone adds none.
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
