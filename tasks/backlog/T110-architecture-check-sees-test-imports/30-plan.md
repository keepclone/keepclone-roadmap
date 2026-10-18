# Plan

**Not executable yet.** One fork reverses a written rule and needs a
change in cairn, so it was not defaulted: it is under "The signal" and
waits for the maintainer. The rest of this plan holds for option C,
the shape to execute if the recommendation (A) is not taken.

## The signal

Should a test's imports be checked against the slice boundaries? Today
they are deliberately not (`doc/architecture/slices/schema.yml`,
`registries.description`), and the check cannot be told otherwise from
this repository: cairn reads and resolves source roots only.

| | Option | For | Against |
|---|---|---|---|
| A | **Keep the exemption; cancel T110** (recommended) | The rule was argued when the registries were made and is stated on five pages. The 183 crossings a scan would find are fixture sharing and tests composing other slices' screens; none is an architectural claim. No cairn change | A test may borrow another slice's fixture and nothing says so |
| B | Hold tests to `may_depend_on` exactly (as filed) | One list; no new field | An edge written for a test also permits production code: a production file could import a test fixture and pass. Every backend slice gains an edge to `test-support`. cairn change; about 30 edges |
| C | A second list, `test_may_depend_on`, governing the test roots | Production edges stay true; tests' reach is recorded and watched | cairn change in two repositories; about 30 new entries, each with a `why`, which is the "registry full of fixtures" the schema rejected |
| D | Check only a test importing another slice's *test* files | Aims at the harm the task names, borrowed fixtures (18 on mobile) | Still needs a cairn change and a way to declare a shared test surface (`mobile/test/support/`, backend `test-support`); a third rule shape to explain |

Why A: the check exists to keep production slices apart, and it does.
What a test reaches is a cost paid in test upkeep, not in the app's
structure. Why C over B if A is refused: B makes the production edges
say something production does not do.

Under A the lead cancels T110 with this reason; nothing in either
repository changes.

## Open to veto

Each holds under C; none matters under A.

| # | Default | Why | Other choice |
|---|---|---|---|
| 1 | C covers all three registries, not only mobile | cairn reads every registry by one rule; a mobile-only switch would be a per-registry field nobody asked for | A per-registry flag, mobile only |
| 2 | The purged-note test moves to the `app` slice's tests (`mobile/test/`) | It composes seven of sync's screens and widgets around the editor; composing slices is what `app` does. `editor` keeps a narrow test edge to `sync` for the presence and its fixture | Keep it in place and widen `editor`'s test edge to those seven files |
| 3 | Shared fixtures (`sync/status_fixture`, `editor/note_fixture`, `pictures/picture_fixture`) stay where they are, reached through test edges | Moving them under `mobile/test/support/` makes `core` own sync's and the editor's test vocabulary | Move them to `mobile/test/support/` |
| 4 | A test file may import what `may_depend_on` or `test_may_depend_on` covers; a source file only what `may_depend_on` covers, and never a file under a test root | Tests reach at least what production reaches; production never reaches a test | Tests governed by `test_may_depend_on` alone |
| 5 | `[dev-dependencies]` stay unread | The core's Rust has no test root; reading them is a separate change | Read them against `test_may_depend_on` |
| 6 | The backend's three documented reach-throughs become test edges with the `why` the backend slices README already gives | They are argued there already | `approved_exceptions` entries |

## Analysis

```yaml
cairn (outside this repository):
  bin/cairn_lib/arch/imports.py:
    _registry_crossings / _source_files: only files under source_roots
      are opened
    _in_sources: an import resolves only to a file under source_roots,
      so a source file importing a test file is invisible too
  bin/cairn_lib/arch/loading.py: reads source_roots and test_roots;
    test_roots feed only coverage and ownership (model.Registry.roots)
  bin/cairn_lib/arch/loading.py:180: optional_fields is supported, so
    a new slice field needs no new loading shape
  doc/reference/arch.md: "The test roots" under "What it still cannot
    see"; bin/tests/test_arch.py asserts the clean run and the
    exception count
this repository:
  doc/architecture/slices/schema.yml: the exemption and its reason
    (registries, may_depend_on, imports, dependency.via)
  doc/architecture/slices/README.md: "What the rule does not cover"
  backend/doc/slices/README.md: "The test root is owned but not
    governed"
  backend/doc/slices/test-support/test-support.md: "Why it is a slice
    with no may_depend_on"
  mobile/doc/slices/*/meta.yml, backend/doc/slices/*/meta.yml: the
    edges the probe says tests need (description, Context)
```

## Implementation Strategy (option C)

Two commits, one per repository (root `CLAUDE.md`, "A change spanning
two repositories"). cairn lands first; this repository's commit takes
`Closes T110`, cairn's names T110 in its body.

**The cairn rule** (for the lead to file on cairn's board):

- Open files under `test_roots` as well as `source_roots`, and resolve
  an import to any present file under either.
- A crossing from a test-root file is permitted when a `via` of
  `may_depend_on` or `test_may_depend_on` covers it, or an
  `approved_exceptions` entry does.
- A crossing from a source-root file into a test-root file is always a
  finding.
- `test_may_depend_on` is an optional slice field, same entry shape as
  `may_depend_on`; the `fields`, `ports`, `children` and `unused`
  groups treat it as they treat `may_depend_on`.
- `arch usage` counts it; `doc/reference/arch.md` and cairn's copy of
  the schema say it; `test_arch.py` gains the fixtures.

**Here**: declare the field in the schema and replace the exemption
prose with the rule and its reason; move the purged-note test
(veto 2); write the test edges the check then reports, each with a
`why`; leave the check clean.

Rejected: B (production edges would lie); an `approved_exceptions`
entry per crossing (the Goal rules it out, and it is a drift number
that only shrinks).

## Files to Modify (option C, this repository)

```yaml
doc/architecture/slices/schema.yml: declare test_may_depend_on under
  optional_fields; registries and imports state the new rule
doc/architecture/slices/README.md: "What the rule does not cover"
backend/doc/slices/README.md: the test-root paragraph
backend/doc/slices/test-support/test-support.md: why it has edges
  pointing at it now
mobile/doc/slices/*/meta.yml, backend/doc/slices/*/meta.yml: test
  edges, about 30 in all
mobile/test/notes/editor/note_purged_elsewhere_test.dart: moves to
  mobile/test/ (veto 2), relative imports adjusted
```

## Task Checklist (option C)

1. Confirm the cairn change has landed: `cairn arch check` reports a
   crossing from a test file.
2. Declare `test_may_depend_on` in this repository's schema; the check
   accepts the field.
3. Move the purged-note test; it still passes.
4. Write the test edges the check reports, each `why` in the code's
   terms; no `approved_exceptions` entry is added.
5. Show the check can fail here: a deliberate test import across a
   boundary no edge permits is flagged, then removed.
6. Update the pages that state the exemption.

Claims to prove: a test file crossing to a slice its own has no edge
to is flagged; a test file covered by `test_may_depend_on` is not; a
production file covered only by `test_may_depend_on` is flagged (the
last two are cairn's tests).

## Boundaries

- No production file under `mobile/lib/` or `backend/src/main/`
  changes: this is about tests and records.
- No `may_depend_on` entry is added or widened for a test's sake; a
  test's reach goes in `test_may_depend_on` only.
- No `approved_exceptions` entry is added.
- `mobile/test/support/` keeps exactly what it holds (the core seam's
  fakes, `mobile/CLAUDE.md` "Testing"); no fixture moves into it.
- cairn's code is not edited from this task's checkout; the cairn
  change is its own commit in cairn.
- The purged-note test's assertions do not change, only its place and
  its import paths.

## Definition of done

Product checks:

```bash
cairn arch check
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

No backend or core code moves, so their suites are not implied.

Assumptions about the tree, checked before the first edit:

- The probe at 90cdd41f found 183 crossings in 75 test files (96 into
  `mobile/test/support/`, 18 mobile fixture-to-fixture, 21 mobile test
  into another slice's code, 48 backend). A new test since then adds
  to it.
- `mobile/test/*.dart` is owned by `app` and nothing else claims it.
- The purged-note test is the only `editor` test that imports `sync`'s
  screens. `note_pictures_test.dart` imports `sync/sync_presence.dart`
  and `status_fixture.dart`, so `editor` still needs a test edge to
  `sync` after the move, through those two files.
- cairn's schema copy and this repository's are separate files that
  differ in examples and the `registries:` block, and carry the
  exemption in the same words; the new field is declared in each,
  in its own repository's commit.

## Risks

- About 30 test edges each needing a `why`: if many read "the test
  builds X", the schema's objection was right, and the executor should
  say so in the result rather than writing filler.
- The cairn change lands without the source-into-test rule; a
  production import of a fixture would then pass unseen.
- A cycle: `test-support` tests reach `server`, `server` tests reach
  `test-support`; harmless for the check, but it reads oddly on the
  page.
