# Log: T053

## Preparation (2026-10-09, on main at 2654b76c)

- The old criteria asked for a split into "op log, ids, container
  overhead". Loro's snapshot format is not split field by field from
  outside the crate. The criteria now split by what the product can
  export (stored form, state alone, checkpoint at the horizon) and by
  commit pattern (one change per second against one change). Veto row 4.
- The cost on the account is set less by Loro than by three policies:
  the ninety-day horizon (nothing younger is ever cut), the server's
  three kept checkpoints, and the 512-byte padding floor on every delta.
  The task now measures through them, not only `export_local()`.
- Found while reading: a note's checkpoint is one row, and the server
  refuses a row over 1,048,576 characters for good. ADR-0039's "a note
  grown large is copied" is not built. A first estimate puts ninety
  days of scattered typing above that limit, which is why bar A files
  in v2.1.
- No deployment sets an account limit (ADR-0035 default is unlimited);
  the 1 GB in the backend's configuration is an example comment. Bar B
  is measured against it for want of a real one. Veto row 9.
