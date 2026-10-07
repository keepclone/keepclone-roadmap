# D029 — log

Executed 2026-10-07 under the v2.1 lead, on branch
`doc/D029-sync-guide-page-matches-the-code`, cut from `5f247661`
(main's tip; `B182` landed as `32f04583`).

## Assumptions

```yaml
B182 on main:
  held: 32f04583 "Closes B182" is an ancestor of 5f247661. It touched
    store.rs, checked.rs, fetch.rs, pass.rs, blobs.rs and others, and
    migration 0009; it added no file to keepclone-sync/src.
27 files plus http/native.rs, no new one:
  held: src/ holds 28 .rs files at 5f247661, the same names as at
    484bc7cb (lib.rs and http/native.rs among them).
store.rs, blobs.rs, note_index.rs say what their columns mean:
  held: each module doc says "what every column means is here" (or
    "what their columns mean is here").
wasm binding names no Session or Account:
  held: grep over core/bindings/wasm/src finds neither;
    core/bindings/flutter/src/actor.rs:49 uses keepclone_core::Session.
```

## Judgement calls inside V3

- `fetch.rs` and `pass.rs` entries extended. `fetch.rs` now also fetches
  a record whose delete was refused (`B182`); the entry listed its
  other two uses, so a reader looking for that path would not find it.
  `pass.rs` sends a record's delete and applies its answers (where
  `B182`'s three answers live); the entry named the pull but not the
  deletes. Both are the modules the plan's analysis says the list
  describes for `B182`.
- `fork.rs` left as is: its entry names the horizon case only, and the
  module also holds the "deleted for good elsewhere" case. That
  omission predates `B182`, and V3 restricts changes to what is false.
- The tables sentence says "each of this crate's steps naming it" rather
  than the draft's "each naming the crate it serves": step 0001 is the
  storage crate's own bookkeeping table and names no crate.
- Entries placed beside their neighbours in the list's reading order
  (rebuild and rejoin after fork, peer and change_id after records,
  blobs and transfer before limits, error after status), not appended.

Lead, review round 1: exit back, 1 finding (the fork.rs entry omits the deleted-elsewhere copy), no RFC; the reviewer ran its own probes against the crate.

## Review round 1

- Finding 1 (fork.rs entry): fixed. The entry gains one line, "a note
  deleted for good elsewhere: an owed edit's copy" (`fork.rs:11-15`,
  `deleted_elsewhere`). This replaces the earlier reading of V3 above:
  the third criterion asks what each file holds, and the entry left
  out half of it.
- Nit ("naming it" read two ways): taken. The sentence now says "where
  each step this crate uses says so".
- Amended into the one commit; rebased onto `327f6ab2` without
  conflict. `cairn arch check` and `cairn adr check`: no findings;
  `cairn context` on both files unchanged.
Lead, review round 2: exit accept, 0 findings, no RFC.
