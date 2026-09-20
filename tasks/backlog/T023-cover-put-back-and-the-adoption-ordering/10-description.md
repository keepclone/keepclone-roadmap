# Cover the SecureStore put-back failure and the adoption ordering

# Abstract

Two test gaps F103's review named and did not close. One path has no
test at all; one test does not guard the thing it sits beside.

# Context

**The put-back failure is untested.** When the core takes the keys out
of the `SecureStore` and the operation that follows fails, it puts them
back. The fake in `core/crates/keepclone-core/tests/support/mod.rs`
carries a `refuse_with` that makes the store refuse, and nothing calls
it — so a put-back that itself fails has never been executed, and what
the caller is told in that case is whatever the code happens to do.

**The adoption test does not guard the ordering.** `tests/enrolment.rs`'s
`an_adoption_the_server_refuses_leaves_the_keys_the_device_had` passes
against the old ordering as well as the new one. Its assertions only see
that the keys survived, which is the put-back's job; the ordering the
test is placed next to could be reversed without turning it red.

A test that cannot fail is worse than a missing one, because it reports
coverage of something nobody is checking.

# Goal

Drive the refusing `SecureStore` through the put-back path, and make the
adoption test fail if the ordering it sits beside is reversed.

# Acceptance Criteria

- A test drives `refuse_with` through the put-back path and asserts what
  the caller is told when the keys cannot be restored.
- `an_adoption_the_server_refuses_leaves_the_keys_the_device_had`, or a
  test beside it, fails when the adoption ordering is reversed — shown
  by reversing it locally and watching it go red.
- Whichever of the two the put-back already covers stays covered; this
  task adds discrimination, it does not move an assertion.

# Evidence

- F103's `50-result.md` — where both gaps were recorded at review.
- `core/crates/keepclone-core/tests/support/mod.rs` — `refuse_with`,
  defined and never called from any test.
- `core/crates/keepclone-core/tests/enrolment.rs` — the named test.
