# D030 log

Lead, 2026-10-07: the preparer reported a signal: ADR-0013 holds preference claims so the clause change is the maintainer's, and wider: "ADR-0023 rejects a switch on the kind inside the sync layer; the core's sync crate switches on kind in fork.rs, apply.rs, checked.rs, blobs.rs and store.rs; records.md still says Both are built." Filed as RFC002, which blocks D030. D030 stays at backlog until it is answered.

- 2026-10-09 lead: RFC002 accepted, option A with a fold: this task drops ADR-0013's clause as drafted; the ADR-0023 revision is T115's, not this task's.
