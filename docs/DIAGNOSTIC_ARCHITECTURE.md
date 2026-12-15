# Clonker 10000 — Embedded Diagnostic Architecture

Chapter 25 — December 15, 2026

Status: Chapter 25 architectural objectives achieved; D1-D5 qualification complete for tested workloads; production deployed; D6 GH23A recurrence documented; extended operational qualification ongoing.

## 1. Purpose

Preserve diagnostic fidelity while minimizing runtime allocation churn,
long-lived dynamic objects, memory fragmentation risk and logging overhead.
The diagnostic system should observe the application without materially
interfering with cooperative command execution.

**Record now. Render later.**

## 2. Motivation and experimental evidence

GH23A v9 isolated Flight Recorder capture independently of serial output.
All profiles retained production dispatch and existing message formatting.

| Profile | FR capture | Serial | Result |
| --- | --- | --- | --- |
| F | ON | ON | MemoryError reproduced |
| F8 | OFF | ON | PASS |
| F9 | ON | OFF | MemoryError reproduced |
| F10 | OFF | OFF | PASS |
| F8 repeat | OFF | ON | PASS |

The three FR-disabled runs completed 540 Den WSS Picture Cycles and 360
Sunroom Roku commands without failures or recovery attempts. Post-retirement
free heap was 229760, 229744 and 229760 bytes respectively.

The existing recorder preallocates 64 object references but retains dynamically
allocated formatted strings. Numerical diagnostic providers are separate and
are evaluated on demand. The results implicate rolling log capture, but do not
prove heap fragmentation, native allocator exhaustion or a common cause with
the original approximately ten-second TCP send ETIMEDOUT Gremlin.

GH22C, GH23A and the original Gremlin remain distinct failure fingerprints.
Disabling capture is an experimental control, not a production solution.

### 2.1 D1 — Diagnostic storage laboratory

December 15, 2026 — PASS.

Test: `firmware/tests/test_diagnostic_storage.py`

Platform: clonker-dev, Raspberry Pi Pico 2 W, CircuitPython 11.0.0.

Each measurement used 128 iterations. Candidate storage buffers used 64 slots.
Automatic garbage collection was temporarily disabled during each measurement
to expose temporary allocation pressure.

| Experiment | us/op | Sample heap delta (B) | Post-GC delta (B) |
| --- | ---: | ---: | ---: |
| Baseline | 6 | 96 | 32 |
| Fixed arguments | 13 | 96 | 32 |
| Variable arguments | 29 | 4192 | 64 |
| Dictionary lookup | 10 | 96 | 32 |
| Tuple lookup | 10 | 96 | 32 |
| Monotonic ns | 14 | 4192 | 32 |
| Ticks ms | 10 | 96 | 32 |
| Numeric array | 22 | 96 | 32 |
| Packed bytearray | 27 | 96 | 32 |
| UTF-8 text copy | 53 | 2144 | 32 |

Resident candidate storage costs:

- Numeric array: 1040 bytes.
- Packed bytearray: 1040 bytes.
- Text buffer: 3088 bytes.

Initial free heap: 395760 bytes.
Final free heap: 395600 bytes.

Relative to the measurement baseline, variable argument calls and monotonic
nanosecond capture each introduced approximately 32 bytes of additional
allocation per invocation. UTF-8 text copying introduced approximately 16
bytes per invocation for the tested string.

Fixed arguments, both catalog lookup mechanisms, millisecond tick capture and
both numeric storage mechanisms showed no additional allocation above the
measurement baseline.

These results support fixed-argument event capture, millisecond diagnostic
timestamps, typed numeric arrays and bounded reusable text storage.

D1 does not establish zero-allocation behavior for the complete diagnostic
subsystem, prove heap fragmentation or demonstrate resolution of GH23A. The
final heap measurement was taken before the test function returned.

## 3. Scope and approved requirements

- Migrate production logging throughout `firmware/clonker/` to coded events.
- Preserve existing laboratory scripts under `firmware/tests/` without mandatory rewrites.
- Permanently support the existing raw logging interface.
- Preserve numerical diagnostic providers, native failure fingerprints, snapshot persistence and download capabilities.
- Preserve severity filtering and independent recorder and serial switches.
- Preserve chronological, human-readable diagnostics.
- Preallocate recorder storage; do not retain dynamically allocated message strings.
- Avoid ordinary runtime text construction when serial output is disabled.
- Do not introduce transport, queue or recovery-policy changes as part of logging migration.

## 4. Message identifiers and catalog

Every coded message has a stable numeric ID, a unique symbolic name, severity,
descriptive template and defined parameter schema. Symbolic names follow:

`MODULE_[SUBSYSTEM_]SEVERITY_DESCRIPTION`

Severity tokens: `DEBUG`, `INFO`, `WARN`, `ERR`.

The optional subsystem component distinguishes related responsibilities within
a catalog owner's section. Device adapter routing and coordination may use
DEV_ROKU, DEV_DENON and DEV_LG prefixes, distinct from the ROKU, DENON and LG
implementation prefixes.

Shared WebSocket transport diagnostics retain distinct WS and WSS prefixes
where appropriate. All definitions remain in their respective module-owned
catalog sections.

Examples (illustrative, not assigned IDs):

| Symbolic code | Descriptive template |
| --- | --- |
| ACT_INFO_QUEUED | {} / {} (depth {}) |
| ACT_INFO_EXECUTED | {} / {} completed in {} ms |
| TLS_INFO_WRAP_COMPLETE | TLS socket established in {} ms |
| TLS_ERR_WRAP_MEMORY | Insufficient memory during TLS wrap |
| WS_INFO_CONNECTED | WebSocket connection established |
| WSS_INFO_CONNECTED | Secure WebSocket connection established |
| WSS_ERR_UPGRADE_TIMEOUT | Secure WebSocket upgrade timed out after {} ms |
| LG_ERR_POINTER_SETUP | Pointer setup failed at stage {} |

### 4.1 Ownership and organization

Maintain a single authoritative catalog, organized into clearly labeled,
module-owned, appendable sections. Readers must be able to see symbolic names,
numeric IDs and descriptive templates together. A module may add messages to
its own section without renumbering existing messages.

Proposed prefixes include SYS, CFG, ACT, QUE, NET, TCP, TLS, HTTP, WS, WSS,
LG, ROKU, DENON, FR, LOG, UI and PWR. Final prefixes follow the source inventory.

Numeric IDs are permanent once assigned. Retired IDs are not reused. Catalog
versioning and compatibility rules must prevent ambiguous decoding. Severity
and lookup metadata must not require parsing symbolic names at runtime.

Reserved ranges are a candidate implementation, not a finalized allocation
scheme. Avoid large sparse lookup tables and unnecessary Python objects.

### 4.2 WS versus WSS

Use distinct WS and WSS codes for protocol-specific connection, upgrade,
send, receive and retirement events where the distinction aids diagnosis.
The shared WebSocket transport already tracks its transport type. Reuse this
state; do not duplicate transport implementations or introduce redundant state.

Underlying TLS and TCP failures retain their own layer-specific codes.
Higher-layer events may describe the consequence without obscuring the
original failure. Avoid redundant logging solely to populate every layer.

## 5. Runtime architecture

Production callers submit a numeric message ID and event parameters.
The Logger filters severity and routes events to independently enabled
recorder and serial destinations. The recorder captures compact data in
preallocated storage. A shared renderer reconstructs readable text for serial
output or on-demand snapshots.

Proposed interface (subject to allocation measurements):

```python
logger.event(ACT_INFO_QUEUED, room_id, action_id, depth)
logger.event(TLS_INFO_WRAP_COMPLETE, elapsed_ms)
```

Do not eagerly format strings, construct argument dictionaries or create
unnecessary diagnostic objects before filtering. Evaluate fixed-arity APIs
against variable argument tuples and measure actual CircuitPython behavior.
When both destinations are disabled, avoid unnecessary capture and rendering.

### 5.1 D1 implementation decisions

Use fixed positional arguments for the structured event capture path. Avoid
variable argument tuples, temporary parameter dictionaries and eager message
formatting.

Prefer preallocated typed numeric arrays for structured event fields and
reusable bytearrays for bounded text storage. Indexed tuple catalog lookup is
preferred provisionally, subject to resident memory cost and permanent ID
management.

The final event width, parameter count, catalog representation and storage
capacities remain subject to implementation measurements.

### 5.2 Operational versus diagnostic timing

**High-precision clocks for execution. Lightweight clocks for observation.**

Preserve existing high-precision timing throughout application scheduling,
transport deadlines, throttling, encoder behavior, cooperative execution,
performance instrumentation and native failure fingerprinting.

Use `supervisor.ticks_ms()` for routine diagnostic event timestamp capture.
Millisecond precision is sufficient for human-readable logging and avoids the
additional allocation pressure observed with `time.monotonic_ns()` in D1.

Defer human-readable timestamp construction until serial output or Flight
Recorder reconstruction requires it. Prefer millisecond display precision for
diagnostic timestamps.

Handle tick rollover, extended uptime, UTC synchronization and subsequent
clock adjustments without misrepresenting historical event times. Preserve
existing operational clock APIs and timing behavior.

Do not introduce operational timing changes as part of Chapter 25.

## 6. Structured event storage

Use bounded, reusable storage allocated during initialization. Candidate
representations include packed bytearrays and typed numeric arrays.

Capture event-time timestamp, message ID and required parameters. Severity
may be derived from immutable catalog metadata. Store numeric identifiers,
integer counters, compact timing values and enumerated states wherever practical.

Do not retain references to transient task dictionaries, exceptions, mutable
configuration objects or dynamically generated strings.

Parameter encoding must preserve sign, range, units and required precision.
Configuration-derived names must decode to the values valid at event time,
even after configuration changes. Timestamp reconstruction must preserve
chronology and distinguish clock synchronization changes and counter wrap.

Record capacity, record width, parameter count, overflow handling and timestamp
encoding remain open until the inventory and laboratory measurements are complete.
Retain explicit overwrite and loss accounting. A diagnostic failure must not
cause command failure or recursively invoke logging.

## 7. Permanent raw logging compatibility

Retain existing interfaces, including debug(), info(), warning(), error(),
log() and the direct Flight Recorder record() interface. Audit their actual
signatures and consumers before implementation. Preserve existing flags and
recorder retrieval, statistics and clear operations.

Reserve four coded identifiers for arbitrary text:

- LOG_DEBUG_RAW
- LOG_INFO_RAW
- LOG_WARN_RAW
- LOG_ERR_RAW

Raw means already constructed arbitrary text, not obsolete functionality.
Dynamic parameters in structured messages do not make them raw messages.

Copy raw text into bounded, reusable storage rather than retaining individual
Python strings. Exceptional text from production coded events may also use
bounded text storage when necessary. Preserve chronological ordering between
raw and structured events. Explicitly mark truncation or unavailable text;
never silently associate overwritten text with the wrong event.

Existing tests need not migrate to the new event API. Compatibility does not
imply unlimited text retention: document and test any bounded-text behavior
or output-format differences against existing consumers.

## 8. Human-readable output

Use the same renderer for live serial output and reconstructed FR history.
The standard line format is:

`[timestamp] MODULE_SEVERITY_DESCRIPTION: Descriptive text`

Illustrative output:

```text
[+00963.4s] ACT_INFO_QUEUED: Sunroom / nav-up (depth 1)
[+00963.5s] ROKU_INFO_HTTP_COMPLETE: HTTP 200 (63.8 ms)
[+00964.1s] LOG_INFO_RAW: Beginning laboratory trial 30
[+00965.5s] WSS_INFO_CONNECTED: Secure WebSocket connection established
[+00966.2s] TLS_ERR_WRAP_MEMORY: Insufficient memory during TLS wrap
```

Symbolic codes must be visible in output, not hidden behind numeric IDs.
Readers should be able to recognize and search codes in source, documentation
and historical snapshots. Preserve existing timestamp semantics where practical.

Keep the numerical diagnostics and recent log sections of FR snapshots.
Rendering and snapshot collection may allocate on demand; prefer streaming
output to avoid constructing a complete formatted history unnecessarily.
Preserve snapshot rotation and nonfatal persistence failure behavior.

## 9. Authoritative message reference

The sole authoritative diagnostic message reference is
[diagnostic_catalog.py](../firmware/clonker/system/diagnostic_catalog.py).

The catalog is intentionally organized for human readability.
Each module-owned section presents permanent numeric IDs,
symbolic names, severity, descriptive templates and parameter
schemas together.

Do not maintain a separate DIAGNOSTIC_MESSAGE_REFERENCE.md
document or a documentation generator. Development and
troubleshooting documentation should refer directly to the
catalog rather than duplicate its definitions.

Validate catalog ID uniqueness, symbolic name uniqueness,
lookup alignment, parameter schemas and template consistency
as part of diagnostic regression testing.

## 10. Implementation sequence

1. Review central diagnostic infrastructure and priority production callers.
2. Establish target-hardware laboratory baselines for candidate storage mechanisms.
3. Introduce the authoritative message catalog and fixed-argument event interface.
4. Separate diagnostic timestamp capture from timestamp rendering.
5. Implement preallocated structured storage, bounded text storage and shared rendering.
6. Introduce compatible Logger and Flight Recorder infrastructure.
7. Validate the central infrastructure with an automated standalone dev Pico test.
8. Migrate main.py, actions.py and device_adapters.py, followed by remaining production modules individually. Perform source inventory and parameter classification as each module is migrated.
9. Perform periodic dev Pico smoke tests, validate catalog integrity and audit remaining raw production calls. Refer developers directly to the authoritative diagnostic catalog.
10. Complete integrated GH23A qualification, followed by consolidated production deployment and operational testing. Retain a known-good production firmware copy for rollback.

Use full file replacements for substantial changes, syntax-check them and verify
user-pushed changes against GitHub. Keep the application coherent at each
migration checkpoint. Preserve GH23A v9 as a comparative baseline; add new
laboratory experiments separately or through clearly documented profiles.

## 11. Validation and acceptance

Measure on the target Pico 2 W and actual CircuitPython version, not only desktop Python.
Compare initialization footprint, retained heap, transient allocation behavior,
contiguous allocation availability if reliably measurable, execution latency and
GH23A outcomes. Free Python heap alone is not a native TLS memory measurement.

Test recorder wraparound, clear, ordering, parameter limits, raw-text truncation,
configuration changes, clock transitions, severity filtering, destination switches,
rendering equivalence, snapshot rotation and error handling. Verify existing
laboratory APIs and consumers without mandatory rewrites.

Repeat full cross-room GH23A workloads with capture enabled and compare with
F, F8, F9 and F10 baselines. Record settings, reset method and serial state.
Regression-test LG WS/WSS, Roku, Denon, custom actions, volume pacing, configuration
and user interface behavior. Observe original Gremlin behavior separately.

Acceptance requires production callers to use coded events, except compatibility
implementation and explicitly documented exceptional cases; no retained dynamic
message strings; bounded recorder memory; readable chronological output; preserved
numerical diagnostics; and no unacceptable responsiveness or stability regression.

Near-zero ordinary capture allocations are a design target, not a demonstrated
property. Static catalogs, packed records, raw buffers and compiled .mpy options
must be evaluated for their actual costs. No specific memory savings or Gremlin
resolution is claimed before measurement.

## 12. D2A -- Application integration checkpoint

Date: 2026-12-15

Platform: clonker-dev, naked Raspberry Pi Pico 2 W,
CircuitPython 11.0.0 (2026-12-08), USB service mode,
PuTTY serial console.

### Migration state

- Central diagnostic infrastructure deployed.
- Catalog contains 50 permanent message IDs.
- main.py: 29 structured logging call sites.
- actions.py: 19 structured logging call sites.
- device_adapters.py: session retirement warning migrated.
- Remaining production modules retain legacy logging.

### D2A.1 -- Application startup

PASS.

Structured SYS messages and legacy LOG_INFO_RAW messages
rendered correctly. Configuration v5 loaded three rooms.
Application entered RUN mode without unexpected exceptions.

Read-only filesystem and unavailable OLED warnings were
expected for this development hardware configuration.

### D2A.2 -- Idle scheduler and diagnostic clock

PASS.

| Metric | Startup | Five minutes |
|---|---:|---:|
| Free heap | 162304 | 161968 |
| Allocated heap | 232192 | 232528 |
| Baseline change | 0 | -336 |

Diagnostic timestamps advanced from +00004.465s to
+00304.467s across the scheduled memory reporting interval.

Normal scheduler operation and timestamp continuity were
observed. Tick rollover handling and long-duration memory
stability remain unqualified.

### D2A.3 -- Application action execution

Application interrupted using Ctrl+C and restarted through
the PuTTY REPL using:

    from clonker.controls import switches
    switches.set_config_override(True)
    from clonker import main
    main.main()

CONFIG override and management HTTP listener operated
successfully.

Den and Sunroom Roku Home/navigation commands succeeded,
including persistent HTTP connection reuse.

Two Den Picture Cycle attempts failed during pointer WSS
establishment. Initial SSAP transmission and custom-action
step scheduling succeeded in both attempts.

The latest native failure fingerprint confirmed GH23A:

- Transport: wss
- Failure count: 2
- Stage: tls_wrap
- Role: pointer
- Exception: MemoryError
- Native elapsed time: 47 ms
- Free heap at failure: 106016 bytes
- Wi-Fi connected: True
- RSSI: -39 dBm
- Raw socket writable: True
- Raw socket error/hangup: False
- Remaining deadline: 9828 ms
- Recovery recorded: None

Both failures were handled by the existing Dumb Queue
failure policy. Structured failure messages rendered
correctly.

This is not the original ten-second native TCP Gremlin.

CONFIG restart memory baseline: 159168 bytes free.
Subsequent scheduled post-GC sample: 146912 bytes free,
a reduction of 12256 bytes relative to that baseline.

This was not a controlled clean-boot memory comparison.
Total free heap does not establish contiguous allocation
availability or native TLS memory availability.

Management HTTP receive timeouts and send error 32 were
also observed. Subsequent management requests succeeded.

### D2A.4 -- Flight Recorder reconstruction

PASS.

Recorder inspected through the REPL using stats() and
iter_entries() without rebooting.

| Counter | Value |
|---|---:|
| Capacity | 64 |
| Total recorded | 167 |
| Retained | 64 |
| Overwritten | 103 |
| Dropped | 0 |
| Truncated parameters | 0 |

Structured ACT events and legacy raw messages reconstructed
in chronological order with original timestamps.

Both WSS failure announcements and associated queue failure
messages remained in the retained event window.

No reconstruction defects were observed. Filesystem
snapshot persistence was not exercised.

### D2A disposition

Central diagnostic integration smoke test passed, with
GH23A transport failures independently recorded.

Successful completion of LG Picture Cycle remains
unqualified in this application checkpoint.

The production logging migration is incomplete. Legacy
management HTTP and transport diagnostics continue to
construct dynamic message strings.

No conclusion regarding reduced GH23A susceptibility,
allocation churn or overall memory savings is justified
by this checkpoint alone.

Continue the planned module-by-module migration without
changing transport behavior, recovery policy or recorder
capacity. Complete D3 controlled measurements and repeat
GH23A laboratory qualification after migration.

## 13. D2B -- Production logging migration checkpoint

Date: 2026-12-15

Status: Source migration complete; integrated runtime
qualification pending.

### Catalog and migration inventory

The authoritative diagnostic catalog contains 115 permanent
message IDs:

- 4 backward-compatible raw logging IDs.
- 111 application-specific structured message IDs.
- 114 structured event call sites across 11 application modules.

| Module | Event sites | Unique IDs |
| --- | ---: | ---: |
| main.py | 29 | 29 |
| actions.py | 19 | 16 |
| devices/device_adapters.py | 1 | 1 |
| net/failure_diagnostics.py | 1 | 1 |
| net/http_transport.py | 1 | 1 |
| net/web_diag.py | 3 | 3 |
| net/web.py | 18 | 18 |
| controls/physical.py | 24 | 24 |
| device_config.py | 2 | 2 |
| system/memory_monitor.py | 2 | 2 |
| system/sleep_manager.py | 14 | 14 |
| **Total** | **114** | **111** |

All migrated modules were verified against the user-pushed
GitHub source. No legacy Logger calls, direct console printing
or direct legacy Flight Recorder record() calls remain in
these modules.

### Implementation characteristics

- Fixed positional event parameters.
- Indexed tuple catalog lookup.
- Millisecond diagnostic timestamps.
- High-precision operational clocks retained.
- Preallocated typed numeric event storage.
- Bounded reusable UTF-8 parameter storage.
- 64 retained events.
- Up to eight parameters per event.
- 160 bytes of reusable text storage per event.
- Shared serial and Flight Recorder rendering.
- Permanent raw logging compatibility.
- Explicit overwrite, dropped-event and truncation accounting.

Integer-valued diagnostic parameters are captured directly.
Some decimal performance measurements, exception descriptions
and configuration-derived values still require individual
text conversion at the call site.

Complete descriptive message construction is deferred until
rendering is required. Zero-allocation capture is not claimed.

### Source inventory disposition

Modules without existing diagnostic logging were not modified
solely to introduce structured events.

Intentional console output in boot.py and code.py remains
outside the application diagnostic migration. Logger serial
output remains the final rendering destination.

The legacy configuration module remains unchanged, pending
confirmation that no active application path imports it.
The subsequent final source audit confirmed no active imports (see D5).

Existing laboratory scripts retain the compatible raw
logging interface without mandatory migration.

Software sleep remains disabled by default. Its diagnostic
migration does not change sleep or wake behavior.

### Authoritative message reference

The diagnostic_catalog.py source is the sole authoritative
message reference. No separate generated message reference
document or documentation generator will be maintained.

### Qualification remaining

Source migration does not establish runtime correctness,
reduced allocation pressure or improved transport reliability.

Complete the final source audit, consolidated clonker-dev
deployment, diagnostic regression testing, controlled memory
measurements and repeated GH23A laboratory workloads before
production deployment.

GH23A and the original ten-second native TCP Gremlin remain
unresolved.

## 14. D2B.1 and D3 -- Integrated diagnostic qualification

Date: 2026-12-15

Platform: clonker-dev, Raspberry Pi Pico 2 W,
CircuitPython 11.0.0 (2026-12-08), USB service mode,
PuTTY REPL following soft reload.

All 16 changed Chapter 25 application files deployed.
Automatic application startup disabled for standalone testing.

### D2B.1 -- Diagnostic regression

Test: firmware/tests/test_diagnostics.py

PASS.

All functional assertions passed with the complete
115-message diagnostic catalog.

| Profile | us/op | Heap delta (B) | Post-GC delta (B) |
| --- | ---: | ---: | ---: |
| Baseline | 5 | 96 | 32 |
| Filtered event | 82 | 96 | 32 |
| Coded text FR-only | 461 | 2144 | 48 |
| Legacy text FR-only | 491 | 2144 | 32 |
| Both destinations off | 19 | 96 | 32 |

Each profile used 128 iterations.

Transient heap deltas were identical to the original D2
measurements with the four-message catalog.

Both enabled capture profiles retained 64 of 128 events,
with 64 overwritten, zero dropped and zero truncated
parameters.

Catalog expansion did not increase measured transient
allocation in these profiles. Resident catalog memory
cost was not isolated by this comparison.

### D3 -- Structured diagnostic allocation laboratory

Test: firmware/tests/test_diagnostic_allocation.py

Git blob: 352a65dbf9a3dd816e4c64fcec682f18fb34114c

PASS.

Each allocation profile used 128 iterations with automatic
garbage collection temporarily disabled. Flight Recorder
capture was enabled and serial rendering disabled.

| Profile | us/op | Heap delta (B) | Post-GC delta (B) |
| --- | ---: | ---: | ---: |
| Baseline | 10 | 96 | 32 |
| D3A: No parameters | 258 | 96 | 32 |
| D3B: Integers | 389 | 96 | 32 |
| D3C: Mixed parameters | 555 | 2192 | 64 |
| D3D: Raw integers | 1002 | 24672 | 32 |
| D3D: Raw mixed | 803 | 12832 | 32 |
| D3D: Raw constant | 508 | 2144 | 32 |

Production message IDs exercised:

- SYS_INFO_STARTED
- MEM_INFO_BASELINE
- ACT_QUEUE_INFO_QUEUED

Raw comparison profiles used equivalent descriptive text
through the current backward-compatible Logger interface.

### D3 allocation analysis

Baseline-adjusted transient allocation per event:

| Parameter profile | Structured (B) | Raw (B) |
| --- | ---: | ---: |
| Parameterless | 0 | 16 |
| Integer-only | 0 | 192 |
| Mixed integer/text | 16.375 | 99.5 |

Parameterless and integer-only structured capture exhibited
no additional detectable allocation above the measurement
baseline.

Mixed-parameter capture reduced measured transient
allocation by approximately 83.5 percent.

Integer-only structured capture reduced execution time
by approximately 61.2 percent relative to equivalent
eagerly formatted raw logging.

Mixed-parameter structured capture reduced execution time
by approximately 30.9 percent.

These results support fixed positional arguments, typed
numeric storage and deferred descriptive message formatting.

The comparison uses the current raw compatibility path,
not the original pre-Chapter 25 Flight Recorder.

### D3E -- Sustained recorder capture

PASS.

Eight rounds of 128 mixed-parameter events, totaling
1024 events without clearing the recorder between rounds.

| Round | Post-GC free heap (B) | Change (B) |
| --- | ---: | ---: |
| 1 | 343536 | 0 |
| 2 | 343472 | -64 |
| 3 | 343472 | -64 |
| 4 | 343472 | -64 |
| 5 | 343472 | -64 |
| 6 | 343472 | -64 |
| 7 | 343472 | -64 |
| 8 | 343472 | -64 |

Recorder saturation and retained event ordering passed
automated assertions. No dropped events or unexpected
parameter truncation occurred.

After an initial 64-byte reduction, post-GC free heap
remained stable through the remaining rounds.

No accumulating retained-memory growth was observed
in this bounded workload.

### D3F -- Catalog integrity and rendering

PASS: 115 of 115 message IDs.

Automated checks covered:

- Numeric ID and indexed lookup alignment.
- Symbolic name uniqueness and constant alignment.
- Valid severity values.
- Parameter count limits.
- Unique parameter names and supported parameter types.
- Template formatting with representative values.
- Structured recorder capture.
- Exact reconstructed descriptive message and timestamp.

The authoritative catalog remains diagnostic_catalog.py.
No separate message reference document is required.

### Disposition

The standalone diagnostic regression and allocation
laboratories passed on the target hardware.

Measured results demonstrate substantial reductions in
transient allocation and execution overhead for the
tested structured capture paths.

These results do not establish zero-allocation behavior
for every production event, quantify total resident
memory savings, measure native TLS memory availability
or prove reduced heap fragmentation.

GH23A susceptibility remains unqualified with the
completed diagnostic migration.

The original ten-second native TCP Gremlin remains
unresolved.

Proceed with controlled GH23A cross-room workloads using
the established v9 laboratory profiles. Preserve transport
behavior, recorder capacity, recovery policy and
CircuitPython settings during comparative testing.

## 15. D4 -- Comparative GH23A laboratory qualification

Date: 2026-12-15

The existing GH23A v9 laboratory was retained without mandatory
migration of its raw logging calls. All 16 changed application files
were deployed to clonker-dev with CircuitPython 11.0.0.

Each run followed a soft reload and used the established cross-room
workload: 30 trials, five Den Picture Cycles, four Sunroom Roku
commands and one additional Den Picture Cycle per trial, with
1.25-second gaps and the existing retry policy.

| Run | FR | Serial | Picture Cycles | Roku commands | Recovery attempts | Retirement free heap (B) | Result |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| F9 #1 | ON | OFF | 180 | 120 | 0 | 180768 | PASS |
| F9 #2 | ON | OFF | 180 | 120 | 0 | 180768 | PASS |
| F #1 | ON | ON | 180 | 120 | 0 | 179488 | PASS |

All 900 workload slots completed successfully. This matches the
cumulative workload of the three earlier FR-disabled runs, now
with capture enabled throughout. The earlier F9 run reproduced
GH23A after five successful Picture Cycles and four Roku commands.

The identical F9 retirement heap measurements are encouraging.
The F retirement heap was 1280 bytes lower; this is not an isolated
measurement of serial rendering cost.

These results support laboratory qualification of the diagnostic
refactor, not elimination of GH23A or proof of reduced fragmentation.
The earlier F profile also had successful runs. The full production
execution environment is not represented by this laboratory.

## 16. D5 -- Production deployment and recorder acceptance

Date: 2026-12-15

The final source audit found no active application imports of the
legacy configuration module. All 16 changed production files were
deployed to the production Clonker, as confirmed by the operator.

Production Logger defaults (logger.py Git blob
a5611e4b1028db2737c8eb23ad87f361ccf516b9):

```python
FLIGHT_RECORDER_ENABLED = True
SERIAL_LOGGING_ENABLED = False
```

Severity remains INFO. Immediate console rendering may be enabled
temporarily through the PuTTY REPL:

```python
from clonker.system import logger
logger.SERIAL_LOGGING_ENABLED = True
```

Set the flag to False to disable it again. A reboot restores the
default. Automatic USB-mode activation is intentionally deferred.
Independent boot and laboratory print statements are unaffected.

The operator elected to defer an additional F repeat and remaining
full application smoke testing in favor of extended production use.

### D5.1 -- Production snapshot acceptance

PASS for the observed snapshot.

Artifact: flight_recorder(20261215-213838).txt

Reason: manual_reboot. Boot ID: 7685049e2993b9f0.

| Counter | Value |
| --- | ---: |
| Capacity | 64 |
| Total | 213 |
| Retained | 64 |
| Overwritten | 149 |
| Dropped | 0 |
| Truncated parameters | 0 |

The handshake reboot persisted a complete retrievable snapshot.
All recorded events were accounted for. The retained history
was chronological and readable, with symbolic codes, millisecond
timestamps and reconstructed numeric and text parameters.
Numerical diagnostic providers and native failure fingerprints
were preserved. The end-of-snapshot marker was present.

Roku recorded nine successful requests and zero failures.
Denon recorded 36 successful sends, 35 connection reuses and
zero send failures. The Denon connection remained active at
snapshot time. Physical dispatch accepted all 46 attempts.

Deferred diagnostic housekeeping:

- WEB DIAG may render an unavailable timing value as nonems.
- Verify sampled lowest_free semantics versus instantaneous free heap.
- Verify the approximately 15.5-second difference between native
  uptime and reconstructed diagnostic clock origin.

This snapshot does not independently qualify UTC synchronization,
tick rollover, snapshot rotation or long-duration memory stability.

## 17. D6 -- Production GH23A recurrence and persistence

The first Den Picture Cycle in the acceptance session opened Quick
Settings but failed before the first pointer DOWN command. The
operator reported no Uh-Oh OLED message. The Dumb Queue correctly
recorded the failure and discarded zero pending tasks.

| Diagnostic time | Event |
| --- | --- |
| +42.213s | Picture Cycle requested |
| +42.927s | SSAP transmitted |
| +42.928s | Next step scheduled after 750 ms |
| +43.679s | Pointer execution begins |
| +43.867s | Native WSS failure recorded |
| +43.911s | Queue failure recorded |

Native fingerprint:

- Transport: wss; role: pointer; stage: tls_wrap.
- Exception: MemoryError; native elapsed time: 47 ms.
- Free heap at failure: 108064 bytes.
- Wi-Fi connected; RSSI -62 dBm; raw socket writable.
- Raw poll flags: 4; remaining deadline: 9821 ms.
- No Clonker deadline expiration or classic Gremlin recorded.

Free heap during failure cleanup was 106656 bytes before close,
135888 after close and 147936 after garbage collection. The total
increase was 41280 bytes, including 12048 reclaimed by GC.
This does not establish a leak or contiguous allocation availability.

The production workload included active Denon TCP traffic in
addition to Roku and LG activity. This is a meaningful difference
from the recent comparative laboratory, not evidence of Denon
causation.

### D6.1 -- Persistent failure state reconfirmed

Operator observations on the new production code base:

- Repeated Den Picture Cycles can abandon at the top of Quick Settings.
- The condition can persist across supervisor.reload() handshake reboots.
- Physical DFRobot power-off/power-on usually restores successful
  Den Picture Cycle operation.
- Sunroom WS Picture Cycle remains consistently reliable.

Individual GH23A failures have been reproduced in standalone tests.
The predictable persistent production state has not been reproduced
in those tests. Native fingerprints were not captured for every
successive post-reload attempt, so identical failure identity across
all attempts is not established.

The existing USE_SUPERVISOR_RELOAD flag remains True. The operator
recalls prior microcontroller.reset() recovery failures. Earlier
CP 10.3.1 native reset investigations identified differences in
cleanup paths and CYW43 reset behavior; requalification against
CP 11 remains future work. No new reset experiment is claimed.

Persistence across Python reload makes Python heap fragmentation
alone a less satisfactory explanation. Retained native networking,
TLS or wireless subsystem state remains a hypothesis, not a proven
cause. The two TVs differ in hardware and firmware as well as
WS versus WSS transport.

### Chapter 25 disposition

Architectural objectives achieved. Production deployment and initial
Flight Recorder acceptance complete. Extended operational qualification
continues with immediate console rendering disabled.

Measured allocation reductions support reduced fragmentation pressure,
but actual fragmentation and native TLS memory availability remain
unmeasured. GH23A persists in production. The original approximately
ten-second native TCP send ETIMEDOUT Gremlin remains unresolved.

Preserve the deployed diagnostic architecture and collect production
snapshots during normal use. Defer unrelated optimizations and
transport or recovery changes until evidence warrants them.

## 18. References

- [Transport Failure Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md)
- [GH23A Adapter Isolation Laboratory](../firmware/tests/test_adapter_isolation.py)
- [Development History](DEVELOPMENT_HISTORY.md)
- [Current Investigation](CURRENT_INVESTIGATION.md)
- [TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md)
- [Python Execution Context Investigation](PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md)

**One Monster. One Dumb Queue. Record now. Render later.**
