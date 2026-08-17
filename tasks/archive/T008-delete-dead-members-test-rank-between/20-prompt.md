# Execution Prompt

Read `10-description.md` first: this prompt assumes its context and evidence
and does not repeat them.

---

Delete `SyncRepository.deviceId` - a leftover from when the log carried a
device id, removed by ADR-0012 - together with everything that exists only
to carry it there: the `App.deviceId` parameter, the `deviceId:` argument
main.dart passes to `App`, and the argument at every `SyncRepository`
construction in the tests. Leave `_loadOrCreateDeviceId` and the key-value
row alone: `AuthService` still sends the device id at enrolment.

Keep `watchNames` on `DeviceNameRepository` and `DeviceNameService`, keep
trash/restore/watchTrash and `KeyringVault.withPassphrase` /
`withoutPassphrase`. They are deliberately below the UI line, and the
screens and tasks that consume them are still ahead of us.

Add a property test for `rankBetween` covering strict betweenness, repeated
insertion at the same position, and both boundary cases (`null` on either
side). Generate the ranks rather than listing them, with a fixed seed so a
failure is reproducible, and respect the documented precondition that
neither bound ends in `a`.

Run `fvm flutter analyze` and `fvm flutter test`.
