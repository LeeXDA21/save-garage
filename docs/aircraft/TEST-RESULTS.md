# Verification

12 December · [Scooter Bros and activation](SCOOTER-LIST.md) · Merged upstream v1.59.3. The focused Windows run passed 124 tests and skipped 26 across aircraft, activation, garage warnings, Cloudflare, routing, download, colour and hair suites. The fake curl download now honours cwd on Windows. No real encryption was requested. C and D still differ only by ItemId.

12 December stationary trial · 15 focused tests passed, including both hash variants of each motion input. The hardware report confirms repeated stationary engine-on passes. The trigger at first roll remains unresolved.

12 December follow-up · 14 focused tests passed with no skips using the command below, including separation of engine toggling and motion in the direct-call index. The [revised hardware record](PS5-VERIFICATION-CHECKLIST.md) supersedes the initial ground pass.

12 December · 13 focused tests passed with no skips. From tests run `python -B -m unittest test_lazer_trial test_lazer_calls test_garage_aircraft_call.Synthetic`. The 142-slot comparison was not repeated.

12 December 2026 · [Retail B flight](FLIGHT-TRIAL.md). On 48709df5 the generator reproduced the original private control, A, B and manifest in memory exactly. No console transfer. The synthetic test protects the B recipe independently from the player-reported outcome.

Before edits: tests/test_garage_aircraft_call.py ran 11, 7 passed and 4 skipped. Full unittest discovery started before edits, completed during development: 5,402 run, 19 failures, 40 errors and 957 skips, 756.075 seconds. Not a clean baseline. Failures include Windows path handling, networking mocks, missing psutil, socket and file locks. No claim that every failure is unrelated.

After installing declared dependencies into an isolated path and adding Node to PATH: 113 run, 87 passed, 26 skipped, zero failures or errors. Includes all seven new synthetic tests plus aircraft call, tracker, call messaging, game variants, trunk and wider call tests. JS syntax checked. No full post-change rerun. No console verification. The tests exercise the existing writer; the new report does not write saves.
