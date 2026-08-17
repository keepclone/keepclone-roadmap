# Analysis

Position 16 of 34 in the v1 execution order.

The same duplication T004 removes, at one tenth the size; do it while the
sync-layer context is still loaded.

# Task Checklist

- [ ] Delete SnapshotQueue._assembleDevices and have scheduleDevices call
      DeviceNameRepository.snapshot(), matching how the label path already
      works - _assembleLabels is the only label assembler and applyRemote
      merges from index().
- [ ] Inject the repository rather than reaching for a global.
- [ ] Prove the pushed devices payload is unchanged with a test.
- [ ] Run `fvm flutter analyze` and `fvm flutter test`.

---

This plan was derived from the legacy roadmap's execution prompt and
ordering rationale. Refine it against the code before moving the task to
in-progress.
