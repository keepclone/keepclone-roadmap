# Name the record delete the backend really has, in its guide and the storage-limit decision

# Abstract

`backend/CLAUDE.md` and ADR-0035, the decision that bounds an account's
storage, both name `records:purge` as a call the storage limit must
never refuse, but the backend has no such call: a record is deleted
with `DELETE /sync/records/{recordId}`, so a developer checking that
rule looks for an endpoint that is not there. It belongs in v2.1, whose
goal includes docs that say what the code does. The guide's line is a
developer's fix, but the decision's sentence changes only on the
maintainer's word, so the task quotes it for them: "`records:purge`,
`snapshots:purge` and deleting a blob, because they are how an account
gets back under".

# Context

Noticed in `B182`'s execution (its `50-result.md`, Noticed). Read again
at main `a9ad5609`.

```yaml
the_calls_the_backend_has (SyncController.kt, AttachmentController.kt):
  delete a record:      DELETE /sync/records/{recordId}   (:60)
  purge snapshots:      POST /sync/snapshots:purge        (:76)
  delete a blob:        DELETE /attachment/blobs/{ciphertextHash}
  no "records:purge":   grep finds it in no code, only in the two
                        pages below (and in tasks)
the_pages:
  backend/CLAUDE.md:93: >-
    "`records:purge`, `snapshots:purge`, `DELETE /attachment/blobs/{hash}`
    and `PUT /account/key-material` must never ask it"
  doc/adr/0035-an-accounts-storage-is-bounded.md:128-129: >-
    "**4. Four calls are never refused by the ceiling.** `records:purge`,
    `snapshots:purge` and deleting a blob, because they are how an
    account gets back under; ..."
what_holds: >-
  The rule itself is true: the record delete never asks the storage
  ceiling (B182's result: `StorageCeilingApiTest` "an account at its
  limit can still purge, delete and rewrap" stays green after B182).
  Only the name is wrong.
the_scope_rule: >-
  v2.1's goal names docs that say what the code does, and also closes
  its scope to found tasks that lose data or block one already there.
  Whether this enters v2.1 is the maintainer's call; it is placed in no
  milestone until then.
the_adr_rule: >-
  ADR-0035's rationale (r2) is a logical claim, which an agent may
  re-derive and propose (doc/adr/00-RULES.md, "What an agent may
  change"); the lead's brief adds that a decision's sentence changes
  only on the maintainer's word. This task proposes the wording; the
  maintainer approves it before it is written.
```

Default wording, open to veto: in both pages, `records:purge` becomes
"deleting a record (`DELETE /sync/records/{recordId}`)"; in ADR-0035 §4
the sentence then reads "Deleting a record, `snapshots:purge` and
deleting a blob, because they are how an account gets back under; ...".
The decision's substance does not change, so no other record's
reasoning moves with it (`doc/adr/00-RULES.md`, "Never change a record
in isolation").

# Goal

Every page that names the calls the storage limit never refuses names
the record delete the backend has.

# Acceptance Criteria

- `grep -rn 'records:purge' backend doc core mobile` finds nothing.
- `backend/CLAUDE.md` and ADR-0035 §4 name the record delete as the
  backend routes it, in the wording the maintainer approved.
- `cairn adr check` reports no findings.

# Evidence

- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncController.kt`
  :60 and :76 at `a9ad5609`.
- `backend/CLAUDE.md`:93, `doc/adr/0035-an-accounts-storage-is-bounded.md`
  :128 at `a9ad5609`.
- `B182`'s `50-result.md`, Noticed.
