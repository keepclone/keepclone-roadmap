# May T115 drop the word gateway from ADR-0038's component diagram?

# Background

ADR-0023 (the old client) put a record gateway between every feature
and the sync machinery, so sync knew nothing of a note's model. RFC002
found the core has no such gateway: one engine over two record
classes. Its answer (option A, 2026-10-09) has T115 fold the knowledge
of a note's model out of the sync crate and revise ADR-0023 in the
same commit to say so.

ADR-0038's component diagram (`doc/adr/0038-one-rust-core-and-a-shell-per-platform.md`, line 244) draws the core's sync slice as:

```
│ sync: gateway, engine, outbox, rungs, quarantine, rejoin, blobs   │
```

After T115 "gateway" names nothing in the core. ADR-0038 holds
preference claims, so an agent may not edit it without the
maintainer's word, and RFC002 authorised only ADR-0023.

T115 does not wait on this answer. Until it comes, T115's executor
leaves ADR-0038 alone and the ADR-0023 revision names the line.

# Discussion

The criterion: whether a word in a component list is reasoning. It is
not; the line lists parts, and the part is gone. Option A keeps the
diagram true in the commit that makes it false. Option B keeps the
record untouched at the price of a diagram explained elsewhere.

If A is chosen after T115 has landed, the one-word drop is a small
doc commit on its own, named here.

# Reviews
