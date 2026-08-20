# Log

## The plan's guard refused the repair it was written to enable

The plan put one new refusal on `POST /account/key-material` — `lastSeq > 0
-> 409 account_has_records` — and had `AccountKeysService.restoreFromThisDevice`
POST to that same route. A damaged account has records by definition, so the
repair was refused by its own guard. `PUT` could not carry it either: `B009`
made `PUT` non-creating and the Boundaries keep it that way.

The server cannot tell a device holding the keyring from one holding nothing
without reading a record, which the Boundaries forbid. So the intent has to
ride something on the wire. Settled with the maintainer: **a second route**,
`POST /account/key-material:restore`, create-only and with no `lastSeq`
guard — the shape `/sync/records:fetch` and `/sync/snapshots:purge` already
use, and the same "intent rides the route, never a flag a client could
forget" the controller already argues for. Both routes insert-if-absent, so
neither can overwrite material that exists.

Rejected with the maintainer: a `restoring: true` flag on the existing route
(contradicts the argument already written on `KeyMaterialController`), and
dropping the server guard entirely (loses the acceptance criterion that
closes the destructive path at its source).

`30-plan.md` was corrected to say this before any code was written.
