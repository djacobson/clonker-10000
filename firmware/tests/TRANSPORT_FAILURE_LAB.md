# The Clonker Transport Failure & Recovery Laboratory™

**Introduced:** Chapter 16 — December 2026  
**Historical qualification platform:** Raspberry Pi Pico 2 W / CircuitPython 10.3.1  
**Current production platform:** CircuitPython 11.0.0 (Chapter 21; see Section 23)  
**Clonker Designed by David Jacobson**

> Breaking things deliberately is considerably more educational than waiting for them to break mysteriously.

---

## 1. Purpose

The Clonker Transport Failure & Recovery Laboratory is part of the
Clonker Test Kitchen Sink™.

It provides controlled, repeatable experiments for investigating
network transport failures, resource ownership, native runtime
behavior and subsequent recovery.

The laboratory was developed during Chapter 16 in support of the
shared WebSocket transport and LG webOS adapter.

The Chapter 16 WebSocket experiments deliberately separate
transport qualification from actual home-theater equipment
operation.

Those experiments do not require LG credentials, television
commands, production configuration changes or the production
action dispatcher.

Chapter 17 extended the laboratory to include:

- Comparative Denon TCP receive-maintenance experiments.
- Controlled production Denon adapter lifecycle qualification.
- Comparative outbound HTTP transport efficiency.
- Deterministic Roku held-key recovery.
- Deterministic and live shared HTTP transport recovery.
- Controlled HTTP and secure WebSocket coexistence.

Some experiments use actual home-theater equipment.
Others use controlled software-level failure injection.

The standalone experiments remain independent of the
production dispatcher and everyday configuration.

Integrated production regression observations are recorded
separately from standalone laboratory results.

The laboratory is intended to remain useful for:

- Future CircuitPython release qualification.
- Shared transport regression testing.
- Development of additional authenticated device adapters.
- Investigation of native socket and TLS resource behavior.
- Controlled reproduction of suspected networking defects.

### 1.1 Test Directory Organization

The Clonker Test Kitchen Sink™ is organized under `firmware/tests/`:

- Root — Active networking tests and experiments.
- `audio/` — Shelved audio experiments and sound assets.
- `hardware/` — Physical hardware and control tests.
- `host/` — Active desktop-side laboratory tools.
- `legacy/` — Retired tests and shelved experiments.
- `system/` — Internal application structures, configuration,
  execution logic and diagnostics.

## 2. Laboratory Inventory

| Laboratory | Pico test module | Purpose |
|---|---|---|
| LAB-16A | [test_websocket_failures.py](test_websocket_failures.py) | Deterministic software-level fault injection |
| LAB-16B.1 | [test_websocket_native.py](test_websocket_native.py) | Actual TCP and ordinary WebSocket failures |
| LAB-16B.2 | [test_websocket_tls_native.py](test_websocket_tls_native.py) | Actual native TLS and secure WebSocket failures |
| LAB-16C | [test_websocket_retirement.py](test_websocket_retirement.py) | Comparative native TLS resource retirement |
| DEN-17C | [test_denon_rx_maintenance.py](test_denon_rx_maintenance.py) | Comparative TCP receive-maintenance strategies |
| DEN-17E | [test_denon_switching.py](test_denon_switching.py) | Production Denon connection lifecycle and controlled failure recovery |
| ROKU-17 | [test_http_transport_efficiency.py](test_http_transport_efficiency.py) | Comparative outbound HTTP transport efficiency |
| ROKU-17E.2 | [test_roku_hold_recovery.py](test_roku_hold_recovery.py) | Deterministic Roku held-key state and release recovery |
| ROKU-17E.3 | [test_http_transport_recovery.py](test_http_transport_recovery.py) | Deterministic shared HTTP transport failure recovery |
| ROKU-17E.4 | [test_http_transport_live_recovery.py](test_http_transport_live_recovery.py) | Live HTTP connection lifecycle and recovery |
| ROKU-17G.1 | [test_http_wss_coexistence.py](test_http_wss_coexistence.py) | Controlled HTTP and secure WebSocket coexistence |

Desktop support programs:

| Program | Purpose |
|---|---|
| [websocket_fault_server.py](host/websocket_fault_server.py) | Controlled ordinary WebSocket server |
| [websocket_tls_fault_server.py](host/websocket_tls_fault_server.py) | Trusted TLS server and deliberate TLS fault endpoints |
| [generate_lab_certificate.py](host/generate_lab_certificate.py) | Dedicated local laboratory certificate generation |

The earlier [LG polling experiment](test_lg_webos_polling.py)
provides complementary receive-maintenance performance evidence.

## 3. Experimental Architecture

```text
       Raspberry Pi Pico 2 W
          CircuitPython
                |
       Standalone Test Module
                |
       Shared WS/WSS Transport
                |
      socketpool / ssl / select
                |
          lwIP / mbedTLS
                |
           Local Network
                |
       Desktop Fault Server
                |
       Controlled Responses
       and Failure Conditions
```

LAB-16A substitutes simulated resources for native networking
operations.

LAB-16B.1 and LAB-16B.2 exercise the actual production shared
WebSocket transport over the local network.

LAB-16C directly investigates native SSL wrapper and raw-socket
retirement behavior.

The desktop fault servers are experimental infrastructure, not
production Clonker services.

## 4. Preparation

### 4.1 Pico preparation

Deploy the current production shared WebSocket module and the
required standalone test modules.

The repository's `firmware/tests/` directory corresponds to
`/tests/` on the Pico.

Preserve the active configuration and private Wi-Fi settings.

The Chapter 16 qualification baseline includes:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
```

This setting specifies the initial Python heap allocation.
It is not a maximum heap limit.

Stop the production application before executing standalone
laboratory experiments from the CircuitPython REPL.

A cold power cycle is recommended before establishing a new
comparative baseline.

Repeated runs without rebooting are useful when investigating
progressive resource degradation.

The laboratory itself does not require Pico-owned filesystem
writes.

### 4.2 Desktop preparation

Use a desktop computer reachable from the Pico over the local
network.

Run the host programs from:

```text
firmware/tests/host/
```

The examples below use the Windows Python launcher, `py`.

Substitute the actual desktop LAN address for `HOST_IP`.

Bind the laboratory servers only to the intended local network
interface.

Do not expose these deliberately faulty services to the Internet.

Allow the required local TCP ports through the desktop firewall
where necessary.

### 4.3 Port assignments

| TCP port | Purpose |
|---:|---|
| 8765 | Ordinary WebSocket laboratory |
| 8766 | Deliberately unavailable TCP endpoint |
| 8767 | Trusted TLS and secure WebSocket laboratory |
| 8768 | Invalid TLS record endpoint |
| 8769 | Stalled TLS handshake endpoint |

Port 8766 must remain without a listening service for the
connection-failure experiments.

The observed error and timing can depend on the host operating
system, firewall and network behavior.

## 5. LAB-16A — Deterministic Software Failure Injection

This laboratory uses simulated sockets, TLS contexts and pollers
to exercise the production shared WebSocket transport.

No desktop server or Wi-Fi connection is required.

From the CircuitPython REPL:

```python
import tests.test_websocket_failures as lab
lab.run()
```

The laboratory exercises Python-level failure handling,
partial initialization, resource retirement and preservation
of the primary exception.

This provides deterministic verification of defensive transport
mechanisms without relying on the timing of real network failures.

### Chapter 16 qualification

**30/30 test cases passed.**

This result establishes the tested Python-level ownership and
exception-handling behavior.

It does not independently establish correct native socket or
TLS resource recovery.

## 6. LAB-16B.1 — Native TCP and WebSocket Failures

### 6.1 Start the desktop server

From `firmware/tests/host/`:

```powershell
py websocket_fault_server.py --bind HOST_IP
```

The default server port is 8765.

Keep the desktop console visible to observe the server-side
connection and fault sequence.

### 6.2 Run the Pico laboratory

From the CircuitPython REPL:

```python
import tests.test_websocket_native as lab
lab.run("HOST_IP")
```

Replace `HOST_IP` with the desktop computer's actual LAN address.

### 6.3 Experimental sequence

| Case | Condition |
|---|---|
| B01 | Successful ordinary WebSocket connection |
| B02 | TCP connection failure |
| R02 | Successful recovery connection |
| B03 | WebSocket upgrade rejection |
| R03 | Successful recovery connection |
| B04 | WebSocket upgrade receive timeout |
| R04 | Successful recovery connection |
| B05 | Unexpected peer disconnection |
| R05 | Successful recovery connection |

A successful recovery connection must receive the expected
laboratory greeting.

Merely catching the intended exception is not sufficient.

### 6.4 Chapter 16 observations

Representative results:

| Condition | Observed result |
|---|---|
| Normal WS establishment | Approximately 114 ms |
| TCP connection failure | OSError 119 |
| Upgrade rejection | WebSocket upgrade rejected |
| Upgrade receive timeout | OSError 116 |
| Unexpected disconnection | WebSocket peer disconnected |
| Subsequent recovery connections | Approximately 111–113 ms |

All four designated recovery connections succeeded.

Four laboratory runs completed **36/36 test cases**.

An initial approximately 4096-byte Python heap reduction was
observed in the native WS experiments.

Subsequent runs did not demonstrate continuing reductions of
that magnitude.

The precise allocation responsible for the initial reduction
was not identified.

Do not classify this observation alone as a memory leak.

Stop the desktop server with Ctrl+C when finished.

## 7. LAB-16B.2 — Native TLS and Secure WebSocket Failures

### 7.1 Generate laboratory trust material

The TLS laboratory requires a dedicated local certificate and
private key.

The certificate generator uses the desktop Python cryptography
package.

From `firmware/tests/host/`:

```powershell
py -m pip install cryptography
py generate_lab_certificate.py
```

The generator creates:

```text
lab_cert.pem
lab_key.pem
```

The certificate hostname is:

```text
clonker-lab
```

The generator refuses to overwrite existing certificate or
private-key files.

An existing valid matching pair can be reused.

Copy only the certificate to the Pico:

```text
/tests/lab_cert.pem
```

Keep the private key on the desktop.

Never commit the generated private key to source control or
copy it to the Pico.

The laboratory certificate is independent of production LG
certificate trust material.

### 7.2 Start the desktop TLS server

From the directory containing the generated certificate and key:

```powershell
py websocket_tls_fault_server.py --bind HOST_IP
```

The server provides three native TLS test endpoints:

- Port 8767: Trusted TLS and WebSocket behavior.
- Port 8768: Deliberately invalid TLS records.
- Port 8769: Deliberately stalled TLS negotiation.

The unavailable TCP endpoint remains port 8766.

### 7.3 Run the Pico laboratory

```python
import tests.test_websocket_tls_native as tls_lab
tls_lab.run("HOST_IP")
```

The native TLS laboratory also imports utilities from
`test_websocket_native.py`.

Both test modules must be deployed.

### 7.4 Experimental sequence

| Case | Condition |
|---|---|
| B06 | Successful trusted WSS connection |
| B07 | TCP failure through TLS wrapper |
| R07 | Successful WSS recovery |
| B08 | Invalid TLS handshake record |
| R08 | Successful WSS recovery |
| B09 | Stalled TLS handshake |
| R09 | Successful WSS recovery |
| B10 | Certificate verification failure |
| R10 | Successful WSS recovery |
| B11 | Encrypted WebSocket upgrade rejection |
| R11 | Successful WSS recovery |
| B12 | Unexpected encrypted peer disconnection |
| R12 | Successful WSS recovery |

### 7.5 Representative Chapter 16 results

| Failure condition | Observed error | Approximate duration |
|---|---|---:|
| TCP failure through TLS wrapper | OSError 119 | 3009 ms |
| Invalid TLS record | OSError -29184 | 120 ms |
| Stalled TLS handshake | OSError 116 | 3113 ms |
| Certificate verification failure | OSError -12288 | 123 ms |
| Encrypted upgrade rejection | WebSocket upgrade rejected | 456 ms |
| Unexpected encrypted disconnection | WebSocket peer disconnected | 265 ms |

The invalid-record failure reported:

```text
MBEDTLS_ERR_SSL_INVALID_RECORD
```

The certificate failure reported:

```text
MBEDTLS_ERR_X509_FATAL_ERROR
```

The successful laboratory connections negotiated TLS 1.2.

Representative successful recovery connections completed in
approximately 447–549 ms.

The desktop server may report a TLS alert when the Pico
deliberately rejects its certificate.

That is expected during the certificate failure experiment.

### 7.6 Repeated-run results

| Run | Passed | Starting free heap | Final free heap |
|---|---:|---:|---:|
| Initial | 13/13 | 377408 | 376816 |
| Repeat 1 | 13/13 | 376816 | 376816 |
| Repeat 2 | 13/13 | 376816 | 376784 |
| Repeat 3 | 13/13 | 376816 | 376816 |

**Total: 52/52 test cases passed.**

All 24 designated recovery connections succeeded.

The initial 592-byte reduction did not accumulate during
subsequent runs.

The precise source of that initial allocation remains
unconfirmed.

The results support stable recovery under the tested conditions.

They do not establish exhaustive native memory-leak qualification.

## 8. LAB-16C — Comparative Native TLS Retirement

### 8.1 Motivation

Source inspection of CircuitPython 10.3.1 identified a specific
native TLS handshake error-path cleanup omission.

The terminal handshake failure path marks the SSL wrapper
closed and releases associated mbedTLS structures without
explicitly closing the underlying raw socket.

A subsequent wrapper close can therefore return without
retiring the raw socket.

Relevant source:

[SSLSocket.c — CircuitPython 10.3.1](https://github.com/adafruit/circuitpython/blob/10.3.1/shared-module/ssl/SSLSocket.c)

The comparative laboratory was designed to investigate the
actual resource consequences of this behavior.

### 8.2 Experimental strategies

| Strategy | Wrapper close | Explicit raw close | Raw references |
|---|---|---|---|
| A | Yes | Deferred until safety cleanup | Retained |
| B | Yes | Yes | Retained |
| C | Yes | No | Released before garbage collection |

All three strategies use the same native invalid-record TLS
failure condition.

Strategies A and B deliberately retain raw socket references
across three failed handshakes.

Strategy C releases references and performs garbage collection
after each failed handshake.

### 8.3 Start the laboratory

Use the same desktop TLS fault server and certificate from
LAB-16B.2.

A cold Pico reboot is recommended before establishing the
comparative baseline.

For the A/B comparison:

```python
import tests.test_websocket_retirement as lab
lab.run("HOST_IP")
```

For the complete A/B/C comparison:

```python
import tests.test_websocket_retirement as lab
lab.run("HOST_IP", include_gc_only=True)
```

Strategy C is optional because it deliberately depends on
garbage collection rather than explicit raw-socket retirement.

### 8.4 Socket-capacity measurement

The laboratory measures available native socket allocation
capacity by attempting a bounded number of socket allocations.

The maximum probe size is eight sockets.

Every successfully allocated probe socket is explicitly
closed after measurement.

The probe handles native socket exhaustion, including:

```text
RuntimeError: Out of sockets
```

The observed capacity is specific to the current laboratory
environment.

It is not a universal platform socket-capacity guarantee.

Socket allocation may itself trigger garbage collection.

Consequently, the capacity probe is not a completely passive
measurement.

It does not enumerate every internal lwIP or mbedTLS resource.

### 8.5 Strategy A — Wrapper-only retirement

Three failed native TLS handshakes were induced while retaining
references to the underlying raw sockets.

The SSL wrapper close operation reported success after each
failure.

| Measurement | Result |
|---|---:|
| Starting available socket capacity | 7 |
| Failed TLS handshakes | 3 |
| Available socket capacity after failures | 4 |
| Capacity following explicit safety cleanup | 7 |

Representative post-GC heap measurements:

| Checkpoint | Free heap |
|---|---:|
| Starting heap | 382832 |
| Failure 1 | 378656 |
| Failure 2 | 374512 |
| Failure 3 | 374464 |
| Following safety cleanup | 382720 |

The retained raw socket references prevented garbage collection
from compensating for the native cleanup omission.

Successful SSL wrapper closure did not establish underlying
socket retirement.

Explicit safety cleanup restored all seven available slots.

A subsequent trusted WSS connection succeeded.

### 8.6 Strategy B — Explicit dual retirement

The same failure condition was repeated while explicitly closing
both the SSL wrapper and the underlying raw socket.

The raw references remained retained during measurement.

| Measurement | Result |
|---|---:|
| Starting available socket capacity | 7 |
| Failed TLS handshakes | 3 |
| Available socket capacity after failures | 7 |
| Capacity following safety cleanup | 7 |

Representative post-GC heap measurements:

| Checkpoint | Free heap |
|---|---:|
| Starting heap | 382832 |
| Failure 1 | 382752 |
| Failure 2 | 382704 |
| Failure 3 | 382656 |
| Following safety cleanup | 382720 |

Explicit dual retirement preserved native socket availability
despite retaining the raw socket references.

A subsequent trusted WSS connection succeeded.

### 8.7 Strategy C — Reference release and garbage collection

The complete comparative laboratory additionally exercised
wrapper-only retirement followed by raw-reference release
and garbage collection.

| Iteration | Available sockets | Post-GC free heap | WSS recovery |
|---|---:|---:|---:|
| 1 | 7 | 382800 | 426.1 ms |
| 2 | 7 | 382800 | 433.6 ms |
| 3 | 7 | 382800 | 450.7 ms |

All three iterations recovered the available socket capacity
and successfully established subsequent trusted WSS connections.

Measured garbage collection durations were approximately
5.2–5.3 ms.

The laboratory reported successful GC-only recovery.

This demonstrates that garbage collection can compensate for
the native cleanup omission after references are released
under the tested conditions.

It does not establish that garbage collection will always
provide timely or complete recovery in a more complex
production application.

### 8.8 Complete comparative result

| Measurement | Result |
|---|---:|
| Initial laboratory free heap | 382864 |
| Final laboratory free heap | 382864 |
| Net measured heap reduction | 0 |
| Final available socket capacity | Restored |

The A/B comparison was reproduced during the complete A/B/C run.

The complete comparative experiment established:

- Wrapper-only retirement can retain native socket resources.
- Explicit dual retirement preserves socket availability.
- Garbage collection can recover the resources following
  reference release under controlled conditions.
- No permanent Python heap reduction remained in the
  complete laboratory run.

### 8.9 Experimental safety

Strategies A and B include explicit safety retirement of
retained raw sockets.

Strategy C checks available socket capacity following each
iteration.

If capacity does not recover, stop the experiment and follow
the reported recovery guidance.

A cold reboot is appropriate if native resources remain
unavailable or laboratory state becomes uncertain.

Do not run deliberate resource-retention experiments
concurrently with the production application.

## 9. Engineering Conclusions

The laboratory identified and reproduced a specific native
TLS handshake cleanup omission in CircuitPython 10.3.1.

The production shared WebSocket transport retains the raw
socket independently of its SSL wrapper.

Failed setup and established connection retirement use
shared defensive resource cleanup mechanisms.

Explicit retirement avoids depending on eventual garbage
collection as the primary native socket recovery mechanism.

The experiments do not establish:

- A permanent CircuitPython memory leak.
- The cause of every intermittent production WSS failure.
- The root cause of the CONFIG Socket Gremlin.
- The cause of earlier unexplained sluggishness or restarts.
- Exhaustive recovery under arbitrary native memory pressure.

The distinction between a reproducible cleanup omission and
a demonstrated permanent memory leak must be preserved.

## 10. Future Runtime Qualification

When evaluating a new CircuitPython release:

1. Record the exact runtime version and hardware platform.
2. Preserve the established initial heap configuration.
3. Review relevant native socket and SSL source changes.
4. Run LAB-16A against the current shared transport.
5. Run LAB-16B.1 and LAB-16B.2.
6. Repeat native experiments without rebooting.
7. Run the comparative LAB-16C experiment.
8. Compare available socket capacity, heap recovery and
   subsequent connection behavior.
9. Record changed error codes or timing behavior.
10. Perform integrated production regression testing.

For the Chapter 17 Denon transport, also repeat the comparative
receive-maintenance experiment and production connection
lifecycle qualification where relevant.

Compare readiness behavior, empty-receive exceptions,
maintenance overhead, resource retirement and subsequent
successful transmissions against the established baseline.

Do not assume that absolute heap measurements will remain
identical across runtime releases.

Compare resource recovery and repeated-run trends within
each controlled environment.

Retain defensive production ownership mechanisms unless
there is a demonstrated reason to change them.

## 11. Chapter 16 Qualification Summary

| Laboratory | Result |
|---|---|
| LAB-16A | 30/30 |
| LAB-16B.1 | 36/36 |
| LAB-16B.2 | 52/52 |
| LAB-16C | Comparative qualification passed |

The first three laboratories completed 118 successful
test executions.

LAB-16C is recorded separately because its principal
evidence consists of comparative resource measurements.

No additional production transport modifications were
required following the final comparative experiment.

Extended everyday production operation remains a separate
qualification activity.

## 12. Chapter 17 — Denon TCP Qualification

Chapter 17 extended the laboratory methodology to the
already-operational Denon persistent TCP adapter.

Unlike the Chapter 16 WebSocket laboratories, these experiments
communicate with actual home-theater equipment.

The objective was to reduce unnecessary receive-maintenance
overhead and qualify defensive resource ownership without
changing established command behavior or introducing an
unnecessary shared TCP transport module.

### 12.1 Preparation

The qualification baseline remains:

- Raspberry Pi Pico 2 W.
- CircuitPython 10.3.1.
- Established initial heap configuration of 196608 bytes.
- Connected Wi-Fi.
- Actual Denon receiver equipment.

Copy the required test module into the Pico's `/tests`
directory.

Set the receiver endpoint constants locally as appropriate.
Do not commit private equipment addresses or production
configuration credentials.

Ensure the receivers are powered on and the volume is at
a comfortable level.

Stop the production application with Ctrl+C before running
the standalone experiments from the CircuitPython REPL.

Neither experiment requires modifying the everyday Clonker
configuration or adding test hooks to production firmware.

### 12.2 DEN-17C — Comparative Receive Maintenance

**Test module:** [test_denon_rx_maintenance.py](test_denon_rx_maintenance.py)

Run:

```python
exec(open("/tests/test_denon_rx_maintenance.py").read())
```

The experiment independently evaluates five receive-maintenance
strategies using native TCP connections to a Denon receiver.

| Case | Strategy |
|---|---|
| A | Direct nonblocking receive on every maintenance call |
| B | Readiness check on every maintenance call |
| C | Readiness check at 10 ms intervals |
| D | Readiness check at 20 ms intervals |
| E | Readiness check at 50 ms intervals |

Each case includes:

- Fresh TCP connection establishment.
- Initial settling period.
- 30-second idle measurement phase.
- 20 alternating volume commands with 50 ms pacing.
- Final response settling.
- Explicit connection retirement.
- Heap measurements before and after the experiment.

The laboratory records maintenance calls, readiness checks,
receive attempts, empty-receive exceptions, socket timeout
changes, execution timing and memory behavior.

All five cases completed successfully.

Representative comparison:

| Measurement | Direct receive | 50 ms readiness |
|---|---:|---:|
| Idle receive attempts | 9201 | 0 |
| Idle empty-receive exceptions | 9201 | 0 |
| Idle timeout changes | 18402 | 0 |
| Idle maintenance time | 1328.16 ms | 380.80 ms |
| Active receive attempts | 936 | 22 |
| Active empty-receive exceptions | 914 | 0 |
| Successful volume commands | 20 | 20 |

The 50 ms strategy reduced measured idle maintenance time
by approximately 71% and active receive attempts by
approximately 98%.

This strategy was selected for production independently
of the existing 50 ms command-pacing interval.

The standalone measurements include instrumentation overhead
and do not reproduce every aspect of the original production
application's receive behavior.

### 12.3 DEN-17E — Production Connection Lifecycle Qualification

**Test module:** [test_denon_switching.py](test_denon_switching.py)

The earlier Denon receiver-switching experiment was modernized
to exercise the actual production adapter.

Configure both receiver endpoints locally before running.

```python
exec(open("/tests/test_denon_switching.py").read())
```

| Test | Result |
|---|---|
| Connect Den | PASS |
| Reuse Den | PASS |
| Switch to Sunroom | PASS |
| Reuse Sunroom | PASS |
| Switch back to Den | PASS |
| Volume transmission and pacing | PASS |
| Controlled send failure retirement | PASS |
| Recovery after send failure | PASS |
| Controlled receive failure retirement | PASS |
| Recovery after receive failure | PASS |
| Explicit retirement | PASS |
| Repeated retirement | PASS |

**Result: 12/12 passed.**

The send failure deliberately closes the underlying socket
while the adapter retains its ownership references.

The subsequent transmission raises OSError 9 and exercises
the production transmission failure path.

The receive failure temporarily replaces the readiness helper
with a function that raises an OSError.

The original readiness helper is restored following the
controlled failure.

Both cases verify resource retirement and successful
reconnection through a subsequent explicitly requested
volume command.

Final resource accounting:

| Measurement | Result |
|---|---:|
| Connections established | 5 |
| Connections retired | 5 |
| Successful volume transmissions | 6 |
| Intentional send failures | 1 |
| Intentional receive failures | 1 |
| Unexpected connect failures | 0 |
| Socket close errors | 0 |
| Poller unregister errors | 0 |
| Empty-receive exceptions | 0 |
| Active socket | False |
| Active poller | False |

Both recovery transmissions completed in approximately
103 ms, consistent with ordinary fresh connection
establishment.

No reboot, automatic command replay or additional explicit
garbage collection was required during recovery.

These controlled failures qualify the tested cleanup and
reconnection paths. They do not reproduce every possible
native TCP or Wi-Fi failure.

### 12.4 Memory observations

| Experiment | Initial free heap | Final free heap | Difference |
|---|---:|---:|---:|
| Receive-maintenance comparison | 381808 | 377424 | -4384 |
| Connection lifecycle qualification | 382304 | 378160 | -4144 |

An isolated 4096-byte difference appeared before the final
receive-maintenance case's idle measurement phase.

Similar allocation-sized discrepancies have been observed
during earlier CircuitPython networking investigations.

The observations do not establish a common cause, permanent
native resource retention or progressive memory loss.

Further investigation was deferred pending evidence of
repeated degradation or operational consequences.

### 12.5 Production regression and disposition

Two battery-powered production regression sessions exercised
the optimized Denon adapter alongside the existing Roku
and LG implementations.

Combined Denon transport observations:

- 82 successful volume transmissions.
- 13006 readiness checks.
- 570 successful receives.
- Zero empty-receive exceptions.
- Zero transport failures.

The user reported noticeably improved volume knob
responsiveness.

The comparative laboratory, production regression and
connection lifecycle qualification were successful.

No corrective production modifications were required
following deployment of the optimized adapter.

Detailed measurements and implementation behavior are
recorded in [Firmware, Network & Clock](../../docs/FIRMWARE_NETWORK.md),
Section 9.

The Chapter 16 WebSocket qualification remains unchanged.
The Chapter 17 Denon results are recorded separately rather
than combined into the earlier 118-test execution count.

**Different protocols. Common engineering discipline.**

## 13. Chapter 17 — HTTP Transport and Roku Qualification

Chapter 17 extended the laboratory to support extraction of
the shared outbound HTTP transport and defensive refinement
of the Roku ECP adapter.

The qualification separates:

- Comparative transport efficiency.
- Device-specific held-key behavior.
- Deterministic transport failure injection.
- Live equipment connection lifecycle.
- Integrated production regression.

These experiments do not require a second action dispatcher
or changes to the active configuration schema.

### 13.1 ROKU-17 — HTTP Transport Efficiency

**Module:** [test_http_transport_efficiency.py](test_http_transport_efficiency.py)

The comparative laboratory investigated opportunities to
reduce unnecessary HTTP transport processing while preserving
successful equipment communication.

The experiment supported the subsequent consolidation of
one-shot and persistent HTTP mechanisms into:

`clonker/net/http_transport.py`

Qualification results:

| Measurement | Result |
|---|---:|
| Successful transactions | 80/80 |
| Initial-to-final free heap difference | -4128 bytes |

The memory difference resembles allocation-sized discrepancies
observed during earlier native networking experiments.

It does not independently establish a memory leak or a common
underlying cause.

### 13.2 ROKU-17E.2 — Held-Key Recovery

**Module:** [test_roku_hold_recovery.py](test_roku_hold_recovery.py)

This deterministic laboratory exercises the production Roku
adapter using controlled time and simulated HTTP transmission.

It separates held-key behavior from actual network availability
and equipment response.

The laboratory covers:

- Normal keydown and local hold extension.
- Successful hold timing and idle release.
- Direction reversal and endpoint replacement.
- Uncertain keydown transmission.
- Explicit and maintenance-driven release recovery.
- Pending-release safeguards.
- Prevention of premature release retries.
- Blocking new keydowns while release remains unresolved.
- Bounded and paced recovery attempts.
- Maximum hold duration.
- Independent volume and physical-button maintenance.
- Preservation of the primary exception.

Qualification results:

| Measurement | Result |
|---|---:|
| Successful checks | 18/18 |
| Initial free heap | 359792 bytes |
| Final free heap | 359648 bytes |
| Difference | -144 bytes |

The production functions were restored following the experiment.

Neither volume nor physical-button held-key state remained
active at completion.

These results qualify the tested local state transitions and
failure-handling behavior.

They do not guarantee remote key release during an actual
network interruption.

### 13.3 ROKU-17E.3 — Controlled HTTP Transport Recovery

**Module:** [test_http_transport_recovery.py](test_http_transport_recovery.py)

The laboratory exercises the shared production HTTP transport
using controlled sockets, time and network availability.

The one-shot path is qualified for:

- Fragmented response status lines.
- Partial request transmission.
- Invalid and oversized status lines.
- Non-success HTTP responses.
- Premature connection closure.
- Preservation of the primary exception.

The persistent path is qualified for:

- Fragmented response headers and bodies.
- Partial request transmission.
- Successful connection reuse.
- Endpoint replacement.
- Idle and disconnected-network retirement.
- Server-requested connection closure.
- HTTP version and keep-alive behavior.
- Missing, invalid and conflicting Content-Length values.
- Unsupported transfer encoding.
- Malformed headers.
- Header and body size limits.
- Truncated responses.
- Unexpected additional response bytes.
- Socket creation and connection failures.
- Zero-byte and reused-connection transmission failures.
- Response failures combined with cleanup failures.
- Total operation deadline enforcement.
- Independent one-shot connections.
- Repeated retirement.

Qualification results:

| Measurement | Result |
|---|---:|
| Successful checks | 37/37 |
| Initial free heap | 360128 bytes |
| Final free heap | 360112 bytes |
| Difference | -16 bytes |

Production references were restored following the experiment.

The laboratory verifies deterministic software behavior.
It does not reproduce every native CircuitPython networking
failure.

### 13.4 ROKU-17E.4 — Live HTTP Connection Recovery

**Module:** [test_http_transport_live_recovery.py](test_http_transport_live_recovery.py)

This experiment exercises actual CircuitPython sockets and
two operational Roku endpoints.

Use locally appropriate equipment endpoints. No production
configuration changes are required.

Stop the production application before running the laboratory.

The experiment verifies:

- Fresh persistent connection establishment.
- Successful connection reuse.
- Replacement when changing equipment endpoints.
- Independent one-shot HTTP requests.
- Persistent connection reuse following independent requests.
- Idle retirement and repeated maintenance.
- Explicit reconnection after retirement.
- Retirement following an intentional HTTP rejection.
- Recovery through a subsequent explicitly requested command.
- Independence of one-shot and persistent failure handling.
- Explicit and repeated connection closure.

Qualification results:

| Measurement | Result |
|---|---:|
| Successful checks | 18/18 |
| Persistent connection establishments | 6 |
| Successful persistent requests | 10 |
| Reused persistent requests | 4 |
| Intentional persistent request failures | 1 |
| Idle retirements | 1 |
| Cleanup errors | 0 |
| Final active persistent connection | False |
| Initial free heap | 367472 bytes |
| Final free heap | 366688 bytes |
| Difference | -784 bytes |

Representative measured request durations:

| Connection behavior | Mean duration |
|---|---:|
| Fresh persistent connection | 136.7 ms |
| Reused persistent connection | 36.2 ms |

Connection reuse reduced mean transaction duration by
approximately 73.5 percent in this sampled workload.

The principal saving was avoidance of repeated TCP connection
establishment.

The live experiment did not deliberately induce native
connection timeouts or physical Wi-Fi interruption.

### 13.5 Combined HTTP and Roku Qualification

| Experiment | Result |
|---|---:|
| HTTP efficiency | 80/80 transactions |
| Held-key recovery | 18/18 checks |
| Controlled HTTP recovery | 37/37 checks |
| Live HTTP recovery | 18/18 checks |
| Combined | 153/153 transactions and checks |

The combined count includes different categories of evidence
and is not a count of unique native failure scenarios.

Following these experiments, the shared HTTP implementation
and Roku held-key recovery improvements were retained in
production.

### 13.6 Expanded Persistent Command Eligibility

A subsequent production refinement expanded persistent HTTP
eligibility to recognized fundamental Roku commands:

- Home.
- Back.
- Select.
- Play/Pause.
- Mute.

The ordinary tap execution path remains separate from the
native physical-button hold path.

Power and configured HTTP Custom Action steps retain one-shot
HTTP execution.

The expanded `test_typed_adapters.py` regression passed all
162 assertions.

Initial and final measured free heap were identical at
284688 bytes.

A subsequent battery-powered production session recorded:

| Measurement | Result |
|---|---:|
| Accepted physical dispatches | 66/66 |
| Successful persistent HTTP transactions | 58 |
| New connections | 22 |
| Reused connections | 36 |
| Idle retirements | 22 |
| Persistent HTTP failures | 0 |
| Cleanup errors | 0 |

The operator reported highly responsive Roku button behavior.

The retained event history confirmed execution through the
new ordinary Roku tap path.

Neither Denon TCP nor LG transport activity occurred in
this particular production session.

Extended mixed-adapter operation remains a separate
qualification objective.

Encoder-driven volume idle-release timing remains unchanged
at 250 ms.

## 14. Chapter 17 — HTTP/WSS Coexistence Laboratory

**Module:** [test_http_wss_coexistence.py](test_http_wss_coexistence.py)

### 14.1 Motivation

Intermittent cold WSS setup failures remained observable
during integrated operation of the newer LG television.

Some production failures followed Roku held-key activity,
while several isolated LG and ordinary HTTP workloads
completed successfully.

These observations motivated a controlled investigation
of whether preceding HTTP activity affected subsequent
secure WebSocket connection establishment.

The production correlations did not establish causation.

### 14.2 Experimental design

The laboratory uses the production HTTP, Roku and LG
transport mechanisms independently of the complete
application scheduler.

The experiment separates six preceding workloads:

| Case | Preceding activity |
|---|---|
| A | No HTTP activity |
| B | Generic HTTP taps |
| C | Persistent HTTP taps |
| D | Direct persistent keydown and keyup |
| E | Production Roku physical-button hold helpers |
| F | Production Roku encoder-driven volume hold helpers |

Each active workload exercises 12 command pairs.

The laboratory services the Roku maintenance path and
allows the persistent connection and held-key state to
retire before LG connection establishment.

Each case performs two LG probes, separated by a
70-second interval.

Each probe exercises control registration and pointer
connection establishment.

LG resources are explicitly retired following each probe.

The laboratory does not execute the Picture Cycle Custom
Action or reproduce its intermediate SSAP and pointer
command sequence.

### 14.3 Preparation and execution

Stop the production application and use the CircuitPython
REPL.

Import the laboratory:

```python
from tests import test_http_wss_coexistence as lab
```

Assign `lab.ROKU_ENDPOINT` and `lab.LG_ENDPOINT` to the
appropriate local equipment endpoints.

The LG endpoint must select WSS for secure transport
qualification.

Supply a valid client key through a local REPL variable
named `key`.

Do not publish the credential in laboratory documentation,
screenshots or shared diagnostic output.

Run the selected workload groups:

```python
lab.run(key, cases=("A", "C", "D"))
```

```python
lab.run(key, cases=("B", "E", "F"))
```

No active configuration or private deployment setting needs
to be modified.

### 14.4 Initial coexistence results

| Workload group | WSS probes | HTTP transactions |
|---|---:|---:|
| A, C, D | 6/6 | 48/48 |
| B, E, F | 6/6 | 72/72 |
| Total | 12/12 | 120/120 |

All tested workloads completed successfully.

The intermittent production WSS failure was not reproduced.

Initial-to-final free heap differences were -800 bytes
and -384 bytes for the respective workload groups.

### 14.5 Reduced available heap experiment

An additional experiment reduced available Python heap
using a temporary bytearray allocation.

The allocation was intended to approximate the available
heap observed during production operation.

It was not intended to reproduce native allocator state
or the complete production memory allocation history.

Cases A, E and F were repeated.

| Measurement | Result |
|---|---:|
| Free heap before temporary allocation | 328000 bytes |
| Free heap following allocation | 249408 bytes |
| Laboratory initial free heap | 249376 bytes |
| Laboratory final free heap | 246880 bytes |
| Successful WSS probes | 6/6 |
| Successful HTTP transactions | 48/48 |

The temporary allocation was released after the experiment.

All reduced-heap probes completed successfully.

### 14.6 Combined coexistence results

| Measurement | Result |
|---|---:|
| Successful WSS probes | 18/18 |
| Successful HTTP transactions | 168/168 |
| Reproduced intermittent WSS failures | 0 |

The experiments establish successful coexistence under
the tested standalone conditions.

They do not establish that integrated production operation
is free of HTTP/WSS interactions.

The standalone laboratory differs from production in:

- Available memory and allocation history.
- Complete application scheduler activity.
- Native networking resource history.
- LG application command sequencing.
- Explicit session retirement.
- Physical input and management-server activity.

Reduced Python heap availability alone did not reproduce
the production failure.

### 14.7 Subsequent production experiments

Additional production experiments compared alternative
initial heap settings and WSS connection timeout policies.

The established private deployment baseline was restored:

`CIRCUITPY_HEAP_START_SIZE = 196608`

The experimental WSS recovery policy permits one bounded
replacement connection attempt following an eligible
initial connection-stage failure.

It does not replay registration or application commands
with uncertain delivery outcomes.

Initial successful production sessions did not exercise
the replacement-attempt branch.

Two subsequently observed replacement attempts failed.

Failure containment was observed, but successful
replacement connection recovery remains unqualified.

See [Firmware, Network & Clock](../../docs/FIRMWARE_NETWORK.md)
for current timing parameters and production observations.

### 14.8 Future qualification

Remaining objectives include:

- Deterministic WSS replacement-attempt qualification.
- Successful replacement connection recovery.
- Retry eligibility and original deadline enforcement.
- Additional native HTTP failure scenarios.
- Extended integrated mixed-adapter operation.
- Investigation of recurring allocation-sized heap differences
  when supported by new operational evidence.

The laboratory remains available for comparative qualification
of future CircuitPython releases.

**A successful experiment narrows the investigation.
It does not necessarily close it.**

## 15. Adaptive Rotary Control Qualification

Chapter 17 extended the transport tune-up to adapter-specific
adaptive rotary volume control.

The objective was to improve responsiveness without introducing
synthetic volume commands, unbounded command accumulation,
or unnecessary complexity in the shared dispatcher.

### 15.1 Roku adaptive hold duration

Laboratory:

`test_hold_recovery.py`

The Roku adapter adjusts its native volume hold duration
according to observed encoder detent intervals.

The adaptive hold duration remains bounded between
60 and 200 milliseconds.

Qualification covers:

- Nonlinear attack and deceleration behavior.
- Observed detent timing independent of queue execution timing.
- Direction reversal and gesture history reset.
- Invalid or missing observation timestamps.
- Native hold recovery and release behavior.
- Adaptive timing diagnostics.

Final deterministic qualification:

| Measurement | Result |
|---|---:|
| Successful tests | 24/24 |
| Initial free heap | 356752 bytes |
| Final free heap | 356704 bytes |
| Heap delta | -48 bytes |

Subsequent production operation demonstrated responsive
rotary behavior with adaptive hold durations spanning
the configured range.

### 15.2 Denon adaptive transmission pacing

Laboratory:

`test_denon_adaptive_pacing.py`

The Denon adapter adjusts its minimum volume command
transmission interval according to observed encoder
detent timing.

The nominal 50 ms interval progressively approaches
a 25 ms minimum during rapid rotation.

The algorithm preserves one volume command per accepted
detent and does not synthesize additional volume changes.

Qualification covers:

- Initial detent behavior.
- Slow rotation and nonlinear acceleration.
- Progressive deceleration.
- Direction reversal.
- Inactivity and observation history reset.
- Invalid or missing observation timestamps.
- Transmission deadline enforcement.
- Independence from transport execution timing.
- Sustained acceleration.
- Failure containment without command replay.
- Resource retirement and adaptive diagnostics.

Final deterministic qualification:

| Measurement | Result |
|---|---:|
| Successful tests | 15/15 |
| Initial free heap | 340176 bytes |
| Final free heap | 339760 bytes |
| Heap delta | -416 bytes |

Production observations subsequently confirmed adaptive
pacing reaching the configured 25 ms minimum.

The pacing limit is an adapter policy, not a guarantee
of receiver processing capacity.

### 15.3 Design principle

Rotary behavior remains adapter-specific.

Shared transport infrastructure does not dictate the
interaction characteristics of individual devices.

**Standardize the plumbing. Personalize the behavior.**

**Fast to Adapt. Fast to Forget.**

## 16. LG Runtime Session Recovery

### 16.1 Bounded WSS recovery

Subsequent production development extended recovery
beyond replacement of an individual connection.

An eligible pointer connection establishment failure
may require retirement and reconstruction of the
associated LG runtime session.

Recovery may include:

- Retirement of the pointer and control connections.
- Release of associated TLS resources.
- Explicit garbage collection.
- A bounded settling interval.
- Fresh control connection establishment.
- Fresh registration and pointer discovery.

Recovery remains subject to eligibility checks and
the original operation deadline.

Recovery does not authorize replay of an application
command whose delivery outcome is uncertain.

### 16.2 Production recovery observation

A subsequent production Flight Recorder capture
demonstrated successful WSS runtime session recovery.

The initial pointer connection establishment failed
with native error 119 (EINPROGRESS).

The bounded session recovery completed successfully,
allowing the active Picture Cycle Custom Action to
continue.

The subsequent warm Picture Cycle completed normally.

This establishes that successful runtime recovery
is possible under actual production conditions.

It does not establish that every eligible failure
will recover successfully.

Other production observations include unsuccessful
recovery attempts.

### 16.3 Natural resource lifecycle laboratory

Laboratory:

`test_lg_custom_action.py`

The natural lifecycle experiment exercised the
configured Picture Cycle Custom Action without
explicit session retirement between actions.

The laboratory included a 300-second serviced
inactivity interval.

Both Custom Actions completed successfully.

Observed behavior included:

- Natural control and pointer connection retirement.
- TLS context release and subsequent reconstruction.
- Automatic garbage collection.
- Successful establishment following inactivity.
- Successful application command completion.

Raw free heap exhibited allocation and collection
cycles during the inactivity interval.

The laboratory itself performs allocations and
does not reproduce every production scheduler activity.

The observed heap fluctuations do not independently
establish a memory leak.

## 17. Native Failure Fingerprinter™

### 17.1 Objective

Rolling diagnostic logs may overwrite the evidence
associated with an intermittent native transport
failure before a Flight Recorder capture is requested.

The Native Failure Fingerprinter preserves bounded
failure evidence independently of the rolling log.

Production module:

`clonker/net/failure_diagnostics.py`

The mechanism captures failure evidence without
retaining native exception or socket objects.

Diagnostic capture is best-effort and must not
prevent resource retirement or replace the primary
transport exception.

### 17.2 Captured evidence

Depending on availability, a failure fingerprint
may include:

- Transport category and connection role.
- Failure sequence and uptime.
- Connection endpoint and failure stage.
- Native exception type and bounded arguments.
- Numeric errno and recognized errno name.
- Available Python heap.
- Elapsed time and remaining operation budget.
- Wi-Fi connection and signal information.
- Raw socket polling evidence.
- Associated recovery attempt and outcome.

The fingerprint retains numeric error values even
when the runtime errno dictionary does not provide
a corresponding symbolic name.

Raw socket polling evidence must not be interpreted
as definitive proof of TCP connection establishment.

### 17.3 Bounded retention

The fingerprint store retains bounded initial and
recovery failure records by transport category.

A subsequent initial failure in the same category
may replace the previous retained evidence.

Successful operations do not automatically erase
the retained failure fingerprint.

Recovery outcomes are associated with the applicable
initial failure sequence.

The Flight Recorder includes the diagnostic snapshot
under:

`native_failure_fingerprints`

The mechanism does not require periodic polling
or independent filesystem writes.

### 17.4 Deterministic qualification

| Laboratory | Passed |
|---|---:|
| test_failure_diagnostics.py | 33/33 |
| test_failure_diagnostics_integration.py | 20/20 |
| test_lg_failure_recovery.py | 15/15 |
| Total | 68/68 |

Qualification includes:

- Native error identity extraction.
- Bounded exception argument formatting.
- Repeated capture and bounded retention.
- Snapshot isolation.
- Failure evidence preservation across successful operations.
- Independent diagnostic and resource retirement paths.
- Injected diagnostic allocation failures.
- Preservation of primary transport exceptions.
- HTTP and WebSocket establishment failure capture.
- LG recovery eligibility and outcome association.
- Flight Recorder retention after rolling log overwrite.

The integration laboratories exercise production
transport and recovery code using controlled
simulated dependencies.

They do not constitute exhaustive native network
failure or actual out-of-memory qualification.

### 17.5 Production status

The fingerprint mechanism is integrated with shared
HTTP and WebSocket establishment paths and LG
recovery reporting.

Extended mixed-adapter battery qualification was
interrupted by a subsequent LG Picture Cycle failure.

The resulting investigation motivated additional
native TCP establishment experiments.

The existence of improved diagnostic evidence
does not imply elimination of the underlying failure.

## 18. Native TCP Establishment Laboratory

### 18.1 Motivation

Repeated WSS establishment failures motivated
investigation of the native TCP connection path
independently of TLS negotiation.

The investigation targeted the Raspberry Pi Pico 2 W
running CircuitPython 10.3.1.

Laboratory milestone:

LG-17Q.6

The investigation examined:

- Blocking raw TCP establishment.
- Nonblocking raw TCP establishment.
- Repeated connection-state observation.
- Raw socket polling behavior.
- Independent socket retirement.

### 18.2 Native connection observations

The laboratory observed the following native
numeric error values:

| Value | Interpretation |
|---|---|
| 119 | EINPROGRESS |
| 120 | EALREADY |
| 127 | Observed connected-state guard |

The public runtime errno interface did not expose
a symbolic EISCONN constant.

Subsequent calibration demonstrated that repeated
connect calls on a known-connected socket returned
numeric error 127.

The experimental connected-state interpretation
is specific to the tested native implementation.

It must not be assumed portable across platforms
or CircuitPython releases without qualification.

### 18.3 Raw polling limitation

A newly allocated TCP socket reported writable
polling status before any connect call had occurred.

The same writable indication was observed during
connection establishment and after connection.

Consequently, POLLOUT alone is insufficient to
establish that a TCP connection has completed
on the tested implementation.

This also limits interpretation of raw polling
evidence retained in production failure fingerprints.

### 18.4 Blocking connection observation

Successful blocking raw TCP connection calls
consistently returned after approximately 100.6 ms
in the standalone experiments.

Nonblocking connection initiation returned in
approximately one millisecond or less.

The blocking observation is consistent with
the native implementation's connection wait cadence.

It is not a direct measurement of TCP handshake
duration on the network.

## 19. Cooperative Connection Laboratory

Laboratory:

`test_cooperative_connection.py`

Milestone:

LG-17Q.7

### 19.1 Cooperative TCP establishment

The laboratory initiated raw TCP establishment
using a nonblocking socket.

Connection progress was subsequently observed
using short, scheduled native calls.

The observed progression was:

    EINPROGRESS (119)
        |
        v
    EALREADY (120)
        |
        v
    Connected-state guard (127)

The laboratory calibrated the connected-state
guard against a known-connected socket.

Six conventional and six cooperative TCP
establishment cases completed successfully
across the Den LG and Roku endpoints.

A subsequent HTTP transaction over the original
cooperatively established Roku socket returned
HTTP 200 successfully.

This establishes that the original socket can
remain usable without replacement following
cooperative establishment.

### 19.2 Separating TCP and TLS

Four experimental TLS establishment paths
were investigated:

| Case | Establishment method |
|---|---|
| E0 | Conventional SSL connect |
| E1 | Preconnected TCP, wrap, SSL connect, then I/O |
| E2 | Preconnected TCP, wrap, then I/O only |
| F | Nonblocking SSL connect and subsequent I/O |

Initial laboratory failures identified incorrect
assumptions concerning the available CircuitPython
SSL interface and certificate hostname configuration.

The laboratory was corrected to use the existing
production LG certificate policy.

Certificate verification was not disabled.

All four corrected experiments successfully
received an HTTP 101 Switching Protocols response.

All four reported successful resource retirement.

### 19.3 E2 establishment technique

The E2 experiment demonstrated:

1. Allocate a raw TCP socket.
2. Initiate nonblocking TCP establishment.
3. Observe connection completion.
4. Wrap the established TCP socket.
5. Perform encrypted application I/O.
6. Allow the native SSL implementation to negotiate
   TLS implicitly during the initial I/O operation.
7. Receive the WebSocket upgrade response.

No SSL connect call was required.

Representative E2 measurements:

| Measurement | Result |
|---|---:|
| Initial TCP connect call | 0.702 ms |
| Total TCP observation | 15.900 ms |
| Longest connection observation call | 0.275 ms |
| TLS wrapping | 7.080 ms |
| Encrypted upgrade operation | 451.172 ms |

These are individual experimental observations,
not statistically qualified performance benchmarks.

The initial laboratory validated the HTTP 101
response status, but did not independently validate
all required WebSocket upgrade headers.

That qualification was addressed by LG-17Q.8.

## 20. Cooperative Transport Qualification Laboratory

Laboratory:

`test_cooperative_transport.py`

Milestone:

LG-17Q.8

This was the final standalone exploratory
laboratory of Chapter 17.

### 20.1 Qualification configuration

| Parameter | Setting |
|---|---:|
| TCP establishment budget | 6000 ms |
| TLS and upgrade budget | 6000 ms |
| Connection observation interval | 10 ms |
| Reduced free heap target | 240 KiB |
| Individual native call timing target | 25 ms |
| Extended inactivity interval | 300 seconds |

The reduced-heap target approximates production
memory availability but does not reproduce
production allocation history or fragmentation.

The timing target is an experimental engineering
criterion, not a production real-time guarantee.

### 20.2 Qualification results

| Phase | Functional | Retirement | Timing target |
|---|---:|---:|---:|
| A - Blocking TLS I/O | 3/3 | 3/3 | 0/3 |
| B - Nonblocking TLS I/O | 3/3 | 3/3 | 0/3 |
| C - Reduced-heap blocking TLS | 3/3 | 3/3 | 0/3 |
| D - Reduced-heap nonblocking TLS | 3/3 | 3/3 | 0/3 |
| E - Cancellation and deadline | 3/3 | 3/3 | 3/3 |
| F - Extended inactivity | 2/2 | 2/2 | 0/2 |
| Total | 17/17 | 17/17 | 3/17 |

All fourteen complete connection cases successfully
validated the WebSocket upgrade.

Validation included:

- HTTP 101 response status.
- Upgrade header.
- Connection header.
- Sec-WebSocket-Accept value.
- Rejection of unrequested extensions and protocols.

No LG registration or control commands were sent.

### 20.3 Cancellation and deadline qualification

The three controlled termination cases exercised:

- Cancellation after TCP establishment and before
  TLS resource allocation.
- Deadline expiration before encrypted I/O.
- Cancellation following an actual pending SSL write.

All three completed successfully.

These cases do not establish the ability to
interrupt an already-blocked native call.

Cancellation of a still-pending raw TCP connection
was not independently qualified by this laboratory.

### 20.4 Memory and resource retirement

| Measurement | Result |
|---|---:|
| Initial free heap | 364192 bytes |
| Final free heap | 364176 bytes |
| Overall heap delta | -16 bytes |
| Successful retirement | 17/17 |
| Individual case heap delta | -192 bytes |

Every individual case reported the same heap delta.

The overall collected heap measurement remained
essentially unchanged after releasing retained
laboratory objects.

No significant cumulative Python heap loss was
observed during this qualification run.

These observations do not establish the absence
of native resource leakage under every failure
condition or extended production workload.

### 20.5 Residual TLS blocking

All fourteen complete connection cases exceeded
the experimental 25 ms individual native-call
timing target.

This includes cases using nonblocking TLS I/O.

The final blocking reference case reported a
maximum simulated service gap of approximately
482.3 ms.

The retained summary does not identify the
specific longest native operation in each
nonblocking TLS case.

The laboratory therefore establishes functional
TLS continuation but does not establish fully
cooperative TLS negotiation.

**Nonblocking SSL does not necessarily mean
cooperative SSL.**

### 20.6 Production implications

The experimentally demonstrated E2 technique
permits TCP establishment to be separated from
TLS resource allocation and negotiation.

Potential advantages include:

- Cooperative TCP connection observation.
- Independent TCP establishment deadlines.
- Reduced dispatcher blocking during TCP establishment.
- Deferred allocation of TLS resources.
- More precise connection failure classification.
- Observation of an original pending connection
  before deciding whether to retire it.
- Reusable connection infrastructure for future
  transport implementations.

These advantages remain subject to production
architecture and integration qualification.

The laboratory does not demonstrate that the
original intermittent production TCP establishment
failure has been eliminated.

The cooperative establishment technique has not
been integrated into production firmware.

## 21. Chapter 17 Qualification Boundary

Chapter 17 concludes with production transport
improvements and experimentally demonstrated
alternatives for future connection establishment.

The next development chapter may investigate
production integration of cooperative TCP
establishment, initially targeting LG WSS.

Remaining engineering objectives include:

- Explicit ownership of pending connections.
- Dispatcher integration without command reordering.
- Cancellation during pending TCP establishment.
- Original deadline preservation.
- Independent TCP and TLS failure classification.
- Bounded TLS operation handling.
- Native failure fingerprint integration.
- Deterministic regression qualification.
- Extended integrated battery operation.

The original intermittent TCP establishment failure
remains unresolved.

Fully cooperative TLS negotiation remains
unqualified.

The existing production transport implementation
remains the operational baseline.

The laboratories are retained for comparative
qualification of future CircuitPython releases.

**Inspect. Measure. Understand. Optimize. Qualify.**

## 22. Related Documentation

- [System Architecture](../../docs/ARCHITECTURE.md)
- [Firmware, Network & Clock](../../docs/FIRMWARE_NETWORK.md)
- [Device Adapter Design](../../docs/DEVICE_ADAPTER_DESIGN.md)
- [Development History](../../docs/DEVELOPMENT_HISTORY.md)
- [Shared WebSocket Transport](../clonker/net/websocket.py)
- [Shared HTTP Transport](../clonker/net/http_transport.py)
- [Native Failure Fingerprinter](../clonker/net/failure_diagnostics.py)

## 23. Chapter 21 — CircuitPython 11 Laboratory Extension

The preceding sections retain their historical qualification
results. Chapter 18 subsequently integrated cooperative TCP
and TLS transport infrastructure into production.

The accepted Chapter 21 production platform is Raspberry Pi
Pico 2 W / CircuitPython 11.0.0, with the private initial
heap setting of 196608 bytes. Earlier laboratory results
are not automatically requalified by this platform upgrade.

### 23.1 E12 — Standalone TCP transmission comparison

E12 separates native TCP transmission from the production
application, using a local desktop receiver to verify actual
payload delivery. The production application is stopped.

The workload compares flash streaming, cached RAM payloads,
whole-file allocation and RAM allocation/copying. Fresh TCP
connections, 1024-byte chunks and 50 ms pacing are used.
No explicit garbage collection is introduced between sends.

| Mode | Completed connections |
|---|---:|
| A — Flash streaming | 1000 |
| B — Cached RAM | 1000 |
| C — Whole-file allocation | 1000 |
| D — RAM copying, initial run | 776 |
| D — Repeat without reboot | 1000 |
| Total | 4776 |

The initial Mode D run ended with EINPROGRESS (119).
The repeat completed without rebooting.

Across the completed connections, the receiver verified
47,760 payload sends and 48,676,992 payload bytes.
No classic ten-second native send stall was reproduced.

These results do not establish that allocation and copying
are sufficient triggers, or that native TCP is universally
reliable. The standalone workload does not reproduce the
production scheduler, TLS allocation history or retained
session state.

### 23.2 E13 — Heap and TCP comparison

Pico module: [e13_heap_tcp.py](e13_heap_tcp.py).

Desktop receiver: [e13_tcp_receiver.py](host/e13_tcp_receiver.py).

Use the local laboratory network and stop the production
application. Start the receiver from firmware/tests/host:

```powershell
python e13_tcp_receiver.py
```

The receiver uses TCP port 9130 and verifies the expected
payload before acknowledging delivery. Configure the local
endpoint as appropriate. Run the deployed Pico module from
the REPL:

```python
exec(open("/tests/e13_heap_tcp.py").read())
```

The E13 series compared manual heap allocation/release,
automated allocation workloads and initial heap settings.
The final E13.5 comparison used three phases of ten fresh
connections per setting, without the earlier large allocation
cycle. Each transfer used a 1024-byte verified payload.

| Experiment | Verified transfers | Classic stall |
|---|---:|---|
| E13.4 | 70 | None |
| E13.4B | 70 | None |
| E13.5A — 196608 bytes | 30 | None |
| E13.5B — 131072 bytes | 30 | None |
| E13.5C — 262144 bytes | 30 | None |
| Total | 230 | None |

E13.5 maximum observed send durations were approximately
0.73 ms, 0.73 ms and 0.70 ms respectively. E13.5D was not
run. The accepted 196608-byte setting was restored.

Use a cold physical power cycle between initial heap
settings and after restoring the production baseline.
The final comparison was performed on USB power with the
battery disconnected.

### 23.3 Memory measurement interpretation

CircuitPython 11 source inspection established that the
private heap setting controls the initial Python heap, not
its maximum size. Additional Python heap areas are obtained
from the native allocator and can be released when empty.

With automatic split-heap expansion enabled, gc.mem_free()
includes free space in existing Python heap areas plus an
estimate of the largest available additional split area.
It is neither a direct measurement of contiguous Python
allocation capacity nor total native free memory.

Manual E13 allocation/release observations were consistent
with temporarily retained expanded heap areas. Automated
comparisons did not reproduce persistent degradation or the
classic Gremlin. The native allocator failure hypothesis
remains unconfirmed.

### 23.4 Integrated qualification boundary

Standalone E12 and E13 results must remain separate from
production CONFIG refresh and WSS qualification.

The S4 cached CONFIG response workload completed two
300-refresh runs. Later mixed WSS/CONFIG tests recorded
100 completed refreshes in FR123 and 66 in FR125 before a
host timeout associated with a native WSS maintenance stall.
Neither of those two captures recorded a CONFIG JSON
allocation failure.

Final production qualification accepted CP 11.0.0 with the
known unresolved native send-stall limitation. Both rooms,
assisted pairing and changed configuration activation were
functionally verified. Historical plain TCP CONFIG failures
remain valid evidence even though the final ordinary-use
report identified only WSS timeouts.

The native retry-loop hypothesis is not proven. A reported
successful send is not independent proof of peer delivery.
The standalone receiver verification is therefore an
important distinction from native send return values alone.

### 23.5 Carry-forward

Retain these experiments for comparative CP 11 maintenance
release qualification. Preserve the historical test counts
and distinguish new executions from earlier results.

Chapter 22 will review adapter-owned connection retention.
Preserve a diagnostic option to retain WSS sessions during
CONFIG stress so that the mixed workload remains comparable.
No new lifecycle policy is implemented by this documentation.

See [TCP Gremlin Investigation](../../docs/TCP_GREMLIN_INVESTIGATION.md)
for the detailed native evidence, R-series and LGO8 findings,
and unresolved hypotheses. See [Development](../../docs/DEVELOPMENT.md)
for the current production qualification procedure.

## 24. Chapter 22 — Integrated execution-context laboratory

### 24.1 GH-22B — Dispatcher lifecycle laboratory

Script: `test_lg_dispatcher_lifecycle.py`

This laboratory exercises the configured Den LG WSS
Picture Cycle through the application action dispatcher
and LG adapter without running the complete production
application.

Supported test modes:

| Mode | Workload |
| --- | --- |
| P | One Picture Cycle |
| R | Five Picture Cycles with 5-second intervals |
| N | Two Picture Cycles separated by 300 seconds of idle maintenance |

The laboratory retains cooperative adapter polling,
action processing, transport diagnostics and explicit
resource cleanup.

The test validates SSAP command and acknowledgement
counts and pointer command activity rather than relying
solely on visual observation of the television.

### 24.2 GH-22C — Subsystem isolation laboratory

Script: `test_lg_subsystem_isolation.py`

This wrapper reuses the GH-22B laboratory while
substituting its service routine to compare different
application subsystem combinations.

| Mode | Service configuration |
| --- | --- |
| B | LG adapter followed by action processing |
| C | CONFIG subsystem present but inactive; actions followed by LG |
| D | Actions followed by adapter coordinator, including idle Roku and Denon |

The wrapper normally invokes GH-22B mode N and restores
the original service routine during cleanup.

Modes B and C differ in both subsystem presence and
service order. Their comparison alone cannot isolate
either variable as the sole cause of a failure.

Subsequent execution-context experiments used direct
service substitution and the shorter mode P workload.

### 24.3 Execution-context findings

The laboratory reproduced an immediate native TLS
EINVAL during the LG Picture Cycle.

The observed fingerprint included:

- Successful control WSS connection.
- Successful launcher acknowledgement.
- Failure while sending the pointer discovery request.
- Immediate native TLS EINVAL.
- No corresponding prolonged TCP send stall.
- Raw socket readiness indicating writable.
- No completed pointer connection.
- Action queue cancellation.

Passing and failing executions were demonstrated
within the same interpreter session.

The action error latch was explicitly cleared during
selected diagnostic comparisons. This was a laboratory
procedure, not a production recovery policy.

Ordinary nested Python functions subsequently reproduced
the execution-context sensitivity. Dynamic execution
through exec() is not required.

### 24.4 PYSTACK capacity comparison

| CIRCUITPY_PYSTACK_SIZE | Observed result |
| --- | --- |
| 2048 bytes | FAIL |
| 4096 bytes | PASS |
| 2048 bytes, restored | FAIL |

The reversal established a reproducible relationship
between PYSTACK capacity and the GH-22C failure under
the tested execution context.

The accepted production configuration subsequently
adopted an 8192-byte PYSTACK while retaining the
196608-byte initial GC heap.

The exact exception and native TLS error translation
mechanism remains unconfirmed.

### 24.5 Qualification boundary

GH-22C must not be classified as a reproduction of
the complete original TCP Gremlin.

The original production TCP Gremlin recurred after
the PYSTACK enlargement.

Retain both laboratory scripts as experimental
baselines. No script changes are required by this
documentation checkpoint.

Use the dedicated clonker-dev Pico 2 W for disruptive
platform resource experiments.

Record the firmware version, initial GC heap,
PYSTACK capacity, reset method and execution context
when comparing future results.

### 24.6 Related investigations

- [Python Execution Context Investigation](../../docs/PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md)
- [CircuitPython Platform Tuning](../../docs/CIRCUITPYTHON_PLATFORM_TUNING.md)
- [TCP Gremlin Investigation](../../docs/TCP_GREMLIN_INVESTIGATION.md)

## 25. GH23A — Adapter and Logging Isolation

December 14–15, 2026 — Chapter 24.

### 25.1 Objective

Investigate the reproducible LG pointer WSS TLS
MemoryError observed during cross-room operation.

Distinguish this failure from:

- GH22C execution-context-sensitive TLS EINVAL.
- The original approximately ten-second native TCP
  send ETIMEDOUT (the production Gremlin).

Laboratory:

`test_adapter_isolation.py`

Final laboratory version: GH23A v9.

### 25.2 Experimental workload

Each complete cross-pattern run consists of:

- 30 trials.
- Five Den LG Picture Cycles.
- Four Sunroom Roku navigation commands.
- One additional Den LG Picture Cycle.
- 1.25-second gap following each completed operation.
- 180 total Picture Cycles.
- 120 total Roku navigation commands.
- 300 total operation slots.

The retry option permits up to three follow-up attempts
after a quiescent runtime failure.

No additional cleanup or garbage collection is introduced
between the initial failure and follow-up attempts.

### 25.3 Progressive adapter isolation

| Profile | Experimental configuration |
| --- | --- |
| F | Full production dispatcher and coordinator |
| F4 | Suppress Roku commands |
| F5 | Restore direct persistent HTTP navigation |
| F6 | Restore cooperative Roku tap execution |
| F7 | Restore cached adapter lookup and router execution |

All profiles retain production imports and configuration.

F5, F6 and F7 each completed 180 Picture Cycles
and 120 HTTP commands without failure.

Restoring the complete F dispatcher reproduced the
pointer TLS MemoryError after 59 successful Picture
Cycles and 40 successful Roku commands.

The first follow-up attempt succeeded.

This narrowed the investigation toward dispatcher
activity and its associated allocation behavior.

### 25.4 Logging destination isolation

The production logger supports independent Flight
Recorder capture and serial output switches.

GH23A v9 introduced three additional profiles.

| Profile | FR capture | Serial output | Result |
| --- | --- | --- | --- |
| F | ON | ON | MemoryError reproduced |
| F8 | OFF | ON | PASS |
| F9 | ON | OFF | MemoryError reproduced |
| F10 | OFF | OFF | PASS |
| F8 repeat | OFF | ON | PASS |

All profiles retain full production dispatch,
coordinator activity and logger message formatting.

The switches are restored during laboratory cleanup.

Disabling both logging destinations does not eliminate
the existing logger's message formatting allocations.

### 25.5 F9 failure fingerprint

- Five successful Den Picture Cycles.
- Four successful Sunroom Roku commands.
- Failure on the first return to the Den.
- Pointer setup failure at tls_wrap.
- Initial MemoryError after approximately 45 ms.
- First follow-up reproduced the MemoryError.
- Second follow-up succeeded without reboot.
- No characteristic prolonged native TCP send stall.

### 25.6 Combined FR-disabled results

| Measurement | Result |
| --- | --- |
| Complete runs | 3 |
| Successful Picture Cycles | 540 |
| Successful Roku commands | 360 |
| GH23A failures | 0 |
| Recovery attempts | 0 |

Post-retirement Python heap:

| Run | Free heap |
| --- | --- |
| F8 original | 229760 bytes |
| F10 | 229744 bytes |
| F8 repeat | 229760 bytes |

Only 16 bytes of variation were observed across
the three completed runs.

### 25.7 Flight Recorder architectural finding

The existing Flight Recorder preallocates a ring
containing 64 Python object references.

Each recorded message is a dynamically allocated
formatted string retained until overwritten.

The container is preallocated, but its message
contents are not.

The numerical diagnostic providers are separate
from this rolling text history and are evaluated
when diagnostic snapshots are requested.

The experimental results implicate rolling
log capture more strongly than serial output
or message formatting alone.

Potential contributing mechanisms include:

- Extended lifetimes of dynamically allocated strings.
- Non-compacting Python heap fragmentation.
- Reduced contiguous allocation availability.
- Interaction with native TLS resource requirements.

The exact mechanism has not been established.

### 25.8 Qualification boundary

GH23A remains distinct from GH22C and the original
production TCP Gremlin.

The laboratory has not reproduced the characteristic
approximately ten-second native TCP send stall.

Disabling Flight Recorder capture is an experimental
isolation technique, not an accepted production fix.

The successful FR-disabled runs do not establish
that the original production Gremlin is resolved.

### 25.9 Chapter 25 architectural direction

Investigate an embedded-oriented diagnostic
architecture incorporating:

- Stable numerical message identifiers.
- Human-readable symbolic message codes.
- Static message templates.
- Preallocated structured event storage.
- Deferred timestamp and message rendering.
- Separate WS and WSS diagnostic identifiers.
- Bounded raw-text compatibility.
- Preservation of existing laboratory logging APIs.
- Preservation of numerical diagnostic providers.
- Preservation of native failure fingerprints.

Migrate production logging under firmware/clonker/
without requiring wholesale laboratory script changes.

Validate the proposed architecture experimentally
before production deployment.

Preserve GH23A v9 as the comparative laboratory
baseline.

No production changes were made during this
isolation investigation.

## 26. Chapter 25 — Embedded Diagnostic Architecture Qualification

Date: December 15, 2026

### 26.1 Laboratory configuration

Platform: clonker-dev, Raspberry Pi Pico 2 W.
CircuitPython 11.0.0 (2026-12-08).

All 16 changed Chapter 25 application files deployed.

The existing GH23A v9 laboratory remains unchanged
in executable behavior. Permanent raw logging
compatibility preserves existing laboratory scripts.

The new diagnostic architecture incorporates:

- 115 permanent diagnostic message IDs.
- Fixed positional event parameters.
- Preallocated structured event storage.
- 64 retained events.
- Eight parameters per event.
- 160 bytes of reusable text storage per event.
- Millisecond diagnostic timestamps.
- Deferred descriptive message rendering.
- Independent recorder and serial destinations.

High-precision operational timing remains unchanged.

### 26.2 Diagnostic-specific laboratory qualification

| Laboratory | Purpose | Result |
| --- | --- | --- |
| test_diagnostic_storage.py | D1 storage and allocation measurements | PASS |
| test_diagnostics.py | D2 and D2B.1 functional regression | PASS |
| test_diagnostic_allocation.py | D3 allocation and catalog qualification | PASS |

D3 demonstrated no additional detectable transient
allocation above baseline for the tested parameterless
and integer-only structured capture paths.

Mixed integer/text capture reduced measured transient
allocation by approximately 83.5 percent relative
to equivalent raw logging.

Sustained capture of 1024 events demonstrated stable
post-GC free heap after an initial 64-byte reduction.

All 115 catalog definitions passed integrity and
rendering assertions.

These measurements do not establish actual heap
fragmentation, total resident memory savings or
native TLS allocator availability.

Detailed results are maintained in:

../../docs/DIAGNOSTIC_ARCHITECTURE.md

### 26.3 Comparative GH23A workload

Each run began with a fresh Python interpreter
following a soft reload.

PuTTY REPL invocation:

    from tests import test_adapter_isolation as lab
    lab.run(profile='F9', room='den', cycles=30,
            pattern='cross', burst=5, gap=1.25, retry=True)

For the F comparison, substitute profile='F'.

The established cross-room workload consists of:

- Five Den Picture Cycles.
- Four Sunroom Roku navigation commands.
- One additional Den Picture Cycle.
- Thirty trials.
- 1.25-second gaps.
- Existing bounded laboratory follow-up policy.

Each complete run contains 180 Picture Cycles
and 120 Roku commands.

### 26.4 Comparative results

| Run | FR | Serial | Pictures | HTTP successes | Result |
| --- | --- | --- | ---: | ---: | --- |
| F9 #1 | ON | OFF | 180 | 120 | PASS |
| F9 #2 | ON | OFF | 180 | 120 | PASS |
| F #1 | ON | ON | 180 | 120 | PASS |

All three runs completed without failures
or recovery attempts.

Post-retirement free Python heap:

| Run | Free heap (bytes) |
| --- | ---: |
| F9 #1 | 180768 |
| F9 #2 | 180768 |
| F #1 | 179488 |

The two F9 retirement measurements were identical.

The 1280-byte difference between F9 and F is not
an isolated measurement of serial rendering cost.

### 26.5 Comparison with Chapter 24

| Measurement | Chapter 24 FR-disabled | Chapter 25 FR-enabled |
| --- | ---: | ---: |
| Complete runs | 3 | 3 |
| Successful Picture Cycles | 540 | 540 |
| Successful Roku commands | 360 | 360 |
| Failures | 0 | 0 |
| Recovery attempts | 0 | 0 |

The Chapter 25 workload matched the cumulative
successful Chapter 24 FR-disabled workload while
retaining Flight Recorder capture.

The earlier F9 profile reproduced GH23A after
five successful pictures and four Roku commands.

These results support the diagnostic architectural
improvements but do not establish a GH23A cure.

The previous F profile also exhibited successful
runs. Failure susceptibility remains variable.

Absolute retirement heap comparisons do not isolate
the resident costs of the new diagnostic architecture.

### 26.6 Production qualification

The operator elected to defer an additional F repeat
and remaining full application smoke testing in favor
of extended production use.

All 16 changed application files were deployed.

Production Logger defaults:

    FLIGHT_RECORDER_ENABLED = True
    SERIAL_LOGGING_ENABLED = False

Production Flight Recorder snapshot acceptance passed.

The first acceptance snapshot contained:

- 213 total recorded events.
- 64 retained events.
- 149 overwritten events.
- Zero dropped events.
- Zero truncated parameters.
- Complete numerical diagnostics and native fingerprints.
- Successful persistence and chronological reconstruction.

### 26.7 Production GH23A recurrence

Despite successful standalone qualification, GH23A
recurred in the full production environment.

Confirmed native fingerprint:

- Transport: wss.
- Role: pointer.
- Stage: tls_wrap.
- Exception: MemoryError.
- Native elapsed time: 47 ms.
- Free Python heap: 108064 bytes.
- Wi-Fi connected.
- Raw socket writable.
- Raw poll flags: 4.
- Remaining deadline: 9821 ms.

This is not the original approximately ten-second
native TCP send ETIMEDOUT Gremlin.

The production session also included active Denon
TCP command traffic, which was not equivalently
exercised in the recent comparative laboratory.

This difference is an investigation candidate,
not an established cause.

### 26.8 Persistent production failure state

The operator reconfirmed that:

- Repeated Den Picture Cycles can abandon at the
  top of Quick Settings.
- The observed condition persists across
  supervisor.reload().
- Physical DFRobot power cycling usually restores
  successful Picture Cycle operation.
- Sunroom WS Picture Cycle remains consistently reliable.

Individual GH23A failures and immediate recurrence
have been reproduced in standalone testing.

The predictable persistent production failure state,
including persistence across software reload,
has not been reproduced in the standalone laboratory.

Identical native fingerprints across all successive
post-reload attempts remain unconfirmed.

Earlier microcontroller.reset() recovery failures
are recalled by the operator. No new experiment
using that reset method was performed in Chapter 25.

Previous CP 10.3.1 native reset-path findings require
requalification against CircuitPython 11.0.0.

### 26.9 Laboratory disposition

Chapter 25 diagnostic architectural objectives
have been achieved.

Preserve GH23A v9 as the comparative baseline.
No executable laboratory changes are required.

Future experiments should distinguish:

- Individual failure reproduction.
- Persistent failure-state reproduction.
- Recovery requirements and reset boundaries.
- Production versus standalone resource ownership.
- Python allocation versus native subsystem state.

GH22C remains mitigated through increased PYSTACK.

GH23A and the original native TCP Gremlin remain
unresolved.

Continue extended production observation before
introducing additional laboratory or production
changes.

## 27. Chapter 26 — Production Application Failure Reproduction

December 15, 2026.

### 27.1 Denon adapter isolation — F11

The GH23A v9 laboratory was extended to substitute
persistent Denon TCP traffic for persistent Roku HTTP
traffic.

Each F11 trial consists of:

- Five Den WSS Picture Cycles.
- Four alternating Denon volume commands.
- One additional Den WSS Picture Cycle.
- Existing 1.25-second inter-operation gap.
- Flight Recorder ON, serial rendering OFF, INFO.
- Production dispatcher and device adapters.

All activity remains within the Den.

| Test | Pictures | Denon | Total | Result |
| --- | ---: | ---: | ---: | --- |
| F11.1 | 6 | 4 | 10 | PASS |
| F11.2 | 18 | 12 | 30 | PASS |
| F11.3 | 60 | 40 | 100 | PASS |

All 140 operations completed successfully without
failure or follow-up recovery.

F11.3 established one Denon TCP connection and
reused it for the remaining 39 volume commands.

The proposed 300-operation F11.4 was deferred.

Active Denon TCP traffic did not independently
reproduce either outstanding failure under these
laboratory conditions.

### 27.2 Preallocated Dumb Queue qualification

The dynamically allocated task queue was replaced
with a fixed-capacity, preallocated task-slot design.

Production capacity is 16 slots.

The public dispatcher interface and existing
cooperative adapter execution policies are retained.

New system regression:

    firmware/tests/system/test_dumb_queue.py

DQ1-DQ12 passed on both the original dynamic queue
and the replacement preallocated queue.

DQ13-DQ16 additionally verified:

- All 16 task-slot identities.
- Slot retirement and field clearing.
- Cancellation before slot recycling.
- Permanent task-container identity.

All 16 tests passed on the replacement queue.

F11.1-PQ subsequently passed with six Picture Cycles
and four Denon commands.

Production qualification reproduced GH23A despite
the replacement queue.

Dynamic task-container allocation is therefore
not a necessary condition for GH23A.

Retain the independently qualified queue improvement.

### 27.3 OLED allocation optimization

The production OLED renderer was optimized using
permanent rendering and I2C packet workspaces,
bounded glyph processing and removal of redundant
rendering work.

New system regression:

    firmware/tests/system/test_oled_rendering.py

The simulated SH1106 bus verifies transmitted
display content and command sequences.

Fourteen rendering cases produced identical
cumulative fingerprints before and after optimization.

Final cumulative fingerprint: 0xb2313f4d.
Total writes: 401.

Acknowledgement inversion, sleep and wake passed.

Comparative 280-operation rendering benchmark:

| Metric | Original | Optimized |
| --- | ---: | ---: |
| Elapsed ms | 2986.969 | 2177.581 |
| Sampled heap drawdown | 178144 | 60512 |
| Free heap before | 383296 | 381072 |
| Free heap after GC | 383296 | 381072 |

Measured elapsed time decreased approximately 27.1%.
Sampled heap drawdown decreased approximately 66.0%.

Permanent workspace cost was approximately 2224 bytes.

These measurements do not directly quantify heap
fragmentation or native contiguous allocation capacity.

The simulated bus benchmark does not measure
physical I2C transfer timing.

Production OLED behavior was satisfactory during
initial operator qualification.

The classic TCP Gremlin subsequently recurred
with the optimized OLED and preallocated queue.

### 27.4 Motivation for the Full Application Driver

Extensive adapter-isolation testing had failed to
reliably reproduce the characteristic approximately
ten-second production native TCP send stall.

Individual GH23A MemoryError failures had been
reproduced, but the characteristic production
failure remained difficult to recreate.

The investigation therefore moved toward executing
the complete production application rather than
continuing to reconstruct selected portions of it.

The Full Application Driver (FAD) preserves the
actual production scheduler, physical-control
processing, OLED rendering, configuration, action
dispatch, device adapters and networking stack.

Only the external GPIO and I2C hardware interfaces
are virtualized.

Actual network commands are transmitted to the
configured production devices.

### 27.5 FAD implementation

Laboratory files:

    firmware/tests/system/test_app_driver.py
    firmware/tests/system/app_driver_hardware.py

The driver invokes the actual production app.main().

The driver substitutes virtual hardware interfaces
for buttons, encoders, selectors and the OLED bus.

The physical CONFIG switch input is injected
through its cached input interface.

The Den is selected through virtual room-selector
GPIO state.

The production physical.poll() function is retained
and called by a laboratory wrapper.

The wrapper injects scheduled GPIO transitions
and permits the production physical-control code
to perform normal interpretation and dispatch.

Each transition remains present until serviced.

The test does not bypass physical-control processing
by directly dispatching a Picture Cycle.

Production physical-control and OLED polling
must remain enabled.

The driver records:

- Physical polling and dispatch statistics.
- GPIO transition completion.
- OLED bus writes and transmitted bytes.
- Scheduler performance.
- Heap observations.
- Queue status.
- Roku transport statistics.
- LG transport statistics where applicable.
- Native Failure Fingerprinter snapshots.
- Flight Recorder entries where applicable.

Transport evidence is captured before normal
application resource retirement.

The laboratory terminates the production scheduler
through its controlled Finished exception.

Injected hardware interfaces are restored in
the finally block.

Use a fresh interpreter for each invocation.

A fresh interpreter does not imply a fresh
native networking subsystem.

### 27.6 Progressive FAD qualification

| Scenario | Workload |
| --- | --- |
| G0 | Production scheduler, virtual hardware, idle |
| G1A | Five Den Roku navigation taps |
| G1B | Custom Action encoder selection without dispatch |
| G1C | One Den Picture Cycle through virtual physical controls |
| G1D | Production-derived mixed Roku and Custom Action workload |

G1A passed with five accepted physical dispatches,
five successful Roku requests and ten GPIO transitions.

G1B passed with twelve GPIO transitions and
the expected Custom Action indices [1, 2, 1].

Final selected action: Music.

No network commands were dispatched by G1B.

G1C passed with one accepted Custom Action dispatch,
six GPIO transitions and successful SSAP and pointer
command execution.

The operator independently confirmed that the
physical Den television advanced its picture mode.

The G1C qualification demonstrates that the complete
production scheduler and virtual physical controls
can successfully execute the actual Picture Cycle.

### 27.7 G1D — Reference reproduction workload

G1D approximates a retained production Flight
Recorder sequence preceding a classic Gremlin failure.

It requires the original five Den Custom Actions:

1. Movie
2. Music
3. Vinyl
4. Audio Cycle
5. Picture Cycle

Picture Cycle must occupy zero-based index 4.

The workload is relative to the first physical poll:

1. Wait 40 seconds.
2. Send eight DOWN button taps.
3. Wait 2500 ms.
4. Rotate the Custom Action encoder five detents
   forward and five detents backward.
5. Wait 1500 ms.
6. Send one HOME button tap.
7. Wait 3100 ms.
8. Rotate the Custom Action encoder four detents
   forward to select Picture Cycle.
9. Wait 2600 ms.
10. Press and release the Custom Action encoder.
11. Continue the production scheduler until the
    requested test duration expires.

Button presses are held for 80 ms.

The eight DOWN taps use 90 ms inter-press delays.

Encoder transitions use 40 ms delays, with
300 ms spacing between the final selection detents.

The driver verifies the selected Picture Cycle
index before injecting the final button press.

Expected workload:

- 76 GPIO transitions.
- 14 Custom Action selection detents.
- 10 accepted physical button dispatches.
- Nine successful Roku requests.
- One Picture Cycle invocation.
- No Denon command activity.
- No room transitions.

The standard duration is 90 seconds.

G1D requires at least 85 seconds.

### 27.8 Running the reference reproduction

Use clonker-dev with the qualified production
application and laboratory files.

Use the established PuTTY REPL workflow.

Ensure the Den television is awake and its
settings menus are dismissed before each run.

Record whether the interpreter was entered
following a physical power cycle or REPL reload.

    import tests.system.test_app_driver as fad
    fad.run("G1D", seconds=90)

Do not execute multiple scenarios in the same
interpreter without reloading.

Do not silently change the initial conditions,
configuration, diagnostic policy or workload.

The driver reports application PASS or FAIL.

A G1D FAIL is not automatically a successful
Gremlin reproduction.

Inspect the numerical native failure fingerprint
to determine the actual failure classification.

### 27.9 G1D initial reproduction series

All six initial G1D runs failed.

| Run | Starting condition | Failure |
| --- | --- | --- |
| 1 | REPL_RELOAD | Classic TCP stall, runtime_send |
| 2 | REPL_RELOAD | Classic TCP stall, runtime_send |
| 3 | STARTUP after power cycle | GH23A, tls_wrap |
| 4 | REPL_RELOAD | Classic TCP stall, runtime_send |
| 5 | STARTUP after power cycle | GH23A, tls_wrap |
| 6 | REPL_RELOAD | Classic TCP stall, upgrade_send |

All six runs completed the scripted GPIO workload.

All ten physical button dispatches were accepted.

All nine Roku requests succeeded.

The action queue peaked at depth one.

No concurrent queue pressure or cross-room
activity was necessary for these reproductions.

Four runs reproduced the characteristic
approximately ten-second native TCP send stall.

Two runs reproduced GH23A.

No successful G1D Picture Cycle occurred
in this initial six-run series.

### 27.10 Classic runtime TCP stall fingerprint

G1D runs 1, 2 and 4 reproduced the characteristic
production failure during Picture Cycle step 4.

The SSAP command and first two pointer commands
completed successfully.

The subsequent ENTER pointer command failed.

Representative measurements:

- Transport: WSS.
- Connection role: pointer.
- Failure stage: runtime_send.
- Native TCP send duration: approximately 9997.7 ms.
- Native TCP bytes requested: 59.
- Native TCP bytes returned: 59.
- Raw socket writable.
- Poll flags: 4.
- Wi-Fi connected.
- OSError 116 / ETIMEDOUT.
- Clonker deadline: True.
- Exception: CLONKER_DEADLINE: tls.after_io.

The native send returned the requested byte count
after the prolonged stall.

The exception was generated by the Clonker TLS
deadline check following the native operation.

Do not describe this specific fingerprint as
a native send exception.

### 27.11 GH23A cold-start fingerprint

G1D runs 3 and 5 followed physical power cycles.

Both reproduced the pointer TLS-wrap MemoryError.

| Diagnostic | Run 3 | Run 5 |
| --- | ---: | ---: |
| Heap before main | 152016 | 152016 |
| Free heap at failure | 92288 | 92288 |
| Failure duration ms | 48 | 48 |
| OLED writes | 436 | 436 |
| GPIO transitions | 76 | 76 |
| Successful Roku requests | 9 | 9 |

The SSAP command completed successfully.

The first pointer command, DOWN, could not
complete pointer connection establishment.

Failure stage: tls_wrap.
Exception: MemoryError.
Connection role: pointer.

No classic ten-second TCP send stall occurred.

The identical measured free heap at failure
is notable, but does not establish identical
heap layout or native allocator state.

### 27.12 Classic TCP stall during WebSocket upgrade

G1D run 6 followed a REPL reload.

It reproduced the characteristic native TCP
stall at an earlier protocol stage.

- Failure stage: upgrade_send.
- Connection role: pointer.
- Custom Action step: 2.
- Requested pointer command: DOWN.
- Pointer TLS wrap completed.
- Native TCP send duration: 9997.804 ms.
- Native TCP bytes requested: 151.
- Native TCP bytes returned: 151.
- TLS operation duration: approximately 11000 ms.
- OSError 116 / ETIMEDOUT.
- Clonker deadline: False.
- Native receive error recorded.
- Free heap at failure: 63780 bytes.
- Pointer commands transmitted: zero.

This is a classic TCP stall family reproduction,
not a GH23A MemoryError.

Unlike the runtime failures, the exception
was not marked as a Clonker-generated deadline.

The characteristic native send stall can
therefore occur before pointer WebSocket
establishment completes.

An established pointer WebSocket and the ENTER
command are not necessary conditions.

### 27.13 Interpretation and limitations

The initial G1D series establishes repeatable
automated reproduction of both outstanding
production failure signatures.

Observed starting-condition correlation:

- Two of two physical power-cycle runs: GH23A.
- Four of four REPL-reload runs: classic TCP stall.

This is an observed correlation in a small
experimental series, not an established causal law.

GH23A may precede or contribute to the native
TCP failure condition.

Alternatively, both failures may reflect a
common underlying resource condition.

Differences in Python allocation history and
retained native networking state remain plausible.

The initial series does not distinguish these
possibilities.

The native TCP stall location is not invariant.

G1D is a full-application reproduction, not yet
a minimum standalone platform reproducer.

Virtual hardware and the test driver introduce
their own allocations and timing effects.

Physical GPIO transitions and physical I2C
transfers are not necessary for the observed
G1D failures.

Production control processing and OLED rendering
remain active and have not yet been excluded.

### 27.14 Experimental preservation and next direction

Freeze G1D as the reference reproduction scenario.

Preserve its workload, timing, production
configuration and diagnostic policy.

Introduce separate G2-series subtraction
scenarios rather than altering G1D.

Change one experimental variable at a time.

Candidate subtraction dimensions:

- Initial idle interval.
- Custom Action encoder selection activity.
- Roku navigation activity.
- Roku HOME activity.
- OLED rendering and bus activity.
- Nonessential production scheduler services.

Where practical, preserve the original timing
when removing an operation.

Distinguish removal of network traffic from
removal of physical-control processing.

Record both STARTUP and REPL_RELOAD conditions
when qualifying promising experimental results.

Retest unchanged G1D as a positive reproduction
control when necessary.

Do not classify disappearance of a single
failure signature as complete success if the
other signature remains present.

No additional production transport changes,
automatic recovery policies or platform migration
are authorized by this checkpoint.

The immediate objective is the minimum
reproducible failure-inducing execution context.

**Preserve the reference. Subtract the suspects.**

## 28. Timing-sensitive TLS failure isolation

**Chapter:** 26
**Date:** December 16, 2026
**Platform:** Pico 2 W / CircuitPython 11.0.0 alpha
**Driver:** tests/system/test_app_driver.py

### 28.1 Objective

Continue progressive subtraction of the G1D
full-application reproduction workload.

Identify the minimum execution conditions necessary
to reproduce GH23A and the classic TCP stall.

Preserve the production scheduler, dispatcher,
physical-control processing, OLED rendering,
adapter maintenance and networking implementation.

Retain structured Flight Recorder capture,
serial rendering OFF and INFO severity.

No production transport changes were introduced
during this experimental series.

### 28.2 Additional G1D reference runs

| Run | Starting condition | Result |
| --- | --- | --- |
| 7 | REPL reload | GH23A |
| 8 | Physical power cycle | GH23A |
| 9 | REPL reload | GH23A |

All three runs failed during pointer TLS
establishment at the first DOWN operation.

Reported free heap at failure:

- Run 7: 92272 bytes.
- Run 8: 92240 bytes.
- Run 9: 92240 bytes.

TLS wrap failures occurred within 48–49 ms.

Cumulative G1D results:

- Nine runs.
- Four classic native TCP stalls.
- Five GH23A failures.
- Zero successful Picture Cycles.

The original association between REPL reload
and classic TCP stalls did not persist.

The G1D workload remains a reliable failure
reproducer, but the specific failure signature
is not invariant.

Driver additions changed the surrounding Python
allocation layout. G1D workload preservation
does not guarantee an identical memory layout
across driver revisions.

### 28.3 G2A — Remove exploratory encoder activity

Remove ten exploratory Custom Action detents
and their associated 40 GPIO transitions.

Preserve the eight Roku DOWN taps, Roku HOME,
four final Custom Action detents and Picture
Cycle dispatch.

Compensate for removed activity by increasing
the HOME delay from 1500 ms to 5560 ms.

Expected:

- 36 GPIO transitions.
- Ten accepted dispatches.
- Nine successful Roku requests.
- One Picture Cycle.

Results:

| Run | Result | Free heap at failure |
| --- | --- | ---: |
| 1 | GH23A | 93552 |
| 2 | GH23A | 93664 |

Both runs failed at the first pointer DOWN
operation during TLS wrap, approximately 49 ms
after entering the failing native operation.

Exploratory Custom Action encoder activity
is not necessary to reproduce GH23A.

### 28.4 G2B — Remove Roku navigation activity

Starting from G2A, remove all eight Roku DOWN
taps and their associated 16 GPIO transitions.

Preserve the original approximate HOME timing
using a compensated HOME delay of 46830 ms.

Expected:

- 20 GPIO transitions.
- Two accepted dispatches.
- One successful Roku HOME request.
- One Picture Cycle.

Run 1:

- GPIO transitions: 20/20.
- Accepted dispatches: 2/2.
- Roku requests: 1/1 successful.
- Roku connections: one new, zero reused.
- Pointer TLS wrap: MemoryError.
- Failure duration: approximately 48 ms.
- Free heap at failure: 94160 bytes.
- Failure location: first pointer DOWN.

Repeated Roku HTTP traffic and persistent Roku
connection reuse are not necessary to reproduce
GH23A.

### 28.5 G2C — Remove remaining Roku activity

Starting from G2B, remove the remaining
Roku HOME operation.

Transfer its timing into the initial final
Custom Action selection delay.

Initial selection delay: 50010 ms.

Expected:

- 18 GPIO transitions.
- One accepted dispatch.
- Zero Roku requests.
- One Picture Cycle.
- No Denon commands.
- No room transitions.

Run 1:

- GPIO transitions: 18/18.
- Accepted dispatches: 1/1.
- Roku activity: zero.
- SSAP operation: successful.
- Pointer TLS wrap: MemoryError.
- Failure duration: approximately 48 ms.
- Free heap at failure: 94848 bytes.
- Failure timestamp: approximately 60.721 s.
- No successful pointer connection or send.

GH23A is reproducible without any Roku or
Denon command activity.

This is a substantially reduced full-application
reproduction workload.

### 28.6 G2D — Reduce initial idle duration

Preserve the G2C operation sequence.

Change only the initial selection delay:

    G2C: 50010 ms
    G2D:  2000 ms

Preserve the 90-second observation window.

Run 1:

- GPIO transitions: 18/18.
- Accepted dispatches: 1/1.
- Roku activity: zero.
- SSAP commands: one successful.
- Pointer commands: six successful.
- Pointer connections: one new, five reuses.
- Picture Cycle: PASS.
- Native failure counts: zero.
- Picture Cycle completion: approximately 16.865 s.
- Both LG connections active at test completion.
- Successful WebSocket ping/pong activity.

This is the first successful Picture Cycle
in the G1D/G2 full-application isolation series.

### 28.7 Same-revision confirmation

Repeat G2C and G2D using the same driver
revision and fresh REPL interpreter.

Observed sequence:

    G2D run 1: PASS
    G2C run 2: GH23A
    G2D run 2: PASS

G2C run 2 and G2D run 2 reported identical
initial heap measurements:

    Initial free heap: 385872
    Before main:       151632
    Main baseline:     137408

| Measurement | G2C run 2 | G2D run 2 |
| --- | ---: | ---: |
| Initial selection delay | 50010 ms | 2000 ms |
| GPIO transitions | 18/18 | 18/18 |
| Accepted dispatches | 1/1 | 1/1 |
| Roku requests | 0 | 0 |
| SSAP commands successful | 1 | 1 |
| Pointer commands successful | 0 | 6 |
| Maximum main-loop duration | 459.107 ms | 1935.425 ms |
| Picture Cycle | FAIL | PASS |

G2C run 2:

- Pointer TLS wrap MemoryError.
- Failure duration: approximately 48 ms.
- Free heap at failure: 94688 bytes.
- RSSI: approximately -34 dBm.
- Failure timestamp: approximately 60.718 s.
- No successful pointer connection or send.

G2D run 2:

- Picture Cycle completion: approximately 16.794 s.
- One new pointer connection and five reuses.
- Both encrypted connections remain active.
- Four successful ping/pong exchanges.
- Native failure counts: zero.

The G2C failure timestamps differed by
approximately 3 ms between the two runs.

The G2D results demonstrate successful early
connection establishment and continued connection
viability during the observation window.

They do not demonstrate successful establishment
of another pair of connections after extended idle.

### 28.8 Cumulative experimental results

| Scenario | Runs | Classic stall | GH23A | PASS |
| --- | ---: | ---: | ---: | ---: |
| G1D | 9 | 4 | 5 | 0 |
| G2A | 2 | 0 | 2 | 0 |
| G2B | 1 | 0 | 1 | 0 |
| G2C | 2 | 0 | 2 | 0 |
| G2D | 2 | 0 | 0 | 2 |
| Total | 16 | 4 | 10 | 2 |

The reduced G2C workload is the preferred
GH23A reference for the next experimental series.

G1D remains the reference for reproduction
of both outstanding failure signatures.

G2D provides the corresponding successful
short-idle control.

Preserve all three workloads.

### 28.9 Interpretation and limitations

The following are not necessary conditions
for GH23A reproduction:

- Roku commands.
- Persistent Roku connection reuse.
- Denon commands.
- Room transitions.
- Exploratory Custom Action encoder activity.
- Physical GPIO hardware activity.
- Physical I2C bus activity.

Production physical-control processing and
OLED rendering remain active.

Initial idle duration, or accumulated application
execution during that interval, is associated
with the observed failure condition.

Identical initial Python heap availability
does not establish identical heap fragmentation,
native allocator availability or execution
context at TLS establishment.

Successful early communication may be protective,
but this remains an untested hypothesis.

Successful SSAP establishment alone does not
prevent the subsequent pointer TLS wrap failure.

No common cause has been established for
GH23A and the classic TCP stall.

### 28.10 TLS lifecycle investigation

Distinguish three separate reuse mechanisms:

1. Persistent encrypted socket reuse.
2. SSL context reuse.
3. Negotiated TLS session resumption.

Clonker uses persistent connections and
SSL context reuse.

Native session-resumption behavior in the
current CircuitPython build remains unverified.

Investigate:

- Native mbed TLS context ownership.
- TLS session caching and session tickets.
- Simultaneous encrypted connection requirements.
- Partial initialization failure cleanup.
- Native versus Python allocation ownership.
- SSL context and socket retirement ordering.
- Resource retention across interpreter reloads.

Potential diagnostic variants include independent
SSL contexts and deliberate SSAP retirement
before pointer establishment.

Evaluate these independently.

Creating another SSL context also changes
allocation requirements and memory layout.

### 28.11 Cooperative execution-boundary hypothesis

The standalone F-series tests exercise production
dispatch, adapter maintenance and networking
modules, but not the complete production scheduler.

The full-application driver introduces production
physical-control processing, OLED rendering,
memory monitoring and other scheduler services.

The TLS wrap call itself is synchronous from
the application's perspective.

However, surrounding TCP establishment,
TLS establishment, WebSocket upgrade and
initial transmission may span separate
cooperative execution intervals.

Intervening application execution could affect:

- Python allocation activity.
- Garbage collection timing.
- Native resource lifetime.
- Python execution-stack context.
- Adapter maintenance interleaving.
- Timing between native networking operations.

A latent CircuitPython defect may be exposed
by a particular combination of these conditions.

This is an experimental hypothesis, not an
established explanation.

Audit actual source-level yield boundaries
before implementing the blocking experiments.

### 28.12 Proposed BL-series experiments

Use G2C as the failing reference workload.

Retain its 50010 ms initial selection delay
and 90-second observation window.

Provisional blocking groups:

| Test | Application-level blocking scope |
| --- | --- |
| BL1 | TCP establishment + TLS establishment |
| BL2 | BL1 + WebSocket upgrade |
| BL3 | BL2 + first WebSocket transmission |
| BL4 | Complete SSAP-to-pointer establishment |

Exact definitions remain subject to source audit.

The intent is to prevent intervening application
scheduler activity across selected operation
boundaries.

Do not confuse application-level blocking with
changing native socket blocking mode.

Preserve the existing native socket mode for
the initial BL experiments where practical.

CircuitPython internal background processing
may continue during application-level blocking.

Prefer a narrowly scoped diagnostic toggle
with current production behavior as default.

Preserve bounded deadlines, error classification,
resource ownership and failure fingerprinting.

Do not introduce unrelated changes to recovery,
retry, throttling or connection-retention policy.

### 28.13 BL qualification criteria

For every experimental run record:

- Driver and transport revision.
- Starting condition and uptime.
- Initial and pre-TLS heap measurements.
- SSL context creation and reuse.
- TCP and TLS establishment timing.
- WebSocket upgrade timing.
- First transmission timing.
- Native failure fingerprints.
- Physical polling gaps.
- Queue latency.
- Maximum main-loop duration.
- Picture Cycle completion.
- Connection state after completion.

Retest unchanged G2C as a positive failure
control and G2D as a successful control.

Repeat promising variants under REPL reload
and physical power-cycle conditions.

A single successful run is insufficient to
qualify a production workaround.

Disappearance of GH23A alone does not establish
elimination of the classic TCP stall.

If a blocking variant succeeds, progressively
narrow the blocking scope and identify the
specific contributing execution boundary.

### 28.14 Deferred G2E experiment

Perform an early successful Picture Cycle,
retain an extended idle interval, then
execute a second Picture Cycle.

Subsequent variants may explicitly retire
the established encrypted connections
before the second cycle.

Distinguish:

- Protection from earlier successful communication.
- Protection from retained connection state.
- Avoidance of subsequent TLS establishment.
- Effects of accumulated application execution.

G2E remains planned but is temporarily
secondary to the BL investigation.

### 28.15 Long-term architectural objective

If synchronous establishment proves beneficial,
evaluate a hybrid architecture:

- Synchronous connection establishment.
- Cooperative runtime communication.
- Persistent connection retention.

Measure the responsiveness cost rather than
assuming it is acceptable.

After root-cause isolation, requalify the
existing defensive networking settings,
including blocking/nonblocking modes,
throttling, readiness checks, explicit GC,
connection retention and recovery policies.

Retain independently qualified architectural
improvements.

Prefer the simplest stable networking
implementation with the best measured
application responsiveness.

No BL experiment has yet been implemented
or executed.

No production behavior changes are authorized
by this documentation checkpoint.

**Preserve the controls. Isolate the boundary.**

---

## 29. Module initialization sensitivity — MI-series

**Chapter:** 26
**Date:** December 16, 2026
**Platform:** Pico 2 W / CircuitPython 11.0.0 alpha
**Laboratory:** clonker-dev
**Status:** Reproducible initialization-sensitive GH23A

### 29.1 Objective

Investigate the unexpected influence of Python
module initialization on native TLS establishment.

The investigation originated with the proposed
BL-series cooperative execution-boundary experiments
described in Section 28.

The first BL experiment exposed an additional
experimental variable that required isolation
before further blocking experiments could proceed.

### 29.2 BL1 experimental confound

A diagnostic BL1_SYNC_TCP toggle was introduced
in clonker/net/websocket.py.

The experimental workload remained G2C:

- Full production application scheduler.
- Virtual GPIO and I2C.
- Extended initial idle interval.
- Four final Custom Action encoder detents.
- One Picture Cycle dispatch.
- No Roku or Denon commands.
- No room transitions.
- Ninety-second observation window.

The REPL invocation explicitly imported websocket
before importing the Full Application Driver.

Example disabled-BL1 invocation:

    from clonker.net import websocket
    websocket.BL1_SYNC_TCP = False
    from tests.system import test_app_driver as fad
    fad.run("G2C", seconds=90)

Successful Picture Cycles occurred with the
diagnostic toggle both enabled and disabled.

This prevented attribution of the successful
results specifically to synchronous TCP
establishment.

The explicit early module import was itself
an experimental intervention.

### 29.3 Physical power-cycle observations

An early-websocket-import test with BL1 disabled
reproduced GH23A following a physical power cycle.

Recorded measurements:

- Run reason: STARTUP.
- Uptime at invocation: 82.102 seconds.
- Initial free heap: 308976 bytes.
- Heap before main: 151392 bytes.
- Application baseline free heap: 137168 bytes.
- Native failure: pointer tls_wrap MemoryError.
- Native failure duration: 49 ms.
- Free heap at failure: 94490 bytes.
- Raw poll flags: 4.
- Remaining setup deadline: 9813 ms.
- GPIO transitions: 18 of 18.
- Successful SSAP transmission.
- Failed first pointer DOWN command.

A subsequent early-websocket-import test with
BL1 disabled passed following a REPL reload.

Another physical power-cycle test also passed.

Recorded measurements for the successful
physical power-cycle test:

- Run reason: STARTUP.
- Uptime at invocation: 73.587 seconds.
- Initial free heap: 308976 bytes.
- Heap before main: 151392 bytes.
- Application baseline free heap: 137168 bytes.
- GPIO transitions: 18 of 18.
- Native failure counts: zero.
- Pointer connections opened: one.
- Pointer connection reuses: five.
- Successful pointer transmissions: six.
- Maximum application polling gap: 1130.188 ms.
- Picture Cycle completed: approximately 63.799 s.

Identical initial, pre-main and application
baseline free-heap measurements accompanied
opposite experimental outcomes.

Early websocket import is therefore not
sufficient to guarantee successful operation.

Physical power cycling is not sufficient to
guarantee either success or failure.

### 29.4 Historical context

Earlier production investigations included an
observation that recopying tcp.py sometimes
appeared to restore normal operation.

That observation was not a controlled experiment.

Potential contributing effects included:

- Filesystem modification.
- Automatic interpreter reload.
- Module reinitialization.
- Changed Python allocation order.
- Changed garbage collection timing.
- Native resource cleanup or reinitialization.

The BL1 confound renewed interest in this
historical observation.

The original standalone adapter-isolation tests
also generally demonstrated substantially better
transport reliability than the full application.

In this context, standalone refers to the
pre-FAD adapter-isolation laboratory, not the
G-series Full Application Driver.

The original standalone tests used production
transport and adapter modules without the complete
production application execution environment.

### 29.5 MI1 — Early TCP module import

MI1 reduces the explicit early-import intervention
to the TCP module.

No TCP connection is deliberately established
by the REPL test command before the Full
Application Driver begins.

MI1 invocation:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Normal G2C control invocation:

    from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Use a fresh interpreter for every invocation.

Dismiss the Den LG settings menus before each
test to preserve the expected Picture Cycle
navigation starting point.

Retain identical firmware source, configuration,
diagnostic settings and workload parameters.

The intentional experimental difference is
the explicit early TCP module import.

This changes initialization order and may
change allocation placement, dependency loading,
garbage collection and execution timing.

It is not an isolated test of any one of those
underlying mechanisms.

### 29.6 Controlled experimental sequence

| Run | Early TCP import | Result |
| --- | --- | --- |
| MI1 #1 | Yes | PASS |
| MI1 #2 | Yes | PASS |
| G2C control #1 | No | GH23A |
| MI1 #3 | Yes | PASS |
| G2C control #2 | No | GH23A |

All five runs produced their predicted outcomes.

All five used REPL reload.

No intervening physical power cycles or source
modifications occurred during this sequence.

The experiment demonstrated:

- Repeated success with early TCP import.
- Repeated failure without early TCP import.
- Successful-to-failing outcome reversal.
- Failing-to-successful outcome reversal.
- A second successful-to-failing outcome reversal.

The outcome was reproducibly associated with
the selected initialization sequence.

### 29.7 MI1 successful-run measurements

| Measurement | MI1 #1 | MI1 #2 | MI1 #3 |
| --- | --- | --- | --- |
| Uptime at invocation, s | 789.904 | 1005.356 | 1492.941 |
| Initial free heap, bytes | 380928 | 380928 | 380928 |
| Heap before main, bytes | 151408 | 151424 | 151424 |
| Application baseline, bytes | 137200 | 137200 | 137200 |
| Physical polls | 30042 | 30025 | 30046 |
| Maximum loop gap, ms | 1207.337 | 1211.914 | 1200.409 |
| Heap after main, bytes | 110320 | 70832 | 119344 |
| GPIO transitions | 18/18 | 18/18 | 18/18 |
| Native failures | 0 | 0 | 0 |
| Picture Cycle | PASS | PASS | PASS |

All three runs successfully transmitted the
SSAP Quick Settings command and all six
subsequent pointer commands.

Each run established one pointer connection
and reused it five times.

Both SSAP and pointer connections remained
active at the pre-retirement checkpoint.

No Roku or Denon command activity occurred.

The differences in post-main free heap are
observations, not evidence of a memory leak.

Garbage collection timing and temporary
allocation state were not controlled at
that measurement point.

### 29.8 MI1 successful-run timing

| Event, seconds | MI1 #1 | MI1 #2 | MI1 #3 |
| --- | --- | --- | --- |
| Picture Cycle requested | 58.995 | 59.000 | 59.002 |
| SSAP transmitted | 59.679 | 59.691 | 59.692 |
| First pointer execution | 60.435 | 60.442 | 60.448 |
| First pointer transmitted | 61.832 | 61.883 | 61.834 |
| Picture Cycle complete | 63.904 | 63.954 | 63.908 |

The successful runs exhibit closely comparable
application and connection-establishment timing.

The first pointer command includes connection
establishment overhead.

Subsequent pointer transmissions reuse the
established encrypted WebSocket connection.

Maximum native pointer TCP send durations
remained below one millisecond in these runs.

No classic ten-second native TCP send stall
was observed.

### 29.9 Normal G2C failure controls

| Measurement | Control #1 | Control #2 |
| --- | --- | --- |
| Uptime at invocation, s | 1207.156 | 1769.144 |
| Initial free heap, bytes | 385808 | 385808 |
| Heap before main, bytes | 151584 | 151584 |
| Application baseline, bytes | 137360 | 137360 |
| Physical polls | 31594 | 31613 |
| Maximum loop gap, ms | 461.212 | 461.639 |
| Heap after main, bytes | 75088 | 43184 |
| GPIO transitions | 18/18 | 18/18 |
| Native failure duration, ms | 48 | 49 |
| Free heap at failure, bytes | 94704 | 94672 |
| Remaining deadline, ms | 9815 | 9817 |
| Native exception | MemoryError | MemoryError |
| Native failure stage | tls_wrap | tls_wrap |
| Raw poll flags | 4 | 4 |
| Failed pointer command | DOWN | DOWN |
| Picture Cycle | FAIL | FAIL |

Both controls successfully transmitted the
SSAP Quick Settings command.

Both failed during establishment of the
pointer WSS connection, before transmitting
the first pointer command.

No pointer connection was successfully opened.

The native failure was not a Clonker-generated
deadline exception.

The native failure was not the classic
ten-second TCP send stall.

Both failures reproduce the GH23A fingerprint.

### 29.10 Failure-control timing

| Event, seconds | Control #1 | Control #2 |
| --- | --- | --- |
| Picture Cycle requested | 59.140 | 59.106 |
| SSAP transmitted | 59.895 | 59.795 |
| First pointer execution | 60.647 | 60.548 |
| Native failure | 60.839 | 60.741 |
| Queue failure | 60.886 | 60.787 |

The two failure controls exhibit closely
comparable timing, free-heap measurements
and native failure fingerprints.

The native TLS failure occurred with substantial
remaining setup deadline.

Increasing the setup deadline is not supported
as a corrective action for these failures.

### 29.11 Total free heap comparison

The successful MI1 runs reported an application
baseline of 137200 free bytes.

The failing normal G2C controls reported
137360 free bytes.

The failing controls therefore began with
160 bytes more free Python heap than the
successful MI1 runs.

This observation weakens a simple explanation
based solely on total available Python heap.

It does not exclude:

- Contiguous allocation failure.
- Different allocation topology.
- Different native allocation requirements.
- Different allocation domains.
- Garbage collection timing.
- Native resource initialization differences.
- Execution-stack differences.

The largest available contiguous allocation
was not measured.

Native TLS allocator capacity was not measured.

### 29.12 Relationship to the timing investigation

Section 28 demonstrated an association between
extended initial idle execution and GH23A.

MI1 demonstrates that the extended initial
idle interval can be retained while changing
the experimental outcome.

The extended initial idle interval is therefore
not sufficient by itself to produce GH23A.

Successful early network communication is not
required for the observed MI1 successes.

The explicit early TCP import is sufficient
to alter the outcome under the tested conditions,
without intentionally establishing an early
network connection.

This strengthens the hypothesis that initialization
context or accumulated application allocation
activity influences the failure.

It does not establish the precise mechanism.

### 29.13 Relationship to the classic Gremlin

The controlled MI1 experiment reproduced and
avoided GH23A.

It did not reproduce the classic ten-second
native TCP send stall.

Consequently, MI1 has not yet demonstrated
prevention of the classic Gremlin.

The possibility that both failure signatures
share an underlying allocation or initialization
mechanism remains open.

Retain separate failure classifications.

Future MI-series qualification must include
the frozen G1D mixed workload and eventual
production-derived stress workloads.

### 29.14 Interpretation of persistent failure state

The controlled sequence demonstrates that a
failed G2C run can be followed by a successful
MI1 run without a physical power cycle.

A successful MI1 run can likewise be followed
by another GH23A failure.

A persistent hardware or native networking
failure state is therefore not required to
explain these particular outcome reversals.

This does not exclude native state differences
introduced during interpreter reload or
module initialization.

It also does not invalidate earlier production
observations in which recovery required a
physical power cycle.

Those observations may involve different
failure mechanisms or resource states.

### 29.15 Next investigation — Allocation and initialization

Inspect the actual CircuitPython 11 source
corresponding to the laboratory firmware build.

Identify:

1. Python module import implementation.
2. Module allocation and dependency loading.
3. Garbage collection behavior during imports.
4. Python heap allocation topology.
5. Native TLS context and session allocation.
6. Native TLS allocator implementation.
7. Translation of native allocation failures
   into Python MemoryError.
8. Resource ownership across interpreter reload.

Determine whether the failing TLS allocation
uses the Python-managed heap, a separate native
allocator or multiple allocation domains.

Compare actual import sequences across:

- Original standalone adapter-isolation tests.
- Normal Full Application Driver invocation.
- MI1 Full Application Driver invocation.
- Production application startup.

Determine whether the earlier standalone
environment naturally establishes an initialization
sequence similar to the successful MI1 condition.

Do not infer that relationship without source
inspection or experimental confirmation.

### 29.16 Future MI-series experimental discipline

Preserve MI1 as the smallest currently
demonstrated initialization intervention.

Potential subsequent experiments include:

- Early import of individual TCP dependencies.
- Alternative transport-module import ordering.
- Explicit garbage collection at controlled
  initialization boundaries.
- Controlled allocation perturbations.
- Import-order qualification after physical
  power cycling.
- MI1 qualification with the frozen G1D workload.
- Production startup import-order comparison.

Change one experimental variable at a time.

Avoid broad module preloading or multiple
simultaneous initialization changes.

Such changes could produce a successful result
without identifying the responsible mechanism.

Avoid intrusive diagnostic allocations until
their influence on the reproducer is understood.

Record exact REPL commands, firmware revisions,
reset conditions and failure fingerprints.

### 29.17 BL-series disposition

Suspend further BL-series implementation while
investigating module initialization sensitivity.

Retain the diagnostic BL1 toggle.

Do not adopt synchronous TCP establishment as
production policy based on the existing results.

Any future BL comparison must use identical
explicit import sequences in both experimental
and control conditions.

The original cooperative execution-boundary
hypothesis remains open.

The current evidence does not establish that
returning to the production scheduler between
TCP and TLS establishment causes GH23A.

### 29.18 Experimental checkpoint

Controlled MI1 sequence:

- Three early-TCP-import runs: three PASS.
- Two normal G2C controls: two GH23A.
- Five predicted outcomes in five runs.
- No intervening physical power cycles.
- No intervening source modifications.

This is reproducible evidence of initialization
sensitivity, not a statistical reliability
qualification or established root cause.

The early TCP import remains a diagnostic
intervention.

No production import-order change is authorized.

No production blocking-mode change is authorized.

No automatic recovery policy change is authorized.

Preserve the independently qualified structured
diagnostics, preallocated Dumb Queue and optimized
OLED implementation.

**The Gremlin is sensitive to its initialization environment.**

**Find the mechanism, not merely the favorable arrangement.**

## 30. Chapter 27 — Module Initialization and Allocation Laboratory

December 16, 2026.

### 30.1 Purpose

Extend the Chapter 26 MI1 investigation through
controlled module initialization and ordinary
Python allocation experiments.

Determine whether the favorable MI1 environment
can be disrupted and subsequently restored.

Preserve the deployed laboratory firmware.

No changes to the Full Application Driver,
virtual hardware implementation or production
Clonker modules are required for these experiments.

### 30.2 Laboratory baseline

Hardware: clonker-dev, Raspberry Pi Pico 2 W.

CircuitPython 11.0.0, December 8, 2026 build.

Private settings.toml:

    CIRCUITPY_HEAP_START_SIZE = 196608
    CIRCUITPY_PYSTACK_SIZE = 8192

Diagnostics:

- Flight Recorder capture ON.
- Serial rendering OFF.
- INFO severity.

Use the existing deployed G2C-capable Full
Application Driver revision.

The subsequent documentation-only MI1 update
to the driver is not required for execution.

Preserve the existing BL1 diagnostic toggle
without enabling synchronous TCP establishment.

### 30.3 Common execution procedure

Use PuTTY and a fresh REPL interpreter for
every invocation.

Dismiss any remaining Den LG settings menus
before starting the next run.

Do not perform a physical power cycle between
controlled REPL-reload comparisons.

Retain the original five Den Custom Actions,
with Picture Cycle at zero-based index 4.

All MI-series experiments use:

- G2C scenario.
- 50010 ms initial selection delay.
- Four final Custom Action encoder detents.
- One Den Picture Cycle.
- 90-second observation window.
- No Roku commands.
- No Denon commands.
- No room transitions.
- 18 expected virtual GPIO transitions.

Only the explicit initialization sequence
preceding the FAD import is varied.

### 30.4 Normal G2C control

REPL one-liner:

    from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Controlled comparison results:

- Run 1: GH23A.
- Run 2: GH23A.

Both failures occurred during pointer TLS wrap,
after successful SSAP transmission.

These two controls are the original Chapter 26
MI1 comparison controls.

### 30.5 MI1 — Early TCP import

REPL one-liner:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Results:

- Run 1: PASS.
- Run 2: PASS.
- Run 3: PASS.
- Run 4: PASS.

The first three runs were completed during
Chapter 26. Chapter 27 added run 4.

MI1 is the minimum repeatedly successful
initialization intervention identified by
the current laboratory investigation.

### 30.6 MI2 — Early TCP and TLS imports

REPL one-liner:

    from clonker.net import tcp, tls; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Results:

- Run 1: GH23A.
- Run 2: GH23A.

Both runs successfully transmitted the initial
SSAP command and subsequently failed during
pointer TLS wrap with MemoryError.

Early TLS module initialization reverses
the favorable observed MI1 outcome.

### 30.7 MI3 — Early TCP, TLS and WebSocket imports

REPL one-liner:

    from clonker.net import tcp, tls, websocket; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Results:

- Run 1: Native TCP stall during upgrade_send.
- Run 2: GH23A during tls_wrap.

Run 1 maximum native TCP send:
approximately 9998.26 ms.

Run 2 TLS wrap failure:
49 ms, MemoryError, 94544 bytes free heap.

Both runs reported identical initial,
pre-main and application baseline free heap.

### 30.8 MI4 — Early TCP and select imports

REPL one-liner:

    from clonker.net import tcp; import select; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Results:

- Run 1: PASS.
- Run 2: PASS.

Both runs completed one SSAP transmission
and six pointer transmissions.

One pointer connection was established
and reused five times.

No native transport failures occurred.

MI4 provides the successful reference
environment for MI5 and MI6.

### 30.9 MI5 — Retained Python allocation

REPL one-liner:

    from clonker.net import tcp; import select; mi_pad = bytearray(3520); from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

The mi_pad reference must remain live
throughout the entire FAD invocation.

Results:

- Run 1: Native TCP stall during upgrade_send.
- Run 2: Native TCP stall during upgrade_send.

Both runs recorded a maximum native TCP
send duration of 9997.804 ms.

Run 1 final exception: ETIMEDOUT (116).

Run 2 final exception:

    OSError(-9984, 'MBEDTLS_ERR_X509_CERT_VERIFY_FAILED')

The native send stall and final exception
must be recorded independently.

The second failure must not be classified
as an identical ETIMEDOUT exception.

The retained bytearray does not deliberately
perform any network operation.

### 30.10 MI6 — Allocation release and GC

REPL one-liner:

    from clonker.net import tcp; import select; mi_pad = bytearray(3520); del mi_pad; import gc; gc.collect(); from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Allocate the same bytearray used by MI5,
delete its reference and explicitly perform
garbage collection before importing FAD.

Result:

- Run 1: PASS.

Observed:

- One successful SSAP transmission.
- Six successful pointer transmissions.
- One pointer connection establishment.
- Five pointer connection reuses.
- Zero native transport failures.
- 18 of 18 virtual GPIO transitions.

MI6 has one successful observation.

The explicit GC operation is an additional
experimental variable.

Do not attribute the successful outcome
exclusively to allocation reclamation.

### 30.11 Allocation comparison

All measurements are bytes of free Python heap.

| Scenario | Initial | Before main | Main baseline |
| --- | ---: | ---: | ---: |
| MI4 run 1 | 380864 | 151392 | 137168 |
| MI4 run 2 | 380864 | 151392 | 137168 |
| MI5 run 1 | 377392 | 147872 | 133648 |
| MI5 run 2 | 377392 | 147872 | 133648 |
| MI6 run 1 | 380832 | 151248 | 136896 |

MI5 application baseline reduction relative
to MI4: exactly 3520 bytes.

MI6 application baseline reduction relative
to MI4: 272 bytes.

These measurements do not establish the
largest available contiguous allocation,
heap fragmentation or native allocator capacity.

### 30.12 Cumulative MI-series results

| Scenario | PASS | GH23A | TCP stall |
| --- | ---: | ---: | ---: |
| Normal G2C controls | 0 | 2 | 0 |
| MI1 | 4 | 0 | 0 |
| MI2 | 0 | 2 | 0 |
| MI3 | 0 | 1 | 1 |
| MI4 | 2 | 0 | 0 |
| MI5 | 0 | 0 | 2 |
| MI6 | 1 | 0 | 0 |
| Total | 7 | 5 | 3 |

15 controlled runs.
Seven successes.
Eight failures.

These totals include the original Chapter 26
MI1 comparison.

They exclude earlier standalone and G-series
experiments outside that controlled comparison.

### 30.13 Result classification

PASS requires successful completion of
the complete Picture Cycle action sequence
with no observed native transport failure.

GH23A requires the established pointer
WSS tls_wrap MemoryError fingerprint.

Classic TCP stall classification requires
the characteristic approximately ten-second
native TCP send stall.

Record the final exception separately.

Do not classify a Clonker-generated deadline
exception as a native TCP send exception.

Retain the distinction between GH23A and
the classic Gremlin.

No common underlying mechanism is established.

### 30.14 Laboratory disposition

Suspend further MI-series allocation experiments.

Preserve all existing reference scenarios,
including:

- Original standalone adapter-isolation tests.
- G1D mixed-workload reproduction.
- G2C extended-idle reproduction.
- G2D short-idle comparison.
- MI1 through MI6 initialization comparisons.

Do not modify the deployed laboratory firmware
to incorporate the production initialization
candidate.

MI1 remains the leading candidate for
controlled production qualification.

The Chapter 27 production authorization
supersedes the prohibition on production
import-order changes in Section 29.18.

Production qualification is separate from
laboratory qualification.

Continue source-level investigation into
CircuitPython module loading, allocation,
garbage collection, TLS and native networking.

No additional memory padding, explicit GC,
blocking-mode or recovery-policy modification
is authorized for the initial production
intervention.

Detailed interpretation and production
design disposition are maintained in:

    docs/TCP_GREMLIN_INVESTIGATION.md
    Section 51

    docs/CURRENT_INVESTIGATION.md

**Preserve the reproducible failure environment.**

**Preserve the reproducible success environment.**

**Change one production initialization variable at a time.**

---

**THE CLONKER TRANSPORT FAILURE & RECOVERY LABORATORY™**

*We break things so the Monster doesn't have to.*

**Less sleek. More CLONK.**
