# U024 log

## 2026-10-03, the decision and the record

Put to the maintainer in one session, together with `B111`.

```yaml
first round:   A, B, C with a recommendation for A
maintainer:    A, a new record; asked where the answer would be kept
               before anything was written
design session (design-sparring), written in plain words after the
  maintainer asked for them:
  choice 1:    the record also covers the caret coming back (B111 A1),
               recommended; taken
  choice 2:    refused typing re-sent by each app, not by the core,
               recommended; taken
  defaults:    the floor in the record; "refused when a change may have
               moved its line"; the details stay on the API page
B111 checked on the devices the same day (a subagent): still happens;
  with a 20 s delay before the read-back it showed every time
maintainer:    the draft read in full, "write it as drafted"
```

## Recorded

```yaml
doc/adr/0043-an-edit-is-counted-in-the-note-the-app-showed.md: new,
  r1-r7, eight alternatives, refines ADR-0038, depends_on ADR-0039#r7,
  derives_from P001, built partial (B111)
doc/adr/README.md: the ADR-0043 row
core/doc/architecture/application-api.md: one sentence naming the record
mobile/doc/architecture/editor.md: one sentence naming the record
cairn adr check: no findings
```
