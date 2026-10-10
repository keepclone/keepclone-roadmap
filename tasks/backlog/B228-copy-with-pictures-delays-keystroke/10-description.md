# Stop a note's copy with pictures making the next keystroke's save late

# Abstract

When sync turns one note into two (a phone back online after a very
long time, or a note deleted for good elsewhere while this device still
owed it an edit), the copy's pictures are encrypted again in one
database step, and a keystroke typed meanwhile is saved only after that
step ends. On a laptop that step grows by 181 to 264 ms with four 3 MiB
photos, 145 to 229 ms with one picture at the 10 MiB cap and 658 to 849
ms with four at the cap, against a bar of 50 ms; a phone is slower. The
character still appears at once, but its save and any automatic change
such as "* " turning into "• " come that late, and lifting it means
splitting the work across steps, which gives up making the copy in one
transaction.

# Context

## Where this comes from

T055 measured what sync's database work makes a keystroke wait for and
set the bar at 50 ms (its plan, row 5: half the 100 ms at which an
answer stops reading as immediate). For this piece the lead chose
option (a) of signal S1: record the figures and file the fix as a task
of its own, because it changes the pass's steps and gives up the
fork's one transaction. This is that task; the proposal is T055's
`50-result.md`, Follow-up 1.

## What a keystroke waits for

The phone's core is one thread with one inbox
(`core/bindings/flutter/src/actor.rs`). A sync pass is a series of
steps, each one database transaction, with the network between them
(ADR-0038, "One writer, and what it serialises"). A keystroke that
arrives while a step runs is saved after that step returns.

A "fork" is sync keeping this device's edit as a separate copy of a
note. "Sealing again" (re-seal) is encrypting a picture again under a
new key, so the copy and the note that stays never name the same
picture (ADR-0014 §4). Path: `apply.rs:272` and `:425` ->
`fork.rs:175` `keep_as_copy` -> `fork.rs:236` `reseal_shared_pictures`,
all inside the step that applies the pulled page.

## The figures

Growth of the step that applies the forking page, over the same fork
with 64-byte pictures. Release, this laptop, median; the executor's two
runs and the reviewer's one (`40-log.md` of T055):

```yaml
                          on a file (as a phone has it)   in memory
one 3 MiB photo           29-36 ms                        19-20 ms
four 3 MiB photos         181-264 ms                      78-83 ms
one picture at the cap    145-229 ms                      65-73 ms
four pictures at the cap  658-849 ms                      285-297 ms
```

In memory is the sealing and the writes alone, about 7 ms per MiB. On
a file the step also pays SQLite's automatic checkpoint once its write
log passes 4 MiB (T118 measures that cost for downloads). Re-run by the
`attachments` row of `doc/toolbox.md`, test
`a_forked_copys_reseal_holds_the_step_that_applies_its_page`.

## The design point

The proposal: seal each shared picture again in a step of its own
before the page applies, and let the page's step name the new
addresses. That changes the pass's steps (`pass.rs`) and gives up the
fork's one transaction, which two records rest on:

- ADR-0014 §4: "A copy's pictures are decided before the copy is
  written", inside the record flush.
- ADR-0038: "Every guarantee stands on one transaction."

One step per picture is not enough on its own: sealing one picture at
the cap is 65 to 73 ms in memory, before any write. A second database
connection, or sealing before the transaction opens inside the same
step, does not help either: the keystroke still waits for the step
(`attachments.md`, "The re-seal holds the pull page's transaction").

How often it happens: only on a fork, which is rare. Nothing is lost:
the keystroke is saved, late.

## Affected tasks

- B212 (backlog): its open question 1 may change which pictures a copy
  seals again; "seal every picture" would make this cost larger.
- T118 (backlog): measures the automatic checkpoint's share; a change
  there moves the "on a file" column above.

## Where it should go

Placed in no milestone. v2.1 takes a task found while working it only
if it loses data or blocks a task already there; this does neither.
Proposed for v5 ("does not block one person using this app"): the
fork is rare, the late save is under a second, and the fix is a design
of its own that edits two ADRs. v4 fits instead if the maintainer
wants it beside T118.

# Open questions

1. Split, or accept? The fork is rare and the character is drawn at
   once. Is a save up to 0.85 s late on a laptop worth giving up the
   fork's one transaction, or is the cost recorded (as `attachments.md`
   does now) and this task cancelled?
2. If split: what replaces the one transaction? A kill or a refused
   page between the sealing steps and the applying step leaves sealed
   pictures no note names; a keystroke can also land on the note
   between them. Which record says who removes those pictures, and when?
3. How does one picture at the cap get under 50 ms, when sealing it
   alone takes 65 to 73 ms on this laptop?

# Goal

A keystroke's save is not 50 ms or more late because sync made a copy
of a note with pictures, or the maintainer accepts that cost on its
figures.

# Acceptance Criteria

- With four pictures at the cap, no step of the forking pass grows by
  50 ms or more on a file, measured by the `attachments` row of
  `doc/toolbox.md`, release, on the host.
- The copy still never names an address the note that stays names, and
  a kill between any two of the new steps leaves no copy naming a
  picture that is not stored, and no sealed picture that nothing will
  ever remove: each shown by a test that fails on a broken order.
- ADR-0014 §4 and ADR-0038 say what guarantee stands in place of the
  fork's one transaction, edited as `doc/adr/00-RULES.md` says.
- `core/doc/architecture/attachments.md`, "The re-seal holds the pull
  page's transaction", gives the new figures and the reason.

# Evidence

- T055 `50-result.md`, Follow-up 1, and `40-log.md`, "Figures" and
  "Review round 1" (the reviewer's run)
- `core/doc/architecture/attachments.md`, "The re-seal holds the pull
  page's transaction" (the table, and why a second connection does not
  help)
- `core/crates/keepclone-sync/src/fork.rs:175` `keep_as_copy`, `:236`
  `reseal_shared_pictures`; `apply.rs:272`, `:425`; `pass.rs:133`
  `RecordStep`
- `core/crates/keepclone-sync/tests/attachments.rs`,
  `a_forked_copys_reseal_holds_the_step_that_applies_its_page`
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` §4;
  `doc/adr/0038-one-rust-core-and-a-shell-per-platform.md`, "One writer,
  and what it serialises"
