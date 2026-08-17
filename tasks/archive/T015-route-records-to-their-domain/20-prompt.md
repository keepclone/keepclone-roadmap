# Execution Prompt

Read `10-description.md` fully, then
[ADR-0023](../../../adr/0023-records-route-to-their-domain.md). The design
was argued to conclusion with the user and is not yours to reopen — in
particular `markDirty` is a trigger and never a payload, the pointer map
stays, and `RecordKind` stays an enum in `sync/`.

`frontend/doc/architecture.md` already carries the picture
(`record-gateway.svg`) and the two flow descriptions. Build what it shows,
then change its "decided, not shipped" note to describe what runs.

Order, each step compiling and green:

1. `RecordGateway` and `RecordHandler<P>` in `sync/domain/`, with the
   registry, the two-part composition assert, and `requireTransaction` over
   `Transactor.inTransaction` — `T016` built the marker, this adds the rail
   on top of it.
2. One handler per kind, each in its own feature, and the four snapshot
   types moved out of `sync/domain/` with them. Services bind `apply` and
   `assemble`; modules register. Note the shape `T016` left: `NotesModule`
   builds two services and therefore registers two handlers, `SettingsModule`
   and `AuthModule` one each.
3. Route intake through the gateway and delete the switch, the four imports
   and `applyRemote` from `SyncRepository`.
4. Move assembly: services call `markDirty()`, the gateway calls back for
   the payload, `SnapshotQueue._assemble*` goes. The call sites to convert
   are listed in the Evidence section; `flush`/`flushAll` are cadence and
   stay.
5. Addressing last, because it is what finally lets `LabelService` and
   `DeviceNameService` drop `SettingsService`.

**Pin the labels republish with a test against today's behaviour before you
move it.** Nothing under `test/` references `scheduleFullPush`, so the rule
is currently unpinned in both places. Write the once-per-divergence test
first, watch it pass against the current code, then move the rule under it.
The one predicate that does change — an incoming snapshot naming no pointer
must republish nothing — gets its own test, and it is the only behaviour
this task is allowed to change.

Leave the entry room to grow and nothing more. `B010` adds `resolveFork`,
`F042` adds the generation decoders, `F043` adds severity. One obvious place
for each; none of them implemented here.

A record whose kind has no handler throws with `B003` named in the message.
Do not build the quarantine.

`test/support/test_services.dart` wires the four services the way the
modules do, and ten test files build on it. Handlers have to reach the
tests through it too, or a test can pass against a registration the app
does not perform.

No wire change, no schema change. `fvm flutter analyze` clean,
`fvm flutter test` green, and `frontend/doc/architecture.md` updated in the
same pass.
