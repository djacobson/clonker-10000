# Clonker 10000 — Current Investigation

Last updated: December 16, 2026
Chapter 27 — Module initialization and allocation sensitivity checkpoint

## 1. Purpose

Living engineering checkpoint, not a history.
Read at the beginning of each development conversation.
Replace superseded material; preserve detailed evidence
in the dedicated investigation and history documents.

## 2. Production baseline

- Raspberry Pi Pico 2 W; CircuitPython 11.0.0 alpha.
- CircuitPython build dated December 8, 2026.
- Clonker Config v5.
- One dispatcher and one preallocated 16-slot Dumb Queue.
- Cooperative TCP, TLS, HTTP and WebSocket transports.
- Persistent Roku HTTP and Denon TCP.
- Existing volume pacing and braking policies.
- LG authenticated SSAP and pointer WS/WSS.
- Existing pairing, bounded recovery and adapter retention.
- Structured Flight Recorder and Native Failure Fingerprinter.
- Optimized OLED rendering with permanent workspaces.
- Roku + Denon recipe with LG Picture Cycle.
- FR capture ON, serial rendering OFF, INFO severity.
- USE_SUPERVISOR_RELOAD = True.

Private settings.toml:

    CIRCUITPY_HEAP_START_SIZE = 196608
    CIRCUITPY_PYSTACK_SIZE = 8192

Dedicated laboratory hardware: clonker-dev, Pico 2 W.

## 3. Architectural disposition

Chapter 25 structured diagnostics remain deployed.

Measured mixed diagnostic allocation reduction:
approximately 83.5 percent.

Chapter 26 preallocated Dumb Queue:
DQ1-DQ16 PASS; F11.1-PQ PASS.

Chapter 26 OLED optimization:
identical simulated display output; approximately
66 percent lower sampled heap drawdown and
27 percent lower benchmark elapsed time.

Both Chapter 26 improvements are deployed to production.

Retain all three independently qualified improvements.

Neither GH23A nor the classic TCP stall is eliminated.

Heap fragmentation and native contiguous allocation
availability have not been directly quantified.

## 4. Outstanding failure signatures

Keep these fingerprints distinct:

- GH22C: execution-context-sensitive native TLS EINVAL.
  Mitigated through increased PYSTACK.
- GH23A: pointer WSS tls_wrap MemoryError.
- Classic Gremlin: approximately ten-second native
  TCP send stall, with subsequent transmission failure.

The classic stall may return the complete requested
byte count before an exception is reported elsewhere.

Do not equate a Clonker-generated deadline exception
with a native send exception.

No common root cause has been established.

## 5. Chapter 26 laboratory breakthrough

F11 Denon isolation passed 140 operations:
84 Picture Cycles and 56 Denon commands.

The investigation then introduced the Full Application
Driver (FAD), executing the actual production scheduler
with virtual GPIO and I2C interfaces.

Production physical-control processing, OLED rendering,
configuration, dispatch, adapters and networking remain
active.

Files:

    firmware/tests/system/test_app_driver.py
    firmware/tests/system/app_driver_hardware.py

Progressive G0/G1A/G1B/G1C qualification established
the full-application testing environment.

G1C successfully advanced the physical Den TV
picture mode through virtual physical controls.

G1D reproduces a mixed production-derived workload.

## 6. Frozen G1D reference reproduction

Standard PuTTY REPL invocation:

    import tests.system.test_app_driver as fad
    fad.run("G1D", seconds=90)

Use a fresh interpreter for every run.
Record physical power cycle versus REPL reload.
Dismiss Den LG settings menus before each invocation.

G1D includes a 40-second initial idle period,
eight Roku DOWN taps, Custom Action encoder activity,
one Roku HOME tap, final Picture Cycle selection
and one Custom Action button press.

Expected: 76 GPIO transitions, ten accepted physical
dispatches, nine successful Roku requests.

No Denon command activity or room transitions.

Original five Den Custom Actions required, with
Picture Cycle at zero-based index 4.

Initial results:

| Run | Start | Failure |
| --- | --- | --- |
| 1 | REPL_RELOAD | Classic runtime TCP stall |
| 2 | REPL_RELOAD | Classic runtime TCP stall |
| 3 | STARTUP | GH23A |
| 4 | REPL_RELOAD | Classic runtime TCP stall |
| 5 | STARTUP | GH23A |
| 6 | REPL_RELOAD | Classic upgrade TCP stall |

All six Picture Cycles failed.

Classic runtime: step 4, ENTER, approximately
9997.7 ms native send, 59/59 bytes returned,
Clonker post-I/O deadline exception.

Classic upgrade: step 2, DOWN, 9997.804 ms
native send, 151/151 bytes returned,
native receive error, Clonker deadline False.

GH23A: pointer tls_wrap MemoryError, 48 ms,
92288 bytes free heap in both cold-start runs.

The original classic TCP stall is now reproducible
in an automated full-application laboratory.

This is not yet a minimum standalone platform reproducer.

## 7. G2 subtraction results — December 16, 2026

G1D remains the frozen mixed-workload reference.
Three additional G1D runs (7–9) reproduced GH23A,
including both REPL reload and physical power-cycle
conditions.

Cumulative G1D: nine runs, four classic TCP stalls,
five GH23A failures, zero successful Picture Cycles.
The earlier association between REPL reload and
classic TCP stalls is no longer consistent.

| Scenario | Removed activity | Result |
| --- | --- | --- |
| G2A | Ten exploratory Custom Action detents | 2 GH23A |
| G2B | Eight Roku DOWN taps | 1 GH23A |
| G2C | Remaining Roku HOME tap | 2 GH23A |
| G2D | Extended initial idle interval | 2 PASS |

G2C and G2D retain identical production modules,
four final Custom Action detents, one Picture Cycle
dispatch and a 90-second observation window.
Neither performs Roku or Denon commands or room
transitions.

G2C initial selection delay: 50010 ms.
G2D initial selection delay: 2000 ms.

G2C consistently establishes SSAP and transmits
Quick Settings successfully, then encounters pointer
tls_wrap MemoryError. G2D establishes both encrypted
connections and completes the Picture Cycle. Both
connections remain active during the observation
window, with successful WebSocket ping/pong activity.

### Controlled timing comparison

Using the same G2D-capable driver revision:

- G2D run 1: PASS.
- G2C run 2: GH23A.
- G2D run 2: PASS.

G2C run 2 and G2D run 2 reported identical initial
heap measurements:

    Initial free heap: 385872
    Before main:       151632
    Main baseline:     137408

G2C run 2 failed at approximately 60.718 seconds,
with 94688 bytes of free heap and a 48 ms TLS wrap
failure. G2D run 2 completed the Picture Cycle at
approximately 16.794 seconds.

Cumulative G1D/G2 results: 16 runs, 14 failures,
two successes.

## 8. Current interpretation

Roku activity, Denon activity, room transitions
and exploratory Custom Action selection activity
are not necessary to reproduce GH23A.

Physical GPIO and physical I2C activity are not
required. Production processing of virtual hardware
remains active.

Initial idle duration, or accumulated application
execution during that interval, is associated with
the observed GH23A failure condition.

Identical initial free heap does not establish
identical allocation layout or native resource
availability at TLS establishment.

Successful early communication has not yet been
shown to protect subsequent Picture Cycles.
The G2D observation window demonstrates continued
connection viability, not successful establishment
of a second pair of encrypted connections.

The classic TCP stall and GH23A remain distinct.
GH23A as a precursor to the Gremlin is a hypothesis,
not an established causal relationship. No common
root cause is established.

### Module initialization sensitivity

The December 16 MI1 experiment established a
reproducible association between early TCP module
import and successful G2C execution.

Changing the import sequence reversed the observed
GH23A outcome without a physical power cycle or
source modification.

The extended initial idle interval is therefore
not sufficient by itself to produce GH23A.

Early successful network communication and
synchronous TCP establishment are not necessary
for the observed MI1 successes.

The results strengthen the allocation-layout and
initialization-context hypotheses while weakening
a simple insufficient-total-heap explanation.

A persistent hardware or native networking failure
state is not required to explain the observed
MI1/control outcome reversals.

The precise mechanism remains unknown.

Do not interpret these results as proof of heap
fragmentation, native resource cleanup, a
CircuitPython defect or a permanent Gremlin fix.

The effect of early TCP import on the classic
ten-second TCP stall remains unqualified.

### TLS lifecycle hypothesis

Investigate potential differences in TLS resource
ownership and execution context between standalone
adapter tests and the full production application.

Distinguish persistent encrypted socket reuse,
SSL context reuse and negotiated TLS session
resumption. Native session-resumption behavior of
the current CircuitPython build remains unverified.

Investigate simultaneous SSAP and pointer TLS
resource requirements, native allocation behavior,
cleanup ordering and context ownership.

### Cooperative execution-boundary hypothesis

The production application may expose a latent
CircuitPython networking defect by returning to
the application scheduler between native network
operations.

Potential contributing variables include:

- Intervening Python allocation activity.
- Garbage collection timing.
- Other adapter maintenance.
- Python execution-stack context.
- Timing between native networking calls.
- Partially established connection resource lifetimes.

This hypothesis does not establish a defect in
either CircuitPython or Clonker.

Application-level blocking across multiple network
stages and native socket blocking mode are distinct
experimental variables.

## 9. Immediate next investigation

### BL1 experimental checkpoint

The initial blocking experiment introduced the
diagnostic BL1_SYNC_TCP toggle in net/websocket.py.

The G2C workload retained its extended initial idle
interval and normal Picture Cycle sequence.

Successful runs occurred with BL1_SYNC_TCP enabled
and disabled when websocket was explicitly imported
before the Full Application Driver.

Normal FAD invocation continued to reproduce GH23A.

A physical power-cycle test with early websocket
import and BL1 disabled also reproduced GH23A.
A subsequent physical power-cycle test passed.

Consequently, the BL1 experiment exposed an
important experimental confound: module import
order and interpreter initialization context.

Synchronous TCP establishment has not been
established as the reason for successful runs.

Suspend further BL-series implementation pending
the module initialization investigation.

### MI1 — Early TCP module import

MI1 isolates a smaller initialization change:
explicitly import clonker.net.tcp before importing
the Full Application Driver.

Use a fresh PuTTY REPL interpreter for each run.

MI1 invocation:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Normal G2C control:

    from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Controlled sequence:

| Run | Early TCP import | Result |
| --- | --- | --- |
| MI1 #1 | Yes | PASS |
| MI1 #2 | Yes | PASS |
| G2C control #1 | No | GH23A |
| MI1 #3 | Yes | PASS |
| G2C control #2 | No | GH23A |

All five runs produced their predicted outcomes.

No intervening physical power cycles or source
changes occurred during this controlled sequence.

Chapter 26 MI1 checkpoint: three successes in three runs.
Normal G2C controls: two GH23A failures in two runs.

Chapter 27 subsequently extended MI1 to four
successes in four runs.

Both successful-to-failing and failing-to-successful
outcome reversals have been demonstrated using
REPL reload and a changed import sequence.

### Repeatability of the failure controls

| Measurement | Control #1 | Control #2 |
| --- | --- | --- |
| Main baseline free heap | 137360 | 137360 |
| Free heap at failure | 94704 | 94672 |
| Native failure duration | 48 ms | 49 ms |
| Failure stage | tls_wrap | tls_wrap |
| Exception | MemoryError | MemoryError |

Both controls successfully established SSAP and
failed during pointer establishment for the first
DOWN command.

No Roku commands, Denon commands or room
transitions occurred.

MI1 #3 completed all six pointer transmissions,
with one pointer connection and five reuses.

MI1 #3 main baseline free heap: 137200 bytes.
Maximum native pointer TCP send: approximately
0.61 ms.
Maximum application polling gap: approximately
1200 ms.

The failing controls began with 160 bytes more
free Python heap than MI1 #3.

### Chapter 27 — Module initialization investigation

Source-level import traversal established differences
between production, the original standalone adapter
laboratory, normal FAD and early TCP initialization.

Normal production and FAD encounter tcp.py through
the application dependency chain after initialization
of several diagnostic and system modules.

MI1 moves TCP module loading ahead of that chain.
The TCP module directly imports only time and errno.
Early TCP import does not deliberately establish
network connections or create TLS contexts.

The standalone adapter laboratory follows a different
dependency traversal from production and normal FAD.

Module entry order must not be confused with exact
allocation order. Parsing, compilation, dependency
loading and garbage collection may introduce additional
allocation activity.

boot_history.py is independent of Clonker and excluded
from the module implementation investigation.

### MI-series experimental results

All scenarios use the existing G2C workload and
deployed laboratory firmware, with fresh REPL reloads.

| Scenario | Early initialization intervention | Results |
| --- | --- | --- |
| Normal G2C | None | 2 GH23A |
| MI1 | tcp | 4 PASS |
| MI2 | tcp, tls | 2 GH23A |
| MI3 | tcp, tls, websocket | 1 TCP stall, 1 GH23A |
| MI4 | tcp, select | 2 PASS |
| MI5 | MI4 plus retained bytearray(3520) | 2 TCP stalls |
| MI6 | MI5 allocation deleted, followed by GC | 1 PASS |

Cumulative controlled comparison:
15 runs, seven successes, eight failures.

All MI5 and MI6 interventions occur before importing
the Full Application Driver.

| Scenario | Initial free heap | Before main | Main baseline |
| --- | ---: | ---: | ---: |
| MI4 | 380864 | 151392 | 137168 |
| MI5 | 377392 | 147872 | 133648 |
| MI6 | 380832 | 151248 | 136896 |

MI5 reproduced the characteristic 9997.804 ms native
TCP send stall in both runs during pointer WSS upgrade.

MI5 run 1 ultimately reported ETIMEDOUT (116).
MI5 run 2 ultimately reported mbedTLS error -9984,
MBEDTLS_ERR_X509_CERT_VERIFY_FAILED.

Preserve the distinction between the native send
stall and the final reported exception.

MI6 completed one SSAP transmission and six pointer
transmissions, with one pointer connection, five
reuses and no native transport failures.

Releasing the additional allocation and performing
garbage collection restored successful operation
in the observed MI6 run.

MI6 does not independently isolate memory reclamation
from garbage collection timing or allocation placement.

### Chapter 27 interpretation

The experiments establish reproducible sensitivity
to Python module initialization and allocation
conditions.

Early TCP loading repeatedly suppresses GH23A.
Early TLS loading reverses the favorable outcome.
An ordinary retained Python bytearray allocation
reproduces the characteristic native TCP send stall.

These results do not establish heap fragmentation,
a specific allocator defect, or a common root cause
for GH23A and the classic TCP stall.

Total free Python heap is not a sufficient predictor
of successful encrypted connection establishment.

The historical observation that recopying tcp.py
sometimes appeared to restore operation remains
supporting context rather than controlled evidence.

### Immediate production design direction

Suspend additional MI-series allocation experiments.

Select MI1 as the leading production candidate
because it is the smallest repeatedly successful
initialization intervention.

Design an explicit early TCP module import at the
production application startup boundary.

Do not introduce early TLS or WebSocket imports,
artificial memory padding or additional explicit
garbage collection as part of this modification.

Inspect the production entry point and determine
the appropriate import placement before implementation.

Qualify the intervention under actual production
startup, physical power cycles, supervisor reloads,
extended idle periods and cross-room activity.

The effect of MI1 on the classic TCP stall remains
unqualified.

Continue CircuitPython source investigation into
module loading, allocation, garbage collection,
native TLS allocation and native networking behavior.

Production qualification and root-cause investigation
may proceed independently.

Do not describe MI1 as a permanent Gremlin fix
until supported by extended production evidence.

### Experimental discipline

Preserve G1D, G2C, G2D and MI1 as reference tests.

Use identical source revisions and workload
parameters for controlled comparisons.

Change one initialization variable at a time.

Record:

- Import sequence and explicit REPL command.
- Physical power cycle versus REPL reload.
- Initial and pre-main free heap.
- Application baseline free heap.
- TLS setup heap measurements.
- Native failure fingerprint.
- Application polling gaps.
- Connection establishment and reuse results.

Avoid unnecessary instrumentation that changes
the allocation layout under investigation.

Retain the current BL1 diagnostic toggle without
adopting synchronous TCP as production policy.

### Deferred BL-series experiments

The original execution-boundary hypothesis remains
open but is temporarily secondary.

Candidate operation groups:

- BL1: TCP establishment and TLS establishment.
- BL2: BL1 plus WebSocket upgrade.
- BL3: BL2 plus first WebSocket transmission.
- BL4: Complete SSAP-to-pointer establishment sequence.

Future BL comparisons must control import order
and interpreter initialization context.

Application-level blocking and native socket
blocking mode remain distinct experimental
variables.

Preserve bounded deadlines and native failure
fingerprinting.

A hybrid synchronous-establishment and cooperative
runtime architecture remains a possible future
design, not an approved production change.

### Additional planned experiments

G2E: early successful Picture Cycle, extended idle,
then a second Picture Cycle.

Subsequent variants may retire established connections
before the second cycle to distinguish retained
connection benefits from earlier communication.

Evaluate independent SSL contexts and deliberate
SSAP retirement before pointer establishment as
separate controlled experiments.

Requalify promising module initialization results
under both physical power-cycle and REPL-reload
conditions.

Eventually repeat the frozen G1D mixed workload
to determine whether the initialization intervention
also influences the classic ten-second TCP stall.

GH23A and the classic Gremlin must continue to
be classified independently.

### Post-resolution requalification

After identifying the underlying failure mechanism,
requalify existing defensive networking settings.

Evaluate blocking/nonblocking modes, throttling,
readiness checks, explicit garbage collection,
connection retention and recovery policies.

Retain independently justified architectural
improvements. Prefer the simplest stable implementation
with the best measured responsiveness.

A minimal production import-order modification is
authorized for controlled qualification in Chapter 27.

MI1 is the leading candidate: explicitly load the
TCP module before the normal application import chain.

No transport algorithm, TLS policy, reset policy or
automatic recovery changes are authorized as part of
this intervention.

Preserve the deployed laboratory firmware and its
existing reference workloads.

## 10. Deferred investigations

- CP 11 native reset-path requalification.
- CYW43, lwIP, socket and mbedTLS resource ownership.
- Native allocator capacity and contiguous allocations.
- Native C stack and PYSTACK utilization.
- Diagnostic clock origins and sampled lowest_free.
- UTC synchronization and snapshot housekeeping.
- Preserve earlier GH22B, GH22C and GH23A v9 baselines.
- No platform migration currently authorized.

## 11. Development workflow

Authoritative repository:
https://github.com/djacobson/clonker-10000

Inspect current source before proposing edits.
Provide exact line numbers and descending-order edits
for small changes; complete replacements for large ones.
Syntax-check executable replacements.
User edits and pushes; verify each push.
Use PuTTY for laboratory REPL.
Update this checkpoint before changing chapters.

## 12. References

- DIAGNOSTIC_ARCHITECTURE.md
- DEVELOPMENT_HISTORY.md
- TCP_GREMLIN_INVESTIGATION.md
- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- CIRCUITPYTHON_PLATFORM_TUNING.md
- DEVELOPMENT.md
- FIRMWARE_NETWORK.md
- ../firmware/tests/TRANSPORT_FAILURE_LAB.md (Sections 27 onward)
- ../firmware/tests/test_adapter_isolation.py
- ../firmware/tests/system/test_app_driver.py

**Preserve the Monster. Isolate the Gremlin.**
