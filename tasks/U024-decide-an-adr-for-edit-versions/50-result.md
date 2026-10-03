# U024 result

## Summary

Decided by the maintainer on 2026-10-03: the rules for edits typed on
an older version of a note are a record of their own, **ADR-0043**.
Written in the same session. No code changed.

## Where it is recorded

```yaml
ADR-0043: "An edit is counted in the note as the app showed it, and the
  app keeps a caret only as a marker the core holds"
  r1-r4: offsets in, moved by the core, refused when they cannot be,
         never a view number twice
  r5:    the caret coming back is counted in the note; a kept caret is
         a marker the core holds (B111)
  r6-r7: each app re-sends refused typing once, over unchanged text
doc/adr/README.md: the ADR-0043 row
core/doc/architecture/application-api.md, mobile/doc/architecture/editor.md:
  one sentence each naming the record
```

## Tasks it touches

```yaml
B111: the fork is decided (A1); its plan says so and points at r5;
      ADR-0043's built_note names it
T044: needs no revision; r3 says "a change that may have moved its line"
D044: unchanged; its two sentences are still its job
F099: the browser app follows ADR-0043
```

Folded in: `doc/adr/README.md`'s ADR-0042 row said "not built" while
its record says `built: full` (F100 is done); the row now says built.
