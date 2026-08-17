# Execution Log

## 2026-08-14 — agent — probed before changing anything

Three questions, three probes:

- **Does `tester.runAsync(() => stream.first)` deliver?** Yes. The same read
  that hangs in a test body returns immediately through `runAsync`.
- **Does a suite timeout catch the hang?** `dart_test.yaml`'s `timeout:` does
  not — the binding's own `defaultTestTimeout` wins. Setting that field in
  `test/flutter_test_config.dart` does: the hang now fails at 30s with
  `TimeoutException` and the test's name.
- **Is a pushed route really never unmounted?** No — that was too broad. In
  a `TestHarness` test a pop unmounts the editor normally. What does not
  finish is a pop in a test that has put the app into `hidden` first, which
  is exactly the two `app_test` cases where this was first seen.

A fourth thing fell out of instrumenting `EditorSession._settle`: on app
teardown it fails with *"no service has bound note records"*. `App.dispose`
disposes the modules, which unbinds the record handlers, while a session
started settling a moment earlier. Harmless in production — `_AppState` is
only disposed when the process ends, and `scheduled_snapshots` still owes
the snapshot — but it means a test that leaves an editor open proves nothing
about closing one. Hence `closeAnyOpenEditor`.

`fvm flutter analyze`: clean. `fvm flutter test`: 770 passing, 10 skipped
(no backend running for the integration tests).
