# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Delete SnapshotQueue._assembleDevices and have scheduleDevices call
DeviceNameRepository.snapshot(), matching how the label path already works -
_assembleLabels is the only label assembler and applyRemote merges from
index(). Inject the repository rather than reaching for a global. Prove the
pushed devices payload is unchanged with a test. Run `fvm flutter analyze`
and `fvm flutter test`.
