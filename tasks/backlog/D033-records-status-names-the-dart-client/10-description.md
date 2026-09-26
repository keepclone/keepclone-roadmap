# Take the Dart client out of ADR-0020's, ADR-0027's and ADR-0041's status sentences

# Abstract

Three accepted records still give the frozen Dart client as a status.
`ADR-0027`'s `built_note` says "the Dart client's gate and keep-both
are built"; `ADR-0041`'s says "the Dart client pads nothing";
`ADR-0020`'s 2026-09-16 revision says "The *Library* section below
describes the Dart client being replaced". A `built_note` is the state
of the code that runs, the core and the shell, and a record states the
target, not the transition.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 6:
"Outside this task's authorised record edits; for the lead"). `F117`
moved every record's `frontend/` binds and edited ADR-0038's
`built_note`, and left these.

`D013` was checked first: it was narrowed on 2026-09-26 to
`ADR-0032`'s *Cost accepted* prose and covers no other record, so this
is a task of its own rather than a widening.

```yaml
at 0607bb0f (unchanged on F117's branch, 845a04b4, but for lines):
  doc/adr/0027-fork-detection-and-resolution.md:7-11
    built: partial
    built_note: the Dart client's gate and keep-both are built, and in
      the core the copy a device behind the horizon makes (F098); the
      web shell's copy notice is not built (F099)
  doc/adr/0041-note-payloads-are-padded.md:7-10
    built: full
    built_note: in the core's record envelope (keepclone-crypto), for
      every row the sync engine seals; the Dart client pads nothing
      (ADR-0038)
  doc/adr/0020-key-management.md:320-321 (845a04b4: 318)
    Revisions, 2026-09-16: "The *Library* section below describes the
    Dart client being replaced."
the rules:
  doc/adr/00-RULES.md:70-78 built is whether the code does it yet;
    built: partial names the missing part in built_note
  the maintainer's ruling (quoted in F117): a record states the target
    and why, not how and when things were done
```

A status sentence is removed, never reworded into another status
sentence (the maintainer's practice for records during the
transition).

## Open questions

- `ADR-0027`: are the gate and keep-both built in the core and drawn
  by the Android shell? Its `built_note` then names the core's and the
  shell's parts and what is missing (the web shell's notice, `F099`);
  whether `built` stays `partial` follows from that read.
- `ADR-0020`'s clause sits in a Revisions entry, which is dated
  history: is the clause removed from it, or left as what the entry
  said that day? `D032` decides what the *Library* section is; the two
  land together or this one after.

# Goal

No accepted record's `built_note` or status sentence names the Dart
client; each says what the core and the shell build.

# Acceptance Criteria

- The maintainer's word on removing the three sentences is in the
  task.
- `ADR-0027`'s and `ADR-0041`'s `built_note` name no Dart client and
  say what is built where, and what is not; `built` matches.
- `ADR-0020`'s clause is handled as the second open question settles.
- No `## Revisions` line for a status edit alone (`00-RULES.md`).
- `git grep -n "Dart client" -- doc/adr` outside superseded records
  finds nothing that states a status; each remaining hit is reasoning
  or history, named in the result.
- `cairn adr check` is clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 6
- `doc/adr/0027-fork-detection-and-resolution.md:7-11`
- `doc/adr/0041-note-payloads-are-padded.md:7-10`
- `doc/adr/0020-key-management.md:320-321` (0607bb0f)
- `doc/adr/00-RULES.md:70-78`
- `D013`: narrowed to ADR-0032's prose, so not widened
