# T097 log

## Execution, under a lead

Branch `test/T097-tests-catch-second-device-script-breaks`, cut from
`d4d93c9b` (main's tip when the lead launched this). The plan was written
at `0119513b`; four commits landed since (B161, B162, B046, F152). None
of them touched the example, `fake_server.rs`'s imports or
`measure.dart`.

### The plan's assumptions, checked on `d4d93c9b`

```yaml
only_example_and_caller: held. examples/ holds second_device.rs alone;
  mobile/tool/measure/support/measure.dart (_secondDevice, runSecondDevice)
  is the only automated caller
new_with_generic: held. session.rs:89-101, `S: SecureStore + Clone,
  H: Http + Clone + 'static, C: Clock + Clone + 'static`, public
facade_exports: held in part. keepclone_core exports `Clock` (lib.rs:94)
  and `SystemClock` (lib.rs:42). It does not export `Http`: no `pub use`
  of it anywhere under keepclone-core/src
fake_server_imports: held. keepclone_crypto, keepclone_sync, serde_json,
  std (fake_server.rs:56-62, and no other crate path in the file)
cargo_discovers_main_rs: held, shown by the release build writing
  core/target/release/examples/second_device
arch_check_ignores_dev_dependencies: held. core/doc/slices/README.md,
  "`[dev-dependencies]` aside"
reply_pass_finished: held. messages.rs:784, `PassFinished { outcome }`,
  the Lifecycle exit flush's answer
```

### The script names the session as a type, not as type parameters

The plan has the steps "generic over the HTTP and clock ports". A
function over `Session<S, H, C>` has to repeat `H: Http`, and `Http` is
behind the facade: the example would import it from `keepclone_sync`
through the new dev-dependency. That breaks "a binding sees the facade
and nothing behind it" (`core/CLAUDE.md`), in the example, while
nothing in the facade could change (Boundaries).

So `script.rs` drives `super::Device`, a type alias each includer
declares: the example's `Session<Keychain>` (the platform ports), the
test's `Session<Keychain, FakeServer>` (row 7: the system clock, only
the HTTP port faked). Still one body for both, which is what row 1
asks; no type parameter, and no name from behind the facade.

### Device A uses the measurement's credentials

The measurement hands device B device A's own API key and recovery code,
from `recoveryKit()`. The test does the same through
`Command::RecoveryKit`, rather than minting a second key on the fake or
decoding the keyring as `keepclone-core`'s tests do. So the test needs
no `keepclone_crypto` call of its own; the dev-dependency is there for
`fake_server.rs`.

### Git follows the old file into `script.rs`, not `main.rs`

The plan has `git mv` to `main.rs` "to keep its history". Git finds a
rename by content, and most of the old file's lines are the steps, so
`git diff -M` shows `second_device.rs -> second_device/script.rs` and
`main.rs` as new. The history now follows the steps, which is the part
worth following; nothing was done to change it.
- 2026-10-13 review round 1 at d7080225: exit accept, 0 findings, no RFC; the reviewer ran both mutations and the gates itself (1896 passed, 0 failed, 61 ignored) and judged the Device alias the simplest shape without a core change. Noticed: the #[path] attribute line over 80 columns, which rustfmt cannot wrap; the result cites line 81 where the unwrap is on 80.
