# Plan

## Analysis

```yaml
the record:
  doc/adr/0020-key-management.md:43-51  r5, empirical, evidence
    ../encryption.md: pure-Dart timings, and the pin rests on
    package:cryptography's isolates
  :264-310 "## Library": package:cryptography and package:crypto, the
    sodium alternative, the pure-Dart timing, the isolate trap, the
    Dart vector test
  :313-321 Revisions 2026-09-16 (its last sentence is D033's)
  revised: [2026-09-16]
the pages:
  doc/encryption.md:88-93   "`p` must stay 1" on the Dart reason
  doc/encryption.md:329-333 "~590 ms ... the pure-Dart implementation
    is usable"; the parameters-in-the-wrap sentence holds
  core/doc/architecture/crypto.md:107-123 trap, binds kdf.rs and
    vault.rs, on the Dart reason
the code:
  core/crates/keepclone-core/src/account/keys.rs:21-31 SETTLED_COST,
    comment on the Dart reason
  core/crates/keepclone-crypto/src/kdf.rs:12-25 reads p from the wrap,
    comment points at doc/encryption.md for the pin; holds
  core/crates/keepclone-crypto/tests/argon2id.rs, vectors/argon2id.json
    the settled-cost entry equals the C library's vector (crypto.md:67)
records tied to r5:
  ADR-0037 depends_on ADR-0020#r5: superseded, not edited
  ADR-0038:437-439 refines ADR-0020, "its no-isolate finding stops
    mattering because the unlock runs in a worker": still true as the
    reason for that refinement, not edited
```

## Implementation Strategy

Rewrite r5 in the record's own terms to the decided reason
(`10-description.md`), still `empirical` (it rests on an observation of
this code: the crate's features and the timing), with evidence moved to
`core/doc/architecture/crypto.md`, where the trap carries it.

Cut the *Library* section to what holds for the core:

- one implementation, in Rust, `core/crates/keepclone-crypto`, which
  every shell calls (ADR-0038)
- the sodium paragraph, unchanged (see Boundaries)
- the cost stored in the key material, so a device measurement can
  change it without invalidating a wrap; no pure-Dart timing
- the `p` paragraph: the decided reason, and the trap it sets — a
  writer that runs lanes on threads could pick a cost the slowest
  reader pays alone
- the implementation pinned against the Argon2 C library's own vector,
  naming the core's test

Add a Revisions entry dated 2026-10-07 above the 2026-09-16 one, and
`2026-10-07` to `revised`. It says why r5 changed: its finding was
about a library no running app uses; the pin keeps a reason of its own.
It keeps, in one sentence, the general lesson of the old trap: a
benchmark that does not run the way the product runs can measure a
different code path.

The pages give the reason in a sentence or two and link r5. The
`SETTLED_COST` comment says the same in a line and names r5.

Rejected: leaving r5 and the *Library* section as history beside a new
reason (a record states the target; git holds the history); restating
the full argument on each page (one place to keep true).

## Files to Modify

```yaml
doc/adr/0020-key-management.md: r5, revised, ## Library, ## Revisions
doc/encryption.md: the p paragraph (:88-93), the cost paragraph
  (:329-333)
core/doc/architecture/crypto.md: the p trap's prose; heading and binds
  unchanged
core/crates/keepclone-core/src/account/keys.rs: the SETTLED_COST
  comment only
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Rewrite r5 and add `2026-10-07` to `revised`.
3. Rewrite the *Library* section.
4. Add the Revisions entry.
5. Edit the two `doc/encryption.md` paragraphs.
6. Edit the `crypto.md` trap.
7. Edit the `SETTLED_COST` comment.
8. With `D033`: run the product checks; one commit for both.

## Boundaries

- **No code behaviour changes.** `SETTLED_COST`'s values, `kdf.rs`, the
  vectors and the `argon2` crate's features stay as they are.
- **The sodium alternative is not re-argued.** Its frontmatter entry and
  its *Library* paragraph are argued in Dart terms; whether the
  rejection holds for a Rust core is the maintainer's question, not this
  task's. Name it in the result.
- **ADR-0037 and ADR-0038 are not edited** (see Analysis).
- **The 2026-09-16 Revisions entry** loses only its last sentence, and
  that is `D033`'s edit.
- **Dated design notes are not edited** (`doc/design-notes/`).
- `kdf.rs`'s comment holds and stays.

## Definition of done

Product checks:

```bash
cairn adr check
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
```

Assumptions about the tree:

- r5 is the only claim in ADR-0020 that rests on `package:cryptography`;
  the sodium alternative mentions Dart but argues sodium.
- No other page under `doc/`, `core/doc/`, `mobile/doc/` gives the Dart
  reason for `p`, outside `doc/design-notes/` and ADR-0037.
- `core/doc/architecture/crypto.md:67`'s claim that the settled-cost
  vector equals the C library's is what `tests/argon2id.rs` checks.

## Risks

- The new r5 overstates the measurement: one host, release build, not a
  phone and not wasm. The claim must rest on the sequential computation,
  with the timing only as the observation that it costs the device
  about the same.
- `cairn adr check` may read r5's `evidence` path; a wrong relative path
  shows there.
