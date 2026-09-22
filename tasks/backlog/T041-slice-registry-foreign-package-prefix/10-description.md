# Let a slice registry declare a foreign package prefix, and its one file

# Abstract

`cairn arch check` builds a registry's prefixes from its own source
roots, so a rule about a package another registry owns cannot be written
at all — and `F110` has to enforce `F100`'s one-file criterion with a
grep gate instead.

**This is work in the cairn repository.** It is recorded on this board
because this is where it was found, and because `F110` and `F117` are
the tasks that feel it.

# Context

`F100` asks for "exactly one Dart file names the generated output
directory … enforced by `cairn arch check`". `F110`'s preparation found
that the check cannot answer it:

```yaml
the shape today:  a registry's import prefixes are derived from its own
                  source roots
what mobile/ needs: a rule about package:keepclone_core, whose lib/
                  belongs to the core's registry, not mobile/'s
the consequence:  F110 narrows F100's wording and enforces the
                  one-file half with a grep gate line, which is a check
                  outside the tool that owns the question
```

A gate line works and is honest about being a gate line. What it is not
is the architecture registry: it lives in a different file from the
slice rules it is about, nothing points from one to the other, and
`cairn arch check` reports a clean tree while an untracked rule is being
held up elsewhere.

`F117` takes `frontend/`'s registry out of `cairn arch check` and
freezes the tree as a reference, which is the moment the remaining
registry's rules matter most.

# Goal

A slice registry can name a package another registry owns and say which
one file may import it, and `cairn arch check` enforces that.

# Acceptance Criteria

- A registry can declare a foreign `package:` prefix and the single file
  permitted to name it, in the registry's own schema.
- `cairn arch check` fails on a second file importing that prefix and
  passes on the permitted one; both directions are tested in cairn.
- `mobile/doc/slices/` carries the rule, and `F110`'s grep gate line
  comes out of the gate in the same change — or the task says why it
  stays.
- cairn's own toolbox page and the registry schema describe the new
  field.

# Evidence

- `F110`'s `10-description.md` — "a foreign `package:` prefix is not
  something `cairn arch check` can resolve today", and the gate line it
  ships instead
- `F100` — the criterion this would let the check enforce
- `F117` — the transition that leaves one registry holding the rule
- cairn's `arch check` and its registry schema, in the cairn repository
