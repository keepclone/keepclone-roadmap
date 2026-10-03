# U021 log

## 2026-10-03, the decision

Put to the maintainer in one session, together with `U023`.

```yaml
first round:   recommended B, then the middle (the core never makes an
               unranked note; pulled ones admitted)
maintainer:    no other build exists (alpha, nothing shipped); another
               program is a fair point; leans to A, as a guarantee in
               the data model (rank non-null), every write path writing
               a rank, an importer included
second round:  recommended A with the repair written at intake, foreign
               ranks treated as missing; read as a stand-in and holding
               the record rejected
maintainer:    A with the intake repair: yes; B188 absorbed: yes; the
               implementation folded into U023: yes
```

## Recorded

```yaml
doc/adr/0015-ordering-via-rank-strings.md:
  r4 (preference), "## Every note has a rank", three alternatives,
  depends_on ADR-0039#r22, binds account/notes.rs and fork.rs, a
  rebalance sentence, built_note, "## Revisions" 2026-10-03
doc/adr/README.md: the ADR-0015 row's built text
the store:
  U023 re-scoped to carry the implementation; B188 deprecated into it
cairn adr check: no findings
```
