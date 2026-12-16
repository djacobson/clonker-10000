# THE CLONKER 10000
## Development, Deployment & Testing

**Updated:** December 15, 2026  
**Platform:** Raspberry Pi Pico 2 W (RP2350) / CircuitPython 11.0.0  
**Baseline:** Chapter 26 — Preallocated Dumb Queue and optimized OLED deployed; automated G1D reproduction of GH23A and classic TCP Gremlin established  
**Configuration:** Clonker Config v5  
**Repository:** https://github.com/djacobson/clonker-10000

> Built with modern software, vintage mechanical ambitions, and a development process carefully designed to minimize contact with an aging Windows laptop.

---

## 1. Purpose and Rules of Evidence

This is the practical working guide for editing,
deploying, operating, testing, and debugging
Clonker firmware.

It is not the configuration schema, complete
network specification, architectural reference,
or chronological engineering history.

Those responsibilities belong in:

- [Architecture](ARCHITECTURE.md)
- [Configuration](CONFIGURATION.md)
- [Firmware, Network & Clock](FIRMWARE_NETWORK.md)
- [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md)
- [Development History](DEVELOPMENT_HISTORY.md)
- [Diagnostic Architecture](DIAGNOSTIC_ARCHITECTURE.md)
- [Current Investigation](CURRENT_INVESTIGATION.md)

### 1.1 Rules of evidence

The following represent different levels of
engineering evidence:

- A proposed source modification.
- A committed and pushed modification.
- A verified GitHub source file.
- A file copied to CIRCUITPY.
- A verified deployed file.
- An imported runtime module.
- An admitted application command.
- A completed transport operation.
- An equipment acknowledgement.
- A visible equipment response.

Do not treat one as automatic proof of another.

A successful Git push does not establish
successful hardware deployment.

A successful network transmission does not
necessarily establish equipment behavior.

A successful focused regression does not
establish exhaustive operational reliability.

Prefer one meaningful change and one clear
test at a time.

**Inspect. Measure. Understand. Optimize. Qualify.**

Verify the deployment before interpreting
experimental results.

---

## 2. Source of Truth and Development Workflow

```text
 iPad / Working Copy
 Edit, review, commit, push
             |
             v
 GitHub
 Authoritative maintained source
             |
             v
 Windows / GitHub Desktop
 Fetch and pull
             |
             v
 Pico in SERVICE (USB)
 Deploy selected changed files
             |
             v
 Verify deployed files and paths
             |
             v
 Pico in DEVICE
 Restart and verify runtime settings
             |
             v
 Exercise actual hardware
             |
             v
 Capture evidence and update documentation
```

GitHub establishes the maintained source.

The actual Pico filesystem establishes the
deployed source.

The running interpreter establishes the code
and settings currently executing.

These may differ until deployment and
restart have been completed successfully.

### 2.1 Development tools

| Tool | Responsibility |
|---|---|
| iPad / Working Copy | Source editing, commit, push |
| GitHub | Maintained source and documentation |
| Windows / GitHub Desktop | Repository synchronization |
| Windows USB filesystem | Firmware deployment |
| PuTTY | Sustained CircuitPython serial sessions |
| CircuitPython REPL | Runtime inspection and standalone experiments |
| Browser configuration editor | Active configuration management |
| Browser Test Remote | Shared dispatcher command testing |
| Flight Recorder | Captured application and transport diagnostics |

PuTTY is particularly useful for longer serial
sessions and standalone laboratory experiments.

The CircuitPython browser console may become
unresponsive during extended sessions.

### 2.2 Editing discipline

- Inspect the current repository before editing.
- Do not assume previously discussed source remains current.
- Use precise line-numbered edits for small modifications.
- Apply multiple line-numbered edits from bottom to top.
- Use full-file replacement when it is clearer or safer.
- Preserve unrelated working behavior.
- Verify each meaningful push against GitHub.
- Distinguish a coordinated multi-file implementation from a deployable checkpoint.
- Update the relevant reference documents after qualification.

A documentation-only change does not require
firmware deployment.

### 2.3 Historical implementations

The former ESP32-S3, XML, and Config v4
implementations are historical.

The active firmware uses Clonker Config v5.

The configuration module is:

    clonker/device_config.py

Schema versioning is explicit in the persisted
JSON configuration rather than the Python
module filename.

---

## 3. Active Firmware Map

### 3.1 Application and configuration

| Repository path | Responsibility |
|---|---|
| `firmware/boot.py` | GP17 filesystem ownership at boot |
| `firmware/code.py` | Application entry point |
| `firmware/clonker/main.py` | Initialization, modes, cooperative scheduler |
| `firmware/clonker/device_config.py` | Config v5 validation, persistence, activation, recovery |
| `firmware/clonker/actions.py` | Dumb Queue, continuation, dispatch, sequencing, cancellation |

### 3.2 Device adapters

| Repository path | Responsibility |
|---|---|
| `firmware/clonker/devices/device_types.py` | Central device-type registry |
| `firmware/clonker/devices/device_adapters.py` | Adapter selection, execution and lifecycle coordination |
| `firmware/clonker/devices/denon.py` | Persistent TCP receiver commands and adaptive pacing |
| `firmware/clonker/devices/roku.py` | ECP commands, persistent HTTP, holds and volume policies |
| `firmware/clonker/devices/lg_webos.py` | Authenticated control and pointer sessions, runtime establishment and response tracking |
| `firmware/clonker/devices/lg_webos_pairing.py` | Temporary LG pairing operations and credential handoff |

### 3.3 Shared network infrastructure

| Repository path | Responsibility |
|---|---|
| `firmware/clonker/net/tcp.py` | Cooperative TCP establishment, optional native socket instrumentation, transmission throttling and optional blocking transmission |
| `firmware/clonker/net/tls.py` | Incremental encrypted I/O with optional interval-based readiness and blocking write policy |
| `firmware/clonker/net/websocket.py` | WS/WSS establishment, framing, maintenance and optional TLS write timeout propagation |
| `firmware/clonker/net/http_transport.py` | Cooperative outbound HTTP and synchronous compatibility |
| `firmware/clonker/net/wake_on_lan.py` | Temporary UDP magic packet transmission |
| `firmware/clonker/net/web.py` | CONFIG-only inbound management HTTP |
| `firmware/clonker/net/web_diag.py` | Management connection diagnostics |

### 3.4 Physical controls and presentation

| Repository path | Responsibility |
|---|---|
| `firmware/clonker/controls/pins.py` | GPIO assignment source of truth |
| `firmware/clonker/controls/buttons.py` | Debounced momentary controls |
| `firmware/clonker/controls/switches.py` | CONFIG/RUN input and override |
| `firmware/clonker/controls/selectors.py` | Three-position room selection |
| `firmware/clonker/controls/encoders.py` | Reusable quadrature decoder |
| `firmware/clonker/controls/physical.py` | Physical coordination and action mapping |
| `firmware/clonker/display/oled.py` | OLED initialization and display updates |
| `firmware/clonker/www/index.html` | Browser configuration editor |
| `firmware/clonker/www/remote.html` | Browser Test Remote |

### 3.5 System services and diagnostics

| Repository path | Responsibility |
|---|---|
| `firmware/clonker/system/clock.py` | Clock reference |
| `firmware/clonker/system/logger.py` | Serial diagnostics |
| `firmware/clonker/system/perf.py` | Named performance measurements |
| `firmware/clonker/system/flight_recorder.py` | Diagnostic snapshots |
| `firmware/clonker/system/sleep_manager.py` | Software sleep and wake policy |
| `firmware/tests/` | Standalone experiments and regression utilities |

Preserve package directories and applicable
`__init__.py` files.

Remove obsolete duplicate modules only after
confirming that they are no longer required.

---

## 4. Private Settings and Development LAN

Wi-Fi credentials belong in private
`settings.toml`.

LG client keys belong in the private active
device configuration.

Do not commit actual credentials or
equipment-specific MAC addresses.

### 4.1 Development endpoints

These are installation-specific development
addresses, not universal firmware defaults.

The replacement Pico uses 192.168.50.42.
The original Pico reservation at 192.168.50.12
remains available for rollback.

| Endpoint | Development address |
|---|---|
| Clonker CONFIG UI | `http://192.168.50.42:9090/` |
| Browser Test Remote | `http://192.168.50.42:9090/remote.html` |
| Den AVR-X3700H HTTP | `192.168.50.44:8080` |
| Den Roku ECP | `192.168.50.43:8060` |
| Sunroom AVR-X1800H HTTP | `192.168.50.40:8080` |
| Sunroom Roku ECP | `192.168.50.28:8060` |
| Sunroom LG G1 webOS (WS) | `192.168.50.20:3000` |
| Den LG C6H webOS (WSS) | `192.168.50.52:3001` |

The specialized Denon adapter uses native TCP
port 23 on the configured receiver host for
recognized volume, mute, Quick Select and
sound mode commands.

The configured Denon HTTP endpoint remains
applicable to unrecognized compatible HTTP
commands.

Existing HTTP configuration representations
remain unchanged.

The two LG televisions demonstrate different
WebSocket transport requirements.

The Sunroom G1 uses ordinary WS.

The Den C6H uses secure WSS.

### 4.2 CircuitPython Web Workflow

The development installation has historically
suppressed normal CircuitPython Web Workflow
access using:

```toml
CIRCUITPY_WEB_API_PORT = 0
```

This follows earlier observed interference.
The precise underlying cause was not established.

The CP 11.0.0 source audit found no explicit
port-zero disable check in the Web Workflow
listener initialization path.

Complete suppression of native listener
allocation using port 0 remains unverified.

Omitting CIRCUITPY_WEB_API_PASSWORD explicitly
prevents HTTP Web Workflow startup while
allowing native Wi-Fi association.

The example settings.toml now comments out
the Web Workflow password. Production deployment
and resource effects remain to be qualified.

See [CircuitPython Platform Tuning](CIRCUITPYTHON_PLATFORM_TUNING.md).

Clonker's own CONFIG management server uses
port 9090.

It has no application-level authentication.

Use it only on a trusted LAN.

Do not expose it through public port forwarding.

### 4.3 CircuitPython initial heap configuration

Retain the validated private deployment setting:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
```

This specifies an initial Python GC heap
size of 192 KiB.

It is not a maximum heap size.

Controlled Chapter 14 cold-start experiments
demonstrated that the setting suppressed
a reproducible WSS connection failure.

Removing it reproduced the failure.
Restoring it restored successful operation.

The precise native allocation mechanism
remains unconfirmed.

Later intermittent WSS failures have occurred
even with the accepted setting.

Do not interpret the setting as a universal
solution to native networking failures.

Preserve it through routine firmware updates.

The setting is included in:

    firmware/settings.example.toml

Changes to heap configuration require complete
power-cycle qualification.

Successful Ctrl+C or Ctrl+D experiments alone
do not establish equivalent cold-start behavior.

### 4.4 CircuitPython execution stack configuration

Retain the validated private deployment setting:

    CIRCUITPY_PYSTACK_SIZE = 8192

This specifies an 8 KiB Python execution stack.
The CircuitPython 11.0.0 source default is 2048 bytes.

PYSTACK is separate from the initial GC heap
and native C stack.

The GH-22C laboratory demonstrated a controlled
FAIL/PASS/FAIL reversal using PYSTACK capacities
of 2048, 4096 and 2048 bytes respectively.

The enlarged production setting mitigates that
execution-context-sensitive failure.

It does not resolve the original TCP Gremlin.

Preserve both the initial GC heap and PYSTACK
settings through routine firmware updates.

Use complete power cycles when qualifying
changes to either allocation.

See [CircuitPython Platform Tuning](CIRCUITPYTHON_PLATFORM_TUNING.md)
for confirmed settings.toml controls and other
platform configuration parameters.

### 4.5 Dedicated development hardware

The dedicated clonker-dev Pico 2 W runs
CircuitPython 11.0.0 and is available for
disruptive laboratory experiments.

Keep its private settings, active configuration
and experimental firmware state distinguishable
from the production Clonker.

Do not assume that a successful development-board
experiment constitutes production qualification.

---

## 5. Two Independent Mode Switches

| Switch | OFF / open / HIGH | ON / grounded / LOW | Change timing |
|---|---|---|---|
| GP17 | SERVICE: USB host owns writes | DEVICE: Pico owns writes | Cold boot only |
| GP18 | RUN: management listener disabled | CONFIG: management listener enabled | Live |

### 5.1 Normal operating combinations

| Combination | Intended use |
|---|---|
| DEVICE + RUN | Standalone physical remote |
| DEVICE + CONFIG | Browser configuration and persistent saves |
| SERVICE + RUN | USB deployment and development |
| SERVICE + CONFIG | Browser inspection and Test Remote, without persistent saves |

The shared action engine operates in both
RUN and CONFIG modes.

SERVICE + CONFIG permits browser inspection
and command testing.

Persistent configuration saves are rejected
while the USB host owns filesystem writes.

### 5.2 Boot diagnostics

```text
CLONKER BOOT: SERVICE (USB) mode (switch OFF)

CLONKER BOOT: DEVICE mode (switch ON)
```

Disconnect power completely before changing GP17.

GP17 is evaluated during cold boot.

Ctrl+D performs a CircuitPython soft reload.
It does not substitute for cold boot when
changing filesystem ownership.

GP18 may be changed during normal application
execution.

The physical equipment Power Toggle and room
selector remain independent of both switches.

See [Operating Modes](OPERATING_MODES.md).

---

## 6. Standard Firmware Deployment

### 6.1 Deployment procedure

1. Edit and review the intended source changes.
2. Commit and push to GitHub.
3. Verify the maintained repository version.
4. Fetch and pull the intended commit on Windows.
5. Preserve private configuration and settings.
6. Disconnect Pico power completely.
7. Set GP17 OFF for SERVICE.
8. Reconnect and verify the SERVICE boot message.
9. Copy the intended changed files, preserving directories.
10. Verify destination filenames and paths.
11. Disconnect power completely.
12. Set GP17 ON for DEVICE.
13. Reconnect and verify the DEVICE boot message.
14. Select RUN or CONFIG as appropriate.
15. Verify startup and intended runtime settings.
16. Perform the affected hardware regression.
17. Capture relevant evidence.
18. Update documentation when appropriate.

Routine deployment should copy only the
intended changed files and required dependencies.

A complete directory replacement is not
normally necessary.

### 6.2 Repository-to-device path mapping

The repository's firmware directory represents
the contents of the CIRCUITPY volume.

| Repository path | Pico destination |
|---|---|
| `firmware/boot.py` | `/boot.py` |
| `firmware/code.py` | `/code.py` |
| `firmware/clonker/main.py` | `/clonker/main.py` |
| `firmware/clonker/actions.py` | `/clonker/actions.py` |
| `firmware/clonker/devices/roku.py` | `/clonker/devices/roku.py` |
| `firmware/clonker/net/http_transport.py` | `/clonker/net/http_transport.py` |
| `firmware/tests/test_example.py` | `/tests/test_example.py` |

Do not copy the containing repository
`firmware/` directory as an additional
directory on CIRCUITPY.

Preserve the paths beneath it.

### 6.3 The Curious Case of main.py

The application entry module is:

    /code.py

It starts:

    clonker.main.main()

The scheduler implementation is:

    /clonker/main.py

There is no root-level `firmware/main.py`
in the maintained repository.

Copying the application scheduler to:

    /main.py

does not replace:

    /clonker/main.py

Chapter 18 experienced an extended investigation
because a changed scheduler file had been copied
to the wrong directory.

Direct Pico inspection correctly reported the
older application module.

The actual deployment mistake was eventually
identified.

The incident did not establish a Windows caching
defect, CircuitPython filesystem synchronization
defect, or maintenance switch ownership defect.

The Lenovo was formally acquitted.

**Verify the destination, not merely the source.**

### 6.4 Preserve runtime assets

The active file:

    /clonker/device_config.json

is a runtime asset, not disposable build output.

It may contain more recent browser changes
than the repository configuration example.

Preserve it before any intentional replacement
of the application directory.

Also preserve:

- Configuration backup files.
- Private `/settings.toml`.
- Relevant Flight Recorder snapshots.
- Other deliberately retained private runtime assets.

Store deployment backups on the development
computer when practical rather than accumulating
unnecessary duplicate directories on CIRCUITPY.

Do not overwrite active private configuration
as part of ordinary firmware deployment.

### 6.5 Deliberate complete directory replacement

When a clean application directory deployment
is genuinely required:

1. Preserve the current configuration and private assets.
2. Back up the existing application directory.
3. Verify the intended repository source.
4. Enter SERVICE mode through a complete power cycle.
5. Replace the application directory with the intended version.
6. Restore the applicable private configuration.
7. Verify package structure and required dependencies.
8. Confirm the deployed integrity of selected source files.
9. Restart in DEVICE mode.
10. Verify runtime settings and actual equipment operation.

This is a recovery or deliberate clean
installation procedure, not a mandatory
routine deployment method.

### 6.6 Runtime verification

Use the CircuitPython REPL to verify important
runtime constants after deploying experimental
changes.

Ctrl+C interrupts the application.

For the current Chapter 18 baseline:

```python
import clonker.main as m
print(m.ACTION_POLL_INTERVAL_NS,
      m.http_transport.HTTP_RETRY_INTERVAL_NS,
      m.http_transport.HTTP_SYNC_RETRY_INTERVAL_NS,
      m.PERF_ENABLED,
      m.PERF_REPORT_ENABLED,
      m.PERF_RESET_ON_REPORT)
```

The expected result is:

```text
2000000 0 2000000 True False False
```

Equivalent PuTTY one-liner:

```python
import clonker.main as m; print(m.ACTION_POLL_INTERVAL_NS, m.http_transport.HTTP_RETRY_INTERVAL_NS, m.http_transport.HTTP_SYNC_RETRY_INTERVAL_NS, m.PERF_ENABLED, m.PERF_REPORT_ENABLED, m.PERF_RESET_ON_REPORT)
```

These expected values describe the current
Chapter 18 engineering checkpoint.

Future intentional timing changes require
correspondingly updated expectations.

A successful import and constant check confirms
the inspected settings, not every deployed
source file.

### 6.7 Deployment integrity checker

Chapter 18 introduced a standalone deployment
integrity utility.

Its purpose is to compare selected deployed
source files against known GitHub file
fingerprints.

The original successful audit covered fifteen
application and boot files.

The utility uses normalized source content
for Git blob fingerprint comparison.

CRLF and LF line endings are normalized
for the reference comparison.

Additional SHA-256 fingerprints assist
mismatch investigation.

The audit is read-only.

It does not intentionally inspect private
configuration or credential files.

The utility is maintained under:

    firmware/tests/test_deployment_integrity.py

Deploy it to:

    /tests/test_deployment_integrity.py

Run from the REPL:

```python
from tests.test_deployment_integrity import run; run()
```

Reference fingerprints are specific to a
known repository source checkpoint.

Refresh the expected fingerprints after
legitimate changes to the audited files.

A mismatch does not automatically establish
a deployment defect.

It may indicate an intentional source revision
not yet reflected in the reference set.

Following the Chapter 18 physical driver
and diagnostic refinements, refreshing the
reference fingerprint set was deliberately
deferred.

The existing reference set describes an
earlier source checkpoint.

Expected mismatches for legitimately revised
files must not be mistaken for deployment
failures.

Refresh the reference set at a later
engineering checkpoint.

Do not describe a selected-file audit as
verification of the entire filesystem.

### 6.8 Exporting active configuration

In CONFIG mode, open:

    http://192.168.50.42:9090/api/config

Substitute the current Clonker address.

This returns the active RAM configuration.

It is not independent proof of the persisted
disk contents.

For a reusable public recipe:

- Remove `filesystem_writable`.
- Remove `revision`.
- Remove `device_types`.
- Preserve stable configuration identifiers.
- Replace LG client keys with `PASTE_OR_PAIR_CLIENT_KEY_HERE`.
- Replace actual Wake-on-LAN MAC addresses with synthetic placeholders such as `02:00:00:00:00:00`.

Retain a private unredacted backup separately.

If the host-mounted configuration and browser
configuration appear different, compare
active API output, save logs, and actual
persisted files.

Do not assume that every discrepancy has
the same cause as a previous incident.

---

## 7. Configuration Regression

Use a reversible configuration edit and
record browser behavior, active configuration,
and cold-start persistence.

### 7.1 Fundamental persistence checks

- Save and refresh in DEVICE + CONFIG.
- Cold power-cycle and verify persistence.
- Restore the original configuration value.
- Verify stale revision rejection using two browser sessions.
- Verify no-change save behavior.
- Verify changed-save activation behavior.
- Verify queue cancellation and toggle-history reset when appropriate.
- Verify SERVICE-mode save rejection.
- Verify that Test Remote remains available for supported read-only testing.

### 7.2 Configuration validation

Exercise applicable:

- Room identifiers.
- Device slots.
- Device types.
- Fundamental actions.
- Custom Action identifiers and ordered steps.
- HTTP methods and paths.
- LG SSAP URIs and payloads.
- LG pointer button values.
- Wake-on-LAN MAC, broadcast and port fields.
- Wait limits.
- Configuration size boundaries.

Malformed data must not replace the active
valid configuration.

Backup rotation and recovery are safeguards.

They do not establish atomicity under every
possible sudden power-loss condition.

See [Configuration](CONFIGURATION.md).

### 7.3 Integrated LG pairing

Integrated LG pairing is operational.

The configuration editor provides the
Assisted Paste Utility for supported LG devices.

The pairing helper uses the applicable WS
or WSS transport.

The user approves the request at the television.

A successful pairing can return a detected
client key to the browser editor.

Pairing does not implicitly save or activate
the resulting configuration.

Manual credential insertion remains supported.

Regression should include:

- Successful pairing and key transfer.
- Television-side rejection.
- Browser cancellation.
- Approval timeout.
- Previously issued credential reuse.
- Invalid or unavailable endpoints.
- Leaving CONFIG during pairing.
- Retirement of abandoned pairing sessions.

Chapter 15 qualified these behaviors on
the tested WS and WSS televisions.

Chapter 21 qualified successful assisted pairing
and changed-save activation on both televisions.
A Den WSS pairing attempt also encountered the
known native stall before a successful retry.
The full negative-case checklist was not rerun.

---

## 8. Action and Network Regression

### 8.1 Browser Test Remote

In CONFIG mode, open:

    /remote.html

Select a room and execute a fundamental
action or configured Custom Action.

For example:

    POST /api/action?room=room-1&action=volume-up

A queued response proves command admission.

It does not establish successful transmission
or actual equipment behavior.

Inspect subsequent serial diagnostics and
the controlled equipment.

The Test Remote uses the same application
dispatcher as physical controls.

### 8.2 Operational transport selection

| Path | Current implementation |
|---|---|
| Generic HTTP | Shared bounded HTTP transaction mechanism |
| Denon recognized commands | Persistent native TCP with cooperative establishment and transparent HTTP command translation |
| Roku ordinary taps | Recognized persistent ECP HTTP commands |
| Roku physical holds | Native ECP keydown and keyup |
| Roku encoder volume | Experimental keypress or fixed/adaptive hold |
| LG SSAP | Authenticated control WS/WSS session |
| LG pointer | Separate authenticated-session-derived pointer connection |
| Wake-on-LAN | Temporary UDP magic packet transmission |

The device adapter router uses explicit
configured device types and applicable
command signatures.

A compatible HTTP path alone does not
authorize a manufacturer-specific adapter.

Denon persistent TCP supports the following recognized commands:

    MVUP
    MVDOWN
    MUON
    MUOFF
    MSQUICK1
    MSQUICK2
    MSQUICK3
    MSMOVIE

The DENON_EXTENDED_TCP switch controls eligibility of the six additional non-volume commands.

Existing HTTP command representations remain valid.

The adapter transparently translates recognized HTTP paths into native TCP commands.

Unrecognized compatible HTTP commands retain generic HTTP execution.

Adaptive transmission pacing between 25 and 50 ms remains exclusive to volume commands.

Other recognized commands use standard 50 ms pacing and reset volume gesture history.

Receive maintenance remains independently configured at 50 ms.

Roku retains a one-second persistent HTTP
connection reuse window.

LG retains separate control and pointer
session responsibilities.

Wake-on-LAN is endpoint-independent
transmission and does not require an LG
client key.

### 8.3 Cooperative execution

Chapter 18 integrates cooperative transport
continuation into the existing application
dispatcher.

An incomplete operation can remain associated
with its initiating queue task.

Independent eligible commands may proceed
during subsequent dispatcher opportunities.

Global completion order need not correspond
to admission order.

Necessary protocol, resource ownership,
Custom Action, hold and toggle dependencies
remain applicable.

The current per-pass device-type blocking
policy is conservative and remains under review.

The application retains one Dumb Queue,
with a capacity of 128 entries.

A Custom Action occupies one queue entry
while progressing through its ordered steps
and cooperative waits.

Transport continuation does not require
another command queue.

Execution failures cancel remaining pending
application work.

Previously transmitted commands are not
automatically replayed or rolled back.

Adapter-specific defensive release cleanup
remains a separate responsibility.

**Cooperative concurrency, not parallelism.**

### 8.4 Regression checklist

Exercise relevant combinations of:

1. Generic HTTP and persistent Roku commands.
2. Slow and rapid physical encoder movement.
3. Denon adaptive transmission pacing.
4. Denon persistent connection reuse.
5. Independent work during incomplete transport establishment.
6. Necessary same-operation ownership restrictions.
7. Custom Action waits and ordered progression.
8. Unreachable endpoints and bounded recovery.
9. Queue-wide cancellation after transport failure.
10. Configuration changes while work is pending.
11. LG cold and warm control sessions.
12. LG pointer navigation and Picture Cycle.
13. LG rejection, response timeout and recovery.
14. Roku physical hold and release behavior.
15. Defensive release after uncertain keydown delivery.
16. Wake-on-LAN from verified network-inaccessible standby.
17. CONFIG/RUN transitions with applicable pending work.
18. Test Remote execution following transport changes.
19. Extended battery-powered mixed-adapter operation.

Record which cases were actually exercised.

Do not report an entire checklist as passed
when only a subset was tested.

### 8.4.1 Chapter 20 WSS policy regression

Applicable firmware files:

- `firmware/clonker/net/tcp.py`
- `firmware/clonker/net/tls.py`
- `firmware/clonker/net/websocket.py`
- `firmware/clonker/devices/lg_webos.py`

When deploying changes involving the optional blocking transmission capability, deploy all applicable shared transport and adapter changes together.

Preserve private settings, active configuration and LG pairing credentials.

Reboot after deployment.

Enable Flight Recorder for focused qualification.

Exercise:

1. Cold Den Picture Cycle.
2. Ten consecutive Picture Cycle operations.
3. Picture Cycle following at least 60 seconds of idle time.
4. Ordinary Roku navigation and Denon volume operation.
5. Three additional Picture Cycle operations.
6. Picture Cycle following at least five minutes of idle time.
7. Extended ordinary operation with established WSS sessions.

Capture a Flight Recorder snapshot after the first abnormality or after successful completion.

Inspect:

- Native TCP transmission durations.
- TLS operation durations.
- Connection establishments and retirements.
- SSAP acknowledgments.
- Pointer transmissions.
- WebSocket PING and PONG counts.
- Physical polling gaps.
- Native failure fingerprints.
- Memory measurements at comparable lifecycle boundaries.

A successful Picture Cycle sequence does not establish background WebSocket maintenance reliability.

FR81 passed the initial L2 functional regression.

FR82 subsequently recorded a characteristic native transmission abnormality consistent with a failed background WebSocket protocol response.

The current blocking write and connection retention policies remain enabled.

### 8.4.2 Chapter 20 D1 Denon regression

Applicable firmware files:

- `firmware/clonker/devices/denon.py`
- `firmware/clonker/devices/device_adapters.py`

Deploy both files together and reboot.

No configuration schema or recipe changes are required.

Enable Flight Recorder for focused qualification.

Den regression:

1. Slow volume encoder movement.
2. Rapid volume encoder movement.
3. Direction reversals.
4. Mute on and mute off.
5. Audio Cycle.
6. Movie Custom Action.
7. Music Custom Action.
8. Vinyl Custom Action.
9. Mixed volume, mute and Custom Action operation.

Sunroom regression:

1. Movie Custom Action.
2. Music Custom Action.
3. Audio Cycle.
4. Roku volume operation.
5. Roku mute operation.

Return to the Den and exercise volume and mute again.

Verify that selecting a different Denon receiver replaces the previous receiver connection when a command requires the new connection.

Room selection alone need not retire an established Denon connection.

Verify that adaptive pacing remains exclusive to volume commands.

Capture a Flight Recorder snapshot even when all functional tests succeed.

FR83 completed the D1 functional regression with:

- 80 successful Denon TCP transmissions.
- 77 connection reuses.
- Three connection establishments.
- Two receiver-change retirements.
- Zero Denon transport failures.
- Zero native failure fingerprints.
- Zero physical dispatch failures.
- An empty final Dumb Queue.

D1 remains enabled.

The permanent DENON_EXTENDED_TCP switch permits comparative volume-only TCP operation while preserving HTTP eligibility for the additional commands.

FR83 did not exercise LG WSS and is not evidence of Gremlin correction.

### 8.5 Timing policy

The current Chapter 18 interim settings are:

| Responsibility | Interval |
|---|---:|
| Physical polling target | 1 ms |
| Management HTTP polling target | 1 ms |
| Action dispatcher interval | 2 ms |
| Main-loop yield | 1 ms |
| Cooperative HTTP retry delay | 0 ms |
| Synchronous HTTP retry delay | 2 ms |
| TCP establishment retry interval | 10 ms |
| HTTP inactivity timeout | 500 ms |
| HTTP total timeout | 1500 ms |
| Roku persistent reuse window | 1000 ms |

These are implementation settings and
scheduling targets, not guaranteed latencies.

Zero additional cooperative HTTP retry delay
does not mean unrestricted busy polling.

The existing scheduler provides the
continuation opportunities.

Synchronous compatibility drivers retain
explicit retry pacing.

Individual native networking calls can still
delay cooperative application servicing.

In particular, incremental TLS execution
does not guarantee bounded native TLS calls.

See [Firmware, Network & Clock](FIRMWARE_NETWORK.md)
for transport-specific implementation details.

---

## 9. Physical-Control Verification

### 9.1 Operational hardware

| Control | Status |
|---|---|
| SERVICE/DEVICE maintenance switch | Operational |
| CONFIG/RUN switch | Operational |
| Equipment Power Toggle | Operational |
| Three-position room selector | Operational |
| Bourns volume encoder | Operational in Den and Sunroom |
| Volume encoder push-to-mute | Integrated |
| Custom Action encoder | Rotation, selection and execution |
| Navigation, Select/OK, Back, Home | Integrated |
| Play/Pause and Skip Back/Forward | Integrated |
| Roku navigation and skip holds | Implemented |
| OLED | Primary physical-control feedback |
| Battery and enclosure | Assembled and operational |
| Software sleep and wake | Implemented; endurance qualification continues |
| Audible CLONK | Experimental audio hardware shelved |

GPIO assignments are maintained in:

    clonker/controls/pins.py

See [Hardware Design](HARDWARE_DESIGN.md).

The configured Room 3 placeholder has
blank command mappings.

Ordinary blank fundamental mappings remain
intentional no-ops.

A captured physical release belongs to
the room where its corresponding press began.

LG pointer commands do not currently
implement native hold behavior.

### 9.2 Physical timing

Rotary encoders generate electrical transitions
that must be observed by the firmware.

The physical driver decodes these transitions.

The physical coordinator converts completed
movements into generic application actions.

The queue cannot reconstruct an electrical
transition that was never observed.

Distinguish:

- Physical polling gaps.
- Physical execution duration.
- Queue waiting.
- Transport completion duration.
- Native equipment response behavior.
- Held-key release timing.

Chapter 8 resolved a repeated configuration
validation overhead problem in physical
dispatch.

Do not assume that every later physical
execution spike is a recurrence of that
specific defect.

Chapter 18 physical driver refinements
eliminated unnecessary timestamp acquisition
and temporary room-selector lists during
normal idle polling.

The existing debounce rules and nanosecond
timing precision remain unchanged.

FR 53 versus FR 55:

| Measurement | Before | After |
|---|---:|---:|
| Average physical execution | 0.906 ms | 0.609 ms |
| Average physical gap | 2.732 ms | 2.413 ms |
| Average loop execution | 1.630 ms | 1.309 ms |
| Effective physical polling | 366 Hz | 414 Hz |

These are observational comparisons, not
strictly controlled benchmarks.

Occasional extended physical polling gaps
remain unresolved.

Experiments established that neither
periodic PERF reporting nor the faster
dispatcher interval is necessary for
these interruptions to occur.

Further instrumentation is deferred.

Retain the qualified physical refinements.

### 9.3 Hardware maintenance observation

During Chapter 18, unexpected CONFIG switch
transitions were associated with the battery
assembly contacting switch terminals.

This is a physical hardware maintenance item.

Insulation and mechanical protection should
address the electrical contact problem.

No compensating software behavior is planned
for the observed hardware fault.

---

## 10. The Clonker Test Kitchen Sink™

Development and experimental test scripts
live in:

    firmware/tests/

They are deployed to:

    /tests/

This directory intentionally sits outside:

    firmware/clonker/

It is our kitchen sink of experiments.

Some scripts exercise Clonker modules.

Others investigate the Pico, CircuitPython,
GPIO, hardware peripherals, networking,
memory behavior, or protocol capabilities
independently of the application.

Some are regression tests.

Some are diagnostic utilities.

Others answered a historical question
and may never need to run again.

**Before inventing another test, look in the kitchen sink.**

### 10.1 Test development discipline

Before creating another standalone test:

1. Inspect the current repository test directory.
2. Read existing relevant scripts.
3. Reuse or extend an existing utility when practical.
4. Check the historical results and assumptions.
5. Verify compatibility with current transport APIs.
6. Define the question the experiment should answer.
7. Define meaningful success and failure criteria.
8. Preserve useful results and qualification boundaries.

Git is the authoritative test inventory.

Do not maintain an exhaustive duplicate
inventory in documentation.

Historical tests may require adaptation
following transport API changes.

Do not assume that every historical test
remains executable against the latest source.

### 10.2 Running standalone tests

Interrupt normal application execution
when the experiment requires exclusive
access to sockets, GPIO, or other resources.

A typical module invocation is:

```python
from tests.test_example import run; run()
```

An older script may instead use:

```python
exec(open("/tests/test_example.py").read())
```

Only run tests that actually exist on
the Pico.

Inspect their invocation contract and
resource requirements first.

Filesystem persistence tests may require
DEVICE-mode write ownership.

Restore normal application operation
after the experiment.

### 10.3 Focused historical regression baseline

The six Chapter 13 regression suites passed
on the physical Pico:

| Suite | Assertions passed |
|---|---:|
| `test_config_validation.py` | 71 |
| `test_config_persistence.py` | 56 |
| `test_typed_adapters.py` | 85 |
| `test_config_activation.py` | 54 |
| `test_typed_queue.py` | 153 |
| `test_typed_physical.py` | 129 |
| Total | 548 |

These are historical qualification results,
not a claim that all six suites have already
been rerun against the Chapter 18 baseline.

Subsequent focused adapter and transport
experiments are documented in the Firmware
Network reference and Development History.

### 10.4 Chapter 18 laboratory qualification

The current interim engineering checkpoint
includes:

| Experiment | Observed result |
|---|---|
| Shared TCP establishment | 12/12 cases |
| Initial TLS comparison | 15/15 WebSocket upgrades |
| Shared TLS lifecycle | 17/17 retirement cases |
| Denon integrated TCP exercise, FR 43 | 150 successful transmissions |
| Individual Roku keypress experiments, FR 47–51 | 487/487 successful HTTP transactions |
| Comparative HTTP throughput | 160/160 measured transactions |
| Final cooperative HTTP policy, FR 51 | 121/121 successful HTTP transactions |
| Fixed Roku hold qualification, FR 52 | 307 accepted dispatches; 154 successful HTTP transactions |
| Roku GET pipelining laboratory | 28/28 complete responses |
| Roku POST pipelining laboratory | 80/80 successful HTTP responses |
| Physical driver qualification, FR 55 | 68 accepted dispatches; 89 successful HTTP transactions |
| Deployment integrity audit | 15/15 selected files |

These experiments covered different source
checkpoints, execution conditions and
qualification objectives.

They do not represent one exhaustive
integrated regression run.

### 10.5 The Great HTTP Speed Test™

The standalone comparative HTTP experiment
isolates warm persistent HTTP processing
from the physical application workload.

The test utility is maintained under:

    firmware/tests/test_http_throughput.py

Deploy it to:

    /tests/test_http_throughput.py

Run from the REPL using its applicable
documented invocation.

The original experiment compared:

- Raw blocking socket execution.
- Shared synchronous execution.
- Cooperative execution with 10 ms retry delay.
- Cooperative execution with 2 ms retry delay.
- Cooperative execution with no additional retry delay.

Alternating volume commands minimized
net changes to listening volume.

Use an appropriate starting volume and
verify the intended test endpoint.

The test operates actual equipment.

The original comparison completed 160
measured transactions successfully.

The fastest cooperative mean transaction
duration was 37.26 ms.

The raw blocking reference was 35.66 ms.

The experiment demonstrated that the
cooperative HTTP transport approached
the observed raw transaction duration
while substantially reducing individual
native blocking intervals.

The benchmark must preserve meaningful
timing comparisons when transport APIs
or retry policies change.

See Chapter 18 in [Development History](DEVELOPMENT_HISTORY.md)
for complete results and limitations.

### 10.6 Test retirement

A historical experiment does not need to
remain part of ordinary runtime deployment.

Preserve valuable source and results in Git.

Do not introduce laboratory-only dependencies
into normal production startup.

The Monster's kitchen sink should remain
useful without becoming another Monster.

### 10.7 Chapter 19 — TCPProxy and TLS readiness qualification

Standalone experiments:

- [E9.1 — Native TCPProxy compatibility](../firmware/tests/e9_lg_tcp_proxy.py)
- [E9.1b — Shared TLS readiness comparison](../firmware/tests/e9b_lg_tls_polling.py)

Qualification platform:

- Raspberry Pi Pico 2 W.
- CircuitPython 10.3.1.
- Native SSL and LG WSS endpoint.
- Shared cooperative TCP infrastructure.

E9.1 completed three native and three proxied
WSS upgrades successfully.

Native SSL send and receive callback interception
was verified. Native SSL readiness polling through
the Python proxy was unsupported.

E9.1b qualified the optional interval-based
readiness mechanism using the shared TLSStream.

| Mode | WSS success | Mean WSS ms | Mean live heap |
|---|---:|---:|---:|
| Native TCP, native polling | 5/5 | 548.53 | 32,806 B |
| Native TCP, interval-based | 5/5 | 535.19 | 32,749 B |
| TCPProxy, interval-based | 5/5 | 548.11 | 33,056 B |

The measured incremental TCPProxy heap overhead
was approximately 307 bytes after garbage collection.

No substantial connection-establishment performance
penalty was observed in this limited sample.

These experiments establish transport compatibility,
not exhaustive production reliability.

#### E9.2 — Persistent dual-connection qualification

Experiment:

- [E9.2 — LG Gremlin Hunter](../firmware/tests/e9c_lg_gremlin_hunter.py)

The shared WebSocket transport was extended
to support optional TCPProxy instrumentation
and interval-based TLS readiness.

Standalone qualification exercised authenticated
LG Control and Pointer WSS connections.

| Measurement | Result |
|---|---:|
| Cold connection cycles | 20/20 |
| Warm operation cycles | 100/100 |
| WebSocket frame transmissions | 712 |
| SSAP responses | 247 |
| Pointer transmissions | 442 |
| WSS connections established | 45 |
| Native TCP stalls | 0 |

Persistent dual-connection compatibility
was established.

The standalone environment did not reproduce
the full integrated application workload.

#### E9.3 — Production TCPProxy instrumentation

Production LG WSS connections were migrated
to TCPProxy instrumentation and interval-based
TLS readiness.

Plain WS operation retained native readiness
polling.

Failure Fingerprinter was extended to preserve
underlying native TCP evidence.

FR67 recorded approximately ten-second native
TCP send stalls in the plain TCP Config Server.

FR68 subsequently captured the corresponding
failure during LG WSS establishment:

| Measurement | Result |
|---|---:|
| Native TCP send calls | 1 |
| Requested bytes | 151 |
| Reported accepted bytes | 151 |
| Native TCP send duration | 10004.03 ms |
| Native TLS write duration | 10005.8 ms |

The underlying native TCP send accounted for
approximately 99.98 percent of the native
TLS write duration.

This localized the blocking operation beneath
the TLS layer.

Reported byte acceptance does not independently
establish successful delivery to the peer.

The precise initiating condition remains
unresolved.

#### E9.4 — The Naked Gremlin

Experiment:

- [E9.4 — Native TCP investigation](../firmware/tests/e9d_tcp_pressure.py)

Standalone native TCP testing demonstrated
short blocking events despite nonblocking
socket configuration.

Three native send calls exhibited durations
of approximately 50.6 ms.

These observations are consistent with the
50 ms retry delay found in CircuitPython's
native TCP implementation.

The complete ten-second failure was not
reproduced in this standalone experiment.

The native retry path remains a leading
hypothesis rather than a confirmed root cause.

#### E9.5 — The Gremlin Tamer

Experiments:

- [E9.5 — Cooperative send throttle](../firmware/tests/e9e_tcp_send_throttle.py)
- [E9.5b — Live TCP throttle qualification](../firmware/tests/e9f_tcp_throttle_workload.py)

A generic cooperative transmission throttle
was developed independently of TCPProxy.

Simulated-clock qualification verified:

- Disabled operation.
- Fixed transmission admission.
- Adaptive transmission admission.
- Immediate admission following idle.
- Shared throttle participation.
- Selective transport participation.
- Cooperative fixed-mode deferral.
- Cooperative adaptive-mode deferral.

Live TCP qualification compared unthrottled,
fixed and adaptive operation.

All three modes successfully transmitted
100 application messages each.

The receiving host verified 15100 bytes
for each mode.

No native stalls or backpressure events
occurred during this healthy workload.

Active adaptive intervention was separately
qualified using simulated backpressure.

These results establish functional compatibility
and cooperative behavior, not prevention of
the native TCP Gremlin.

#### E9.6 — Shared throttle and Config Server

TCPSendThrottle was promoted into:

    clonker/net/tcp.py

The shared implementation passed the
standalone simulated-clock qualification.

The Config Server migrated its existing
50 ms response pacing to the shared throttle.

Fixed pacing remained the production policy.

HTTP diagnostics were extended to count
throttle deferrals.

FR69 demonstrated successful configuration
operation without ten-second native stalls.

FR70 subsequently recorded recurring
ten-second Config Server send stalls.

The shared throttle therefore preserves
cooperative pacing but does not eliminate
the underlying native failure.

#### E9.7 — LG WSS transmission admission

Optional throttle admission was integrated
into TLSStream and WebSocketConnector.

LG Control and Pointer WSS connections
share a single throttle instance.

Initial qualification used a fixed 5 ms
transmission interval.

FR71 demonstrated excellent warm Picture
Cycle operation followed by a cold Pointer
connection failure.

The throttle recorded 219 admissions and
zero deferrals.

The observed improvement could not therefore
be attributed directly to enforced pacing.

#### E9.8 — Increased WSS transmission spacing

The fixed WSS transmission interval was
increased from 5 ms to 50 ms.

FR72 recorded 107 admissions and 46 deferrals,
confirming active throttle intervention.

Warm and cold Picture Cycles completed
successfully before a subsequent native
TCP send failure.

The increased interval remains the current
experimental production setting.

#### E9.9 — Cross-transport investigation

Comparative testing examined LG-only operation
and interaction with ordinary Roku and Denon
activity.

FR73 reproduced the Gremlin during LG-only
cold reconnection.

FR74 reproduced a nearly identical failure
following Roku activity.

FR75 reproduced a warm Pointer transmission
failure before the intended Denon workload
was reached.

Neither Roku nor Denon activity is required
for the LG WSS failure to occur.

Cold reconnection is also not a necessary
condition for the failure.

The intended Denon interaction qualification
remains incomplete.

#### E9.10 — The Monster Takes a Nap

Full power-cycle experiments were introduced
to investigate accumulated device and
networking state.

The firmware and throttle configuration
remained unchanged.

| Measurement | FR76: Clonker | FR77: LG |
|---|---:|---:|
| Completed Picture Cycles | 7 | 12 |
| SSAP commands | 7 | 12 |
| Pointer commands | 42 | 72 |
| WSS connections established | 4 | 4 |
| Successful idle closes | 4 | 4 |
| Throttle admissions | 76 | 109 |
| Throttle deferrals | 33 | 31 |
| Gremlin occurrences | 0 | 0 |
| Recovery attempts | 0 | 0 |
| Maximum physical polling gap | 1277.7 ms | 462.7 ms |

Both experiments successfully exercised
warm operation and cold WSS reconnection.

The LG power-cycle experiment completed
the full intended Picture Cycle sequence.

The Clonker was also restarted between
experiments to preserve Flight Recorder
evidence.

The independent contribution of each
device reset therefore remains unresolved.

Extended ordinary-use observation is
preferred before additional power cycles
or firmware modifications.

#### Current Chapter 19 qualification status

- TCPProxy compatibility established.
- Persistent proxied WSS operation qualified.
- Interval-based TLS readiness operational.
- Native TCP blocking operation localized.
- Shared fixed and adaptive throttle qualified.
- Config Server fixed throttle operational.
- LG WSS fixed throttle operational.
- Roku and Denon excluded from new throttling.
- Native TCP Gremlin prevention unresolved.
- Long-term power-cycle benefits unconfirmed.

Successful connection retirement currently
discards individual TCPProxy timing statistics
unless a qualifying stall was recorded.

Preserving aggregate native TCP timing
evidence across healthy connection retirement
remains a potential diagnostic enhancement.

The Chapter 19 investigation subsequently continued into Chapter 20.

Further standalone experiments, native source findings and production qualification are maintained in [TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md).

**Less reinventing. More CLONK.**

---

## 11. The Great Roku Volume Experiment™

Chapter 18 preserves three experimental
encoder-driven Roku volume strategies.

The strategy is selected using internal
adapter constants in:

    clonker/devices/roku.py

### 11.1 Available strategies

| VOLUME_MODE | VOLUME_BRAKE | Behavior |
|---|---|---|
| keypress | Not applicable | One individual command per admitted detent |
| hold | fixed | Native hold with fixed idle-release duration |
| hold | adaptive | Native hold with nonlinear adaptive braking |

These settings are experimental internal
adapter policies.

They are not configuration schema fields.

The application must restart after changing
the selected strategy.

The preferred production settings are:

```python
VOLUME_MODE = "hold"
VOLUME_BRAKE = "fixed"
```

The fixed idle-release duration is 100 ms.

Individual keypress and adaptive braking
remain available for future comparative
experiments.

No additional production volume strategy
modifications are currently planned.

### 11.2 Comparative testing

Use the same room and equipment configuration
when comparing strategies.

Exercise:

1. Individual slow detents.
2. Slow continuous rotation.
3. Slow direction reversal.
4. Moderate rotation with abrupt stops.
5. Fast rotation with abrupt stops.
6. Rapid direction reversals.
7. Recovery after applicable transport failures.

Record subjective responsiveness as well
as measurable queue and transport behavior.

### 11.3 Interpreting skid

Individual keypress mode can accumulate
previously admitted commands when encoder
movement exceeds serial HTTP throughput.

Simulated hold mode can produce a different
form of skid associated with release timing
and native repeat behavior.

Do not assume that both mechanisms require
the same correction.

The shared HTTP optimization work has
established a useful comparative baseline.

Further refinement should concentrate on
demonstrated control-behavior limitations.

Do not introduce equipment-specific braking
logic into the shared dispatcher.

**Standardize the plumbing. Personalize the behavior.**

---

## 12. Diagnostics and Serial Discipline

### 12.1 Record the experiment

Capture as appropriate:

- Repository revision.
- Verified deployed source.
- Runtime settings.
- GP17 and GP18 positions.
- Selected room.
- Active volume strategy.
- Exact test action.
- Serial diagnostics.
- Transport results.
- Flight Recorder snapshot.
- Observed equipment behavior.
- Whether cold restart changes the result.

Do not infer an equipment response merely
from a successful queue or transport message.

### 12.2 First diagnostic checks

| Symptom | First checks |
|---|---|
| Unexpected runtime settings | Correct repository revision, deployed path, direct REPL inspection |
| Unexpected import behavior | Wrong destination, stale duplicate files, package structure |
| Browser unavailable | GP18 CONFIG, Wi-Fi, port 9090, listener startup |
| Browser stalls | Management diagnostics, socket progress, single-client contention |
| Save rejected | GP17 ownership, revision conflict, validation, filesystem state |
| Queued action does not execute | Adapter readiness, pending ownership, queue state |
| Command executes without visible response | Equipment endpoint, protocol result, equipment state |
| Slow Roku volume response | Selected strategy, HTTP latency, queue depth |
| Roku volume skid | Pending commands, hold state, release timing |
| Denon volume delay | Connection establishment, adaptive pacing, physical detents |
| LG command fails | Endpoint, credentials, session setup stage, native failure evidence |
| LG: UH OH! / TRY AGAIN | Gremlin Detector, native TLS fingerprint, recovery policy, manual retry outcome |
| Wake-on-LAN has no effect | MAC, broadcast, port, standby settings, LAN reachability |
| Unexpected CONFIG transitions | Switch wiring and physical electrical contact |
| Wrong room responds | Room selector, active mapping, captured action ownership |
| Serial console appears frozen | Application state, native blocking operation, serial session |
| KeyboardInterrupt | Determine whether Ctrl+C was intentional |

### 12.3 Flight Recorder

The Flight Recorder provides bounded
diagnostic snapshots of recent application
activity and transport state.

Capture relevant evidence before making
another change.

The Native Failure Fingerprinter preserves
additional evidence about important native
transport failures.

Relevant diagnostic areas include:

- Queue state and peak depth.
- Physical admission statistics.
- HTTP and persistent HTTP timing.
- Roku hold and release state.
- Denon connection and pacing statistics.
- LG control and pointer session state.
- TLS operation evidence.
- Memory observations.
- Native failure fingerprints.
- Recent application log messages.

A Flight Recorder captures the available
diagnostic state at its capture boundary.

It is not a complete unbounded history
of all operations since startup.

#### Structured diagnostic architecture

Beginning with Chapter 25, the Flight Recorder
retains structured events rather than dynamically
allocated descriptive message strings.

The central diagnostic modules reside in:

    clonker/system/diagnostic_catalog.py
    clonker/system/diagnostic_renderer.py
    clonker/system/clock.py
    clonker/system/logger.py
    clonker/system/flight_recorder.py

The recorder retains up to 64 events, with eight
parameters and 160 bytes of reusable text storage
per event.

Human-readable timestamps and descriptive messages
are reconstructed when required.

High-precision operational clocks remain unchanged.

#### Everyday diagnostic settings

Production defaults in clonker/system/logger.py:

    FLIGHT_RECORDER_ENABLED = True
    SERIAL_LOGGING_ENABLED = False

The default logging severity is INFO.

Flight Recorder capture does not require immediate
serial rendering.

For temporary console diagnostics, enter the
following through the PuTTY REPL:

    from clonker.system import logger
    logger.SERIAL_LOGGING_ENABLED = True

Disable immediate rendering again with:

    logger.SERIAL_LOGGING_ENABLED = False

A reboot restores the source-defined defaults.

USB SERVICE mode does not automatically enable
serial rendering.

Independent boot and laboratory print statements
are unaffected by these Logger switches.

#### Inspecting the live recorder

From the PuTTY REPL:

    from clonker.system import flight_recorder as fr
    print(fr.stats())

For chronological reconstruction:

    for line in fr.iter_entries():
        print(line)

The streaming iterator avoids constructing a
complete list of rendered messages.

The legacy entries() interface remains available
for compatibility.

Recorder accounting distinguishes:

- Total recorded events.
- Currently retained events.
- Overwritten events.
- Dropped events.
- Truncated parameters.

Overwriting the oldest event when capacity is
reached is normal bounded recorder behavior.

Inspecting or rendering diagnostic data can
itself introduce temporary allocations.

Avoid unnecessary diagnostic reconstruction
during controlled allocation experiments.

#### Adding production diagnostic messages

The authoritative message catalog is:

    clonker/system/diagnostic_catalog.py

Use permanent numeric IDs and symbolic names
following the convention:

    MODULE_[SUBSYSTEM_]SEVERITY_DESCRIPTION

Preserve module-owned catalog sections and the
alignment between numerical IDs and indexed
catalog definitions.

Append new identifiers without renumbering
existing identifiers.

Use static descriptive templates and explicit
parameter schemas.

Prefer structured Logger calls:

    logger.event(catalog.MESSAGE_ID, parameter)

Pass supported numeric parameters directly
rather than eagerly formatting complete messages.

Preserve operational timing precision when
preparing diagnostic parameters.

Avoid unnecessary dynamic parameter construction
when the event would be filtered or both
diagnostic destinations are disabled.

Existing raw Logger interfaces remain supported
for laboratory and compatibility purposes.

Raw compatibility codes:

    LOG_DEBUG_RAW
    LOG_INFO_RAW
    LOG_WARN_RAW
    LOG_ERR_RAW

Update applicable catalog integrity assertions
when extending the catalog.

Qualify diagnostic changes on clonker-dev before
production deployment.

See DIAGNOSTIC_ARCHITECTURE.md for storage
representation, parameter handling, rendering
semantics and measured allocation results.

**Record now. Render later.**

#### The Gremlin Detector™

The LG adapter recognizes the characteristic
prolonged native TLS establishment failure
and displays:

    LG: UH OH!
    TRY AGAIN

This notification identifies a measured native
TLS stall rather than an inferred television
response delay.

The Chapter 18 production recovery policy is:

    GREMLIN_RECOVERY = 'none'

Experimental recovery policies remain available
in clonker/devices/lg_webos.py but are disabled
during ordinary operation.

When investigating a natural gremlin encounter:

1. Note the television's power and activity state.
2. Note recent Clonker startup or reboot activity.
3. Attempt manual recovery.
4. If appropriate, investigate recovery following
   an extended period of inactivity.
5. Capture the Flight Recorder before changing
   firmware or experimental settings.

A manual Clonker reboot may temporarily restore
operation and preserve the diagnostic snapshot.

Verify the Flight Recorder boot ID, recovery
policy, and diagnostic fields before interpreting
a newly retrieved file. USB host filesystem
caching or accidental selection of an older
snapshot can obscure experimental results.

Relevant evidence includes:

- Gremlin occurrence and recurrence counts.
- Native failure sequence and connection role.
- TLS native call duration and WANT results.
- CLONKER_DEADLINE exception markers.
- Experimental intervention outcomes.
- Socket retirement and heap recovery.
- Physical polling gaps and queue execution time.

The standalone investigation utility is:

    tests/test_lg_gremlin_hunt.py

Change only one experimental variable at a time.

Do not confuse temporary recovery with elimination
of the underlying failure mechanism.

See [Firmware & Networking](FIRMWARE_NETWORK.md)
for the measured failure signature and experimental
recovery findings.

#### Persistent Boot History

The independent boot_history utility executes
from code.py before importing the Clonker application.

Persistent diagnostic files:

- /boot_history/boot_history.txt
- /boot_history/boot_history.old.txt

Each entry records the available timestamp,
processor reset reason, interpreter run reason,
and safe mode reason.

Consult both files when investigating unexplained
reboots, overnight failures, suspected power
interruptions, or unexpected application restarts.

History is limited to two 8 KB files.
Console reporting remains available when
filesystem persistence is unavailable.

RTC timestamps are unverified unless supplied
by a trusted application clock.

Read directly through the CircuitPython REPL
if USB host filesystem caching obscures changes.

Preserve these files during firmware deployment.

### 12.4 PERF instrumentation

Scheduler-level PERF is controlled by
settings in:

    clonker/main.py

The current Chapter 18 diagnostic settings
are:

```python
PERF_ENABLED = True
PERF_PHYSICAL_ONLY = False
PERF_REPORT_ENABLED = False
PERF_RESET_ON_REPORT = False
```

Measurements accumulate without periodic
report generation.

Flight Recorder snapshots retain the
accumulated statistics.

Periodic reporting can be independently
enabled without changing measurement
availability.

The automatic reset setting is applicable
when periodic reporting is enabled.

The final everyday instrumentation policy
remains subject to qualification.

Internal physical diagnostics remain
separately controlled in the physical
coordination module.

Instrumentation itself may introduce
execution and allocation overhead.

### 12.5 Timing interpretation

Do not confuse:

- A dispatcher execution pass.
- Complete cooperative transaction duration.
- Queue admission-to-completion duration.
- Individual native socket execution duration.
- Physical polling gap.
- Equipment response latency.

A cooperative transaction may span many
dispatcher opportunities.

The final completing pass may be short
even though the complete operation took
considerably longer.

### 12.6 Memory interpretation

Record free heap observations in context.

Uncollected memory measurements do not
establish a persistent memory leak.

Compare equivalent lifecycle boundaries
and controlled collected heap measurements
when investigating retained allocations.

Python heap availability is not equivalent
to native networking resource availability.

On CP 11 with automatic split-heap expansion,
`gc.mem_free()` includes existing free GC space
and potential expansion from the native heap.
It is not a measurement of contiguous Python
allocation capacity or total native free memory.
A failed large allocation can coexist with a
substantial reported free-memory value.
See the N1 and E13 investigations in
[TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md).

Python execution stack capacity (PYSTACK) is
independent of the garbage-collected heap and
the native C stack.

Substantial reported free Python heap does not
establish sufficient PYSTACK capacity.

GH-22C demonstrated execution-context-sensitive
native TLS failures that responded to changes
in PYSTACK capacity.

Do not infer native stack availability,
PYSTACK utilization or native allocator health
from gc.mem_free() alone.

See [Python Execution Context Investigation](PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md)
for the experimental evidence and unresolved
exception translation mechanism.

Successful TLS wrapper closure is not
independent proof of underlying raw socket
retirement.

Preserve explicit resource ownership and
cleanup evidence.

### 12.7 The Great Poller Strip-Down Experiment™

Developer subsystem isolation switches are available
in clonker/main.py:

```python
POLL_PHYSICAL = True
POLL_ACTIONS = True
POLL_ADAPTERS = True
POLL_WEB = True
POLL_OLED = True
POLL_MEMORY = True
```

All six switches must remain enabled during normal
operation.

To investigate unexpected scheduler interruptions:

1. Verify deployment and establish a reproducible baseline.
2. Disable all six pollers and retain physical-only PERF.
3. Restore physical polling.
4. Restore full PERF instrumentation.
5. Progressively restore adapter maintenance, action
   execution, OLED, management HTTP, and memory monitoring.
6. Exercise all relevant physical controls, including
   room selection.
7. Compare cumulative timing measurements after each change.
8. Inspect the implicated execution path before adding
   more granular instrumentation.

These switches isolate recurring scheduler work, not
application initialization or every background operation.

Control workload, boot mode, power source, USB
connectivity, and measurement capture procedures
when comparing results.

Restore normal settings and remove temporary test
instrumentation after qualification.

See Development History, 18M.2C, for the original
application of this procedure.

---

## 13. Qualification and Handoff

### 13.1 Verification vocabulary

| Term | Meaning |
|---|---|
| Proposed | Design or modification not yet implemented |
| Implemented | Source modification exists |
| Pushed | Modification committed to the maintained repository |
| Repository verified | Intended source inspected in GitHub |
| Deployed | Intended files copied to hardware |
| Deployment verified | Applicable deployed source or runtime settings checked |
| Laboratory qualified | Defined standalone cases passed |
| Hardware verified | Observed on the Pico and applicable equipment |
| Integrated qualified | Defined mixed application regression passed |
| Historical | Earlier implementation or test evidence |
| Deferred | Deliberately outside the present scope |

State the applicable level rather than
using a generic declaration of success.

### 13.2 Chapter 18 interim qualification boundary — historical

Chapter 18 implemented shared
cooperative TCP establishment, incremental
TLS, cooperative WebSocket establishment,
and cooperative HTTP.

Denon and Roku have been migrated to the
applicable shared mechanisms.

The LG adapter retains explicit runtime
session continuation.

Focused HTTP timing optimization and Roku
volume strategy qualification are complete.

Fixed 100 ms hold braking is the preferred
production volume policy.

Standalone HTTP GET and POST pipelining
experiments are complete. Production
integration was deliberately declined.

Physical button and selector refinements
have been deployed and qualified.

The 18M.2C poller isolation investigation identified
and removed unnecessary full configuration revalidation
during physical room selection.

The following investigations are deferred:

- 18L: Further dispatcher ordering modifications.
- Deployment integrity reference refresh.

The following remain outstanding:

- 18N: Intermittent native TLS establishment
  failures and potential avoidance strategies.
- Final Roku physical-hold and defensive
  release regression.
- Synchronous HTTP compatibility qualification.
- CONFIG and Test Remote regression.
- 18Q: Extended battery-powered mixed-adapter
  qualification.
- Final everyday PERF policy selection.
- Chapter 18 documentation and handoff.

The TLS investigation is the next major
engineering priority.

Additional longer-term investigations remain:

- Intermittent management HTTP socket-send stalls.
- Interrupted-write persistence coverage.
- Actual LG SSAP response timeout experiments.
- Additional device and certificate compatibility.
- Future Apple TV and Fire TV adapters.
- Optional audible CLONK experimentation.

This describes the interim Chapter 18 checkpoint,
not the current production qualification boundary.

### 13.2.1 Chapter 20 qualification checkpoint — historical

As of December 8, 2026, the operational baseline was:

- Raspberry Pi Pico 2 W.
- CircuitPython 10.3.1.
- Config v5.
- Initial CircuitPython heap setting of 196608 bytes.
- Shared dispatcher and Dumb Queue.
- Cooperative TCP establishment.
- Persistent Roku HTTP and Denon TCP transports.
- Authenticated LG WS/WSS control and pointer sessions.
- Integrated LG pairing.
- Flight Recorder and Native Failure Fingerprinter.

Chapter 20 retains the following production policies:

| Policy | Current value |
|---|---|
| WSS_IDLE_RETIREMENT | False |
| WSS_WRITE_TIMEOUT | 1.0 seconds |
| WSS_SEND_THROTTLE | True |
| WSS_SEND_INTERVAL_NS | 50000000 |
| DENON_EXTENDED_TCP | True |

The current qualification boundary is:

| Experiment | Disposition |
|---|---|
| E10.7 standalone TCP investigation | Frozen baseline |
| L1 — Leave It Alone | Implemented and retained; not a Gremlin correction |
| L2 — The Monster Takes Its Time | Implemented and retained; initial improvement followed by recurrence |
| D1 — The Denon Gets Promoted | Functional regression passed |
| E11.1 — The False Confession | Deferred; not implemented |
| E11.2 — Follow the Money | Preliminary source review; further investigation deferred |
| TinyTLS | Shelved |
| Resource retention lease | Proposed; not implemented |
| Extended Roku connection retention | Proposed; not implemented |
| Independent packet capture | Deferred |

The production Gremlin remains unresolved.

Native source inspection has identified a plausible explanation for the characteristic ten-second transmission duration and a conditional false-success concern.

Neither has been conclusively correlated with the production failure through native instrumentation.

D1 is independently qualified and does not depend on resolution of the Gremlin.

CircuitPython 11.0.0 qualification is underway.

Migration to a Linux-based platform remains
a contingency rather than an adopted
development objective.

Detailed experimental history and unresolved
questions are maintained in
[TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md).

Chapter 20 is closed.

### 13.2.2 Chapter 21 final qualification checkpoint

As of December 11, 2026, the active
production baseline is:

- Replacement Raspberry Pi Pico 2 W.
- CircuitPython 11.0.0.
- Clonker Config v5.
- Initial heap setting of 196608 bytes.
- Native CircuitPython web workflow disabled.
- Existing Chapter 20 transport policies.
- Supervisor reload manual recovery.
- Flight Recorder and Failure Fingerprinter.
- Persistent Boot History.
- S1–S4 configuration processing optimizations.
- Completed LG LGO1–2, LGO5, LGO7A and LGO8 refinements.
- Prepared LG registration and SSAP payload data.

Functional CP 11 compatibility has been
demonstrated with one identified
compatibility modification:

Byte-oriented persistent HTTP
header parsing.

The production Gremlin remains unresolved.

#### Verified deployment backups

The development workstation retains two
independent deployment baselines under
the Projects directory:

    Clonker-CP10.3.1-Baseline
    Clonker-CP11.0.0-Baseline

The CP 11 baseline contains the complete
deployed filesystem, firmware UF2 image
and SHA256 file manifest.

All 173 backed-up files were verified
with zero SHA256 mismatches.

Preserve both baseline directories unchanged.

These backups predate the S1–S4
configuration processing optimizations.

#### Replacement hardware checkpoint

| Attribute | Original | Replacement |
|---|---|---|
| Hostname | clonker-pico | clonker-pico2 |
| Runtime | CP 11.0.0 | CP 11.0.0 |
| Physical assembly | Existing Clonker | Existing Clonker |
| Disposition | Retained for rollback | Active production |

The replacement hardware reproduced
the full CONFIG Gremlin under both
battery and USB-only operation.

An individual defective Pico or
battery power supply is no longer
a leading hypothesis.

Retain the original Pico and its
network reservation for rollback.

Disconnect all power before removing
or installing either Pico.

#### Current production isolation controls

| Module | Control | Value |
|---|---|---|
| device_config.py | RUNTIME_REVALIDATION_ENABLED | False |
| device_config.py | JSON_CONFIG_COPY_ENABLED | False |
| device_config.py | REVISION_CACHE_ENABLED | True |
| web.py | CONFIG_RESPONSE_CACHE_ENABLED | True |
| web.py | WEB_WRITE_TIMEOUT | 1.0 |

These controls remain available
for controlled developer experiments.

Configuration load and save validation
remain mandatory.

Configuration revision semantics and
independent configuration copies
must be preserved.

The S4 optimizations substantially
reduce repeated configuration
processing and payload allocation.

FR107 and FR108 each completed 300 automated
CONFIG refreshes without failure: 600 refreshes
and 1,800 HTTP transactions combined.

Representative CONFIG response
construction time decreased from
431.5 milliseconds to 1.2 milliseconds.

This is not an established
Gremlin correction.

#### Automated CONFIG qualification

The workstation utility:

    firmware/tests/host/config_refresh_test.py

provides repeatable CONFIG refresh
workloads independent of a browser.

From the firmware/tests/host directory:

    python config_refresh_test.py 192.168.50.42 --count 300

Use the active Pico IP address.

The utility verifies HTTP response
completion and JSON validity.

Testing stops on the first failure.

Capture the Flight Recorder following
both successful and failed experiments.

Use cold power cycles and consistent
power conditions when comparing
independent experimental runs.

#### Prepared LG payloads and deployment dependencies

The final LG implementation prepares static SSAP
suffixes and escaped client keys during configuration
preparation, rather than lazily serializing them
in the runtime command path.

The registration manifest uses shared static bytes.
Request IDs remain fresh. Incoming JSON is parsed
from bytes without an explicit full text decode.
The older LGO3/LGO4 lazy caches are superseded.

Deploy coordinated changes to these modules together:

- `clonker/device_config.py`
- `clonker/devices/device_adapters.py`
- `clonker/devices/lg_webos.py`
- `clonker/devices/lg_webos_pairing.py`
- `clonker/net/websocket.py`
- `clonker/net/web.py`

Configuration preparation precedes persistence and
activation. Prepared command data is associated with
the active configuration's command objects. Preserve
read-only command ownership and coordinated cache
publication when changing these paths.

The WSS receive pacing policy uses 20 ms for active
control responses and 100 ms for idle control and
pointer servicing. Active requests can request an
immediate receive opportunity. Plain WS retains its
existing policy.

#### Mixed WSS and CONFIG regression

After a fresh restart, enable Flight Recorder,
complete a Den Picture Cycle, enter CONFIG and run
from the workstation's firmware/tests/host directory:

    python config_refresh_test.py 192.168.50.42 --count 100

Retain WSS sessions for this diagnostic workload.
Capture a snapshot after success or the first failure.
Compare native connection role, stage, send duration,
reported byte count, HTTP response progress and memory
at equivalent lifecycle boundaries.

FR123 completed 100 refreshes with both WSS sessions
retained. FR125 completed 66 before a host timeout
associated with a native WSS pointer maintenance stall.
Neither recorded a CONFIG JSON allocation failure.
This is improved allocation behavior, not proof that
all allocation or native networking failures are gone.

#### Final production qualification

| Case | Disposition |
|---|---|
| A — Sunroom WS | Functional pass |
| B — Den WSS | Functional pass with known native stall limitation |
| C — CONFIG stress | Improved; native stall limitation remains |
| D — Assisted pairing | Successful on both televisions after Den retry |
| E — Changed configuration activation | Both new LG keys saved and used |
| F — Ordinary mixed operation | User verified both rooms; WSS Gremlin persists |
| G — Documentation | Chapter closeout |

FR124 recorded a shorter native pointer send stall.
FR126 recorded a WSS pairing upgrade stall before
successful retry. FR127 recorded a runtime pointer
upgrade stall after successful pairing activity.

The final ordinary-use report identified no other
observed timeout types. Earlier plain TCP CONFIG
failures remain valid evidence. The focused regression
is not an exhaustive rerun of all historical suites,
revision-conflict tests or power-loss scenarios.

CircuitPython 11.0.0 is accepted as the production
platform with the documented unresolved limitation.
Retain the existing 192 KiB initial heap setting,
50 ms WSS and CONFIG send throttles, one-second
WSS and CONFIG write policies, WSS retention and
extended Denon TCP eligibility.

#### Standalone laboratory results

E12 completed 4,776 verified TCP connections without
the classic ten-second Gremlin. E13 heap and TCP
experiments completed 230 verified transfers without
reproducing it. Restore the accepted heap setting
and cold power-cycle after heap experiments.

The native retry-loop and allocator hypotheses remain
unconfirmed. See [TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md)
for detailed evidence, limitations and laboratory history.

#### Chapter 22 — Resource retirement and idle maintenance

Chapter 22 retained the qualified CircuitPython 11.0.0
production platform and introduced demand-driven
resource retirement and adapter maintenance.

No configuration schema change, additional dispatcher,
generic resource lease or separate maintenance state
machine was introduced.

##### Current adapter policies

| Policy | Production setting |
|---|---|
| WSS room-departure retirement | Enabled |
| WSS CONFIG-entry retirement | Enabled |
| WSS time-based idle retirement | Disabled |
| WSS receive pacing | Enabled |
| WSS active control receive interval | 20 ms |
| WSS idle control receive interval | 500 ms |
| WSS pointer receive interval | 500 ms |
| WSS idle fast path | Enabled |
| Roku idle fast path | Enabled |
| Roku HTTP reuse window | 1000 ms |
| Denon persistent TCP | Retained |
| Denon receive-service interval | 50 ms |

The existing initial heap setting, send throttles,
write policies and native failure diagnostics remain
unchanged.

LG ordinary WS retention behavior remains unchanged.

##### Chapter 22 qualification

| Experiment | Disposition |
|---|---|
| LGO9A — Demand-driven runtime JSON parsing | Retained |
| WSS room-departure retirement | PASS — FR132 |
| WSS CONFIG-entry retirement | PASS — FR133 |
| Repeated WSS reacquisition | Incomplete; native Gremlin encountered |
| LGO10A — Revised WSS receive pacing | PASS — FR140 |
| LGO10B — Wi-Fi connectivity status review | Investigated; no change |
| LGO10C — Shared transport overhead review | Investigated; no change |
| LGO10D — LG idle fast path | PASS — FR141 |
| LGO10E — Roku idle fast path | Retained; partial regression qualification — FR142 |
| Denon idle maintenance review | Existing implementation retained |

FR142 demonstrated successful Roku navigation,
physical button hold and release, HTTP connection
reuse and idle socket retirement.

All 19 Roku HTTP requests succeeded.

Denon volume responsiveness was confirmed by the
user, although FR142 contained no Denon command
telemetry.

Sunroom Roku volume hold and braking qualification
remains deferred.

An actual failed-keyup recovery sequence was not
explicitly exercised. The existing release-recovery
implementation remains unchanged.

##### Deployment dependencies

The Chapter 22 lifecycle policy changes involve:

- `firmware/clonker/main.py`
- `firmware/clonker/devices/device_adapters.py`
- `firmware/clonker/devices/lg_webos.py`

The LGO10E Roku idle fast path involves:

- `firmware/clonker/devices/roku.py`
- `firmware/clonker/net/http_transport.py`

Deploy compatible versions of dependent files
together and reboot before qualification.

In particular, the Roku idle fast path requires
the shared persistent HTTP transport's
`has_idle_socket()` interface.

No configuration migration is required.

##### Diagnostic switches

The following switches permit targeted comparison
with previous maintenance behavior.

In `lg_webos.py`:

- `WSS_ROOM_RETIREMENT`
- `WSS_CONFIG_RETIREMENT`
- `WSS_RX_PACING_ENABLED`
- `WSS_IDLE_FAST_PATH`

In `roku.py`:

- `IDLE_FAST_PATH`

Disabling a retirement switch restores retention
for the corresponding application transition.

Disabling an idle fast-path switch restores the
ordinary maintenance execution path.

Disabling receive pacing is not equivalent to
restoring the previous 100 ms idle receive intervals.

Change one experimental variable at a time where
practical, and restore the accepted production
settings following testing.

##### Retirement qualification procedure

1. Cold power-cycle the Clonker.
2. Enable Flight Recorder.
3. Select Den and perform a successful Picture Cycle.
4. Allow the established WSS connections to remain
   idle briefly.
5. Select another room during RUN mode.
6. Exercise the selected room's ordinary controls.
7. Capture the Flight Recorder snapshot.

Verify that the LG control and pointer connections
closed with reason `room_changed`, the SSL context
was released and no outstanding application work
was abandoned.

For CONFIG-entry retirement, repeat the test without
changing rooms and enter CONFIG instead.

The expected close reason is `config_entered`.

CONFIG retirement is transition-driven. Test Remote
must remain capable of establishing and using
connections during CONFIG operation.

Outstanding-work deferral and extended Test Remote
regression remain additional qualification objectives.

##### Idle maintenance qualification procedure

For LG WSS:

1. Cold power-cycle and enable Flight Recorder.
2. Perform a Picture Cycle.
3. Remain in the selected room for approximately
   90 seconds.
4. Perform another Picture Cycle.
5. Remain idle for another 90 seconds.
6. Enter CONFIG and capture the Flight Recorder.

Inspect:

- SSAP acknowledgments.
- Pointer transmissions.
- PING/PONG counts.
- `rx_idle_skips`.
- `rx_polls`.
- Receive-service and receive-attempt counts.
- Adapter execution duration.
- Physical polling gaps.
- Connection retirement and native failure evidence.

For Roku:

1. Exercise ordinary navigation and command taps.
2. Exercise physical button holds and releases.
3. Exercise slow and fast volume-knob movement,
   abrupt stops and direction reversals.
4. Allow the HTTP reuse window to expire.
5. Issue another command.
6. Capture the Flight Recorder.

Verify successful connection reuse and retirement,
normal control responsiveness and absence of
unresolved holds or pending releases.

The Den may be used for Roku navigation qualification.

The Sunroom recipe is required for qualification
of Roku-controlled volume holds and braking.

##### Performance interpretation

Chapter 22 recorded the following average adapter
coordinator execution durations:

| Recorder | Baseline | Average |
|---|---|---:|
| FR140 | Revised WSS receive pacing | 0.3008 ms |
| FR141 | LG idle fast path | 0.2743 ms |
| FR142 | LG and Roku idle fast paths | 0.2418 ms |

The observed cumulative reduction was approximately
19.6 percent.

These measurements are indicative rather than
controlled benchmarks. Workloads and idle durations
differed, and FR142 encountered a native WSS failure.

Do not interpret the measurements as an isolated
CPU utilization improvement or a demonstrated
reduction in Gremlin occurrence.

##### Flight Recorder capture integrity

Several Chapter 22 downloads returned the same
previously captured snapshot.

The cause was associated with a disconnected
yellow wire at the boot-mode switch.

Hardware correction restored fresh snapshot capture.

When successive downloads appear identical,
compare boot identifiers, uptime and snapshot
contents before interpreting them as independent
test results.

Verify that the manual reboot handshake completed.

If necessary, retrieve the recorder directly from
CIRCUITPY after confirming the hardware state.

##### Outstanding qualification and investigation

- Sunroom Roku volume hold and braking regression.
- Repeated WSS retirement and reacquisition.
- Outstanding-work retirement deferral.
- CONFIG Test Remote regression.
- CONFIG JSON construction and S5 clock serialization.
- LGO7B–E buffer ownership.
- First-runtime-SSAP diagnostics.
- Blocking pairing initiation.
- Native allocator and retry-loop instrumentation.
- Level 3 Wi-Fi recovery.
- Alternative runtime comparison.

Continue monitoring CircuitPython 11 maintenance
and upstream Pico networking changes.

Deployment integrity reference hashes remain
deliberately unchanged. Expected mismatches are
not evidence of a failed deployment.

Chapter 22 production improvements are retained
for their independent resource-management and
maintenance-efficiency benefits.

The native networking Gremlin remains unresolved.

Chapter 22 is closed with the deferred qualification
items explicitly carried forward.

**Preserve the Monster. Isolate the Gremlin.**

**Minimum Viable Gremlin.**

#### Chapter 23 — Platform resource investigation

The final Chapter 22 execution-context investigation
identified a reproducible native TLS EINVAL failure
that is distinct from the original TCP Gremlin.

The accepted production baseline now includes:

- CircuitPython 11.0.0.
- Initial GC heap of 196608 bytes.
- PYSTACK allocation of 8192 bytes.

The original TCP Gremlin remains unresolved.

Use the dedicated clonker-dev Pico 2 W for
disruptive platform resource experiments.

Preserve the GH-22B and GH-22C laboratory scripts
as comparative experimental baselines.

For each platform experiment:

- Record the exact firmware version and board.
- Record the effective private settings.
- Distinguish runtime controls from build parameters.
- Establish a reproducible baseline.
- Change one independent variable where practical.
- Record the reset method and execution context.
- Restore the accepted baseline after testing.
- Qualify production changes independently.

Maintain confirmed platform controls and unresolved
configuration questions in
[CircuitPython Platform Tuning](CIRCUITPYTHON_PLATFORM_TUNING.md).

#### Chapter 25 — Embedded Diagnostic Architecture

The structured diagnostic architecture is deployed
to production and has passed initial Flight Recorder
acceptance.

All 16 changed application files were deployed
following qualification on clonker-dev.

The current production baseline retains:

- CircuitPython 11.0.0.
- CIRCUITPY_HEAP_START_SIZE = 196608.
- CIRCUITPY_PYSTACK_SIZE = 8192.
- Flight Recorder capture enabled.
- Immediate serial rendering disabled.
- INFO logging severity.
- USE_SUPERVISOR_RELOAD = True.
- Existing transport and recovery policies.

Diagnostic regression laboratories:

    tests/test_diagnostic_storage.py
    tests/test_diagnostics.py
    tests/test_diagnostic_allocation.py

Run each laboratory from a fresh PuTTY REPL
interpreter on clonker-dev.

For example:

    from tests import test_diagnostic_allocation
    test_diagnostic_allocation.run()

Preserve the GH23A v9 adapter isolation laboratory
as the comparative transport workload.

Three complete FR-enabled comparative runs passed,
comprising 540 Picture Cycles and 360 Roku commands
without failures or recovery attempts.

GH23A subsequently recurred in production.

Individual GH23A failures have been reproduced
standalone, but the predictable persistent
production failure state has not.

The operator reconfirmed that the observed state
can persist across supervisor.reload(), while
physical DFRobot power cycling usually restores
successful Den Picture Cycle operation.

When recording a natural production failure,
distinguish:

- Initial failure fingerprint.
- Immediate and delayed retry outcomes.
- Persistence across software reload.
- Recovery following physical power cycling.
- Recent room changes and command history.
- Active transport connections.
- Python heap and native resource observations.

Do not assume that repeated visible symptoms
establish identical native failure fingerprints.

Earlier CP 10.3.1 native reset-path findings
require requalification against CP 11.

Chapter 25 architectural objectives are complete.
Extended production qualification continues.

GH22C remains mitigated through increased PYSTACK.
GH23A and the original TCP Gremlin remain unresolved.

Read CURRENT_INVESTIGATION.md before beginning
the next development investigation.

### 13.2.3 Chapter 26 — Full Application Driver checkpoint

The production baseline now includes the
preallocated Dumb Queue and optimized OLED
renderer.

Both improvements have passed focused
system regression and initial production
qualification.

System regression files:

    firmware/tests/system/test_dumb_queue.py
    firmware/tests/system/test_oled_rendering.py

The Full Application Driver provides a
separate laboratory execution environment:

    firmware/tests/system/test_app_driver.py
    firmware/tests/system/app_driver_hardware.py

FAD executes the actual production application
with virtual GPIO and I2C interfaces.

It does not simulate the networking stack
or the configured network devices.

Use a fresh PuTTY REPL for each run.

The reference reproduction scenario is:

    import tests.system.test_app_driver as fad
    fad.run("G1D", seconds=90)

Record whether the run follows physical
power cycling or REPL reload.

Dismiss the Den television's settings
menus before each invocation.

The initial G1D series reproduced four
classic native TCP stalls and two GH23A
MemoryError failures.

Three additional G1D runs reproduced GH23A.

Cumulative G1D reference results:

- Nine runs.
- Four classic native TCP stalls.
- Five GH23A failures.
- Zero successful Picture Cycles.

An application FAIL must be classified
using its native numerical fingerprint.

Preserve G1D, G2C, G2D and MI1 as reference tests.

- G1D: mixed-workload failure reproduction.
- G2C: reduced long-idle GH23A reproduction.
- G2D: corresponding successful short-idle control.
- MI1: G2C with explicit early TCP module import.

MI1 changes the initialization sequence,
not the executable G2C workload.

Do not modify these reference workloads when
introducing new experimental variants.

Retain the production diagnostic policy:

- Flight Recorder ON.
- Serial rendering OFF.
- INFO severity.

Preserve the established production transport
and recovery policies unless a specific
experimental change is authorized.

#### Module initialization and execution context

Identical production networking modules do not
guarantee identical execution conditions.

The original standalone adapter-isolation tests
and the Full Application Driver exercise
different initialization sequences, persistent
allocations, scheduler activity and allocation
histories.

The term standalone adapter-isolation tests
refers to the pre-FAD laboratory, including
the F-series.

The Full Application Driver executes the
production application scheduler and is
a distinct laboratory environment.

The initial BL-series investigation exposed
module import order as an experimental variable.

BL0 removed the unconditional post-TLS yield
but reproduced GH23A.

BL1 introduced synchronous WSS TCP polling
through TLS establishment.

Successful BL1 experiments could not be
attributed independently to synchronous
TCP establishment because explicit early
websocket import changed the initialization
sequence.

The BL1_SYNC_TCP diagnostic toggle remains
available in net/websocket.py.

Its intended reference default is False,
preserving cooperative TCP establishment.

Further BL-series implementation is temporarily
suspended.

#### MI1 initialization-sensitive reference test

MI1 explicitly imports the TCP module before
importing the Full Application Driver.

Experimental invocation:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

Normal G2C control:

    from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

The controlled December 16 sequence produced:

- MI1 #1: PASS.
- MI1 #2: PASS.
- Normal G2C control #1: GH23A.
- MI1 #3: PASS.
- Normal G2C control #2: GH23A.

All five runs used REPL reload.

No intervening source changes or physical
power cycles occurred.

The successful MI1 runs retained the
extended initial idle interval and
cooperative TCP establishment.

The successful runs reported 137200 bytes
of baseline free Python heap.

The failing controls reported 137360 bytes.

Total reported free Python heap is not
sufficient to characterize the allocation
environment.

The precise mechanism remains unresolved.

MI1 is a diagnostic intervention, not
an approved production workaround.

#### Module initialization investigation discipline

Compare actual initialization sequences across:

- Original standalone adapter-isolation tests.
- Normal Full Application Driver execution.
- MI1 Full Application Driver execution.
- Actual production startup.

Identify direct and transitive imports,
persistent allocations, initialization side
effects and garbage collection boundaries.

Inspect the CircuitPython source corresponding
to the actual installed firmware build.

Determine the allocation domains involved
in native TLS establishment.

Identify the source path translating the
relevant allocation failure into MemoryError.

Do not assume that reported free Python
heap measures native allocator capacity
or contiguous allocation availability.

Do not assume that a successful import
sequence proves heap fragmentation.

Treat import order, allocation placement,
garbage collection, native resource state
and execution timing as separate candidate
mechanisms.

Avoid intrusive instrumentation that may
alter the allocation environment under test.

#### Controlled initialization experiments

Preserve identical firmware revisions,
configuration, diagnostic policy and
workload parameters.

Record the complete REPL invocation.

Use a fresh interpreter for every run.

Explicitly distinguish physical power-cycle
conditions from REPL reload conditions.

Change one initialization variable at a time.

Retain failing controls alongside successful
experimental interventions.

A successful experimental run does not
establish a root cause or production fix.

Repeat controlled outcome reversals before
expanding the experimental scope.

Preserve the frozen G1D mixed workload
for subsequent classic Gremlin qualification.

MI1 has demonstrated reproducible influence
over GH23A under G2C.

MI1 has not demonstrated prevention of
the classic ten-second native TCP stall.

#### Retained execution-boundary investigation

The cooperative execution-boundary hypothesis
remains open.

Distinguish:

- Application-level blocking across selected
  networking operations.
- Native socket blocking mode.
- Persistent encrypted connection reuse.
- SSL context reuse.
- Negotiated TLS session resumption.
- Module initialization order.
- Python allocation and execution context.

These are separate mechanisms and should
be evaluated independently where practical.

Future BL-series comparisons must preserve
identical import sequences in experimental
and control conditions.

Preserve bounded deadlines, resource ownership
and native failure fingerprinting.

Prefer narrowly scoped diagnostic toggles
with existing production behavior as default.

Measure both networking stability and
application responsiveness.

A hybrid synchronous-establishment and
cooperative-runtime architecture remains
a possible future design.

It is not an approved production direction.

No production import-order, blocking-mode
or recovery-policy changes are authorized
by the current experimental results.

#### Post-resolution networking requalification

Experimental defenses introduced during
failure investigation are not automatically
permanent architectural requirements.

After root-cause isolation, individually
requalify blocking/nonblocking socket modes,
throttling, readiness checks, explicit garbage
collection, connection retention and recovery.

Nonblocking networking primarily improves
application responsiveness and concurrency,
not necessarily individual transaction latency.

Retain independently qualified architectural
improvements.

Prefer the simplest stable implementation
with the best measured responsiveness.

#### Current experimental references

Detailed procedures and results are maintained
in Sections 27 through 29 of:

    firmware/tests/TRANSPORT_FAILURE_LAB.md

Failure interpretation and investigative
hypotheses are maintained in Sections 48
through 50 of:

    docs/TCP_GREMLIN_INVESTIGATION.md

Read CURRENT_INVESTIGATION.md for the
current investigative direction.

Preserve chronological engineering milestones
in DEVELOPMENT_HISTORY.md.

The Full Application Driver also contains
embedded experimental checkpoint comments.

### 13.3 Documentation discipline

After meaningful engineering work, record:

- Date.
- Changed files.
- Implementation checkpoint.
- Deployment verification.
- Applicable test conditions.
- Observed results.
- Unresolved questions.
- Intended next investigation.

Update the appropriate current reference
document.

Preserve chronological milestones in
Development History.

Do not repeatedly duplicate complete
technical specifications in every document.

### 13.4 Reference map

- [Current Investigation](CURRENT_INVESTIGATION.md) — living engineering checkpoint.
- [Diagnostic Architecture](DIAGNOSTIC_ARCHITECTURE.md)
- [Diagnostic Message Catalog](../firmware/clonker/system/diagnostic_catalog.py)
- [Architecture](ARCHITECTURE.md)
- [Configuration & Recovery](CONFIGURATION.md)
- [Firmware, Network & Clock](FIRMWARE_NETWORK.md)
- [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md)
- [Operating Modes](OPERATING_MODES.md)
- [Hardware Design](HARDWARE_DESIGN.md)
- [Development History](DEVELOPMENT_HISTORY.md)
- [TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md)
- [Python Execution Context Investigation](PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md)
- [CircuitPython Platform Tuning](CIRCUITPYTHON_PLATFORM_TUNING.md)
- [Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md)
- [Configuration Recipe Library](../recipes/)
- [Chapter 2 Handoff](CHAPTER_2_HANDOFF.md) — historical.

---

**Readable beats clever.**

**Inspect. Measure. Understand. Optimize. Qualify.**

**Verify the deployment before interpreting the experiment.**

**Cooperative concurrency, not parallelism.**

**Standardize the plumbing. Personalize the behavior.**

**One Monster. One Dumb Queue.**

> Do not spend three hours engineering a solution to save four seconds unless the resulting mechanism makes an exceptionally satisfying CLONK.

Actually, scratch that last part.

That's probably the entire reason this project exists.

**THE CLONKER 10000 — Less sleek. More CLONK.** ⚡🔩
