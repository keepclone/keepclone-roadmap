# Whether the architecture check should hold tests to their slice's edges

# Background

The slices of each component are data under `mobile/doc/slices/`,
`backend/doc/slices/` and `core/doc/slices/`, checked by `cairn arch
check`. Each slice owns a source root and a test root. Its
`may_depend_on` list says which slices its source may import.
`doc/architecture/slices/schema.yml` says the list governs the source
roots and not the test roots, and gives the reason: a test constructs
the collaborators of what it exercises, and turning each of those
constructions into a port would fill the registry with fixtures that
say nothing about the architecture.

T110 was filed from T071's review on 2026-09-27, when the editor's
`note_purged_elsewhere_test.dart` was found importing the sync slice,
which the editor slice may not reach, with the check clean. Preparing
T110 on 2026-10-18 found the rule above, cairn's reader opening only
source roots, and 183 such crossings in 75 test files when test roots
are read as source roots (mobile 135, backend 48). T110's plan holds
the full analysis and is written for option c.

# Discussion

The question is which of two things the maintainer wrote stands: the
rule that tests are outside the check, or the task that asks the check
to cover them. A lead may not cancel a task or rewrite a rule on its
own, so both go back as options.

The deciding criterion: what the slice registry is for. If it says
what production code may reach, tests are rightly outside it (a). If
it is to say what every file of a slice may reach, tests need their
own list, since the source list would let production import test
files (c). Option d holds a middle rule that catches fixture sharing
but not the crossing T110 was filed for.

Cost that does not decide it but is worth knowing: c needs a change in
cairn, which lives outside this repository, and about thirty edges
here; a needs nothing.

Corrections from the engineering review, which the options above do
not carry: option d would flag T071's crossing after all, through the
test's imports of sync's fixtures, and about 150 of the 183 crossings
with it, so it is not much narrower than c. Two kinds of crossing are
closer to structure than "fixtures": the purged-note test sits in the
editor slice but composes sync's screens, and backend tests reach
another slice's repository. T110's plan also held an option b, tests
held to `may_depend_on` itself; it was dropped because every edge
added for a test would also let production code import test files.
Under a, the purged-note test can still move to the app slice's tests
as an ordinary fix, with no rule change.

# Reviews

### engineering (agent) 2026-10-18

Checked at 90cdd41f: `schema.yml` says what the RFC says
(`registries.description`, `may_depend_on`, `imports`); cairn's
`arch/imports.py` builds its file set and resolves imports from
`source_roots` only (`_source_files`, `_in_sources`), and its
`doc/reference/arch.md` says so under "The test roots";
`cairn arch check` is clean. Spot checks of the probe: the
purged-note test imports seven `lib/sync` files and three of `sync`'s
test files, and `editor` has no `sync` edge; `sync/status_fixture.dart`
is imported from app, editor, list and pictures tests; `core` owns
`mobile/test/support/**`; 20 backend test files import `support`,
whose slice has no edges. All match the plan's breakdown.

1. **What each option changes.** a: nothing in either repository; T110
   is cancelled. c: in cairn, `arch/imports.py`, `arch/loading.py`,
   its schema copy, `doc/reference/arch.md` and `test_arch.py`; here,
   `schema.yml`, `doc/architecture/slices/README.md`,
   `backend/doc/slices/README.md`, `test-support.md`, most slices'
   `meta.yml`, and one moved test. d: the same cairn files, plus a way
   to declare a shared test surface, which the RFC does not mention.
   No option touches an ADR, a principle, a trap or a wire contract.
2. **Core or shell.** Not relevant to a, c or d: this is a question
   about the repository's tooling, not a product rule with a platform.
3. **Where the complexity sits.** a adds nothing anywhere. c spreads
   over two repositories and nearly every slice's meta. It adds a
   second name, `test_may_depend_on`, for the idea `may_depend_on`
   already names. It also makes each new widget test that stands up a
   neighbouring screen edit a registry first. That cost repeats with
   every test written, not once. d is narrower in kind but not in
   count: 96 imports into `test/support/`, 18 mobile fixture imports
   and 39 into backend `support` are all test-to-test-file crossings,
   so d flags about 150 of the 183.
4. **Which test fails if it is built wrong.** a builds nothing. The
   existing check and cairn's `test_arch.py` keep running on the host.
   When a test's borrowed fixture or screen changes, the compiler and
   `flutter test`/`gradlew test` fail on the host, which is where this
   perspective wants a mistake found. Under c, the three cairn tests the
   plan names would run on the host too.
5. **Docs, and going back.** a needs no new doc: the reason is already
   written on five pages, and it gives the why. The one false thing
   left is that `cairn context` lists "may reach" for a test file and
   does not say the edges do not apply (seen on the purged-note test).
   The RFC sends that to cairn. Going back from a costs nothing now,
   and c stays possible later. Going back from c means removing a
   field in cairn and about thirty edges here.

Overclaims and omissions:

- Option d's cost and the Discussion say d would not flag T071's
  crossing. It would flag the file: the purged-note test imports
  three of `sync`'s test files (`covering_run`, `fake_timers`,
  `status_fixture`). d would not flag its seven screen imports.
- Option a's gains say none of the 183 crossings is structure. Two
  kinds are closer to it than "fixture": the purged-note test composes
  seven `sync` screens and is filed under `editor`, which is the `app`
  slice's job; and backend tests reach `auth.DeviceRepository`, another
  slice's repository. Both are already written down
  (`backend/doc/slices/README.md`) or cheap to fix without the check,
  so this does not change the verdict.
- The keys skip b. The plan's option B (tests held to the production
  list) is rejected there, because production edges would then permit
  what production does not do. The RFC does not say so.
- Under a, moving the purged-note test to `mobile/test/` stays
  possible as an ordinary fix. The RFC presents the crossing as
  staying.

Verdict: accept a. Deciding answer (3): c buys a record of what tests
reach at an upkeep cost paid on every new widget test, across two
repositories. Most of what it would record is fixtures. The property
the slices exist for, production code kept apart, is already checked.
