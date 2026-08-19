# Defend the keyless-account adoption race

# Abstract

Two devices adopting one account, later upload wins

# Context

When two devices enrol into an account with no key material inside one round
trip, both generate a keyring and the later `PUT` wins - the first device's
records become permanently unreadable, silently. `doc/encryption.md` records
this as accepted and undefended, and `AuthService._unlockOrCreateKeys` says
the same in a comment.

The same code path hides a second way to lose an account. A device whose
upload is answered ambiguously - a timeout, a dropped response - fails the
enrolment whole and discards the keyring it generated, along with the only
copy of the recovery code for material the server may already hold. Nobody
can open that account afterwards. It is not the race, it is older than this
task, and it is settled by the same re-read.

What the two cost is not the same, and that is what sets the scope. Sealed
notes cannot exist without key material, and nothing deletes that row, so
adoption only ever runs on an account that holds no encrypted notes: losing
the keyring there strands an *empty* account. The race is the one that
reaches notes - the loser goes on writing records under a keyring the
account's material no longer names, and every other device reads them as
garbage for good.

# Goal

Make adoption a create the server refuses twice, and have the loser open
what the winner stored instead of overwriting it.

`POST /account/key-material` creates and answers `409 key_material_exists`
when there already is some; `PUT` stops creating and answers
`404 no_key_material` when there is none, so the guard rides the verb rather
than a flag a client can forget.

# Acceptance Criteria

- `POST /account/key-material` stores an account's first key material and
  answers 204. A second `POST` answers 409 `key_material_exists` and leaves
  the stored document byte for byte unchanged - including when both arrive
  concurrently.
- `PUT /account/key-material` on an account with no key material answers 404
  `no_key_material` and stores nothing. On an account that has some it still
  replaces it, which is what a rewrap needs.
- A device that loses the race opens the winner's material rather than
  overwriting it: given the winner's recovery code it enrols on the winner's
  keys, and given none it fails with a message naming what happened, leaving
  no session, no stored keyring and the server's material untouched.
- A device whose own upload was answered ambiguously enrols on the keys it
  uploaded: it re-reads the material and opens it with the recovery code of
  the keyring it just generated. An upload that never landed still fails, and
  reports why it could not reach the server.
- The server still never parses `material_json`. The guard is existence, not
  content.
- `doc/encryption.md` no longer records the race as accepted and undefended;
  `backend/doc/architecture/api.md`, `backend/doc/slices/account/account.md`
  and `frontend/doc/architecture/keys.md` describe the two verbs, and
  ADR-0020 carries a dated revision recording the write contract and why
  `apiVersion` stayed 1.

# Evidence

- `doc/encryption.md:100-108` - the race, recorded as accepted
- `frontend/lib/auth/domain/auth_service.dart:254-275` - where it happens
- `backend/src/main/kotlin/com/keepclone/backend/account/KeyMaterialService.kt:37`
  - "a blind replace"
- ADR-0020, ADR-0029 §1
