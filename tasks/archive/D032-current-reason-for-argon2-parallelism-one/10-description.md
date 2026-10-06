# Give a current reason why Argon2's parallelism stays at 1

# Abstract

ADR-0020 and two docs say Argon2's parallelism setting must stay at 1
because the old client's Dart encryption library would run it on threads
that hang in tests and do not exist on the web. No running app uses that
library any more, so the stated reason no longer holds, and whether
another reason exists is argued nowhere. The maintainer is to say what
reason, if any, keeps it at 1, and the record and docs then say the
same.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 5:
"Whether the pin keeps another reason ... is ADR-0020's to re-derive;
the text was not reworded here"). A question about a record's
reasoning: the maintainer's, so a D task in v2.1. Nothing a person sees
changes.

```yaml
the record, at 0607bb0f (845a04b4's line numbers in brackets):
  doc/adr/0020-key-management.md:43-51 [43-51] r5 (empirical):
    "Parallelism is pinned to 1 because the library runs lanes on
     spawned isolates, which hangs under `flutter_test` and has no
     counterpart on web." evidence ../encryption.md
  :264-310 [262-308] "## Library": package:cryptography; "Parallelism
    is pinned to 1, and this is the trap worth remembering" (293-305)
  :313-321 [311-318] Revisions 2026-09-16: r5's no-isolate finding
    "stops bearing on the unlock, which runs in a Web Worker in the
    browser; `p=1` stays because nothing needs the lanes. The *Library*
    section below describes the Dart client being replaced."
the pages, at 845a04b4:
  doc/encryption.md:88-93 "**`p` must stay 1**, and not as a cost
    decision: package:cryptography ... A client that writes a wrap with
    a higher p therefore produces key material the Flutter client
    cannot open."
  core/doc/architecture/crypto.md:107-117 the same reason, then:
    "RustCrypto's argon2 has no such limit ... every client reads
    every wrap, so a cost one reader cannot run is a key it cannot
    open"
the core, at 0607bb0f:
  core/crates/keepclone-crypto/src/kdf.rs:16-37 parallelism is read
    from the wrap; the pin is the writer's
```

Decided (the maintainer, 2026-10-07): **`p` stays 1 for a reason,
not as a hard limit.** Every device opens every wrap, and the core
computes Argon2's lanes one after another on every target: the
`argon2` crate's `parallel` feature is off, and the browser's unlock
runs in one Web Worker with no threads to give it. Lanes computed in
sequence cost the device about the same time as one lane, so more
lanes buy it nothing. An attacker with parallel hardware runs the
lanes side by side and holds the memory for a shorter time per guess,
so more lanes make each guess cheaper for them. A writer that ran
lanes in parallel could afford a larger `t` in the same time, and the
slowest reader would then pay that whole cost alone. Any reader still
opens any `p` (`kdf.rs`); the choice is the writer's. Options
rejected: a bare convention any writer may raise (it hides the
slowest-reader cost), and raising `p` with `rayon` on Android (the web
unlock gets about ×p slower, and a new dependency).

Measured in preparation (a probe, not committed): the core's
`stretch_passphrase` at m=65536, t=2, release build on the host,
single-threaded: about 95 ms at both p=1 and p=4 over repeated runs
(review's measurement; preparation's single run, 116 ms against 96 ms,
was a cold first call). `cargo tree` shows no `rayon` and `argon2`
with its default features only.

Decided: r5 is rewritten to that reason, with a Revisions entry,
since the reasoning changes. The *Library* section keeps what holds
for the core: one implementation (ADR-0038), the cost stored in the
wrap, the pin, the vectors. `doc/encryption.md` and `crypto.md` give
the reason in a sentence and link r5. The last sentence of the
2026-09-16 Revisions entry goes, under `D033`; the two land together.

Decided in review (the maintainer, 2026-10-07):

- **r5 keeps its id.** It answers the same question, why `p` is 1,
  and the answer stands; the reason is revised, not removed. A new id
  would leave superseded ADR-0037's `depends_on: ADR-0020#r5` dangling
  and need that record edited. Accepted cost: `rests-on ADR-0020#r5`
  lists ADR-0037 against a reason it did not rest on.
- **Sodium's rejection is rewritten in the same pass.** Its reasons
  were Dart's (little used in Dart; a native build against pinned
  toolchains), and the core compiles C for every target already. It
  stays rejected because no maintained Rust build of libsodium targets
  the browser's `wasm32-unknown-unknown` (`libsodium-sys-stable`
  reaches WebAssembly only through WASI; `sodiumoxide` is unmaintained,
  RUSTSEC-2021-0137), so it would cost the one implementation. The
  cost of RustCrypto is named: ChaCha20-Poly1305 audited by NCC Group
  (2020), Argon2 not audited.

# Goal

The reason `p` stays 1 is stated from the core and the clients that
run it, in ADR-0020 and the pages and code comment that repeat it;
none of them rests the pin, or the cost's timing, on
`package:cryptography`.

# Acceptance Criteria

- ADR-0020's r5 and *Library* section state the current reason, and a
  `## Revisions` entry says why r5 changed (`doc/adr/00-RULES.md`).
- `doc/encryption.md` (the `p` paragraph and the suite's cost
  paragraph), `core/doc/architecture/crypto.md`'s `p` trap and the
  comment on `SETTLED_COST` in `keepclone-core` say the same reason or
  link r5, and none gives a pure-Dart timing as the cost's.
- `cairn adr check` is clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 5, and Documentation
  ("`doc/encryption.md`'s reason for Argon2 `p = 1` (a finding)")
- `doc/adr/0020-key-management.md:43-51, 264-310, 313-321` (0607bb0f)
- `doc/encryption.md:88-93`, `core/doc/architecture/crypto.md:107-117`
  (845a04b4)
- `core/crates/keepclone-crypto/src/kdf.rs:16-37`
- `core/crates/keepclone-core/src/account/keys.rs:21-31` (the
  comment repeats the Dart reason), `doc/encryption.md:329` (the
  pure-Dart timing), both found in preparation
- Neighbour: `D033` (ADR-0020:318's status clause)
