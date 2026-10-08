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

### engineering (agent) 2026-10-09

1. **Records, slices, contracts.** A changes one line of ADR-0038's
   body (line 244, inside the `CD the shape` code block): no claim, no
   `binds:`, no edge, no slice, no wire or schema contract. It also
   removes the ADR-0038 clause from T115's draft ADR-0023 revision
   (plan, "If H1 is answered yes"). B changes nothing in ADR-0038 and
   keeps that clause. The RFC's claim holds: `grep -n -i gateway
   doc/adr/*.md` gives 25 hits, and only 0038:244 sits in a code
   block. The others are about the old client's gateway (ADR-0023):
   ADR-0023's own lines, README:74 (its title), and 0016:297/373/384,
   0018:536/603, 0024:256, 0034:212, which name `RecordGateway` or the
   Dart client's routing. 0033:183 ("the gateway carrying it twice")
   names no class but describes ADR-0026 §3's carry-through, the same
   path 0034:212 names as `RecordGateway.unknownFieldsIn`. "gateway"
   appears nowhere in `core/crates` or `core/doc`.
2. **Core or shell.** Not relevant to either option: both are a word
   in a record and place no rule anywhere. A only makes the diagram's
   core box list parts the core has.
3. **Scope.** A is one line in one file, plus one clause fewer in the
   ADR-0023 revision. No dependency, no large file. B keeps a second
   name for one concept: "gateway" in ADR-0038 would mean the
   `RecordType` dispatch, and reading ADR-0038 would need ADR-0023
   beside it. A is the option that keeps one name per concept.
4. **Test.** No test fails if A is built wrong; it is a doc. The check
   is a host grep: after the commit, `grep -n -i gateway
   doc/adr/0038-*.md` prints nothing, and the box's right border stays
   in its column (drop `gateway, ` and pad nine spaces before `│`).
   T115's grep gate reads `.rs` source only, so it does not cover this.
5. **Docs and undo.** A documents nothing new; the why is in the
   ADR-0023 revision T115 writes. No Revisions entry is consistent with
   b8973434, which edited ADR-0038's body without one; ADR-0038's ports
   entries (2026-09-21) carried a reason of their own, and this word
   does not. Undo is a one-word revert. Under A the ADR-0023 revision
   must drop its ADR-0038 clause, or it cites a word that is gone.

Verdict: accept, A. Conditions: the ADR-0023 revision loses its
ADR-0038 clause in the same commit, and the box keeps its border.
