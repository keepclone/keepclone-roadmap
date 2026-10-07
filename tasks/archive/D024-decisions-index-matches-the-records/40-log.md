# Log

## Execution

Cut from a9ad5609 (main's tip, after B111, D013 and D026 landed).

Plan's assumptions, checked on that tree:

```yaml
only_pipe_block_in_readme: held -- 45 lines start with "|", all of them
  the table (README lines 50-94)
F100_done_no_F099_code: held -- F100 is done in the store, F099 is in
  backlog; no browser shell in the tree (core/bindings/wasm is a
  binding, core/playground is the document playground, frontend/ is the
  frozen reference)
ADR-0028_row_matches: held -- not in the base diff
rows_that_differ: changed -- 10, not 11. ADR-0043's row already
  matched, because B111 edited it with its record. The other ten were
  the ones the description lists.
```

The table was replaced row by row with Edit (the harness refuses a
shell paste into a repository file); the closing diff of the README's
rows against `cairn adr list --table` is what shows the paste is
verbatim.

`cairn context doc/adr/README.md` lists B114 (ready) as an unfinished
task on the README. When it lands it re-drifts ADR-0032's row; the
plan's Risks already gives that row to B114.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer ran its own row diff and checks. Rebased by the lead onto main 08302a20 (clean, mobile only vs doc/adr): tip 688e613c; cairn adr check re-run, no findings.
