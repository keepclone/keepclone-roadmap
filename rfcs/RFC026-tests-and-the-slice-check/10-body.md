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

# Reviews
