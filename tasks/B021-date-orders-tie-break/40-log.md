# Log

## The mutation check in step 8 does not say what it means

The plan's step 8 asks for two mutations: remove `id ASC` and confirm each
new test fails, then "flip it to `desc` and confirm the ascending-direction
assertions fail". The second one does not isolate what it names. A literal
`OrderingTerm.desc(t.id)` breaks the *first* assertion in each test — the
descending read — so the test aborts there and the ascending assertion is
never reached. It would have been a mutation the tests catch, reported as
evidence for an assertion that never ran.

Three mutations were run instead, each restored before the next:

| mutation | what failed |
|---|---|
| the three terms removed | all three tests |
| `OrderingTerm(expression: t.id, mode: axis)` | both date tests; the trash test passed, correctly — `watchTrash` has no direction to derive from |
| `mode:` inverted against `axis` | only the ascending assertion, `note_service_test.dart:585`; both descending reads passed |

The third is the one that earns the ascending read its place. Under it the
natural direction still comes back `[first, second]`, so a test that only
read the order the list opens in would have passed a query whose tie-break
reverses with the direction — the exact defect the boundary "do not derive
the new term's mode from `direction`" forbids.

## The doc comments counted terms, and the counts were the claim

`_termsFor`'s comment said "The other three look every bit as flippable and
are not", and the trap's heading said "the four beside it". Both were
counts of the title order's terms, stated as though they were the rule.
With `id ASC` now under every order the numbers differ per order, so the
counting was dropped rather than corrected: the comment now states the
shared closing term and why every order needs one, and the trap carries the
four orders' terms as a block so a reader counts them instead of trusting a
number in a sentence.

`manual`'s `id` justification moved with it. It was in the
`NoteSortOrder.manual` paragraph — deterministic minting, two offline
devices holding one rank — and it is one of three reasons for the same
term, so it now sits beside the other two rather than being the only one
written down.
