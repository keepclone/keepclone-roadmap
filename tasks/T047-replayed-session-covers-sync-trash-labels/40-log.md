# Log: T047

## Preparation, 2026-10-09 (main 464892b1)

- The filed abstract said a test "has nothing to replay and the fake
  throws". Only `FakeCoreClient.replaying()` throws, and only
  `test/core/golden_path_test.dart` uses it. Every screen test answers
  with hand-built values instead, so the gap is values nobody checks,
  not a throw. The description now says that.
- `F112` V12 already found that a real screen cannot drive the file in
  its fixed order. That is why the plan adds a lookup of one recorded
  reply (V6) rather than asking a screen test to replay a whole walk.
- A second device's command written as a step would carry picture
  bytes or the joining secret, and would shift the shell's command ids
  that `Origin::Local` events name. Hence arrangements in Rust (V3).
