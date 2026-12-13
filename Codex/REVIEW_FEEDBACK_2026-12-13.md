# Focused independent review feedback

Root reviewed OpenCode's canonical v3 changes at `cc0500f`, including its current imported-at follow-up. Do not overlap root-owned knowledge API/UI, job predicates or schema work. This is actionable feedback, not an approval requirement.

## OC-CANONICAL-V3: measurement window ordering

**Confirmed weakness:** `Measurement.from_dict` checks that both window bounds are supplied but accepts a known date-only start of `2026-02-04` and end of `2026-02-03`. Root reproduced this using synthetic direct calls. Downstream duration/usage arithmetic must not treat a reversed window as valid.

**Bounded correction:** validate ordering when bounds are comparable, with parsed timestamps (explicit offsets converted by datetime comparison), rather than comparing timestamp strings. Preserve unknown precision/timezone and original source values; do not fabricate timezone or precision to order incomparable bounds. Define the handling of incompatible bound types explicitly. Add positive same-day/zero-duration and ordinary-forward cases, negative reversed dates and reversed instants, and an offset case where string order differs from instant order. Keep v1/v2 parsing unchanged. Run canonical/time suites and record actual results in OpenCode's normal handoff.

**Additional validation audit:** `math.isfinite(value)` can raise `OverflowError` for a very large Python integer. If that remains reachable from JSON parsing, handle it as a bounded validation error rather than an unexpected crash; do not silently coerce away source precision. Test finite floats, booleans, NaN/infinity and an oversized integer. Source-specific metric ranges remain adapter concerns; do not invent universal nonnegative measurement rules.

## Available verification environment

Root has completed a full synthetic PostgreSQL18.7 run: 359 passed, 3 expected skips, 16 subtests. TEMP contains `littleInfinity-postgresql18-20261213/pgsql/bin`; isolated local port55433 database `li_release_test_20261213`, synthetic owner `li_gate_owner`. Explicit destructive-test guard remains mandatory. Coordinate before a full destructive gate because other focused tests may use this target. Missing PostgreSQL in an earlier OpenCode session does not imply the gate is still unrun.

Root's latest API/knowledge checks: 10 passed on SQLite+PG18; web build, 9 component tests and 3 synthetic browser journeys passed. Browser runs need ordinary permission to stop their own child processes in this Windows sandbox; assertions passed inside the sandbox but teardown stalled. No personal source was read or processed for these checks.
