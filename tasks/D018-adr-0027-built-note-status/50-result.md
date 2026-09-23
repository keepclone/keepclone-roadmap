# Result

## Commit

```text
doc(adr): let ADR-0027 name only what is still unbuilt

Its built_note said no shell shows the core's copy notice, naming
F099 and F100; mobile shows it since F115. Where work stands is the
board's to say, so the status clause goes and the note names the one
part still missing, the web shell's notice.

Closes D018
```

Committed on `doc/D018-adr-0027-built-note` as `3879219`, on top of
`e9f2ba1`.

## Summary

ADR-0027's `built_note` no longer says "no shell shows the core's notice
yet (F099, F100)", which stopped being true when F115 put the notice in
`mobile/`. `built` stays `partial`, and the note now names the part that
is still missing: "the web shell's copy notice is not built (F099)".

## Changes

- `doc/adr/0027-fork-detection-and-resolution.md` — `built_note` only.
  `revised`, the Revisions section and the body are unchanged.

## Tests

- `cairn adr check` — no findings, before and after.
- pre-commit hook (`roady task check`, `cairn adr check`,
  `cairn arch check`) — passed on the commit. `arch check` printed only
  its ten "unused" notices, which were there before this change.

## Documentation

Only the record changed. No architecture doc describes the built_note.

## Follow-up

None.
