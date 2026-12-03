# The Clonker Transport Failure & Recovery Laboratory™

**Introduced:** Chapter 16 — December 2026  
**Qualified platform:** Raspberry Pi Pico 2 W / CircuitPython 10.3.1  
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

- [Shared HTTP Transport](../clonker/net/http_transport.py)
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

## 15. Related Documentation

- [System Architecture](../../docs/ARCHITECTURE.md)
- [Firmware, Network & Clock](../../docs/FIRMWARE_NETWORK.md)
- [Device Adapter Design](../../docs/DEVICE_ADAPTER_DESIGN.md)
- [Development History](../../docs/DEVELOPMENT_HISTORY.md)
- [Shared WebSocket Transport](../clonker/net/websocket.py)

---

**THE CLONKER TRANSPORT FAILURE & RECOVERY LABORATORY™**

*We break things so the Monster doesn't have to.*

**Less sleek. More CLONK.**
