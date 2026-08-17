# Commit

```
doc: correct the Argon2id example in the encryption spec

The key-material example specified m=65536, t=3, p=4 while the code, the
tests and ADR-0020 all use m=65536, t=2, p=1, with p pinned to 1 because
package:cryptography runs Argon2 lanes on spawned isolates. The example is
the spec's only concrete rendering of these parameters, so a client written
in another language would have shipped the combination proven to hang
flutter_test and to be impossible on Flutter web.

Corrects the example and moves the "p must stay 1" warning from 80 lines
below it to directly beside it, leaving one home for the rule.
```

# Summary

`doc/encryption.md`'s key-material example now agrees with `PassphraseCost`
in `frontend/lib/core/crypto/crypto_suite.dart`, and the constraint that
makes `p=1` mandatory sits with the parameters it constrains. Documentation
only — no source file changed.

# Changes

`doc/encryption.md`:

- Example KDF block: `"t": 3, "p": 4` → `"t": 2, "p": 1`.
- Added a line under the example connecting `m: 65536` KiB to the `64 MiB`
  the rest of the document names, so both renderings read as one number.
- Moved the `p must stay 1` paragraph out of `Suite aead-1` to directly
  under the example, and extended it with the consequence a reimplementer
  needs: key material written with a higher `p` cannot be opened by the
  Flutter client. The isolate/`flutter_test`/web reason is a fact about
  this implementation; the interoperability failure is what binds the
  others.
- `Suite aead-1` now points at that warning rather than repeating it. Its
  ~590 ms cost paragraph stays where it was.
- "parameters can be raised later" → "the memory and iteration cost can be
  raised later" in the salt paragraph, which with `p` pinned was otherwise
  contradicted by the warning above it.

# Tests

None run, and none apply: no source, test or build file was touched.
`git status` limits the diff to `doc/`. The parameters the example now
states are the ones
`frontend/test/core/argon2id_vector_test.dart:36-39` already pins against
the Argon2 C library's vectors and
`frontend/test/auth/keyring_vault_test.dart:228` already asserts.

# Documentation

`doc/encryption.md` is the whole change. Every other rendering in the repo
was already correct and was left untouched: `ADR-0020:205-217`,
`frontend/doc/architecture.md:353-358`, `crypto_suite.dart:24-39`,
`argon2_benchmark.dart:57`, and the two tests above. No ADR needed
updating — this corrected the spec toward the decision ADR-0020 already
records, rather than changing a decision.

# Follow-up

`doc/planning/inventory.md` (B9/D16),
`doc/planning/architecture-and-drift-review.md` (B6) and
`doc/planning/roadmap-summary.md` still quote `t: 3, p: 4`. That is
deliberate: they are the dated review that found this defect and the
evidence this task cites, so they describe `encryption.md` as it was, not
as it is. A reviewer who would rather see them annotated as resolved
should say so — it is a roadmap-hygiene decision, not part of this fix.
Their line references into `encryption.md` now point a few lines off for
the same reason.
