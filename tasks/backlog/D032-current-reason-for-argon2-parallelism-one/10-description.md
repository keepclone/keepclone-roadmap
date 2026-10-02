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

## Open questions (the maintainer's)

- **Does `p = 1` keep a reason?** Candidates, none of them written
  down: the browser's unlock runs in one Web Worker with no threads,
  so lanes buy no speed there and only a memory layout; a
  low-end phone's cores; nothing needing the lanes (the 2026-09-16
  revision's own wording). Or the pin is only a convention now and a
  writer could raise it.
- **What the record does with it.** A new reason in r5 (and a
  Revisions line, since the reasoning changes), or r5 and the
  *Library* section left as history of a superseded implementation
  with the current reason stated beside them. The 2026-09-16 revision
  already calls the *Library* section the Dart client's; `D033` removes
  that status clause, and this task decides what the section is.
- Whether `doc/encryption.md` and `crypto.md` then carry the reason
  or point at the record.

# Goal

The reason `p` stays 1 is stated from the core and the clients that
run it, in ADR-0020 and the two pages that repeat it; none of them
rests the pin on `package:cryptography`.

# Acceptance Criteria

- The maintainer's answer to the first open question is recorded in
  the task.
- ADR-0020 states the current reason (or that the pin is a
  convention), with a `## Revisions` line if the reasoning changed,
  per `doc/adr/00-RULES.md`.
- `doc/encryption.md:88-93` and `core/doc/architecture/crypto.md:107-117`
  say the same reason, or link the record for it.
- `cairn adr check` is clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 5, and Documentation
  ("`doc/encryption.md`'s reason for Argon2 `p = 1` (a finding)")
- `doc/adr/0020-key-management.md:43-51, 264-310, 313-321` (0607bb0f)
- `doc/encryption.md:88-93`, `core/doc/architecture/crypto.md:107-117`
  (845a04b4)
- `core/crates/keepclone-crypto/src/kdf.rs:16-37`
- Neighbour: `D033` (ADR-0020:318's status clause)
