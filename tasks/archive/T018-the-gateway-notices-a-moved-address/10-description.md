# Let the gateway notice a moved address, not the settings handler

# Abstract

One feature names two others by kind to report a moved pointer

# Context

When the account moves a record — a device loses the settings race and the
label set is now published under an id it was not writing to — the handler
that owns that address republishes everything it wrote, or the set is
stranded ([ADR-0018](../../../adr/0018-records-on-the-wire.md)).

`T015` put the *routing* of that reaction in `RecordGateway`, which is what
[ADR-0023](../../../adr/0023-records-route-to-their-domain.md) asks for. It
left the *detection* in `SettingsRecordHandler`, which read its two pointers
either side of the apply and called `gateway.addressMoved(RecordKind.labels)`
and `…(RecordKind.devices)`.

That is one feature naming two others by kind, and it is brittle in the way
the bootstrap list was before `T017`: a third pointer-addressed domain gets
the recovery only if somebody remembers to add a third comparison here. The
settings feature has no way to know about it, and nothing fails if it does
not.

## The lever already exists

`RecordFetch.accountEntryPoint`, added by `T017`, means "the record every
other address lives inside". So the registry already knows which record can
move an address and which handler owns each one. Nothing new has to be
declared.

# Goal

No handler names another handler's kind. A domain added later is included in
the recovery by answering the members every handler already answers.

# Acceptance Criteria

- `RecordGateway.receive` compares the addresses either side of an apply and
  tells the handler that owns one that changed.
- It does so **only** when the applied record is the account entry point —
  every other kind costs one enum comparison.
- The predicate is unchanged: a kind whose address this device did not have
  before is not reported, because nothing was published under the old one.
- `SettingsRecordHandler` loses its `applyRecord` override, and with it
  `SettingsService`, which it held for nothing else.
- `RecordGateway.addressMoved` stops being public.
- No behaviour change: the five existing republish tests pass untouched.
- One test added: a record that is not the entry point cannot move an
  address.
- `fvm flutter analyze` clean, `fvm flutter test` green, and ADR-0018,
  ADR-0023 and `frontend/doc/architecture.md` describe the mechanism as
  built.

# Evidence

- `frontend/lib/settings/domain/settings_record_handler.dart` as `T015` left
  it — `applyRecord` naming `RecordKind.labels` and `RecordKind.devices`.
- `doc/adr/0023-records-route-to-their-domain.md` — "cross-domain reactions
  go through the gateway", which was half true in the code.
- `doc/roadmap/tasks/T017-bootstrap-is-the-accounts-not-syncs/` — the same
  fault one layer over, and the enum this reuses.
