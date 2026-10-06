# Stop three decision records giving the old Dart client as their status

# Abstract

ADR-0020, ADR-0027 and ADR-0041 still state what is built in terms of
the frozen Dart client: "the Dart client's gate and keep-both are
built", "the Dart client pads nothing", and a section that "describes
the Dart client being replaced". A reader learns nothing from them about
what the core and the app build today, and the maintainer's rule is that
a record states the target, not the transition.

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

"The Dart client" in these sentences is the frozen `frontend/`
(ADR-0038 uses the name for it), but `mobile/` is a Dart client too,
and a reader today takes the name for it: "the Dart client pads
nothing" then reads as the phone's notes going unpadded, which is
false. `mobile/` has no encryption code; it hands rows to the core,
which seals them.

Read in preparation for `ADR-0027`: the core makes the copy for a
device behind the horizon and for a note deleted for good elsewhere
(`keepclone-sync/src/fork.rs`, `F098`) and keeps the notice (`F127`);
the Android shell shows the notice and its review
(`mobile/lib/sync/widgets/copy_notice_banner.dart`,
`copy_review_screen.dart`); the web shell does not exist (`F099`).
Since ADR-0040 a concurrent edit merges and nothing forks at the
gate, so the gate is not this record's to report.

Decided (the maintainer, 2026-10-07):

```yaml
ADR-0041:
  built_note: >-
    in the core's record envelope (`keepclone-crypto`), for every row
    the sync engine seals; no shell seals a record itself, so every
    shell's rows are padded
  built: full
ADR-0027:
  built_note: >-
    in the core, the copy a device too far behind makes (F098) and the
    notice it keeps (F127); the Android shell shows the notice and its
    review; the web shell's notice is not built (F099)
  built: partial
ADR-0020, Revisions 2026-09-16:
  removed: "The *Library* section below describes the Dart client
    being replaced."
  why: a Revisions entry keeps what a reader needs to follow the
    reasoning or why it changed; this sentence is a status note about
    the page, git history carries it, and after D032 it is false
  kept: the rest of the entry, as the reasoning of that day
```

`D032` rewrites the *Library* section; the two land together.

# Goal

No accepted record's `built_note` or status sentence names the Dart
client; each says what the core and the shell build.

# Acceptance Criteria

- `ADR-0027`'s and `ADR-0041`'s `built_note` read as decided above,
  and `built` matches.
- ADR-0020's 2026-09-16 Revisions entry no longer carries the
  *Library* sentence, and keeps the rest.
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
