# Keep the pinned-sections check where the next reviewer finds it

# Abstract

The notes list puts a card under Pinned or Others by the core's answer,
never by the card's own pinned flag, and the only check of that is a
search one finished task ran by hand and nothing records. The next
reviewer has no reason to run it, so a change that sorts by the flag in
the app could pass unnoticed. It becomes a test if one can be written,
or else an entry in the toolbox page of commands.

# Context

```yaml
F112 30-plan.md:615 and 50-result.md:180
  grep -rn "\.pinned\b" mobile/lib/notes/list | wc -l   # 0
doc/toolbox.md
  no row for it; every "pinned" hit in the file is about pinning a
  toolchain
F118 (2026-09-22)
  a mixed selection pins everything and only an all-pinned one unpins,
  so Card.pinned is read in exactly one function,
  everySelectedIsPinned in selection.dart. The expected answer is
  now one file, not zero:
  grep -rln "\.pinned\b" mobile/lib/notes/list   # selection.dart
```

The invariant it guards is real: the list's two sections come from the
count the core answers, never from a card reading its own flag — which
is what keeps the split a rule of the core's and not a sort in the
shell. `doc/toolbox.md` says a toolchain command without a row is not
shipped; this one is a by-hand check, which the page also covers.

A grep that lives in an archived task's gate is a check that has
already stopped running.

# Goal

The check is where the next reviewer will find it, or it is a test.

# Acceptance Criteria

- Either a test asserts that the sections come from the count — which
  is the better answer if it can be written — or `doc/toolbox.md`
  carries the row: the command, the question it answers, and who reaches
  for it.
- A toolbox row expects exactly one file, `selection.dart`, and says
  why that one read is allowed: it decides pin-or-unpin for a batch,
  never a section.
- The invariant is stated where the list's own documentation is, not
  only in the toolbox.
- `cd mobile && fvm flutter test` is clean if a test is added.

# Evidence

- `F112`'s review — the `.pinned` gate line has no toolbox row
- `F112`'s `30-plan.md:615` and `50-result.md:180` — the command
- `doc/toolbox.md` — the rule that a command without a row is not
  shipped
- `F052` — the decision the check guards
- `F118`'s `30-plan.md`, V2, and its `50-result.md` follow-up — the
  one read, and "one file, not zero"
