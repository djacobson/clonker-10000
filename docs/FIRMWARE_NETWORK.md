# The Clonker 10000 — Firmware, Network & Clock

**Updated:** December 11, 2026  
**Platform:** Raspberry Pi Pico 2 W / CircuitPython 11.0.0  
**Current baseline:** Chapter 22 — Demand-driven resource retirement and adapter maintenance  
**Configuration:** Clonker Config v5

> One Monster. One Dumb Queue™. More than one way to deliver a CLONK.

---

## 1. Purpose and Verified Boundary

This document describes the operational firmware, networking mechanisms, scheduling behavior, transport policies, diagnostics, and known limitations.

Related responsibilities:

- [Architecture](ARCHITECTURE.md) — component boundaries and architectural principles.
- [Configuration](CONFIGURATION.md) — schema, validation, persistence, and recovery.
- [Hardware Design](HARDWARE_DESIGN.md) — physical construction and GPIO assignments.
- [Operating Modes](OPERATING_MODES.md) — filesystem ownership and application modes.
- [Development History](DEVELOPMENT_HISTORY.md) — chronological experiments and engineering decisions.

### 1.1 Operational baseline

Implemented and exercised:

- Wi-Fi networking.
- Config v5 JSON configuration.
- Explicitly typed devices and protocol-aware commands.
- Central device-type registry.
- Browser configuration editor and Test Remote.
- CONFIG-only management HTTP on port 9090.
- Fourteen fundamental actions.
- Room-specific Custom Actions.
- Shared Dumb Queue™.
- Generic outbound HTTP GET/POST.
- Persistent Denon TCP execution for recognized volume, mute, Quick Select and sound mode commands.
- Optional blocking transmission through the shared TCP, TLS and WebSocket transport architecture.
- Device-specific WSS connection retention policy.
- Shared outbound HTTP transport with bounded one-shot and persistent request processing.
- Roku ECP persistent navigation, skip, and recognized ordinary keypress taps.
- Roku ECP physical-button holds.
- Roku ECP encoder-driven volume holds.
- Physical room selection.
- Independent power and mute toggle histories.
- OLED feedback.
- Software sleep and wake.
- Battery-powered operation.
- Flight Recorder diagnostics.
- Revision-protected configuration persistence.
- Configuration recipe import.
- Authenticated LG webOS SSAP and pointer commands.
- Shared WS/WSS transport with independent receive-service cadence, readiness-based receive maintenance, and explicit connection resource retirement.
- Controlled native TCP, TLS, and WebSocket failure-recovery qualification.
- Wake-on-LAN power and Custom Action commands.
- Shared cooperative TCP establishment.
- Shared incremental TLS transport.
- Cooperative outbound HTTP transaction processing.
- Cooperative LG control and pointer establishment.
- Cooperative Denon persistent connection establishment.
- Cooperative Roku command and release execution.
- Experimental Roku keypress, fixed hold, and adaptive hold strategies.

These Chapter 18 features are implemented, with
focused qualification completed as documented
in the corresponding transport sections.

Full integrated regression qualification remains
in progress.

### 1.2 Protocol availability

LG webOS is operational on the tested Sunroom G1 using WS and the Den C6H using WSS. Integrated pairing and assisted client-key insertion are operational on both televisions, with manual credential entry also supported.

The validated Pico 2 W baseline includes an explicit initial heap setting in `settings.toml`. Extended mixed WS/WSS operational verification continues.

Apple TV and Amazon Fire TV remain future device types.

### 1.3 Outstanding limitations

- Intermittent management HTTP socket-send stalls
  and associated network-stack degradation.
  Chapter 14 mitigation and regression testing are
  complete; root-cause investigation is deferred.
- Exhaustive interrupted-write recovery testing.
- Long-duration battery endurance.
- Complete reliability under arbitrary network failures.
- LG physical-button holds and repeat behavior, additional certificate compatibility testing, and longer LG endurance testing.
- Precise native allocation mechanism behind the earlier heap-sensitive WSS connection failure.
- Root cause of intermittent production WSS connection-establishment failures.
- Extended production qualification following the Chapter 16 transport refactor.
- Emergency memory-pressure diagnostics and further management HTTP defensive hardening.

Passing focused regression tests does not establish unlimited operational reliability.

---

## 2. Firmware Layout and Ownership

| Component | Responsibility |
|---|---|
| `firmware/boot.py` | Boot-time filesystem ownership |
| `firmware/code.py` | Application entry |
| `clonker/main.py` | Initialization, modes, cooperative scheduler |
| `clonker/device_config.py` | Config v5 validation, revisions, persistence |
| `clonker/actions.py` | Dumb Queue™, dispatch, sequencing, cancellation |
| `clonker/devices/device_types.py` | Device-type registry |
| `clonker/devices/device_adapters.py` | Adapter selection, execution, lifecycle |
| `clonker/devices/denon.py` | Persistent Denon TCP volume |
| `clonker/devices/roku.py` | Roku ECP transport and held-key behavior |
| `clonker/devices/lg_webos.py` | LG protocol behavior, authentication, pairing, session policy, and asynchronous response tracking |
| `clonker/net/tcp.py` | Cooperative TCP establishment, deadlines, ownership transfer, retirement |
| `clonker/net/tls.py` | Incremental TLS I/O, readiness, operation timing, and resource retirement |
| `clonker/net/websocket.py` | Shared WS/WSS establishment, framing, readiness maintenance, protocol handling, and defensive retirement |
| `clonker/net/wake_on_lan.py` | Temporary UDP socket and magic packet transmission |
| `clonker/net/http_transport.py` | Generic outbound HTTP |
| `clonker/net/web.py` | Inbound management HTTP |
| `clonker/net/web_diag.py` | Management connection diagnostics |
| `clonker/controls/` | Physical inputs and coordination |
| `clonker/display/oled.py` | OLED feedback and rendering |
| `clonker/system/clock.py` | UTC reference and monotonic timing |
| `clonker/system/logger.py` | Serial logging |
| `clonker/system/perf.py` | Performance measurements |
| `clonker/system/flight_recorder.py` | Diagnostic snapshot capture |
| `clonker/system/sleep_manager.py` | Software sleep and wake policy |
| `clonker/www/` | Embedded browser interfaces |
| `firmware/tests/` | Standalone experiments and regression tests |

Paths beginning with `clonker/` are relative to the firmware root.

Active configuration module filenames no longer contain schema-version suffixes.

The active configuration version is defined by `CONFIG_VERSION` and the persisted JSON.

### 2.1 Separation of responsibilities

```text
Physical input / Browser action
              |
              v
        actions.py
         Dumb Queue™
              |
              v
     Validated configuration
       Typed device record
     Protocol-aware command
              |
              v
 devices/device_adapters.py
              |
       +------+------+ 
       |             |
       v             v
 Device-specific   Generic
    adapter         HTTP
       |             |
       +------+------+
              |
              v
          Equipment
```

Physical drivers do not implement network protocols.

The management web server does not independently execute equipment commands.

The device registry does not establish connections.

The adapter coordinator does not own a second action queue.

---

## 3. Startup, Modes, and Cooperative Scheduling

`code.py` starts `clonker.main.main()`.

The application initializes its services, loads validated configuration, prepares adapter selections, initializes available physical controls, and enters its cooperative event loop.

Missing optional hardware should not prevent the core application from running.

### 3.1 Scheduling targets

The established awake-mode scheduling targets are:

| Responsibility | Target interval |
|---|---:|
| Physical polling | 1 ms |
| Management HTTP polling | 1 ms |
| Action queue polling | 2 ms |
| Main-loop yield | 1 ms |

These are target service intervals, not guaranteed maximum latencies.

The current constants in `main.py` remain authoritative.

The scheduler coordinates:

1. Physical GPIO inputs.
2. Eligible queued action execution.
3. Protocol adapter maintenance.
4. Operating-mode evaluation.
5. Management HTTP when enabled.
6. OLED updates.
7. Memory monitoring.
8. Software sleep policy.
9. Brief cooperative yields.

Adapter maintenance continues even when the action queue is empty.

Roku key releases and Denon receive draining must not depend on the arrival of another user action. LG SSAP response processing likewise continues independently of queue depth.

### 3.2 Independent operating modes

| Switch | Open / HIGH | Grounded / LOW |
|---|---|---|
| GP17 | SERVICE | DEVICE |
| GP18 | RUN | CONFIG |

GP17 establishes filesystem ownership at cold boot.

GP18 controls the management HTTP listener during operation.

Changing filesystem ownership requires a full power cycle.

Ctrl+D performs a CircuitPython soft reboot and is not equivalent to a cold boot for filesystem ownership.

| Combination | Behavior |
|---|---|
| SERVICE + CONFIG | Browser inspection and action testing; persistent saves disabled |
| SERVICE + RUN | USB owns filesystem; listener disabled |
| DEVICE + CONFIG | Persistent browser saves permitted |
| DEVICE + RUN | Normal physical remote operation |

The physical equipment Power Toggle is independent of both operating-mode switches.

### 3.3 Physical event polling

The physical coordinator polls:

- Room selector.
- Momentary buttons.
- Volume encoder.
- Custom Action encoder.
- Relevant operating-mode and gesture state.

The room selector requires a valid input and approximately 50 ms stability.

Ordinary momentary buttons use 30 ms debounce.

Navigation and skip buttons use 30 ms press debounce and 10 ms release debounce.

The encoder driver reports completed rotary movements.

The physical coordinator translates those movements into generic actions.

The browser Test Remote's room selection is independent of the physical selector.

### 3.4 Cooperative scheduling limitation

Synchronous network operations can delay subsequent GPIO polling.

A nominal 1 ms physical polling target does not guarantee capture of every electrical transition.

The scheduler cannot preempt a socket operation that has already blocked inside CircuitPython or its networking implementation.

Reducing unnecessary validation, logging, and allocation overhead improves scheduler availability without introducing threads or parallel execution.

Chapter 18 introduces cooperative transport
continuation for incomplete network operations.

Eligible independent commands may complete while
another command remains pending.

The scheduler still cannot preempt an individual
native socket or TLS operation.

The configured polling interval is a minimum
scheduling delay, not a guaranteed service
frequency.

**Cooperative concurrency, not parallelism.**

---

## 4. Wi-Fi, Endpoints, and Socket Ownership

CircuitPython `wifi.radio` and `socketpool` provide network access.

Wi-Fi credentials belong in private `settings.toml`, not public examples.

The development installation has used:

```text
http://192.168.50.12:9090/
http://192.168.50.12:9090/remote.html
```

These addresses are installation-specific.

### 4.1 Networking responsibilities

The operational firmware has six principal networking responsibilities:

1. Inbound management HTTP.
2. Generic outbound HTTP.
3. Persistent Denon TCP.
4. Roku ECP transport and held-key management.
5. LG authenticated control and pointer WebSockets.
6. Wake-on-LAN UDP magic packets.

These mechanisms have different requirements and deliberately different transport policies.

### 4.2 Socket ownership

| Component | Socket behavior |
|---|---|
| Management HTTP | Listening socket and one active client |
| Generic HTTP | Fresh TCP connection per request |
| Denon | One persistent receiver connection and associated readiness poller |
| Roku | Reusable persistent HTTP connection for selected operations |
| LG webOS | One active endpoint/key identity, control and pointer sessions using shared WS/WSS transport |
| LG pairing | Separate temporary WS or WSS session using shared transport |
| Shared WebSocket transport | Per-connection socket, optional TLS wrapper, retained raw socket, readiness poller, and bounded receive storage |
| Wake-on-LAN | Temporary UDP socket per command |

The generic HTTP transport reuses its SocketPool object rather than its individual TCP connections.

The Denon adapter owns its persistent socket, readiness poller, bounded receive buffer, and independent command-pacing and receive-maintenance state.

The Roku adapter owns persistent HTTP resources and logical held-key state.

LG owns authenticated session identity, application policy, SSL context reuse, and bounded pending response metadata. The shared WebSocket transport owns the individual connection resources, including readiness registrations, socket wrappers, and underlying raw sockets.

Wake-on-LAN retains no persistent socket or response state.

Management HTTP does not own outbound equipment sockets.

### 4.3 Independent tuning

Management HTTP and outbound equipment communication should be tuned independently.

The management interface prioritizes reliable administrative transactions and bounded resource use.

Physical remote operations prioritize responsiveness and predictable command execution.

Chapter 12 management HTTP changes did not alter the established outbound Roku, Denon, or generic HTTP transport timing policies.

Do not change working outbound transport settings merely to investigate an inbound management failure.

---

## 5. Inbound Management HTTP

**Modules:** `clonker/net/web.py`, `clonker/net/web_diag.py`, `clonker/main.py`  
**Port:** 9090  
**Availability:** CONFIG mode only  
**Model:** Cooperative single-client listener.

The server accepts one client, receives a bounded request, prepares a response, transmits it incrementally, and closes the connection.

It is not a concurrent web server.

### 5.1 Operational limits

| Setting | Value |
|---|---:|
| Maximum request size | 18432 bytes |
| Maximum header size | 2048 bytes |
| Maximum configuration size | 16384 UTF-8 bytes |
| Configuration POST body allowance | 16640 bytes |
| Pairing POST body limit | 512 bytes |
| Receive chunk | 128 bytes |
| Send chunk | 1024 bytes |
| Minimum send interval | 50 ms |
| Completed-response close grace | 250 ms |
| Silent-client timeout | 200 ms |
| Active-client timeout | 4 seconds |
| Management polling target | 1 ms |
| Listener restart delay | 5 seconds |

The request capacity includes HTTP framing and headers.

Configuration storage capacity and HTTP request capacity are separate limits.

The application-level timeout cannot interrupt a lower-level socket call that is already blocked.

### 5.2 Management routes

| Request | Responsibility |
|---|---|
| `GET /` | Configuration editor |
| `GET /remote.html` | Browser Test Remote |
| `GET /api/config` | Active configuration and response metadata |
| `POST /api/config` | Revision-protected configuration save |
| `GET /api/clock` | Clock source and timestamp |
| `POST /api/clock?utc=...` | Browser-provided UTC reference |
| `POST /api/action?room=...&action=...` | Admit an action to the shared queue |
| `GET /api/flight-recorder` | Download latest diagnostic snapshot |
| `GET /api/flight-recorder?backup=1` | Download previous snapshot |
| `GET /api/flight-recorder?backup=2` | Download older snapshot |
| `GET /api/flight-recorder?backup=3` | Download oldest retained snapshot |
| `POST /api/pair/begin` | Begin temporary device pairing |
| `POST /api/pair/status` | Retrieve pairing status and bounded device responses |
| `POST /api/pair/take` | Retrieve acquired credential and release session |
| `POST /api/pair/cancel` | Release session and discard temporary pairing data |

An action response reporting `queued` means admission to the Dumb Queue™.

It does not establish command transmission or actual equipment execution.

### 5.3 Configuration API metadata

The configuration GET response includes:

- Active schema version.
- Configured rooms.
- Current revision.
- Filesystem writability.
- Device-type registry metadata.

The response-only fields are:

```text
revision
filesystem_writable
device_types
```

These fields are not persisted as part of the configuration schema.

The GET response exports active RAM configuration, not an independent disk verification. Remove these three fields and sanitize client keys and equipment MAC addresses before publishing recipes.

The browser submits the proposed configuration and expected revision.

The firmware remains the authoritative validator.

### 5.4 Bounded response streaming

Static HTML is streamed from flash.

The server retains the response header and current file chunk rather than constructing the entire HTML response in RAM.

Dynamic API responses retain separate HTTP header
and encoded payload buffers.

The connection state tracks:

- Current send buffer.
- Pending dynamic payload or static file stream.
- Buffer offset.
- Total transmitted bytes.
- Expected response size.
- Connection timing.
- Response construction timing.

Chapter 8 introduced static streaming to reduce
unnecessary large HTML allocations.

Chapter 12 increased management send chunks from
128 to 512 bytes.

Chapter 14 increased send chunks to 1,024 bytes,
introduced cooperative send pacing and close grace,
and eliminated the combined dynamic response buffer.

These changes reduce allocation pressure and bound
application-level work without intentionally sleeping
inside the HTTP polling path.

They do not guarantee bounded native socket execution.

### 5.5 Connection-level recovery

Expected nonblocking `EAGAIN` conditions are ordinary control flow.

Receive and send errors normally terminate the affected client transaction.

A failed client does not automatically require rebuilding the listening socket.

For allocation failures escaping `web.poll()`:

1. The scheduler catches `MemoryError`.
2. The active HTTP transaction is discarded.
3. Request, response, file, and client references are released.
4. Normal diagnostic formatting is bypassed where appropriate.
5. Garbage collection runs after cleanup.
6. The application continues.

Unexpected listener errors use a separate teardown and delayed-restart mechanism.

### 5.6 Listener lifecycle

Entering CONFIG starts the management listener.

Entering RUN stops it.

Unexpected listener startup or accept failures are logged.

The scheduler retries listener startup after approximately five seconds while CONFIG remains enabled.

Leaving CONFIG resets the retry deadline.

Earlier fault-injection tests verified:

- Recovery from simulated allocation failures.
- Recovery from unexpected accept failures.
- Recovery from an initial listener startup failure.
- Normal CONFIG → RUN → CONFIG transitions.

These tests establish the intended recovery control flow.

They do not guarantee recovery from every underlying Wi-Fi or socket-stack condition.

### 5.7 Connection diagnostics

`net/web_diag.py` records useful connection-level measurements, including:

- Request route.
- Request size.
- Response construction duration.
- Expected response size.
- Bytes transmitted.
- Send attempts.
- Successful sends.
- EAGAIN occurrences.
- Zero-byte sends.
- Longest individual send duration.
- Slow-send count.
- Connection closure reason.
- Total elapsed time.

Representative output:

```text
WEB DIAG: close=complete, route=...
WEB DIAG: send_calls=..., send_ok=..., EAGAIN=...
WEB DIAG: send_max=...ms, send_slow=...
```

A `close=complete` entry establishes completion through the server's socket interface.

It does not prove that the browser rendered the response.

Detailed management diagnostics are retained for
future investigation of intermittent socket failures.

Allocation-failure diagnostics additionally identify
the processing stage, available Python heap before
and after cleanup, and cleanup failures.

### 5.8 Security

The management service has no application-level authentication or HTTPS.

It is intended for a trusted LAN.

Do not expose it directly to the public internet.

Operational LG client keys are stored in configuration. Protect management access and exported files; the configuration GET response includes stored keys.

Integrated pairing may also return temporary device responses containing authentication credentials.

Protect the pairing dialog, copied credentials and any screenshots containing client keys.

The management HTTP connection remains unencrypted even when the outbound television connection uses WSS.

Pairing session identifiers provide session association, not authentication. Credential-bearing response text must not enter ordinary application logs or diagnostic snapshots.

---

## 6. Configuration Persistence and Memory Management

**Module:** `clonker/device_config.py`

The configuration engine owns:

- Schema validation.
- Canonical serialization.
- Active validated RAM configuration.
- Revision protection.
- Disk consistency checks.
- Verified persistence.
- Backup rotation.
- Configuration activation.

See [Configuration](CONFIGURATION.md) for the complete schema and persistence contract.

### 6.1 Validate at trust boundaries

Full configuration validation constructs normalized configuration objects.

Repeated validation of already trusted configuration creates unnecessary processing and allocation pressure.

Chapter 8 demonstrated this problem in physical-control paths.

Chapter 12 demonstrated a related problem during configuration saves.

The architectural rule is:

**Validate at trust boundaries, not repeatedly throughout the application.**

Runtime consumers use controlled, read-only accessors to validated configuration.

They must not reconstruct the entire configuration merely to resolve a device or command.

### 6.2 Optimized save pipeline

The Chapter 12 save pipeline:

1. Reclaims temporary allocations.
2. Validates the incoming configuration.
3. Serializes the validated object.
4. Reclaims temporary validation and serialization allocations.
5. Loads and validates the existing primary.
6. Checks disk consistency.
7. Prepares replacement adapter selections.
8. Writes and verifies the temporary file.
9. Rotates backups and installs the primary.
10. Verifies the installed bytes.
11. Activates the replacement configuration.

An unchanged save exits without rewriting flash or replacing active routing state.

Temporary and installed file verification uses bounded 512-byte comparisons.

Already validated serialized data does not require another full JSON parse and validation merely to establish byte equality.

### 6.3 Intentional garbage collection

Two explicit `gc.collect()` calls remain in the production save pipeline:

- At save entry.
- After incoming validation and serialization, before loading the existing primary.

These are intentional administrative memory-management boundaries.

They are not periodic garbage collection in the latency-sensitive physical-control path.

Do not remove or relocate them without regression testing.

### 6.4 Configuration activation

After a successful changed save:

- Existing adapter sessions are retired.
- Prepared adapter selections become active.
- The validated RAM configuration is published.
- Physical configuration-dependent gesture state is cleared.
- Pending actions are canceled.
- Volatile toggle histories are reset.

Session retirement is best effort.

An unchanged save preserves sessions, queue state, and toggle histories.

### 6.5 Persistence versus acknowledgment

Configuration persistence and HTTP response delivery are separate operations.

The primary file may be successfully installed and activated even if the browser does not receive the save acknowledgment.

The browser must not automatically replay a configuration POST following an uncertain outcome.

Instead, reload the active configuration and revision when management HTTP becomes available.

Determine whether the intended change was persisted before attempting another save.

### 6.6 Chapter 12 memory investigation

Temporary `SAVE MEM` checkpoints measured free heap at selected save-processing boundaries.

One successful save entered the pipeline with only 32160 bytes of free heap.

The first explicit garbage collection increased free heap to 243808 bytes.

The second collection reclaimed a further 39456 bytes before disk validation.

These measurements demonstrated substantial reclaimable temporary allocations.

They did not establish a persistent memory leak in CircuitPython or its JSON implementation.

### 6.7 Repeated-save endurance

Twenty consecutive changed browser saves succeeded without rebooting or manually refreshing.

The test covered Room 3 Save Tests 8 through 27.

Selected free-heap measurements:

| Checkpoint | Save 8 | Save 13 | Save 20 | Save 27 |
|---|---:|---:|---:|---:|
| After GC1 | 243808 | 235072 | 236400 | 236416 |
| After GC2 | 230016 | 221280 | 222608 | 222624 |
| After disk validation | 175376 | 166672 | 167984 | 168016 |
| After activation | 142048 | 133376 | 134752 | 134784 |

The initial reduction in available heap did not continue progressively.

The final two sampled post-collection measurements differed by only 16 bytes.

No progressive heap depletion was evident in these samples.

### 6.8 Save performance

Representative measured save durations:

| Implementation | Save duration |
|---|---:|
| Earlier instrumented implementation | 2361.7 ms |
| Optimized implementation with targeted GC | 1345.1 ms |

The final sampled save was approximately 43% shorter.

Three additional changed saves succeeded after removal of temporary memory diagnostics.

Post-cleanup configuration save durations were approximately 1.3–1.4 seconds.

Subsequent configuration GET requests completed in approximately 0.4 seconds.

Production `CONFIG PERF` timing remains enabled.

Temporary `SAVE MEM` checkpoints were removed.

### 6.9 Evidence limits

The repeated-save allocation failure was substantially improved under the tested conditions.

Heap fragmentation remains a plausible contributor to earlier allocation failures but was not directly measured.

A CircuitPython JSON memory leak has not been demonstrated.

The intermittent management socket-send stall remains unresolved and must not be conflated with the improved save-memory behavior.

---

## 7. The Dumb Queue™

**Module:** `clonker/actions.py`

The Dumb Queue™ is the shared execution mechanism for physical and browser actions.

Its responsibilities include:

- Action admission.
- Bounded pending work.
- Eligibility and ordering.
- Command resolution.
- Adapter readiness.
- Execution.
- Custom Action progression.
- Failure cancellation.

### 7.1 Capacity and identity

The queue holds up to 128 entries.

Ordinary tasks identify the room and action.

Custom Action tasks additionally retain step progression and eligibility timing.

Explicit physical hold events retain their original validated device and command references.

The queue does not persist pending work across reboot.

### 7.2 Eligibility

The first eligible task is selected.

A task waiting for a future deadline does not block immediate eligible work.

If the selected adapter is not ready, the task remains pending rather than allowing later eligible work to overtake it.

At most one eligible queued command executes per action poll.

### 7.3 Fundamental actions

Fundamental actions resolve their typed device and protocol-aware command from active validated configuration.

Selected blank commands and missing required endpoints produce intentional no-ops. Wake-on-LAN does not require an endpoint.

Disabled device types must not silently fall back to generic HTTP.

### 7.4 Toggle histories

Power and mute toggles use independent ON and OFF command objects.

The dispatcher tracks next-direction history by room and action.

Successful execution advances the history. For LG SSAP and Wake-on-LAN, successful transmission is the completion boundary, not confirmation of equipment state.

Immediate failure or an intentional no-op does not advance history. A later asynchronous LG failure does not roll back history already advanced.

A changed configuration save or reboot resets the history.

The remote does not query actual equipment state to determine toggle direction.

### 7.5 Custom Actions

A Custom Action occupies one queue task while progressing through its ordered steps.

Each step executes one configured command.

After successful completion, a nonfinal step establishes its next monotonic eligibility deadline. For LG SSAP and Wake-on-LAN, this deadline begins at successful transmission.

Other eligible work may execute during the wait.

Existing Roku and Denon Custom Action steps retain ordinary single-command HTTP behavior.

They do not implicitly acquire specialized hold or repeat behavior.

LG SSAP and pointer steps use the LG adapter. Wake-on-LAN steps use the shared UDP transport and need no endpoint or client key.

### 7.6 Failure policy

An execution exception cancels remaining pending work.

Unfinished Custom Actions are canceled.

New work may subsequently be admitted.

Uncertain commands are not automatically replayed.

Adapter-specific key-release cleanup is a separate safety mechanism.

A failed command may already have reached the equipment.

Blind replay could duplicate the intended action.

LG asynchronous rejection or response timeout retires the affected session and propagates an adapter/error pair through the coordinator to the main loop, which calls `actions.fail_async()`. Remaining queued work is canceled. Commands already transmitted are neither replayed nor rolled back. Idle socket failures without pending requests do not cancel unrelated work.

### 7.7 Physical hold context

Explicit hold events preserve the device and command associated with the original press.

A later room change must not redirect the release.

When queue capacity temporarily prevents release admission, the physical coordinator retains the necessary release context.

This is gesture bookkeeping, not a second execution queue.

A successful changed configuration save invalidates obsolete gesture state.

---

## 8. Device Registry and Adapter Coordinator

**Modules:**

```text
clonker/devices/device_types.py
clonker/devices/device_adapters.py
```

### 8.1 Device registry

The registry defines device identity, supported command kinds, runtime availability, suggested ports, additional attributes, and pairing capability.

| Type | Command kinds | Runtime |
|---|---|---|
| `generic-http` | HTTP, Wake-on-LAN | Enabled |
| `denon` | HTTP, Wake-on-LAN | Enabled |
| `roku` | HTTP, Wake-on-LAN | Enabled |
| `lg-webos` | SSAP, Pointer, Wake-on-LAN | Enabled |
| `apple-tv` | None | Future |
| `fire-tv` | None | Future |

The registry does not import protocol implementations or establish network connections.

### 8.2 Adapter selection

Config v5 explicitly identifies the device type.

Specialized execution additionally depends on action context and recognized command mappings.

A generic HTTP device does not acquire Denon or Roku specialization solely because its path resembles one of their commands.

### 8.3 Operational execution paths

| Path | Selection | Transport |
|---|---|---|
| `denon-tcp` | Recognized Denon fundamental or Custom Action command | Persistent TCP port 23 |
| `roku-volume-hold` | Recognized Roku fundamental volume | Persistent ECP keydown/keyup |
| `roku-button-tap` | Recognized Roku navigation/skip tap | Persistent ECP keypress |
| `roku-button-hold` | Explicit supported physical hold event | Persistent ECP keydown/keyup |
| `generic-http` | Other compatible operational HTTP commands | Fresh bounded HTTP request |
| `lg-webos` | Compatible LG SSAP and pointer commands | Authenticated WebSockets |
| `wake-on-lan` | Compatible Wake-on-LAN command | UDP magic packet |

Wake-on-LAN is selected by command kind before manufacturer-specific routing, after device availability and compatibility checks.

### 8.4 Recognized Denon commands

Method: GET

```text
/goform/formiPhoneAppDirect.xml?MVUP
/goform/formiPhoneAppDirect.xml?MVDOWN
/goform/formiPhoneAppDirect.xml?MUON
/goform/formiPhoneAppDirect.xml?MUOFF
/goform/formiPhoneAppDirect.xml?MSQUICK1
/goform/formiPhoneAppDirect.xml?MSQUICK2
/goform/formiPhoneAppDirect.xml?MSQUICK3
/goform/formiPhoneAppDirect.xml?MSMOVIE
```

The configured device must explicitly be type `denon`.

Recognized commands select native persistent TCP execution for both Fundamental Actions and Custom Actions, including dynamically resolved toggle commands.

Denon eligibility is evaluated before the generic HTTP Custom Action fallback.

The Denon adapter owns the recognized command translation table.

The `DENON_EXTENDED_TCP` switch controls eligibility of the six additional non-volume commands.

Unrecognized Denon commands continue through generic HTTP.

Existing HTTP configuration representations remain unchanged.

### 8.5 Recognized Roku volume commands

Method: POST

```text
/keypress/VolumeUp
/keypress/VolumeDown
```

The configured device must explicitly be type `roku`.

These mappings select encoder-driven held-volume execution.

### 8.6 Recognized Roku navigation and skip commands

Method: POST

```text
/keypress/Up
/keypress/Down
/keypress/Left
/keypress/Right
/keypress/Rev
/keypress/Fwd
```

Compatible ordinary actions select persistent taps.

Compatible physical hold events select explicit keydown/keyup execution.

### 8.7 Adapter cache

Specialized fundamental selections are cached by:

```text
(room_id, action_id)
```

Physical hold selections use:

```text
("hold", room_id, action_id)
```

The cache is derived from validated configuration.

It is not persisted as equipment state.

Cache preparation and publication are separate operations.

A replacement cache is prepared before changed configuration persistence and published during activation.

### 8.8 Lifecycle interface

The coordinator provides:

- Execution-path resolution.
- Cache preparation and publication.
- Adapter readiness.
- Ordinary command execution.
- Supported physical hold execution.
- Maintenance polling.
- Active-state cancellation.
- Session retirement.
- Pairing adapter selection for enabled device types declaring pairing capability.

The coordinator receives typed device records and protocol-aware command objects.

Protocol-specific behavior remains in the appropriate adapter.

LG readiness checks pending capacity and session-transition constraints without performing network I/O. Power and mute toggles resolve their selected command at dispatch time.

---


## 9. Denon Persistent TCP Adapter

**Module:** `clonker/devices/denon.py`  
**Port:** TCP 23  
**Commands:** `MVUP`, `MVDOWN`, `MUON`, `MUOFF`, `MSQUICK1`, `MSQUICK2`, `MSQUICK3`, `MSMOVIE`  
**Current implementation:** Chapter 20

### 9.1 Established timing and resource limits

```python
TCP_PORT = 23
SOCKET_TIMEOUT = 1.0

MIN_COMMAND_INTERVAL_NS = 50_000_000
RX_POLL_INTERVAL_NS = 50_000_000

RX_BUFFER_SIZE = 256
MAX_RX_READS = 8
```

The configured HTTP endpoint identifies the receiver host.

Recognized native command execution uses TCP port 23 independently of the configured HTTP port.

Command pacing and receive maintenance use
independent monotonic deadlines.

Receive maintenance retains its fixed 50 ms
polling interval.

The nominal volume command interval is 50 ms,
with Chapter 17 adaptive pacing permitting
a minimum interval of 25 ms.

The one-second socket timeout remains unchanged.

#### Chapter 17 adaptive transmission pacing

The Denon adapter adjusts transmission pacing
according to observed encoder detent intervals.

| Parameter | Value |
|---|---:|
| Nominal command interval | 50 ms |
| Minimum command interval | 25 ms |
| Attack threshold | 80 ms |
| Gesture inactivity reset | 200 ms |

The nonlinear Attack Zone progressively reduces
the command interval during rapid rotation.

For a valid detent interval x between 20 and
80 milliseconds, the pacing policy is:

    interval = 50 - 25 * ((80 - x) / 60)^2

The result is bounded between 25 and 50 ms.

Slow rotation retains the nominal interval.

Direction reversal, inactivity and invalid
observation timing restore conservative pacing.

The observation timestamp originates from the
accepted encoder event rather than transport
execution time.

Transmission eligibility remains governed by
the adapter's monotonic pacing deadline.

A command that is not yet eligible for
transmission remains deferred rather than
being transmitted prematurely.

The next transmission deadline is established
following successful transmission.

The algorithm preserves one volume command
per accepted detent.

It does not synthesize volume increments,
implement momentum or automatically replay
uncertain transmissions.

Receive maintenance remains independent of
adaptive command pacing.

Final deterministic adaptive pacing qualification
completed 15/15 checks.

Production battery observations demonstrated
adaptive pacing reaching the configured
25 ms minimum.

The theoretical maximum transmission rate
increases from 20 to 40 commands per second.

This is an adapter pacing limit, not a
guarantee of receiver processing capacity.

**Designed for human gestures, not laboratory rotation.**

### 9.2 Connection ownership and lifecycle

The adapter maintains one persistent receiver connection and its associated readiness poller.

Connection establishment acquires both resources locally before publishing active ownership.

Subsequent commands to the same receiver reuse the existing connection.

An unchanged endpoint uses a fast reuse path without repeatedly parsing and validating its IPv4 address. A changed HTTP port does not require replacing an otherwise reusable connection to the same receiver.

Changing receivers retires the previous connection before establishing the replacement.

Explicit retirement:

1. Detaches the active socket and poller.
2. Clears endpoint identity, connection age and scheduling deadlines.
3. Attempts to unregister the readiness poller.
4. Independently attempts to close the socket.
5. Records best-effort retirement diagnostics.

Repeated retirement is harmless.

Selecting another room does not by itself retire the Denon connection. The connection can remain active while the Clonker operates equipment through other adapters.

No idle-retirement deadline is currently imposed.

The adapter does not maintain a pool of simultaneous receiver connections.

### 9.3 Command pacing and transmission

`ready()` checks the monotonic send deadline.

The dispatcher preserves a selected task when the adapter is not ready.

Native Denon commands are ASCII strings terminated by carriage return.

Chapter 20 generalizes the preallocated payload table:

```python
_TCP_PAYLOADS = {
    command: (command + "\r").encode("ascii")
    for command in TCP_COMMANDS.values()
}
```

Recognized command payloads are encoded once rather than constructed during each transmission.

The `tcp_command()` function translates a recognized HTTP path to its native command.

The `send_command()` function transmits the preallocated native payload.

Successful transmission establishes the next eligible send time.

Volume commands use adaptive pacing between 25 and 50 ms.

Other recognized commands use the standard 50 ms interval and reset volume gesture history.

The send path does not perform receive maintenance before returning success.

Connection establishment and transmission failures propagate through the existing execution failure policy.

Uncertain commands are not automatically retried.

A successful TCP write does not prove that the receiver executed the command.

### 9.4 Receive draining

Persistent Denon connections can accumulate unread responses and unsolicited receiver messages.

Earlier firmware did not sufficiently drain this data.

Chapter 11 added receive draining and periodic adapter maintenance following an observed freeze during heavy volume use.

Aggressive subsequent volume testing did not reproduce that freeze.

Before Chapter 17, receive maintenance was invoked by the adapter coordinator on every awake application iteration and immediately following successful volume transmission.

The previous implementation repeatedly:

- Changed the socket to nonblocking mode.
- Attempted one or more receives.
- Handled expected empty-receive exceptions.
- Restored the normal socket timeout.

This occurred even when no incoming receiver data was available.

Because the Denon connection could remain open throughout extended idle periods, the cumulative cost of this maintenance was substantially greater than the cost associated with actual volume commands.

Chapter 17 replaced this behavior with independently paced readiness-based maintenance.

The production receive path now:

1. Returns immediately when no connection exists.
2. Returns immediately when the receive-service deadline has not arrived.
3. Advances the independent receive-service deadline.
4. Checks socket readiness using the registered poller.
5. Returns without attempting a receive when no data is ready.
6. Temporarily selects nonblocking mode when readable data exists.
7. Performs at most eight receive attempts using the preallocated 256-byte buffer.
8. Checks readiness before each additional receive.
9. Restores the normal socket timeout after successful draining.

Readiness remains advisory. Defensive handling of EAGAIN and EWOULDBLOCK remains in place.

Readiness error flags, unexpected receive exceptions and end-of-stream conditions retire the affected connection.

Receive maintenance does not depend on queue depth or the arrival of another volume command.

Receive draining is transport maintenance. It does not establish an authoritative receiver-state model or correlate incoming status with pending application requests.

### 9.5 Historical performance verification

Live Denon TCP volume execution passed following the Chapter 12 typed-adapter redesign.

Representative observations included:

- Initial volume command: approximately 104 ms.
- Subsequent command on the existing connection: approximately 3 ms.

During the later management socket investigation:

- Initial connection and command: approximately 204 ms.
- Subsequent commands: approximately 2.6–2.8 ms.

These measurements are observations, not guaranteed latencies.

### 9.6 Chapter 17 production baseline

Before modifying the adapter, representative battery-powered production measurements were captured using the existing implementation.

The baseline session ran for approximately 7 minutes and 32 seconds.

Observed transport behavior included:

| Metric | Original implementation |
|---|---:|
| Successful volume transmissions | 56 |
| Connections established | 1 |
| Connection reuses | 55 |
| Received bytes | 723 |
| Transport failures | 0 |
| Connection retirements | 0 |
| Connection age at snapshot | Approximately 6m 16s |

Representative idle application measurements included:

- Physical polling gap: approximately 3.52–3.54 ms.
- Application loop execution: approximately 2.20–2.28 ms.
- Approximately 283 application iterations per second.
- Final adapter maintenance average: approximately 0.266 ms.

The original adapter was already operational and reliable during this session.

The optimization objective was to reduce unnecessary maintenance overhead without compromising established responsiveness or persistent connection behavior.

### 9.7 Comparative receive-maintenance laboratory

**Test:** `firmware/tests/test_denon_rx_maintenance.py`

Five strategies were compared using native TCP connections to an actual Denon receiver.

| Case | Receive-maintenance strategy |
|---|---|
| A | Direct nonblocking receive on every maintenance call |
| B | Readiness check on every maintenance call |
| C | Readiness check at 10 ms intervals |
| D | Readiness check at 20 ms intervals |
| E | Readiness check at 50 ms intervals |

Each case established a fresh connection, performed a 30-second idle phase, transmitted 20 alternating volume commands with 50 ms pacing, and explicitly retired its connection.

The standalone laboratory used a nominal 3.5 ms application iteration target, a 256-byte receive buffer, bounded receive processing, and periodic garbage collection.

All five cases completed successfully.

#### Idle measurements

| Metric | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| Maintenance calls | 9201 | 9353 | 9565 | 9606 | 9642 |
| Readiness checks | 0 | 9353 | 2394 | 1374 | 570 |
| Receive attempts | 9201 | 0 | 0 | 0 | 0 |
| Empty-receive exceptions | 9201 | 0 | 0 | 0 | 0 |
| Socket timeout changes | 18402 | 0 | 0 | 0 | 0 |
| Total maintenance time (ms) | 1328.16 | 1058.21 | 492.25 | 420.17 | 380.80 |
| Average maintenance call (ms) | 0.1443 | 0.1131 | 0.0515 | 0.0437 | 0.0395 |
| Maintenance duty fraction | 4.43% | 3.53% | 1.64% | 1.40% | 1.27% |

#### Active measurements

| Metric | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| Successful commands | 20 | 20 | 20 | 20 | 20 |
| Receive attempts | 936 | 22 | 22 | 22 | 22 |
| Successful receives | 22 | 22 | 22 | 22 | 22 |
| Empty-receive exceptions | 914 | 0 | 0 | 0 | 0 |
| Socket timeout changes | 1828 | 44 | 44 | 40 | 36 |
| Total maintenance time (ms) | 144.41 | 113.01 | 58.59 | 51.03 | 41.44 |
| Average send time (ms) | 0.424 | 0.415 | 0.389 | 0.395 | 0.385 |

Relative to direct receive maintenance, the 50 ms readiness-based strategy demonstrated:

- Approximately 71.3% lower idle maintenance time.
- Elimination of empty-receive exceptions during both phases.
- Approximately 97.6% fewer active receive attempts.
- Approximately 98.0% fewer active socket timeout changes.
- Lower observed transient Python heap pressure.

The laboratory did not demonstrate a meaningful transmission latency penalty from independently paced receive maintenance.

The 50 ms strategy was selected for production.

The existing 50 ms command-pacing interval was retained rather than optimized simultaneously.

These measurements include standalone instrumentation overhead and do not represent identical full-application workloads. Case A approximates the earlier periodic receive behavior but does not reproduce its additional immediate post-transmission receive call.

No battery-runtime improvement is inferred directly from these processing-time measurements.

### 9.8 Chapter 17 production implementation

The production adapter was updated following the comparative laboratory.

Changes included:

- Explicit socket and readiness-poller ownership.
- Independent resource retirement.
- Local resource acquisition before publishing active connection state.
- Cleanup before failure diagnostics.
- Independent receive-maintenance and command-pacing deadlines.
- Readiness checks before bounded nonblocking receives.
- Removal of immediate post-transmission receive maintenance.
- Preallocated command payloads.
- Efficient unchanged-endpoint reuse.
- Expanded transport diagnostics.

The following remained unchanged:

- Native TCP port 23.
- One-second socket timeout.
- 50 ms command pacing.
- Persistent connection reuse without an idle deadline.
- Shared dispatcher and Dumb Queue.
- Existing configuration schema and command mappings.
- Roku, LG webOS and generic HTTP implementations.
- CircuitPython version and validated initial heap configuration.

No additional shared TCP module was introduced.

The Denon adapter remains a self-contained reference implementation for simpler persistent TCP command transports.

### 9.9 Battery-powered production regression

Two production regression sessions exercised the optimized adapter on battery power using the everyday Roku/Denon recipe.

The first session also exercised LG WSS control and idle retirement. The second exercised extended operation and Denon/Roku coexistence without active LG sessions.

| Metric | Session 1 | Session 2 |
|---|---:|---:|
| System uptime | 4m 06s | 15m 48s |
| Persistent Denon connection age | 2m 50s | 8m 11s |
| Connections established | 1 | 1 |
| Connection reuses | 32 | 48 |
| Successful volume transmissions | 33 | 49 |
| Receive-maintenance services | 3129 | 9307 |
| Readiness checks | 3256 | 9750 |
| Receive attempts | 127 | 443 |
| Successful receives | 127 | 443 |
| Received bytes | 2015 | 6606 |
| Empty-receive exceptions | 0 | 0 |
| Transport failures | 0 | 0 |
| Connection retirements | 0 | 0 |
| Peak queue depth | 1 | 1 |

Combined production observations included 13006 readiness checks, 570 actual receive attempts and zero empty-receive exceptions.

Representative PERF measurements:

| Metric | Session 1 | Session 2 |
|---|---:|---:|
| Average Denon TCP send | 0.49 ms | 0.51 ms |
| Average Denon total | 0.90 ms | 0.92 ms |
| Average physical polling gap | 3.28 ms | 2.90 ms |
| Average application loop execution | 2.04 ms | 1.68 ms |

The second session's representative application execution time was approximately 25% lower than the original approximate 2.24 ms baseline.

These are representative reporting windows rather than controlled identical workloads.

The user reported noticeably improved physical volume knob responsiveness.

The current recipe uses Denon TCP volume in the Den and Roku volume control in the Sunroom. Consequently, these sessions exercised cross-adapter coexistence rather than replacement of one Denon receiver connection with another.

Receiver replacement was qualified separately.

### 9.10 Connection lifecycle qualification

**Test:** `firmware/tests/test_denon_switching.py`

The earlier receiver-switching experiment was modernized to import and exercise the actual production Denon adapter without modifying the everyday configuration.

The qualification passed all 12 cases:

| Case | Result |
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

The send failure was induced by deliberately closing the underlying socket while the adapter retained its ownership references. The subsequent transmission produced OSError 9.

The receive failure was induced by temporarily replacing the readiness helper with a function that raised an OSError. The actual socket and poller remained available to the production cleanup path.

Both failures retired the active connection without automatically replaying the failed command.

Subsequent explicitly requested volume commands established fresh connections and completed successfully.

Final diagnostics included:

| Metric | Result |
|---|---:|
| Connections established | 5 |
| Connection retirements | 5 |
| Successful volume transmissions | 6 |
| Intentional send failures | 1 |
| Intentional receive failures | 1 |
| Connect failures | 0 |
| Socket close errors | 0 |
| Poller unregister errors | 0 |
| Readiness checks | 115 |
| Successful receives | 12 |
| Empty-receive exceptions | 0 |
| Active socket | False |
| Active poller | False |

Representative connection and recovery measurements:

| Operation | Time |
|---|---:|
| Initial Den connection | 102.1 ms |
| Switch to Sunroom | 102.9 ms |
| Switch back to Den | 102.1 ms |
| First transmission after send failure | 102.33 ms |
| First transmission after receive failure | 102.57 ms |

Recovery required no Clonker reboot, automatic retry loop or additional explicit garbage collection.

The controlled qualification establishes the tested production cleanup and reconnection behavior. It does not establish exhaustive native network failure coverage.

### 9.11 Memory observations

The comparative receive-maintenance laboratory demonstrated lower transient heap pressure with readiness-based receive maintenance.

An isolated 4096-byte difference appeared during the final laboratory case, before its idle measurement phase.

The complete laboratory began with 381808 free bytes and ended with 377424 free bytes, a difference of 4384 bytes.

The subsequent connection lifecycle qualification began with 382304 free bytes and ended with 378160 free bytes, a difference of 4144 bytes.

Both experiments therefore exhibited a residual difference close to 4096 bytes.

Similar allocation-sized discrepancies have been observed during earlier CircuitPython networking investigations.

These measurements do not establish a common underlying cause, permanent native resource retention or a progressive memory leak.

Further investigation of this isolated discrepancy was deferred in the absence of demonstrated operational consequences.

During the second production regression:

| Measurement | Free heap |
|---|---:|
| Startup baseline | 252352 bytes |
| RUN memory sample at 15m 03s | 240864 bytes |
| RUN exit at 15m 25s | 239072 bytes |
| Final CONFIG snapshot | 69184 bytes |

The substantially lower final CONFIG measurement occurred after leaving RUN mode and enabling the management interface.

The final snapshot is not necessarily a post-collection measurement and must not be interpreted as evidence of a Denon transport leak.

The separate CONFIG memory and socket-send investigations remain unresolved.

### 9.12 Diagnostics and interpretation

The Denon transport snapshot includes:

- Active socket and poller state.
- Connected receiver identity and connection age.
- Last successful transmission age.
- Remaining command-pacing delay.
- Configured pacing and receive-service intervals.
- Connection establishment and reuse counters.
- Transmission success and failure counters.
- Receive services, readiness checks and readiness hits.
- Receive drains, attempts, successful reads and empty exceptions.
- Received byte count.
- Receive failures.
- Connection retirements and cleanup errors.
- Latest recorded error and retirement reason.

Counters describe activity within the current runtime.

A readiness hit does not necessarily imply a successful receive.

Retirement diagnostics describe the latest recorded event rather than a complete connection history.

Following Chapter 17, the `denon.total` PERF measurement covers the transmission path, including connection establishment or reuse where applicable, but no longer includes immediate receive maintenance.

Historical and current timing measurements must be interpreted with that changed measurement boundary in mind.

The shared `adapter.exec` measurement continues to include cooperative adapter maintenance.

### 9.13 Failure policy and remaining boundaries

The adapter retires its connection after applicable connection, transmission or receive failures.

Synchronous execution failures propagate through the existing queue failure policy.

Background Denon receive-maintenance failures retire the connection and propagate to the main loop's existing adapter-maintenance exception handling.

This is distinct from the LG adapter's asynchronous application-response failure mechanism.

The Denon adapter does not automatically replay previously transmitted commands or establish authoritative receiver state.

It does not:

- Interpret every unsolicited Denon message.
- Maintain simultaneous connections to every configured AVR.
- Guarantee actual receiver execution after a successful TCP write.
- Guarantee strictly nonblocking behavior for every native networking operation.
- Provide exhaustive qualification of all possible native network failures.

Chapter 17 concludes the Denon optimization with the updated production implementation retained and extended everyday operation continuing.

Further changes require new evidence or a specific demonstrated requirement.

**Reuse the connection. Bound the maintenance. Retire resources explicitly. Never replay uncertainty.**

### 9.14 Chapter 20 — D1: The Denon Gets Promoted

The existing persistent TCP adapter now supports eight recognized Denon commands rather than only volume commands.

The permanent eligibility switch is:

    DENON_EXTENDED_TCP = True

Disabling the switch restores volume-only TCP eligibility.

The adapter retains its existing cooperative connection establishment, blocking transmission, readiness-based receive maintenance and explicit resource ownership.

Adaptive pacing remains exclusive to MVUP and MVDOWN.

Other recognized commands use the standard 50 ms command interval and reset the adaptive volume gesture history.

FR83 recorded:

| Metric | Result |
|---|---:|
| Successful TCP transmissions | 80 |
| Connection establishments | 3 |
| Connection reuses | 77 |
| Receiver-change retirements | 2 |
| Connection failures | 0 |
| Transmission failures | 0 |
| Receive failures | 0 |
| Close errors | 0 |
| Average native send duration | 0.498 ms |
| Maximum native send duration | 0.641 ms |
| Adaptive volume pacing samples | 30 |
| Received status bytes | 5256 |

The complete functional regression passed in both development rooms, including volume, mute, Quick Select Custom Actions, Audio Cycle and receiver switching.

The retained Flight Recorder log independently confirms native MUON and MUOFF execution.

D1 remains enabled in production.

No configuration schema or recipe changes were required.

The test did not exercise LG WSS and therefore does not establish an improvement in Gremlin reliability.

---

## 10. Roku Persistent HTTP Transport

**Adapter:** `clonker/devices/roku.py`  
**Transport:** `clonker/net/http_transport.py`

The Roku adapter uses a code-defined transport policy.

Selected ECP operations use persistent HTTP.

Other compatible commands retain ordinary generic HTTP execution.

### 10.1 Established timing

| Parameter | Value |
|---|---:|
| Per-operation socket timeout | 500 ms |
| Total request deadline | 1.5 seconds |
| Connection reuse window | 1 second |
| Failed-release retry delays | 500 ms, then 2 seconds |

The current adapter constants remain authoritative.

### 10.2 Persistent connection behavior

A successful request may leave the connection eligible for reuse.

Repeated compatible requests can avoid a new TCP connection.

Idle or obsolete connections are retired.

Endpoint changes require appropriate connection replacement.

Transport failures close or invalidate the affected connection.

The adapter does not automatically replay uncertain navigation taps or keydown commands.

### 10.3 Navigation and skip taps

Recognized navigation and skip commands use persistent ECP keypress requests.

Examples:

```text
POST /keypress/Right
POST /keypress/Left
POST /keypress/Fwd
POST /keypress/Rev
```

Persistent reuse improves repeated button responsiveness without changing the fundamental action vocabulary.

### 10.4 Verified performance

Earlier November 18 testing measured:

- New connection taps: approximately 135–146 ms.
- Reused connection taps: approximately 34–43 ms.

Chapter 12 regression testing measured:

- New connection tap: approximately 141 ms.
- Reused taps: approximately 38–39 ms.

Later testing during the management socket investigation measured reused taps at approximately 36–44 ms.

The typed configuration redesign did not introduce an evident regression in these sampled operations.

---

### 10.5 Chapter 17 transport extraction and eligibility

The adapter owns ECP command selection, hold state, and release recovery. The shared HTTP module owns request construction, socket lifecycle, bounded transmission and response processing. Roku owns its `PersistentConnection` instance; there is no global connection manager.

Recognized fundamental Home, Back, Select, Play/Pause and Roku VolumeMute keypresses now use persistent HTTP in addition to navigation, skip and volume operations. Ordinary taps resolve through `roku-tap`, separately from hold-capable `roku-button-tap`. Matching requires the expected action, POST method and ECP path. Ordinary taps do not acquire native hold behavior. Power, Custom Action HTTP steps and unmatched commands retain generic execution.

Persistent connection reuse remains limited to one second. Retirement detaches obsolete state before closing the socket. Failed commands are not replayed. Volume release, physical-button release and persistent maintenance are independently attempted so one failure does not suppress the other maintenance paths.

Live two-endpoint recovery testing measured approximately 136.7 ms for fresh requests and 36.2 ms for reused requests. A subsequent battery run recorded 58 successful persistent requests, including 36 reused connections, with no transport or cleanup failures. The retained log explicitly confirmed Back through the new ordinary-tap route. This run did not exercise Denon or LG networking and does not independently establish every newly eligible command's live behavior.

### 10.6 Chapter 18 cooperative Roku execution

Roku persistent taps, volume commands, physical
holds, and release operations now use the shared
cooperative HTTP transaction machinery during
queued application execution.

The existing queued task identifies its incomplete
request.

Maintenance releases use dedicated internal
ownership identities.

The adapter retains a single outstanding HTTP
request slot.

An incomplete request cannot be advanced by
an unrelated command.

Local same-direction volume hold extensions
remain independent of network transmission.

Queue cancellation retires incomplete command-owned
transactions and marks recorded held keys for
defensive release.

An already-active maintenance release can continue.

The existing bounded release recovery policy
remains intact.

Explicit adapter shutdown retains best-effort
synchronous final release behavior.

Full physical-hold, cancellation, Test Remote,
and shutdown regression qualification remains
outstanding.

---

## 11. Roku Encoder-Driven Volume Holds

**Module:** `clonker/devices/roku.py`

In hold mode, the volume adapter converts encoder
movement into temporary Roku ECP key holds.

This avoids one HTTP request per encoder detent.

Chapter 18 additionally provides an individual
keypress comparison mode and a fixed-brake hold
strategy, described in Section 11.10.

### 11.1 Established timing

| Parameter | Value |
|---|---:|
| Initial idle-release duration | 100 ms |
| Minimum adaptive idle-release duration | 60 ms |
| Maximum adaptive idle-release duration | 200 ms |
| Maximum continuous volume hold | 2 seconds |
| Failed-release retry | 500 ms |

These are experimentally selected behavior parameters.

They do not guarantee identical volume changes
across equipment combinations.

#### Chapter 17 adaptive hold duration

The Roku adapter adjusts the idle-release duration
according to observed encoder detent intervals.

The nonlinear attack behavior reduces the duration
during rapid rotation while permitting progressively
longer hold extensions during deceleration.

For a valid observed detent interval x, expressed
in milliseconds, the adaptive policy is:

    duration = 1.5 * x - max(0, 80 - x)^2 / 100

The result is bounded between 60 and 200 ms.

The initial detent uses the 100 ms default.

The observation timestamp represents the encoder
event as accepted for queued execution, rather
than the later transport execution time.

This reduces distortion caused by variable queue
and network delays.

The idle-release deadline is renewed relative to
actual adapter execution time.

Direction reversal, hold release and retirement
reset gesture observation history.

The adapter retains native Roku key-hold behavior
and bounded release recovery.

The algorithm does not attempt to control the
native Roku repeat rate directly.

The shared dispatcher does not calculate the
adaptive hold duration.

Final deterministic hold qualification completed
24/24 checks.

Production battery observations demonstrated
adaptive durations spanning the configured
60 to 200 ms range.

**Fast to Adapt. Fast to Forget.**

### 11.2 First detent

A new direction starts the appropriate held key.

Example:

```text
POST /keydown/VolumeUp
```

Before attempting the keydown transmission, the adapter records:

- Endpoint.
- Direction.
- Hold start time.
- Idle-release deadline.

An uncertain keydown is not automatically replayed. Retaining the hold context permits bounded keyup recovery even when acknowledgment of the original keydown is lost.

### 11.3 Same-direction movement

Additional same-direction detents extend the idle deadline.

No additional HTTP request is required.

The execution log distinguishes a new `keydown` from a local `extended` operation.

Chapter 12 local extension measurements were commonly approximately 0.7–1.0 ms.

### 11.4 Idle release

When encoder activity stops, the idle deadline eventually expires.

Adapter maintenance attempts the corresponding release:

```text
POST /keyup/VolumeUp
```

This maintenance continues independently of queue depth.

### 11.5 Direction reversal

Reversal requires release of the previous key before starting the opposite hold.

Example:

```text
POST /keyup/VolumeUp
POST /keydown/VolumeDown
```

An unresolved release must not knowingly be bypassed by a new opposing hold.

### 11.6 Maximum hold

A continuous volume hold is bounded to approximately two seconds.

Continued rotation can require release and a new hold.

This prevents a single local hold from extending indefinitely.

### 11.7 Failed-release safety

If keyup fails, unresolved held-key state is retained.

Release attempts are paced rather than retried on every scheduler iteration. At most three release attempts are made, with retry delays of 500 ms and 2 seconds. Exhaustion abandons the release and clears local state; it does not establish that the equipment released the key.

This is specialized cleanup behavior, not general action replay.

Network failure can still prevent confirmation that a remote key was released.

### 11.8 Chapter 12 verification

Live Sunroom testing verified:

- Initial volume keydown.
- Same-direction local extensions.
- Direction reversal.
- Idle release.
- Responsive physical operation.

During the later management HTTP investigation, initial volume keydowns were approximately 113–114 ms, with local extensions around 0.7 ms.

### 11.9 Limitations

The adapter does not guarantee:

- One receiver volume step per encoder detent.
- A fixed volume-change rate.
- Zero overshoot.
- Actual receiver volume knowledge.
- Successful release when equipment becomes unreachable.

It is a time-based physical control mechanism, not a volume-position controller.

### 11.10 Chapter 18 experimental volume strategies

The adapter retains three selectable volume-control
strategies using the same shared cooperative HTTP
transport.

Internal code-defined settings select the strategy
at startup:

    VOLUME_MODE = "hold"       # "hold" or "keypress"
    VOLUME_BRAKE = "fixed"     # "adaptive" or "fixed"

| Strategy | Behavior |
|---|---|
| keypress | One individual HTTP volume keypress per admitted detent |
| hold / fixed | Native hold with a fixed 100 ms idle-release duration |
| hold / adaptive | Native hold with the existing nonlinear 60–200 ms adaptive brake |

The brake setting is applicable only to hold mode.

These settings are experimental adapter policies,
not configuration schema fields.

Changing strategies requires restarting the
application.

Individual keypress mode does not create simulated
volume hold state.

It does not require an adaptive braking timer.

Each admitted detent instead retains its own queued
HTTP command.

Rapid rotation may consequently produce a backlog
of commands that continues executing after the
encoder stops or reverses.

The hold strategies reduce this network workload
through inexpensive local extensions.

Both hold strategies retain the existing defensive
release and bounded recovery policies.

The adaptive algorithm remains unchanged.

All three strategies will remain available for
comparative development.

The preferred production strategy is native
hold with a fixed 100 ms idle-release duration.

Hardware qualification demonstrated satisfactory
stopping behavior and direction reversal.

Individual keypress and adaptive braking remain
available for comparative development.

The physical Roku remote continues to exhibit
a faster volume repeat rate than the tested
ECP strategies.

No further production volume-control optimization
is currently planned.

**The Great Roku Volume Experiment™ is complete.**

---

## 12. Roku Physical Navigation and Skip Holds

**Modules:**

```text
clonker/controls/physical.py
clonker/actions.py
clonker/devices/device_adapters.py
clonker/devices/roku.py
```

The four navigation buttons and two skip buttons support specialized Roku tap/hold behavior.

### 12.1 Supported controls

| Action | Roku key |
|---|---|
| `nav-up` | Up |
| `nav-down` | Down |
| `nav-left` | Left |
| `nav-right` | Right |
| `skip-back` | Rev |
| `skip-forward` | Fwd |

Specialization requires a compatible explicitly typed Roku device and recognized POST command.

### 12.2 Press-first behavior

With:

```python
NAV_PRESS_FIRST = True
```

The physical coordinator:

1. Queues an ordinary tap immediately after the debounced press.
2. Promotes a sustained press to a hold after 250 ms.
3. Queues the corresponding release when the button is released.
4. Does not issue an additional command for an ordinary short-press release.

A sustained press may produce an initial movement followed by the native held-key behavior.

This was accepted as a practical tradeoff for immediate tap responsiveness.

### 12.3 Release-first alternative

With `NAV_PRESS_FIRST = False`, the original release-first behavior remains available.

Short presses dispatch on release.

Sustained presses use hold start and release.

The choice affects gesture interpretation rather than the underlying Roku protocol.

### 12.4 Ordinary fallback

A compatible HTTP action without specialized hold support receives one ordinary command.

The firmware does not invent repeat behavior for an arbitrary configured HTTP endpoint. LG pointer commands likewise receive ordinary single-command execution; native LG holds remain deferred.

### 12.5 Preserved gesture context

A physical hold retains its original:

- Room.
- Action.
- Typed device.
- Command object.
- Adapter selection.
- Gesture timing.

Changing rooms while holding a button must not redirect its release.

A temporarily full queue does not justify discarding the original release context.

### 12.6 Configuration-change reset

A changed configuration save clears outstanding physical gestures and pending release bookkeeping.

The dispatcher clears obsolete queued work.

Adapter activation retires existing sessions.

This prevents a pre-save gesture from restarting against obsolete configuration.

### 12.7 Protocol execution

The Roku adapter translates supported events into:

```text
POST /keydown/<key>
POST /keyup/<key>
```

Physical-button hold state is separate from encoder-driven volume hold state.

A maximum hold safety limit bounds continuous remote key activity.

Failed releases use paced, bounded recovery attempts.

If recovery is exhausted, the adapter abandons the
release and clears its local held-key state.

This protects application survivability but does
not confirm that the equipment received a keyup.

Uncertain taps and keydowns are not automatically replayed.

### 12.8 Regression evidence

The Chapter 12 typed physical regression suite passed 129 assertions.

Coverage included:

- Immediate tap behavior.
- Hold promotion.
- Release behavior.
- Navigation and skip controls.
- Room changes during holds.
- Ordinary HTTP fallback.
- Blank commands and endpoints.
- Queue capacity handling.
- Pending release ordering.
- Configuration-change reset.

Live Roku navigation tap and hold execution also passed.

The automated suite and live tests are complementary evidence.

---

## 13. Shared Outbound HTTP

**Module:** `clonker/net/http_transport.py`

The shared HTTP transport provides bounded empty-body
GET and POST requests through a common cooperative
transaction engine, supporting both one-shot and
persistent connection lifecycles.

Synchronous compatibility drivers remain available.

See Section 13.6 for the Chapter 18 implementation
and current timing policy.

### 13.1 Responsibilities

It handles:

- Roku ECP commands not selected for specialized persistent execution.
- Denon HTTP commands.
- Existing Roku and Denon Custom Action steps.
- Other compatible generic HTTP commands.

Each ordinary request uses a fresh TCP connection.

The transport reuses its SocketPool object.

It does not reuse individual ordinary HTTP connections.

### 13.2 Transport policy

Generic HTTP remains intentionally small.

It is not:

- A general-purpose browser.
- A TLS client.
- A comprehensive HTTP library.
- An authenticated session framework.
- A concurrent execution engine.

Current timeout and request-format constants remain defined in `http_transport.py`.

Management HTTP timeout changes must not silently alter outbound transport behavior.

### 13.3 Verified behavior

Chapter 12 live tests exercised generic HTTP power, mute, Home, and Custom Action commands.

Representative observed durations were approximately 110–150 ms.

During the later management socket failure investigation:

- Roku Home completed in approximately 141 ms.
- The Sunroom Movie Custom Action completed its Roku command, cooperative three-second wait, and Denon command.

These results support continued use of the existing outbound transport.

### 13.4 Failure behavior

Transport exceptions propagate to the dispatcher.

Remaining pending work is canceled.

Uncertain commands are not automatically repeated.

A successful HTTP response is not independent confirmation of physical equipment state.

---

### 13.5 Chapter 17 shared transport implementation

The one-shot path uses buffered status-line processing rather than reading one byte at a time. It validates the status and retires the socket without requiring the entire response body. The persistent path consumes a complete bounded response before reuse, validates framing and Content-Length, rejects unsupported transfer encoding and unexpected trailing bytes, and honors connection-close semantics.

Both paths share endpoint validation, SocketPool access, request construction, partial-send handling and deadline enforcement. Persistent requests retain their own connection state and bounded response buffers. Failed setup does not publish a usable connection; retirement and diagnostics preserve the primary failure. Neither path automatically repeats a failed request.

PERF distinguishes `http.*` one-shot timing from `http.persist.*` timing. Local Roku volume extensions are not HTTP transactions. Outbound transport remains separate from the CONFIG management server; improvements here do not establish resolution of its intermittent socket-send stall.

### 13.6 Chapter 18 cooperative HTTP implementation

The earlier one-shot and persistent implementations
have been consolidated around a common transaction
engine.

HTTPTransaction owns one incomplete HTTP request.

Its poll operation advances at most one native
connect, send, or receive operation per invocation.

TCP establishment uses the shared TCPConnector.

Successful phase transitions preserve cooperative
continuation opportunities rather than synchronously
completing the entire request.

PersistentConnection owns either an idle reusable
socket or an active transaction, never both.

The persistent transport exposes begin and advance
operations for cooperative callers.

Synchronous compatibility drivers use the same
transaction implementation.

No HTTP pipelining, parallel request execution,
automatic command replay, or independent command
queue is introduced.

#### HTTP timing policy

| Parameter | Chapter 18 interim value |
|---|---:|
| TCP establishment retry interval | 10 ms |
| Cooperative HTTP retry interval | 0 ms |
| Synchronous HTTP retry interval | 2 ms |
| HTTP inactivity timeout | 500 ms |
| HTTP total deadline | 1500 ms |
| Roku persistent reuse window | 1000 ms |

HTTP retry timing is independent of TCP
establishment timing.

Each transaction captures its retry policy.

A zero cooperative retry interval removes additional
transport-imposed waiting; it does not remove
scheduler pacing.

Synchronous callers retain a 2 ms retry interval.

The CONFIG management HTTP server remains separate.

#### Comparative HTTP throughput laboratory

The Sunroom Roku was exercised using five execution
strategies over already-established persistent
connections.

Each strategy completed 32 measured requests,
for a total of 160 successful transactions.

| Execution strategy | Mean duration |
|---|---:|
| Raw blocking reference | 35.66 ms |
| Shared synchronous driver | 37.99 ms |
| Cooperative, 10 ms retry | 42.18 ms |
| Cooperative, 2 ms retry | 38.61 ms |
| Cooperative, 0 ms retry | 37.26 ms |

The fastest cooperative variant operated within
approximately 1.60 ms of the observed raw blocking
reference.

The longest observed native call decreased from
approximately 36.87 ms in the raw reference to
0.98 ms in the cooperative zero-retry variant.

The approximately 32 ms first-response-byte interval
persisted even in the raw reference.

The experiment therefore identified a substantial
latency component outside the shared cooperative
HTTP transaction implementation.

The precise division between equipment processing
and native networking latency remains unknown.

These results apply to the tested equipment,
warm connections, and standalone workload.

They do not establish universal HTTP performance
or a guaranteed maximum native execution duration.

#### Production observations

The final cooperative timing policy completed
121/121 individual Roku keypress transactions
in FR 51.

The average complete HTTP transaction was
50.43 ms, including new and reused connections.

The average response phase was 45.40 ms.

Rapid encoder rotation could still produce
commands faster than the serial HTTP connection
could complete them.

The resulting queue accumulation contributed
to stopping skid and direction reversal delay.

This is an application throughput limitation,
not evidence that a second dispatcher is required.

#### Performance measurement interpretation

PERF records HTTP phase and transaction durations
separately from dispatcher execution durations.

A completing dispatcher pass does not represent
the entire elapsed lifetime of a cooperative
transaction.

PERF_RESET_ON_REPORT permits cumulative measurement
collection across periodic reports.

Cumulative collection remains enabled with
periodic reporting disabled.

#### HTTP pipelining experimental disposition

Standalone testing verified that the Sunroom
Roku supports HTTP/1.1 pipelining for both
GET queries and POST volume commands.

Eight pipelined GET requests completed in
62.10 ms, compared with 207.43 ms sequentially.

Twenty consecutive volume commands were
transmitted in approximately 1.5 ms, but
returning all responses required approximately
565–581 ms.

Measured volume command throughput improved
from 29.45 to 34.90 commands per second.

This suggests that equipment command processing,
rather than HTTP response waiting alone, accounts
for much of the remaining latency.

The precise equipment-side mechanism is unknown.

Production pipelining integration is declined.
The modest improvement does not justify additional
request ownership, partial-failure handling, or
stopping and reversal uncertainty.

Retain the shared single-outstanding-request
HTTP transport.

Preserve the standalone pipelining experiments.

---

## 14. Development Equipment Configuration

The development installation uses two operational rooms and an optional third test room.

The following addresses describe the Chapter 13 development installation, not firmware defaults.

| Room | Equipment | Endpoint |
|---|---|---|
| Den | Denon AVR | `192.168.50.44:8080` |
| Den | Roku | `192.168.50.43:8060` |
| Sunroom | Denon AVR | `192.168.50.40:8080` |
| Sunroom | Roku | `192.168.50.28:8060` |
| Sunroom | LG G1 | `192.168.50.20:3000` |
| Den | LG C6H (experimental, no assigned commands) | `192.168.50.52:3000` |

### 14.1 Mixed volume control

The Den volume encoder targets Denon.

The Sunroom volume encoder targets Roku.

The same physical encoder therefore exercises different transport mechanisms according to the selected room.

No manufacturer-specific behavior is required in the encoder driver.

### 14.2 Power and mute

The development configuration uses Roku for equipment power commands.

Mute mappings are room-specific.

The Den targets Denon mute.

The Sunroom targets Roku mute.

Toggle histories remain independent by room and action.

### 14.3 Custom Actions

The development configuration includes named actions such as:

- Movie.
- Music.
- Vinyl.
- Audio Cycle.
- Picture Cycle (Sunroom LG).

The available list varies by room.

The verified Sunroom Movie sequence performs:

1. Roku Home.
2. A cooperative 3000 ms wait.
3. Denon Quick Select 1.

This sequence uses the same Dumb Queue™ as ordinary physical commands.

Picture Cycle uses LG pointer MENU, RIGHT, ENTER, RIGHT, MENU with respective waits of 500, 250, 250, 500 and 0 ms. It assumes Quick Settings starts closed. It was verified on the G1; the everyday recipe retains Roku navigation and existing audio mappings.

### 14.4 Room 3

Room 3 has been used as a blank configuration placeholder and management persistence test room.

Blank device endpoints are valid.

Changing the test room name during persistence experiments does not require executing equipment commands.

The browser supports removing and recreating room slots without renumbering existing rooms.

---

## 15. Clock and Timing

**Modules:**

```text
clonker/system/clock.py
clonker/system/logger.py
```

### 15.1 UTC reference

Before browser synchronization, the firmware uses `DEFAULTTIME` and monotonic uptime rather than asserting an authoritative wall-clock date.

The browser can provide UTC Unix time through:

```text
POST /api/clock?utc=...
```

Readable timestamps are calculated using that reference and subsequent monotonic elapsed time.

Automated NTP synchronization is not established by the current verified baseline.

### 15.2 Monotonic timing

Scheduling and elapsed-time measurements use monotonic time.

This includes:

- Queue eligibility.
- Custom Action waits.
- Denon pacing.
- Roku hold deadlines.
- LG session idle and SSAP response deadlines.
- Release retry timing.
- Management connection deadlines.
- Performance measurement.
- Memory-monitor intervals.
- Software sleep inactivity.

Changing the UTC reference must not shift these deadlines.

Human-readable timestamps and scheduling time are separate concerns.

### 15.3 Timebase discipline

Chapter 9 unified application timing around monotonic measurements.

Diagnostic comparisons should use a consistent elapsed-time reference.

Wall-clock synchronization must not introduce discontinuities into protocol state machines or queue scheduling.

---

## 16. Logging and Performance Diagnostics

### 16.1 Serial logging

Serial diagnostics record:

- Startup.
- Configured rooms.
- Operating-mode transitions.
- Physical actions.
- Queue admission.
- Execution results.
- Adapter failures.
- Configuration save timing.
- Memory observations.
- Management connection diagnostics.

Logs should expose useful context without revealing private credentials or unnecessarily dumping protocol payloads.

### 16.2 Shared PERF infrastructure

**Module:** `clonker/system/perf.py`

The reusable performance helper supports:

- Named measurements.
- Start/stop timing.
- Direct elapsed-time recording.
- Accumulated statistics.
- Snapshot generation.
- Reporting interval resets.

The current scheduler-level diagnostic settings are:

```python
PERF_ENABLED = True
PERF_REPORT_ENABLED = False
PERF_RESET_ON_REPORT = False
PERF_INTERVAL_NS = 30_000_000_000
GC_TEST_ENABLED = False
```

Performance measurements accumulate without
periodic reporting.

Flight Recorder snapshots retain the accumulated
statistics.

Chapter 18 experiments established that neither
periodic PERF reporting nor the faster 2 ms
dispatcher interval is necessary for occasional
physical polling gaps approaching 160 ms.

Subsequent physical driver refinements eliminated
unnecessary idle timestamp calls and temporary
room-selector lists.

FR 53 versus FR 55 demonstrated an observed
reduction in average physical execution from
0.906 ms to 0.609 ms.

Effective physical polling increased from
approximately 366 Hz to 414 Hz.

The occasional long polling interruptions remain
unresolved. Further instrumentation is deferred.

### 16.3 Physical internal instrumentation

The physical coordinator supports focused internal diagnostics.

The established normal baseline is:

```python
PHYSICAL_PERF_ENABLED = False

PERF_SCAN = False
PERF_EVENTS = False
PERF_VOLUME = False
PERF_DISPATCH = False
PERF_HOLD = False
```

Disabling internal physical instrumentation does not disable scheduler-level timing of physical polling.

Enable only the measurements needed for a specific investigation.

### 16.4 Interpreting measurements

Distinguish:

1. Physical polling gap.
2. Physical polling execution duration.
3. Network execution duration.
4. Adapter maintenance duration.
5. Management HTTP duration.
6. Configuration persistence duration.

A blocking network operation can delay the next physical poll without increasing the measured execution duration of the physical poll itself.

Chapter 8 traced physical execution spikes to repeated configuration validation.

Replacing that validation with lightweight configuration access substantially reduced physical execution overhead.

Blocking network operations remain a separate source of scheduler gaps.

### 16.5 Memory measurements

Free heap and allocated heap are useful observations.

They do not independently establish the size of the largest available contiguous allocation.

Temporary allocation growth between garbage collections is not necessarily a memory leak.

Compare equivalent lifecycle checkpoints when evaluating memory trends.

The Chapter 12 repeated-save experiment demonstrated the value of deliberate collection boundaries and reduced temporary allocation.

### 16.6 Production versus experimental diagnostics

Retain useful production diagnostics.

Remove temporary high-volume instrumentation after an investigation concludes.

Chapter 12 retained:

- `CONFIG PERF` timing.
- Management connection diagnostics.
- Memory monitoring.
- Flight Recorder capture.

Temporary `SAVE MEM` checkpoints were removed after successful post-cleanup regression testing.

---

## 17. Flight Recorder

**Module:** `clonker/system/flight_recorder.py`

The Flight Recorder retains recent diagnostic information for deliberate capture before reboot.

### 17.1 RAM history

The recorder retains the most recent 64 logger messages in a bounded ring buffer.

Older messages are overwritten.

Diagnostic providers are registered during application startup and evaluated when a snapshot is requested.

Established providers include:

- Performance statistics.
- Memory statistics.
- RUN-exit memory checkpoint.
- Queue state.
- Physical event and dispatch counters.

Adapter diagnostics can provide additional transport context.

Chapter 13 registers `lg_transport` through the LG adapter snapshot provider. It reports session lifecycle, transmissions, pending requests, acknowledgements, failures and timing without exposing client keys.

Chapter 15 extends the LG snapshot with integrated pairing outcome counters and credential-free pairing status.

Temporary device response text and acquired credentials are available only through the management pairing interface and are excluded from Flight Recorder snapshots.

Connection setup diagnostics distinguish runtime control, runtime pointer, pairing and credential verification roles.

#### Native Failure Fingerprinter™

Chapter 17 introduces a bounded native transport
failure evidence store:

`clonker/net/failure_diagnostics.py`

The Flight Recorder registers its snapshot provider
under:

`native_failure_fingerprints`

The mechanism preserves important native failure
evidence independently of the rolling logger history.

Captured evidence may include:

- Transport category and connection role.
- Failure sequence and uptime.
- Endpoint and failure stage.
- Native exception type.
- Numeric errno and recognized symbolic name.
- Bounded exception argument representation.
- Available Python heap.
- Elapsed time and remaining operation budget.
- Wi-Fi connection and signal information.
- Raw socket polling evidence.
- Associated recovery attempt and outcome.

The runtime errno dictionary is consulted before
any explicitly qualified supplemental error names.

Unknown numeric errors remain visible.

Raw socket polling evidence is diagnostic context,
not proof of successful TCP establishment.

The store retains bounded initial and recovery
records by transport category.

A new initial failure may replace the previous
record for that category.

Successful operations do not automatically erase
the retained evidence.

Recovery outcomes are associated with the
applicable initial failure sequence.

Diagnostic capture does not retain native exception
objects, socket objects or arbitrary argument
objects.

Capture is best-effort.

Diagnostic failures must not replace the original
transport exception or prevent independent
resource retirement.

The mechanism requires no periodic polling,
independent filesystem writes or additional
normal-path network operations.

Chapter 17 integrates failure capture with
shared HTTP and WebSocket establishment paths,
including LG recovery outcome reporting.

The Denon TCP category is reserved for possible
future diagnostic integration.

The deterministic qualification completed
68 checks covering bounded retention, formatting,
transport integration, recovery association
and Flight Recorder snapshot preservation.

A fingerprint can survive rolling log overwrite,
but it is not a permanent history of every
failure.

The evidence remains subject to bounded
replacement and the lifetime of the current
application runtime.

Deliberate Flight Recorder capture remains
necessary to preserve the evidence across reboot.

A live snapshot after approximately 25 minutes recorded 20 SSAP transmissions, 19 acknowledgements, one abandoned request, 103 pointer transmissions, two failures consistent with intentional fault tests, zero timeouts and zero pending requests. The last acknowledgement took 36.4 ms. Pointer session reuse occurred on 88 of 103 pointer transmissions. These are observations from one run, not endurance guarantees.

### 17.2 RUN-exit memory checkpoint

Before CONFIG services start, the firmware records a memory checkpoint associated with the RUN → CONFIG transition.

This captures:

- Uptime.
- Free heap.
- Allocated heap.

The checkpoint does not force garbage collection.

It is retained in RAM for inclusion in the next Flight Recorder snapshot.

This distinguishes memory observed during normal RUN operation from memory observed later during CONFIG operation and snapshot capture.

Earlier verification recorded:

- RUN-exit checkpoint at 39 seconds: 214656 bytes free.
- Regular snapshot at 46 seconds: 250960 bytes free.

The difference did not independently establish a leak.

### 17.3 Deliberate snapshot capture

A completed secret manual-reboot handshake requests a synchronous diagnostic snapshot before reboot.

The writer streams a human-readable text file.

Completed snapshots are rotated.

### 17.4 Snapshot files

| File | Purpose |
|---|---|
| `/clonker/flight_recorder.txt` | Latest completed snapshot |
| `/clonker/flight_recorder.txt.1` | Previous snapshot |
| `/clonker/flight_recorder.txt.2` | Older snapshot |
| `/clonker/flight_recorder.txt.3` | Oldest retained snapshot |
| `/clonker/flight_recorder.tmp` | Temporary write |

Rotation is not fully atomic across power loss.

### 17.5 Filesystem ownership

Successful snapshot writes require Pico-owned filesystem writes.

In SERVICE mode, the application normally cannot write these files.

Snapshot failures are caught and do not prevent a deliberate reboot.

### 17.6 Persistence policy

Snapshots are written during the deliberate manual-reboot procedure.

There are no periodic Flight Recorder flash writes in ordinary physical button dispatch.

Earlier snapshot writes took approximately 225–484 ms.

This synchronous work is acceptable during deliberate reboot.

Scheduled or frequent snapshots would require separate evaluation.

### 17.7 HTTP retrieval

In CONFIG mode, the existing management server provides read-only retrieval:

```text
GET /api/flight-recorder
GET /api/flight-recorder?backup=1
GET /api/flight-recorder?backup=2
GET /api/flight-recorder?backup=3
```

Responses use plain text and an appropriate download filename.

Files are streamed in bounded chunks.

Invalid backup parameters return HTTP 400.

Missing snapshots return HTTP 404.

Retrieval does not create, rotate, clear, or modify snapshots.

The original latest-snapshot endpoint was verified on November 19 with an approximately 8 KB response completing in about 398 ms.

Backup selection was implemented; exhaustive retrieval testing of every rotated generation remains a separate verification item.

### 17.8 Limitations

The recorder captures the state at snapshot time.

It does not necessarily preserve the state at the beginning of an earlier malfunction.

The 64-message ring buffer can overwrite earlier evidence.

Unexpected power loss does not automatically trigger a snapshot.

Continuous excessive logging can reduce the useful historical window and distort application timing.

---

## 18. Software Sleep and Wake

**Module:** `clonker/system/sleep_manager.py`

The current power-management mechanism is software sleep.

It is not hardware light sleep or deep sleep.

The CPU continues running to monitor physical wake inputs.

### 18.1 Sleep eligibility

Sleep requires:

- Sleep policy enabled.
- CONFIG mode inactive.
- Inactivity timeout elapsed.
- No pending queued actions.

CONFIG mode inhibits sleep.

Physical activity resets inactivity timing.

### 18.2 Sleep entry

The established sleep sequence:

1. Display `Going Zzzz!`.
2. Close the OLED and release its I²C resources.
3. Disable the Wi-Fi radio.
4. Enter software sleep state.

Shutdown failures use recovery reboot rather than intentionally remaining partially shut down.

### 18.3 Asleep scheduling

While asleep:

- Physical GPIO polling continues.
- Action execution is suspended.
- Adapter maintenance is suspended.
- Management HTTP cannot start.
- OLED polling is suspended.
- Memory-monitor polling is suspended.
- Main-loop delay increases to 25 ms.

Very short wake-button presses may be missed.

### 18.4 Wake behavior

Wake-eligible inputs include supported momentary button presses and a physical CONFIG/RUN switch transition.

Encoder rotation and room-selector movement do not wake the Clonker.

The wake-triggering input is consumed rather than dispatched as an equipment command.

Real wake calls `microcontroller.reset()`.

Normal application initialization restores networking and services.

Dry-run sleep restores simulated awake state without rebooting.

### 18.5 Runtime override

The physical coordinator recognizes the room-selector sequence:

```text
1 -> 2 -> 1 -> 2 -> 1 -> 2
```

The sequence must occur within ten seconds while the physical CONFIG switch is enabled.

The sleep manager toggles its volatile enabled state.

OLED confirmation reports:

```text
SLEEP ON
SLEEP OFF
```

A reboot restores the configured startup default.

### 18.6 Earlier power measurements

Approximate USB-side measurements at 5 V:

| Condition | Current |
|---|---:|
| Awake RUN | 38 mA |
| Initial software sleep | 25 mA |
| Optimized software sleep | 24 mA |

These measurements do not include all battery conversion losses or power-module consumption.

Battery-powered sleep and wake have been demonstrated.

Earlier overnight testing covered approximately twelve hours.

Full-discharge endurance and hardware-assisted sleep remain separate investigations.

---

## 19. The Intermittent Ten-Second Socket Gremlin

**Status: OPEN**

This issue predates Config v5 and remains unresolved after Chapter 13.

It must be distinguished from the configuration-save allocation failures that were substantially improved through save-pipeline optimization.

### 19.1 Observed behavior

Individual management socket sends occasionally take approximately ten seconds to return despite intended nonblocking operation.

Symptoms include:

- Partial HTML responses.
- Partial JSON responses.
- Browser timeouts.
- Uncertain save outcomes.
- Repeated failures across new client connections.
- Successful byte counts returned after unusually long send calls.

The duration is remarkably consistent, often close to 10005 ms.

This is suggestive of an internal timeout mechanism but does not identify the responsible implementation layer.

### 19.2 Earlier investigation

November 15–16 experiments investigated:

- Management chunk size.
- Web polling frequency.
- Adapter polling interaction.
- Filesystem ownership.
- Battery versus USB power.
- Attached serial console.
- Flash writes and backup rotation.

No reliable trigger was established.

The standalone `socket_send_stall.py` experiment did not reproduce the production failure.

### 19.3 Chapter 12 production observations

The failure occurred during ordinary GET requests as well as configuration saves.

Representative observations with 128-byte send chunks included:

- Configuration responses stalling after approximately 1664 transmitted bytes.
- HTML responses stalling after approximately 1662 or 2046 transmitted bytes.
- Individual send durations around 10005 ms.
- No corresponding EAGAIN events.

Small clock responses sometimes continued working.

Both Safari and Chrome experienced failures.

Stopping and restarting the management listener did not reliably clear the condition.

### 19.4 Standalone socket pacing laboratory

**Test:**

```text
firmware/tests/socket_send_pacing.py
```

The laboratory uses a separate HTTP listener on port 9091.

It allows adjustment of:

- Response body size.
- Send chunk size.
- Send delay.
- Connection cooldown.
- Repeated request count.

The laboratory is independent of the production configuration editor and does not perform configuration flash writes.

### 19.5 Laboratory results

| Body size | Chunk | Delay | Requests | Result |
|---|---:|---:|---:|---|
| 8700 bytes | 128 | 0 ms | 20 | 20/20 |
| 37500 bytes | 128 | 0 ms | 20 | 20/20 |
| 37500 bytes | 128 | 5 ms | 20 | 20/20 |
| 37500 bytes | 128 | 0 ms | 40, two browsers | 40/40 |

One concurrent-client test produced 384 EAGAIN events during a successful response.

The response completed in approximately 882 ms without a slow-send event.

This demonstrates successful handling of substantial nonblocking backpressure within the laboratory.

It does not establish that the laboratory reproduces every relevant production condition.

The server still processes one active client at a time.

Across the explicitly counted batches, 100 requests succeeded.

The production ten-second stall was not reproduced.

### 19.6 Management chunk-size change

Production management send chunks were increased from 128 to 512 bytes.

Ordinary page delivery became more efficient.

The original intermittent stall nevertheless returned.

Chunk size alone is therefore not a demonstrated solution.

No artificial send delays or connection cooldowns were introduced into the production management server.

### 19.7 Distinguishing the two failures

Following the configuration-save memory improvements, twenty consecutive changed saves succeeded.

After normal physical operation and a CONFIG → RUN → CONFIG transition, Save Test 28 encountered another management HTTP failure.

The serial log established:

- Configuration validation succeeded.
- Disk consistency checks succeeded.
- Persistence succeeded.
- Installed file verification succeeded.
- Configuration activation succeeded.
- Physical and queue resets succeeded.

The subsequent HTTP acknowledgment stalled.

A single send of only 188 bytes took approximately 10004 ms.

This establishes that a large response is not necessary for the failure to occur.

### 19.8 Persistent failure state

Subsequent requests showed:

| Request | Expected bytes | Sent bytes | Longest send |
|---|---:|---:|---:|
| POST `/api/config` | 188 | 188 | 10004.2 ms |
| GET `/` | 37578 | 638 | 10004.7 ms |
| GET `/api/config` | 8773 | 1024 | 10004.2 ms |
| GET `/api/config` | 8773 | 1024 | 10004.3 ms |

The failure persisted across multiple management client connections.

No configuration allocation failure accompanied this incident.

### 19.9 Outbound operation during investigation

Browser tabs were closed.

Without rebooting or changing operating modes, physical controls were exercised.

Observed successful operations included:

- Generic HTTP Roku Home.
- Persistent Roku navigation taps.
- Roku volume holds.
- Denon persistent TCP volume.
- Sunroom Movie Custom Action.

Representative measurements:

| Operation | Observed duration |
|---|---:|
| Roku Home | 141.3 ms |
| New Roku navigation connection | 140.5 ms |
| Reused navigation connection | 35.8–44.4 ms |
| Roku volume keydown | 113–114 ms |
| Local volume extension | 0.7 ms |
| Initial Denon connection | 203.8 ms |
| Subsequent Denon volume | 2.6–2.8 ms |

The physical controls remained responsive during these tests.

This establishes healthy outbound operation between failed management requests.

It does not establish physical responsiveness during an individual ten-second blocking send.

### 19.10 Recovery without reboot

Following the physical-control tests, management HTTP recovered.

Successful responses included:

| Request | Bytes | Total duration |
|---|---:|---:|
| GET `/` | 37578 | 575.1 ms |
| GET `/api/clock` | 180 | 32.2 ms |
| GET `/api/config` | 8773 | 406.5 ms |
| GET `/api/config` | 8773 | 420.0 ms |

No slow sends or EAGAIN events were reported in these successful responses.

The recovered configuration confirmed that Save Test 28 had persisted.

Save Test 29 subsequently succeeded.

No reboot, explicit listener restart, or manual REPL garbage collection was required.

### 19.11 What remains unknown

The recovery mechanism was not isolated.

Possible contributors include:

- Expiration of TCP connection state.
- Closing browser tabs.
- Elapsed time without management requests.
- Outbound socket activity.
- Production socket lifecycle behavior.
- CircuitPython or underlying networking-stack behavior.

None has been established as the root cause.

The experiments do not prove a CircuitPython, CYW43, or lwIP defect.

### 19.12 Operational recovery procedure

If the failure returns:

1. Preserve available serial diagnostics.
2. Avoid repeating an uncertain configuration POST.
3. Close Clonker browser tabs.
4. If practical, capture a Flight Recorder snapshot
   using the manual reboot handshake.
5. Perform a cold power cycle if networking remains
   impaired.
6. Verify configuration readback before repeating
   an uncertain save.
7. Verify normal physical remote operation.

A soft restart may restore operation, but a cold
power cycle has been the more dependable recovery
during the observed investigations.

Passive recovery and listener restart remain useful
diagnostic experiments, not guaranteed recovery methods.

Automatic network-stack recovery is not implemented.

### 19.13 Engineering conclusion

The observed configuration allocation failures and intermittent socket stalls are distinguishable failure mechanisms.

A shared underlying contributor has not been ruled out.

The optimized persistence pipeline should remain intact.

Working outbound transport policies should remain intact.

The socket pacing laboratory and useful production connection diagnostics should be preserved.

**The Monster has two gremlins. One has been substantially addressed. The other remains under investigation.**

### 19.14 Chapter 13 observations

The stall has been observed with the configuration page (`index.html`), but not yet with the Test Remote (`remote.html`). Browser request patterns, JavaScript fetch behavior and CircuitPython socket handling are investigation candidates, not established causes. A comment at the management `_client.send(chunk)` call preserves this observation. No speculative transport change was made.

A separate stale Windows mounted-filesystem observation showed an older configuration despite successful activation and browser readback. A USB service-mode reboot/remount exposed the expected file. This supports a stale host view but does not establish its root cause or a firmware persistence defect.

### 19.15 Chapter 14 investigation

Chapter 14 focused on reducing application-level
allocation pressure, improving failure diagnostics,
and preserving application survivability during
network-stack degradation.

#### Native socket findings

Inspection of CircuitPython 10.3.1's Raspberry Pi
socket implementation identified a retry loop in
`lwip_tcp_send()`.

Following `tcp_write()` returning `ERR_MEM`, the
implementation can retry for approximately ten seconds,
even when the socket is configured as nonblocking.

Source reference:

- [CircuitPython 10.3.1 Socket.c](https://github.com/adafruit/circuitpython/blob/10.3.1/ports/raspberrypi/common-hal/socketpool/Socket.c)

This is consistent with the repeatedly observed
10,004 ms socket-send durations.

The native resource condition responsible for these
stalls has not been directly measured.

#### Memory allocation findings

One configuration response failed while attempting
to allocate 9,476 bytes, despite reporting 229,712
bytes of free Python heap.

Cleanup and garbage collection restored free memory
to 246,576 bytes, close to the boot baseline.

A subsequent configuration GET succeeded before
the persistent socket failure appeared.

Heap fragmentation is a plausible explanation for
the allocation failure, but its relationship to
the native socket stalls remains unproven.

Python heap availability alone does not establish
the availability of native networking resources.

#### Application improvements

Chapter 14 retained the following improvements:

- Reusable HTTP receive storage.
- Cached request-length and header-parsing state.
- Improved socket ownership and cleanup.
- Stage-specific allocation-failure diagnostics.
- Bounded Roku key-release recovery.
- Serialized browser initialization requests.
- 1,024-byte management send chunks.
- Cooperative 50 ms send pacing.
- Cooperative 250 ms completed-response close grace.
- Separate dynamic HTTP header and payload buffers.

Separating dynamic response buffers eliminates
an unnecessary contiguous allocation approximately
equal to the complete HTTP response size.

The pacing and close-grace settings remain
conservative experimental transport parameters.
Their individual effectiveness has not been isolated.

#### Persistent network degradation

The failure can occur during ordinary sequential
configuration saves and reloads, without deliberately
interrupting browser requests.

Once established, the condition can affect both
inbound management HTTP and outbound Roku HTTP.

Stopping and restarting the management listener
did not reliably restore networking.

Extended idle periods also failed to restore
normal operation in some experiments.

Physical input processing, OLED feedback, queue
management, and the manual reboot handshake remained
operational after the bounded-release improvements.

Remote command delivery and equipment state cannot
be guaranteed during this condition.

#### Final regression

Experiment E verified the separate header and
payload implementation on CircuitPython 10.3.1.

The final test sequence included:

- Cold startup and physical controls.
- Configuration loading, saving, and readback.
- Test Remote commands in two rooms.
- Ten additional consecutive configuration saves.
- Ten consecutive full configuration page reloads.
- Final physical navigation taps, holds, and releases.

All tests succeeded.

Boot free memory was 247,216 bytes.
The five-minute checkpoint reported 245,200 bytes,
a reduction of approximately 0.82 percent.

No allocation failures or slow socket sends were
observed during the final regression.

#### Investigation disposition

The current implementation is accepted as the
working baseline.

The intermittent socket gremlin remains a known
limitation rather than a confirmed resolved defect.

Further repetitive stress testing and speculative
networking workarounds are deferred.

CircuitPython 10.3.1 was the production runtime at this
historical checkpoint. CircuitPython 11.0.0 was subsequently
qualified and accepted during Chapter 21. See Section 21.3
for the current production platform.
Future stable CircuitPython releases and relevant
native networking improvements may justify renewed
investigation.

The objective remains a reliable remote control,
not a general-purpose embedded networking laboratory.

---

## 20. LG webOS and Wake-on-LAN Networking

### 20.1 LG operational integration

**Module:** `clonker/devices/lg_webos.py`

Config v5 supplies the endpoint, client key, SSAP URI and optional JSON payload, or pointer button name. Chapter 13 connected the experimental adapter to the shared dispatcher and verified native control on the Sunroom G1.

Chapter 14 extended the operational adapter to support secure WebSockets on the Den C6H, using port 3001 and bundled certificate trust material. Both WS and WSS use the same adapter, dispatcher and Dumb Queue™ execution architecture.

Chapter 15 integrated LG pairing directly into the configuration editor. Client keys can be entered manually or acquired through the reusable pairing dialog.

Blank and published placeholder keys are valid configuration data but are rejected for authenticated execution.

Separate pairing and runtime registration manifests are retained.

See Section 20.8 for pairing implementation, session ownership and hardware verification.

### 20.2 Session ownership and timing

The adapter owns one active endpoint/key identity, an authenticated control WebSocket and a separate pointer WebSocket. Endpoint or key changes retire obsolete sessions. Pointer acquisition requires pending control responses to drain. Configuration activation retires existing sessions.

| Parameter | Value |
|---|---:|
| WS idle session retirement | 10 seconds |
| WSS idle session retirement | Disabled (Chapter 20 L1; configured threshold 25 seconds) |
| WS receive-service interval | 20 ms |
| WSS receive-service interval | 20 ms |
| Per-operation socket timeout | 500 ms |
| WS setup deadline | 1.5 seconds |
| WSS setup deadline | 10 seconds (Chapter 17 experimental baseline) |
| WSS connect timeout | 4 seconds (Chapter 17 experimental baseline) |
| SSAP response deadline | 1.5 seconds |
| Maximum pending requests | 8 |
| Maximum reads per receive-service pass | 4 |
| Maximum frames per poll | 8 |
| Receive buffer limit | 8192 bytes |
| Read chunk | 256 bytes |
| LG pairing approval deadline | 45 seconds |

Current module constants remain authoritative. Setup, registration, pointer acquisition and transmission contain bounded blocking operations; the adapter is not fully nonblocking.

### 20.3 Completion and asynchronous failure

Successful transmission completes the queue task or advances its Custom Action step. SSAP request IDs and deadlines remain in bounded adapter metadata until responses arrive. This metadata is not a second execution queue.

Maintenance processes responses cooperatively, including when the action queue is empty. Rejection or timeout with pending requests retires the session and cancels remaining queued work through the dispatcher. Already transmitted commands are not replayed or rolled back. Idle transport failure without pending requests retires the session without canceling unrelated work.

A successful transmission is not necessarily acknowledged; acknowledgement is not independent confirmation of physical equipment state.

### 20.4 Live G1 measurements

| Operation | Observed duration |
|---|---:|
| Initial SSAP volume | 139.6 ms |
| Warm SSAP volume | 6.2–20.2 ms |
| Warm pointer navigation | 5.2–5.7 ms |
| Pointer reconnect after idle | 384.9 ms |
| Warm mute | 6.7–7.0 ms |
| Network-disconnected pointer failure | Approximately 500–600 ms |

These are observed execution/transmission durations, not response deadlines or guaranteed latencies.

Live tests verified volume, mute, pointer navigation, Custom Actions, network disconnect recovery and asynchronous rejection. An invalid SSAP URI followed by a delayed pointer step transmitted successfully, then the rejection canceled the remaining step. A new manual action succeeded without reboot. Actual response-timeout testing remains outstanding.

### 20.5 Wake-on-LAN transport

**Module:** `clonker/net/wake_on_lan.py`

Wake-on-LAN is available for either Power Toggle direction and Custom Action steps on all operational device types. The command supplies a MAC address, IPv4 broadcast address and UDP port. It requires neither a device endpoint nor an authentication key.

The transport builds a 102-byte packet (six FF bytes followed by sixteen copies of the six-byte MAC), opens a temporary UDP socket, sets a 500 ms timeout, sends the packet, checks the transmitted byte count and closes the socket. No persistent session, automatic retry or response tracking is introduced.

The editor defaults to port 9 and broadcast `255.255.255.255`. The development G1 used subnet broadcast `192.168.50.255`, port 9. Public recipes use a synthetic MAC such as `02:00:00:00:00:00`.

Pointer POWER worked during short standby but failed after the TV became unreachable. Wake-on-LAN woke the G1 from extended standby. Production testing verified wake approximately 11 minutes 18 seconds after SSAP `ssap://system/turnOff`, after a failed pointer probe established that the normal control path was unavailable. UDP transmission took approximately 2.4–2.6 ms. Sending the packet to an already-on TV left it on.

Successful UDP transmission advances applicable toggle history but does not confirm wake-up. External power changes can desynchronize remembered direction.

### 20.6 Secure WebSocket integration

Chapter 14 extended the production LG adapter to support secure WebSockets (WSS) alongside ordinary WebSockets (WS).

| Development equipment | Transport | Port |
|---|---|---:|
| Sunroom LG G1 (2021) | WS | 3000 |
| Den LG C6H (2026) | WSS | 3001 |

The secure connection uses CircuitPython's SSL implementation and the bundled certificate trust material in `clonker/devices/lg_webos_ca.pem`.

The adapter establishes TLS before performing the HTTP WebSocket upgrade. The tested LG certificate identity is `LGE TV SSG`, rather than the television's IP address.

The certificate trust configuration was validated against the development televisions. It does not establish universal LG certificate compatibility or unique cryptographic identification of individual televisions.

The authenticated control and pointer connections share an SSL context during an operational session. The context is released when both connections have been retired.

Standalone laboratory measurements demonstrated a Python heap saving of approximately 2,224 bytes from sharing the context rather than maintaining separate contexts.

WSS introduces substantially greater connection setup cost than WS. Warm connections avoid repeating TLS setup for every command.

### 20.6.1 The WSS connection failure

Standalone experiments successfully exercised TLS, WebSocket upgrade, registration, pointer acquisition, command transmission, response processing and repeated connection retirement.

However, the complete production application exhibited reproducible WSS connection failures, commonly during establishment of the second (pointer) connection.

The characteristic failure was:

- OSError 119 during socket connect.
- Approximately 3,006 ms elapsed in the connect stage.
- Substantial free Python heap still reported.
- Occasional subsequent degradation of ordinary WS connectivity.

Increasing the WSS connection timeout from three to six seconds merely extended the observed failure. The original timeout was restored.

Production safeguards added during the investigation include:

- Explicit garbage collection before WSS socket setup.
- Shared SSL context ownership.
- Independent WS and WSS setup-failure diagnostics.
- Session cleanup and garbage collection following operational failure.
- Memory checkpoints surrounding failure recovery.

These safeguards improved diagnostic visibility and failure containment but did not independently eliminate the reproducible WSS connection failure.

### 20.6.2 Cold boot versus soft reload

Successful standalone laboratory experiments were commonly conducted from the serial REPL.

Further investigation established that the distinction between cold startup and Ctrl+C / Ctrl+D soft reload was more significant than the distinction between battery and USB power.

Cold-start failures were reproduced using battery power, a USB wall charger, and a connected development computer.

Successful production WSS operation was reproduced following a deliberate serial soft reload.

An experimental early application-triggered soft reload did not eliminate the failure. The experimental code was removed.

No automatic startup reload is required by the accepted working baseline.

### 20.6.3 Initial heap configuration — The Heap Gremlin™

CircuitPython's Python GC heap can grow dynamically through additional allocations from the underlying native allocator.

Consequently, reported free Python heap is not equivalent to available native networking memory. Allocation history and contiguous native memory availability may be significant even when Python reports substantial free space.

The following private `settings.toml` entry was evaluated on CircuitPython 10.3.1:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
```

This selects an initial Python GC heap size of 192 KiB. It does not impose a maximum heap size.

A controlled intervention, removal and restoration experiment produced the following results:

| Flight Recorder | Initial heap setting | Den HOME |
|---|---|---|
| FR 28 | 192 KiB | PASS |
| FR 29 | 192 KiB | PASS |
| FR 30 | Default | FAIL |
| FR 31 | 192 KiB | PASS |

All four experiments used standalone cold starts on battery power, without requiring serial interruption or reload.

The production adapter remained unchanged throughout this experiment.

### 20.6.4 Reproducible memory fingerprints

| Measurement (bytes) | Default, FR 30 | 192 KiB, FR 28/29/31 |
|---|---:|---:|
| Startup free Python heap | 264,720 | 268,880 |
| Startup allocated Python heap | 138,736 | 138,800 |
| Total startup Python heap | 403,456 | 407,680 |
| Pre-pointer GC result | 226,816 | 224,960 |
| Den HOME result | FAIL | PASS |

The successful runs reproduced identical startup and pre-pointer garbage-collection memory measurements.

The default configuration reproduced the earlier WSS failure fingerprint, including 194,292 bytes of free Python heap at failure and 262,784 bytes following recovery garbage collection.

Notably, the successful configuration had a slightly larger total Python heap at startup. The results therefore do not support a simplistic explanation based solely on reducing total Python heap capacity.

The evidence strongly implicates initial heap configuration and allocation behavior. Native allocator layout, fragmentation and networking allocation availability remain plausible mechanisms, but the precise internal failure has not been established.

### 20.6.5 Accepted working baseline

Retain `CIRCUITPY_HEAP_START_SIZE = 196608` in the private settings file when deploying the validated CircuitPython 10.3.1 / Pico 2 W baseline.

The selected value is an empirically validated working configuration, not an established optimum.

Successful cold Den HOME execution times were:

| Flight Recorder | Execution duration |
|---|---:|
| FR 28 | 3,047.5 ms |
| FR 29 | 2,831.0 ms |
| FR 31 | 2,801.7 ms |

Each successful experiment also verified Sunroom WS operation before and after Den WSS operation, with balanced socket opens and closes and no recorded LG transport failures.

Retain the existing adapter cleanup, timeout and diagnostic safeguards.

Extended everyday operation remains under evaluation. Final snapshot heap measurements taken at different garbage-collection phases must not be interpreted as evidence of persistent memory leakage.

The effect of the initial heap setting on the earlier intermittent CONFIG server socket stall has not been tested. Existing CONFIG server optimizations remain in place, and further stress testing is deferred.

### 20.6.6 Remaining LG development

- Extended mixed WS/WSS operational testing.
- LG physical-button hold and repeat behavior.
- Den Picture Cycle Custom Action verification.
- Deliberate asynchronous response-timeout testing.
- Additional certificate and equipment compatibility testing.

LG hold behavior must be investigated rather than assuming equivalence with Roku's native key-down/key-up protocol.

An occasional missing OLED acknowledgment during cold WSS setup was observed. Subsequent operation was satisfactory, and display modifications are deferred unless the behavior becomes a practical problem.

The standalone protocol experiments remain under `firmware/tests/`, the Clonker Test Kitchen Sink™.

### 20.7 Future Apple TV and Fire TV

Apple TV and Fire TV remain reserved future device types. Investigate authenticated or encrypted protocol requirements in standalone experiments before importing large frameworks into the Pico.

### 20.8 Integrated device pairing — Chapter 15

The Clonker Assisted Paste Utility™ integrates device pairing into the configuration editor without changing Config v5 or the runtime command execution architecture.

#### 20.8.1 Implementation ownership

| Component | Responsibility |
|---|---|
| `www/index.html` | Generic pairing dialog, endpoint validation, status polling and credential insertion |
| `devices/device_types.py` | Pairing capability metadata |
| `devices/device_adapters.py` | Pairing adapter selection |
| `net/web.py` | Temporary management session, API routing, cooperative polling and expiry |
| `devices/lg_webos.py` | LG connection setup, registration, approval processing and credential extraction |

The editor supplies the currently entered device type and endpoint, including unsaved changes.

The coordinator resolves the pairing adapter using registry metadata. The management server does not construct LG protocol messages.

Pairing is independent of the Dumb Queue™ and ordinary command execution.

#### 20.8.2 Connection ownership

The LG adapter owns a separate temporary pairing connection.

Beginning pairing retires existing LG runtime sessions. Pairing does not reuse or promote its temporary socket into an authenticated runtime control session.

Port 3001 selects WSS; other ports select WS. Port 3000 remains the suggested LG default.

WSS pairing uses the existing certificate trust material and bounded secure connection setup. Its temporary SSL context is independent of the shared runtime control/pointer context.

Separate tested pairing and runtime registration manifests remain in use.

#### 20.8.3 Timing and bounded resources

| Parameter | Value |
|---|---:|
| Concurrent management pairing sessions | 1 |
| Pairing POST body limit | 512 bytes |
| Management endpoint length limit | 64 characters |
| Adapter pairing poll interval | 250 ms |
| Browser status polling interval | 1 second |
| Browser pairing HTTP request timeout | 15 seconds |
| LG approval deadline | 45 seconds |
| Management session lifetime | 60 seconds |
| Retained device response entries | 4 |
| Retained characters per response entry | 512, plus truncation marker |

Connection establishment and registration transmission use bounded blocking I/O.

Human approval is handled cooperatively through the existing management polling path. No synchronous wait for human interaction, additional thread, or separate scheduler is introduced.

The adapter approval deadline begins after registration transmission. The management session deadline begins after the adapter's initial pairing operation returns.

The two deadlines serve different purposes. Approval timeout limits the pending television interaction, while management expiry also limits retention of completed but unclaimed pairing data.

#### 20.8.4 Management API

All pairing operations use HTTP POST with a JSON request body.

Begin a pairing session:

```http
POST /api/pair/begin
```

```json
{
  "type": "lg-webos",
  "endpoint": "192.168.50.100:3000"
}
```

The endpoint above is illustrative.

The response includes the temporary session identifier, pairing state, endpoint, remaining approval time, credential availability, error information, user instructions and bounded device response text.

Subsequent requests reference the returned session identifier:

```json
{
  "session": "SESSION_IDENTIFIER"
}
```

| Route | Responsibility |
|---|---|
| `/api/pair/status` | Retrieve current browser-facing pairing status |
| `/api/pair/take` | Retrieve an available client key and release the session |
| `/api/pair/cancel` | Release the session and discard temporary pairing data |

The credential retrieval response contains `client_key`. Cancellation returns a cancelled management-operation state.

A stale or unavailable session identifier is rejected. A second begin request is rejected while a management pairing session remains active.

A credential retrieval request without an available key is rejected.

Configuration saves are also rejected while a management pairing session remains active.

The session identifier associates requests with the current management session. It is not an authentication credential.

#### 20.8.5 Session retirement and credential ownership

The adapter closes its temporary pairing connection when approval, rejection, cancellation, timeout or failure terminates the protocol interaction.

An approved credential may remain temporarily available to the management session until explicitly retrieved or discarded.

Management session cleanup releases the adapter reference, session identifier, deadlines, temporary response text and unclaimed credential.

Cleanup occurs on:

- Successful credential retrieval.
- Explicit browser cancellation.
- Management session expiry.
- Management listener shutdown, including leaving CONFIG mode.
- Management low-memory abort.
- Relevant management pairing exceptions.

The browser is not responsible for eventual resource cleanup.

Credential retrieval updates only the editable configuration field through an explicit browser action. Configuration persistence and activation remain separate operations.

No temporary pairing data is written to the filesystem.

#### 20.8.6 Flight Recorder diagnostics

Pairing has separate outcome counters:

- Started.
- Approved.
- Failed.
- Cancelled.
- Timed out.

The diagnostic pairing status includes the endpoint, terminal outcome, credential availability, remaining approval time and safe error information.

Raw device responses and acquired client keys are excluded from ordinary logging and Flight Recorder snapshots.

Cleanup preserves an already completed adapter pairing outcome. For example, discarding a credential after approval does not convert the approved protocol outcome into a cancelled outcome.

Connection setup diagnostics distinguish four roles:

| Role | Meaning |
|---|---|
| `control` | Authenticated runtime control connection |
| `pointer` | Runtime pointer connection |
| `pairing` | Temporary integrated pairing connection |
| `verify` | Standalone credential verification connection |

Pairing and credential verification initialize their setup diagnostic contexts before opening a connection.

The existing independent WS and WSS setup-failure records remain in use. A newer failure may replace the previous record for that transport, regardless of setup role.

Pairing failures do not represent ordinary runtime command failures and do not enter the action queue failure path.

#### 20.8.7 Chapter 15 hardware verification

Integrated pairing was successfully exercised on both the Sunroom LG G1 using WS and the Den LG C6H using WSS.

Both televisions issued new client keys during forced pairing while continuing to accept their previously issued keys. Both old and new credentials were exercised through normal equipment control.

This is an observed equipment behavior, not a general guarantee of credential coexistence.

Negative-path testing verified television rejection, cancellation before and after approval, approval timeout, malformed endpoint rejection, unavailable destination handling, CONFIG exit cleanup and abandoned browser session recovery.

Flight Recorder 35 confirmed no available temporary client key, no active runtime LG connections, no pending requests, and no connection cleanup errors after the lifecycle tests.

It also exposed two diagnostic bookkeeping defects: terminal pairing outcomes were overwritten during cleanup, and temporary pairing setup inherited obsolete connection timing and transport context.

Both defects were corrected without changing transport settings.

Flight Recorder 36 recorded the final WS pairing diagnostic regression:

| Diagnostic | Observed result |
|---|---|
| Pairing attempts | 2 |
| Approved | 1 |
| Deliberately failed | 1 |
| Final pairing state | failed |
| Temporary key available | False |
| Failed setup role | pairing |
| Failed setup transport | ws |
| Failed setup stage | connect |
| Failed setup elapsed time | 129 ms |
| Failed connection stage duration | 107 ms |
| Failed setup error code | 104 |
| Runtime transport failures | 0 |
| Connection cleanup errors | 0 |

The deliberate unavailable-port failure populated the WS setup-failure record without populating the WSS record.

Free heap at the RUN-exit checkpoint was 241,824 bytes. The final snapshot reported 241,856 bytes free.

These observations support effective cleanup during the tested sequence, but do not establish exhaustive memory endurance.

The final regression verified preservation of the failed terminal outcome. Preservation of the approved outcome and the standalone credential verification diagnostic changes were source-reviewed but not independently demonstrated by that final snapshot.

Integrated pairing was accepted as operational. Additional transport changes, heap tuning and generalized authentication infrastructure were not required.

LG physical-button holds, additional certificate compatibility and extended transport endurance remain separate development tasks.

### 20.9 Chapter 15 — WSS Endurance, Failure Recovery and Memory Pressure

#### 20.9.1 Experimental scope

Following integrated pairing, development shifted toward configuration-defined Picture Cycle operation on the newer Den LG C6H.

The resulting Custom Action combines an SSAP application launch with subsequent pointer navigation. It exercises both authenticated control and pointer connections over WSS within one queued action.

No new production transport mechanism was required.

Testing also exposed intermittent symptoms warranting further investigation:

- WSS connection-establishment failures.
- Unexpected apparent application or device restarts.
- Persistent physical Custom Action encoder sluggishness during some operating sessions.

A common cause has not been established.

#### 20.9.2 Intermittent WSS connection-establishment failure

Flight Recorders 37 and 47 captured substantially similar failures while establishing a WSS pointer connection.

Flight Recorder 47 recorded:

| Diagnostic | Observed result |
|---|---:|
| Transport | WSS |
| Setup role | pointer |
| Failed setup stage | connect |
| Exception | OSError |
| Error code | 119 |
| Failed connection stage duration | 3,006 ms |
| Total failed setup duration | 3,129 ms |
| Remaining setup budget | 1,870 ms |
| Free heap entering setup | 215,392 bytes |
| Free heap at failed setup | 189,220 bytes |

The preceding SSAP Quick Settings launch transmitted successfully. The first pointer command failed during connection establishment.

The remaining Custom Action steps were abandoned through the existing queue failure path.

The failure occurred before pointer command transmission and did not exhaust the overall connection setup budget. The available evidence does not identify the underlying cause or establish that additional timeout allowance would prevent the failure.

No automatic command replay was introduced.

#### 20.9.3 Resource accounting and recovery

Flight Recorder 47 captured approximately 21 minutes of continuous operation, including ordinary navigation, HOME commands and repeated mixed SSAP/pointer Custom Actions.

| Diagnostic | Observed result |
|---|---:|
| Physical dispatch attempts | 9 |
| Accepted physical dispatches | 9 |
| Peak queue depth | 1 |
| Final queue depth | 0 |
| Control connections opened / closed | 9 / 9 |
| Pointer connections opened / closed | 8 / 8 |
| SSL contexts created / released | 9 / 9 |
| SSAP requests sent / acknowledged | 6 / 6 |
| Pointer commands transmitted | 28 |
| Runtime transport failures | 1 |
| Connection cleanup errors | 0 |
| Pending LG requests at shutdown | 0 |

Neither LG connection remained active at shutdown.

Physical controls remained responsive following the transport failure. The application continued operating until an intentional manual reboot captured the Flight Recorder.

These results support effective application-level failure containment and resource cleanup for the observed failure.

Balanced adapter counters do not independently establish that every underlying CircuitPython, lwIP or mbedTLS resource was released.

#### 20.9.4 Memory observations

Flight Recorder 47 recorded the following memory checkpoints:

| Checkpoint | Free heap |
|---|---:|
| Original RUN baseline | 264,896 bytes |
| Before failure cleanup | 214,068 bytes |
| After connection cleanup | 243,412 bytes |
| After recovery garbage collection | 253,984 bytes |
| Periodic MEM report at 20 minutes | 255,088 bytes |
| RUN exit | 253,216 bytes |
| Final snapshot in CONFIG | 33,056 bytes |

Connection cleanup and recovery garbage collection increased available heap by 39,916 bytes.

The periodic MEM report at approximately 20 minutes was within 3.7 percent of the original RUN baseline.

Instantaneous PERF measurements fluctuated substantially during otherwise responsive operation. Low readings subsequently recovered without reboot.

The final snapshot was taken after leaving RUN and entering CONFIG. It is not directly comparable with the earlier memory checkpoints and does not independently establish a memory leak.

The observed behavior reinforces the importance of distinguishing:

- Instantaneous free heap.
- Free heap following garbage collection.
- Comparable checkpoints within the same operating mode.
- Application-level resource accounting.
- Potential allocations or retained resources within the underlying runtime and networking stack.

#### 20.9.5 Physical responsiveness and apparent restarts

Earlier experimental sessions exhibited persistent Custom Action encoder sluggishness and apparent unexpected restarts.

The restart mechanism was not conclusively identified. Serial disconnection alone is not sufficient evidence of a device reset.

Local-control testing captured in Flight Recorders 45 and 46 reproduced encoder sluggishness without any LG command execution, pairing activity or established LG transport connections during those boots.

A standalone CircuitPython rotaryio test subsequently demonstrated apparently normal encoder operation.

Further testing exercised:

- The ordinary Roku + Denon configuration.
- A configuration containing only one Custom Action in the Den.
- Activation of the LG-only configuration without reboot.
- A cold boot into the LG-only configuration.
- Ordinary WSS pointer navigation.
- WSS HOME commands.
- Repeated mixed SSAP/pointer Picture Cycle execution.

Persistent encoder sluggishness and unexpected restarts were not reproduced during the final FR47 test session.

The intermittent WSS connection failure was reproduced, but the application recovered and remained responsive.

A causal relationship between the three observed symptoms remains unproven.

#### 20.9.6 Deferred runtime investigation

One working hypothesis is that particular WSS failure paths may retain resources within CircuitPython or its underlying networking and TLS implementation, even when application-level resource counters remain balanced.

Severe runtime memory pressure could potentially contribute to sluggish operation or an eventual restart.

This remains an unconfirmed hypothesis. FR47 demonstrated substantial memory recovery following the observed connection failure and does not establish an underlying runtime leak.

A future investigation should examine the actual CircuitPython 10.3.1 implementation, including:

- Socket connection failures and timeout handling.
- TLS setup and handshake failure paths.
- Partially initialized connection cleanup.
- Socket and TLS resource ownership and deallocation.
- lwIP and mbedTLS error propagation.
- Differences between application heap accounting and underlying runtime resource availability.
- Relevant changes in subsequent CircuitPython releases.

The existing private CIRCUITPY_HEAP_START_SIZE setting remains unchanged at 196608 bytes. This is the initial GC heap size, not a maximum heap limit.

No production timeout, transport, encoder or heap-setting changes were justified by the final Chapter 15 tests.

#### 20.9.7 Potential emergency Flight Recorder capture

A future diagnostic enhancement may provide automatic evidence capture when runtime memory pressure becomes severe.

A candidate approach is to detect unusually low available heap, perform a controlled garbage collection, and evaluate whether available heap remains critically low.

If sustained memory pressure is confirmed, the application could attempt a lightweight emergency Flight Recorder snapshot before a possible runtime failure.

Design considerations include:

- Avoid triggering on ordinary transient allocation fluctuations.
- Minimize allocations during detection and serialization.
- Consider a smaller emergency snapshot instead of the full recorder.
- Respect filesystem write ownership and availability.
- Bound capture frequency to prevent repeated flash writes.
- Preserve useful existing Flight Recorder evidence.
- Record the memory condition and reason for automatic capture.
- Investigate reset-reason and previous-boot diagnostic information.
- Avoid introducing an automatic reboot policy as part of the initial diagnostic implementation.

Emergency capture cannot be guaranteed if the runtime has already stalled, exhausted critical resources or become unable to write to the filesystem.

Thresholds, capture format and implementation details remain open design questions.

This is a proposed diagnostic enhancement, not an implemented Chapter 15 feature.

#### 20.9.8 Operational disposition

Chapter 15 concluded with a return to the ordinary Roku + Denon configuration, now including generation-specific LG Picture Cycle Custom Actions in both rooms.

PERF instrumentation was temporarily enabled for continued observation.

Everyday battery-powered operation and additional Flight Recorder captures are preferred over speculative production changes while the intermittent symptoms remain difficult to reproduce.

LG physical-button hold and repeat behavior, runtime WSS/TLS error-path analysis and potential emergency memory-pressure diagnostics are deferred to Chapter 16.

### 20.10 Chapter 16 — Defensive Transport Engineering

Chapter 16 investigated the LG adapter's resource ownership, native CircuitPython TLS failure behavior, receive-maintenance overhead, and recovery mechanisms.

The resulting production implementation separates reusable WebSocket transport machinery from LG-specific protocol and application policy.

The dispatcher, Dumb Queue, configuration schema, physical-control timing, and established Roku and Denon execution paths remain unchanged.

#### 20.10.1 Shared WebSocket transport

**Production modules:**

- `clonker/devices/lg_webos.py`
- `clonker/net/websocket.py`

The LG adapter retains responsibility for:

- SSAP commands and response interpretation.
- Pointer commands and pointer endpoint acquisition.
- Registration, authentication, and pairing.
- Certificate trust and SSL context reuse.
- Application activity and session-retention policy.
- Pending-response metadata and asynchronous failure propagation.
- Adapter-specific diagnostics.

The shared WebSocket module provides:

- TCP and optional TLS connection establishment.
- HTTP WebSocket upgrade.
- Masked client-frame transmission.
- Frame decoding and bounded receive buffering.
- Readiness-based receive maintenance.
- WebSocket PING, PONG, and peer-close handling.
- Explicit ownership and retirement of connection resources.

The `WebSocketConnection` class provides reusable transport mechanisms. The LG-specific subclass adds application activity tracking and receive diagnostics.

The `open_connection()` factory supports optional TLS context providers, connection subclasses, and diagnostic callbacks.

Ordinary WS connections can use the factory without LG-specific dependencies or callbacks.

The shared transport is not a second dispatcher, command queue, or device adapter.

#### 20.10.2 Defensive resource ownership and retirement

Chapter 16 established explicit ownership boundaries for partially initialized and established connections.

A secure connection retains both its SSL wrapper and its underlying raw TCP socket.

Connection retirement independently attempts:

1. Readiness poller unregistration.
2. Socket or SSL wrapper closure.
3. Closure of the distinct underlying raw socket, when present.

Failed connection establishment uses the same underlying retirement mechanism.

Connection references are detached before retirement. Failure of one cleanup operation must not prevent subsequent cleanup attempts.

Diagnostic callbacks are optional and best-effort. They must not replace the primary transport exception or prevent resource retirement.

The LG adapter independently retires pointer and control sessions. Shared runtime SSL context ownership is released when neither runtime connection remains.

Pending response metadata is cleared during adapter retirement.

Temporary pairing and credential-verification connections remain separate from reusable authenticated runtime sessions.

These mechanisms provide deterministic retirement attempts, not an unconditional guarantee that the native runtime has successfully released every internal resource.

#### 20.10.3 Receive-maintenance optimization

The original LG adapter frequently attempted nonblocking receives even when no incoming data was available.

Standalone experiments compared:

- Direct receive attempts on every application pass.
- Readiness checks on every application pass.
- Direct receives at 10, 20, and 50 ms intervals.
- Readiness-based receives at 20 and 50 ms intervals.
- Extended readiness-based operation.
- Small receive buffers and repeated connection establishment.

**Standalone experiment:** `tests/test_lg_webos_polling.py`

Both tested LG generations successfully completed the polling experiments.

The extended qualification produced:

| Measurement | Result |
|---|---:|
| Successful responses | 64/64 |
| Readiness checks | 11593 |
| Actual receive attempts | 176 |
| Empty-receive exceptions | 0 |
| Readiness checks avoiding a receive attempt | Approximately 98.5% |

These results supported adoption of a 20 ms receive-service interval for both WS and WSS.

The production transport uses `select.poll()` to check receive readiness before attempting nonblocking reads.

Readiness errors are treated as transport failures rather than ordinary empty receives.

The existing maximum read and frame-processing bounds remain in place.

The receive-service interval is independent of physical-control polling, action admission, outbound transmission, and Custom Action timing.

Application-level frame and response processing remains cooperative. The browser pairing management cadence also remains independent.

Readiness checks reduce unnecessary native receive operations but do not establish that every underlying TLS operation is strictly nonblocking.

No corresponding receive-maintenance changes were made to the Roku or Denon adapters during Chapter 16.

#### 20.10.4 Connection retention and application activity

The cost of establishing a secure WebSocket connection is substantially greater than the cost of sending a command through an established connection.

Chapter 16 introduced separate LG retention intervals:

| Transport | Idle-retirement interval |
|---|---:|
| WS | 10 seconds |
| WSS | 60 seconds |

Successful WSS pointer commands renew the parent control session's application activity.

WSS PING/PONG maintenance does not renew application activity merely because a protocol response was transmitted.

This distinction prevents periodic peer PING messages from unintentionally keeping an otherwise unused secure connection alive indefinitely.

Pointer sessions may expire independently. Retirement of the parent control session also retires its dependent pointer session.

Ordinary WS retains its established activity and expiration behavior.

Endpoint changes, credential changes, configuration activation, pairing initiation, and transport failures can retire sessions before their idle intervals expire.

No background keepalive traffic was introduced to preserve idle connections.

#### 20.10.5 CircuitPython native TLS source investigation

**Investigated runtime:** CircuitPython 10.3.1 on Raspberry Pi Pico 2 W.

Relevant source:

- [CircuitPython 10.3.1 SSLSocket.c](https://github.com/adafruit/circuitpython/blob/10.3.1/shared-module/ssl/SSLSocket.c)
- [Pico native Socket.c](https://github.com/adafruit/circuitpython/blob/10.3.1/ports/raspberrypi/common-hal/socketpool/Socket.c)

Inspection of the native SSL implementation identified a specific cleanup omission in the TLS handshake failure path.

The normal SSL socket close operation closes the underlying socket and releases the associated mbedTLS structures.

The terminal handshake error path instead marks the SSL wrapper closed and releases its mbedTLS structures without explicitly closing the underlying socket.

A subsequent wrapper close can return immediately because the wrapper is already marked closed.

Consequently, successful return from the SSL wrapper's close operation does not establish that its underlying raw socket has been retired.

The production transport was defensively modified to retain the raw socket independently and explicitly attempt closure of both socket layers.

The observed native behavior was subsequently investigated using controlled hardware experiments.

#### 20.10.6 Clonker Transport Failure & Recovery Laboratory

Chapter 16 introduced a focused laboratory for repeatable transport failure and recovery testing.

The laboratory separates software-level fault injection from actual native TCP, TLS, and WebSocket failures.

| Laboratory | Scope | Qualification |
|---|---|---:|
| LAB-16A | Controlled software-level transport and cleanup failures | 30/30 |
| LAB-16B.1 | Native TCP and ordinary WebSocket failures | 36/36 |
| LAB-16B.2 | Native TLS and secure WebSocket failures | 52/52 |
| LAB-16C | Comparative native TLS resource retirement | Qualified |

The first three laboratories completed 118 successful test executions.

LAB-16C was evaluated separately using comparative resource measurements rather than adding its iterations to the earlier test count.

Native TLS experiments exercised:

- Successful certificate verification and WSS establishment.
- TCP connection failure through a TLS wrapper.
- Invalid TLS records.
- Stalled TLS handshakes.
- Certificate verification failure.
- Encrypted WebSocket upgrade rejection.
- Unexpected encrypted peer disconnection.
- Successful subsequent WSS connections.

The desktop laboratory uses a dedicated locally generated certificate and private key.

The certificate is copied to the Pico for trusted laboratory connections. The private key remains on the desktop host and must not be committed or deployed to the Pico.

The laboratory is independent of production equipment credentials and does not require changes to the active configuration.

#### 20.10.7 Native error classification and recovery

Controlled experiments produced the following native errors:

| Failure condition | Observed error |
|---|---|
| Plain TCP connection failure | OSError 119 |
| TCP connection failure through TLS wrapper | OSError 119 |
| Invalid TLS handshake record | OSError -29184 |
| Stalled TLS handshake | OSError 116 |
| Certificate verification failure | OSError -12288 |
| Ordinary WS receive timeout | OSError 116 |

The invalid-record failure reported `MBEDTLS_ERR_SSL_INVALID_RECORD`.

The certificate failure reported `MBEDTLS_ERR_X509_FATAL_ERROR`.

The controlled TCP connection failure through the TLS wrapper occurred after approximately 3009 ms with a configured 3000 ms connect timeout.

Earlier production Flight Recorders 48 and 63 reported WSS pointer connection failures with OSError 119 after approximately 3006 ms.

The similarity supports an underlying TCP connection-establishment failure as a plausible explanation for those production observations.

It does not conclusively identify their cause.

The native TLS laboratory completed four consecutive runs without rebooting between runs:

| Run | Tests passed | Starting free heap | Final free heap |
|---|---:|---:|---:|
| Initial | 13/13 | 377408 | 376816 |
| Repeat 1 | 13/13 | 376816 | 376816 |
| Repeat 2 | 13/13 | 376816 | 376784 |
| Repeat 3 | 13/13 | 376816 | 376816 |

The initial 592-byte reduction did not accumulate during subsequent runs.

Initialization of the default certificate trust resources is a plausible explanation, but the precise allocation was not identified.

All 24 designated WSS recovery connections succeeded.

No progressive degradation in recovery connection performance was apparent.

These observations support stable recovery under the tested conditions, not exhaustive native memory-leak qualification.

#### 20.10.8 Comparative native TLS retirement experiment

**Standalone experiment:** `tests/test_websocket_retirement.py`

LAB-16C compared three retirement strategies following deliberately induced native TLS handshake failures.

The same invalid-record TLS server, certificate trust material, and native TLS implementation were used for each strategy.

Strategies A and B retained three raw socket references during measurement.

Strategy C released the raw references and performed garbage collection.

| Strategy | Wrapper close | Explicit raw close | Reference handling | Available socket capacity |
|---|---|---|---|---|
| A | Yes | Deferred | Retained | 7 -> 4 |
| B | Yes | Yes | Retained | 7 -> 7 |
| C | Yes | No | Released before GC | 7 -> 7 |

Strategy A demonstrated that the native SSL wrapper could report successful closure while underlying socket allocation capacity remained occupied.

Three failed handshakes consumed three available socket slots.

Explicit safety retirement restored all seven available slots.

Strategy B preserved all seven slots despite retaining the same number of raw socket references.

Strategy C demonstrated that releasing the references and performing garbage collection could also restore socket availability under the controlled test conditions.

Each of the three Strategy C iterations recovered all seven available socket slots and successfully established a subsequent trusted WSS connection.

Post-GC free heap was 382800 bytes after each Strategy C failure.

The complete comparative laboratory began and ended with 382864 bytes of measured free heap.

No net Python heap reduction remained.

**Engineering conclusion:**

The native TLS handshake error path contains a reproducible resource-cleanup omission.

Wrapper-only retirement is insufficient while the underlying raw socket remains referenced.

Explicit dual retirement avoids depending on eventual garbage collection for native socket availability.

Garbage collection successfully compensated for the omission after reference release in this experiment.

The results do not establish a permanent native memory leak.

The socket-capacity probe measures available native socket allocation capacity rather than every lwIP or mbedTLS resource. Socket allocation can itself trigger garbage collection.

The observed seven available slots are specific to the laboratory environment and are not a universal platform capacity guarantee.

The laboratory also established that native socket exhaustion can raise `RuntimeError: Out of sockets`, rather than only OSError or MemoryError.

The bounded capacity probe explicitly handles this condition.

#### 20.10.9 Production disposition and remaining boundaries

The Chapter 16 shared WebSocket transport and LG adapter passed incremental integrated hardware qualification throughout development.

Verified operational paths included:

- Ordinary WS and secure WSS navigation.
- SSAP command execution.
- Generation-specific Picture Cycle Custom Actions.
- Endpoint transitions.
- Integrated pairing approval, cancellation, and timeout.
- Idle session retirement and subsequent reconnection.
- Configuration management.
- Recovery from observed connection failures.

Flight Recorder diagnostics were extended with readiness-service counters, receive attempts, empty-receive exceptions, protocol-maintenance counters, and bounded connection-retirement reasons.

Retirement diagnostics describe the latest recorded events rather than an exhaustive history of every connection.

The validated initial heap setting remains unchanged:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
```

This is an initial Python heap configuration, not a maximum heap limit or a substitute for defensive resource ownership.

The CONFIG Socket Gremlin remains a separate unresolved investigation.

Neither the comparative TLS retirement experiment nor the production refactor establishes that the native cleanup omission caused the original CONFIG socket-send stalls, earlier physical sluggishness, spontaneous restarts, or every intermittent WSS connection failure.

Chapter 16 concludes with the current production transport retained and extended everyday operation continuing.

Further production changes require new evidence or a specific demonstrated requirement.

Deferred work includes:

- LG physical-button hold and repeat behavior.
- Emergency Flight Recorder capture under sustained critical memory pressure.
- Defensive hardening of the management HTTP server.
- Further WebSocket upgrade validation.
- Evaluation of readiness-based receive maintenance for Roku and Denon.

**Chapter 17 follow-up:** The Denon receive-maintenance investigation has since been completed, including comparative laboratory measurements, production optimization, battery-powered regression and controlled connection lifecycle qualification. See Section 9. The Roku investigation subsequently produced the shared outbound HTTP transport, defensive held-key recovery improvements and expanded persistent HTTP command eligibility. See Sections 10–13. Further Roku volume-release timing optimization remains pending.

See [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md) for reusable engineering principles and [Development History](DEVELOPMENT_HISTORY.md) for the chronological investigation.

**Explicit ownership. Independent retirement. Measured recovery.**

---

### 20.11 Chapter 17 — WSS recovery experiments and pairing separation

Intermittent cold WSS failures remained observable during mixed Roku/LG operation. Failures occurred during TLS-wrapped connection establishment and, in one case, pointer discovery receive. CircuitPython reported EINPROGRESS (119) and ETIMEDOUT (116). The recorded connect stage includes TLS-wrapped socket connection work; it is not evidence of a purely TCP failure.

Standalone coexistence testing completed 18/18 LG probes and 168/168 HTTP transactions across ordinary requests, persistent taps, direct key holds and adapter-driven holds, including reduced Python heap experiments. These tests did not reproduce the full production scheduler or every production allocation pattern. Neither Roku causation nor a common native memory leak was established.

Experiments with initial heap settings of 163840 and 229376 produced worse WSS behavior in limited trials. The accepted private deployment setting remains 196608. The recurring approximately 4 KiB discrepancy remains an observation, not a diagnosed leak.

An eight-second connect attempt still failed in production. The retained experimental policy instead uses a ten-second setup budget, a four-second connect timeout, and at most one fresh connection attempt following a qualifying initial WSS connect error. Retry requires successful retirement of the failed setup and sufficient remaining setup budget (at least four seconds). A 500 ms settling interval and garbage collection precede the replacement attempt. Registration and application commands are not replayed. Ordinary WS and warm-session behavior are unchanged by this connection retry policy.

The retry counters distinguish attempted replacement connections from successful replacement WebSocket establishment. Successful Picture Cycles without retries do not qualify recovery. Two observed retry attempts also failed; cleanup completed without recorded cleanup errors. The policy is bounded but remains experimental, and synchronous setup can temporarily delay physical polling. A failed Custom Action may leave the television menu partially navigated; restore the expected starting UI before retrying manually.

Pairing implementation now resides in `clonker/devices/lg_webos_pairing.py`. The runtime adapter retains its public pairing interface and owns shared connection, registration and retirement mechanisms. The helper owns temporary pairing state, bounded response processing, approval deadlines and credential handoff. The management HTTP contract and Config v5 schema are unchanged. Both tested televisions completed pairing approval after extraction. Active cancellation and timeout were not independently requalified in that approval run. The extended registration manifest remains in the runtime adapter because WSS runtime authentication also uses it.

### 20.12 Runtime session recovery

Subsequent Chapter 17 development extended bounded
WSS recovery to the complete LG runtime session.

An eligible pointer connection establishment failure
may require retirement and reconstruction of both
the pointer and control connections.

The recovery mechanism may:

- Independently retire existing runtime connections.
- Release associated TLS resources.
- Perform garbage collection.
- Observe a bounded settling interval.
- Establish a fresh control connection.
- Perform fresh registration and pointer discovery.
- Continue the pending operation when delivery
  of its application command has not yet occurred.

Recovery remains subject to the original operation
deadline and explicit eligibility checks.

An uncertain application command is not replayed.

Successful runtime session recovery was subsequently
observed during production battery operation.

Other recovery attempts failed, demonstrating that
the policy improves recovery opportunities without
guaranteeing successful connection establishment.

A failed Picture Cycle Custom Action may still
leave the television UI partially navigated.

### 20.13 Natural resource lifecycle

Standalone qualification exercised the configured
Picture Cycle Custom Action across a five-minute
serviced inactivity interval.

Both Custom Actions completed successfully.

The experiment observed natural connection
retirement, TLS context release, automatic garbage
collection and subsequent cold establishment.

The laboratory did not explicitly retire the
runtime session between the two actions.

The experiment supports the intended resource
lifecycle but does not reproduce every production
scheduler activity or allocation pattern.

Raw free heap fluctuations between collections
are not independently evidence of a memory leak.

### 20.14 Native TCP establishment investigation

Subsequent native failure evidence motivated
investigation of TCP establishment independently
of TLS negotiation.

The investigation used the Raspberry Pi Pico 2 W
running CircuitPython 10.3.1.

Successful blocking raw TCP connect calls
consistently returned after approximately 100.6 ms
in the standalone laboratory.

This observation is consistent with the native
implementation's connection wait cadence.

It is not a direct measurement of network
handshake duration.

Nonblocking connection initiation returned in
approximately one millisecond or less.

Repeated native connection calls demonstrated
the following state progression:

| Numeric error | Observed interpretation |
|---|---|
| 119 | EINPROGRESS |
| 120 | EALREADY |
| 127 | Connected-state guard |

Numeric error 127 was calibrated against a
known-connected socket.

The public errno interface did not expose
a symbolic EISCONN constant.

This connected-state observation is specific
to the tested native implementation and
requires qualification on future platforms
and firmware releases.

A newly allocated socket also reported POLLOUT
before any connect call had occurred.

Consequently, writable polling status alone
must not be interpreted as confirmation of
TCP connection establishment.

### 20.15 Cooperative TCP establishment

The Cooperative Connection Laboratory demonstrated
that a raw TCP connection can be initiated and
observed through short native calls.

The original socket remained usable after
connection establishment.

A subsequent HTTP transaction over the original
cooperatively established Roku socket returned
HTTP 200 successfully.

The experimental approach permits application
service opportunities between connection-state
observations.

Production integration would require explicit
pending-connection ownership and dispatcher
continuation semantics.

The production dispatcher does not currently
implement this experimental connection mechanism.

### 20.16 Separating TCP establishment from TLS

The E2 laboratory technique demonstrated an
alternative secure connection sequence:

1. Allocate a raw TCP socket.
2. Initiate nonblocking TCP establishment.
3. Observe successful connection completion.
4. Wrap the established TCP socket.
5. Initiate encrypted I/O.
6. Allow implicit native TLS negotiation.
7. Validate the WebSocket upgrade response.

No SSL connect call is required by this
experimentally demonstrated sequence.

The native SSL implementation performs TLS
negotiation implicitly during encrypted I/O.

The laboratory retains the production LG
certificate trust and hostname configuration.

Certificate verification is not disabled.

Representative E2 measurements:

| Measurement | Observed result |
|---|---:|
| Initial TCP connect call | 0.702 ms |
| Total TCP observation | 15.900 ms |
| Longest connection observation call | 0.275 ms |
| TLS wrapping | 7.080 ms |
| Encrypted upgrade operation | 451.172 ms |

These are individual experimental measurements,
not statistically qualified performance benchmarks.

Separating TCP establishment from TLS allocation
and negotiation may provide:

- Independent TCP establishment deadlines.
- Reduced blocking during TCP establishment.
- Deferred allocation of TLS resources.
- Improved failure-stage classification.
- Observation of pending connections before
  deciding whether retirement is necessary.
- Reusable establishment infrastructure for
  multiple transport protocols.

### 20.17 Final cooperative transport qualification

LG-17Q.8 completed seventeen functional cases,
including repeated establishment, reduced-heap
operation, controlled termination and establishment
following extended inactivity.

All seventeen cases reported successful resource
retirement.

All fourteen complete connection cases validated
the required WebSocket upgrade response headers.

The laboratory used a 240 KiB reduced free heap
target for its memory-pressure experiments.

Initial collected free heap was 364192 bytes.

Final collected free heap was 364176 bytes.

No significant cumulative Python heap loss was
observed during this run.

The laboratory did not transmit LG registration
or application control commands.

The results establish functional feasibility,
not complete production adapter qualification.

### 20.18 Residual native TLS blocking

Nonblocking SSL I/O successfully completed
encrypted WebSocket upgrades.

However, all fourteen complete connection cases
exceeded the experimental 25 ms individual
native-call timing target.

This includes the nonblocking TLS cases.

The final blocking reference case reported
a maximum simulated service gap of approximately
482.3 ms.

The retained qualification summary does not
identify the specific longest native operation
in every nonblocking TLS case.

Consequently, fully cooperative TLS negotiation
has not been demonstrated.

A Python operation deadline cannot necessarily
interrupt an already-blocked native call.

**Nonblocking SSL does not necessarily mean
cooperative SSL.**

Separating TCP establishment from TLS remains
a potentially valuable architectural improvement
even if residual native TLS blocking cannot
be eliminated.

### 20.19 Production boundary and future development

The cooperative TCP and implicit TLS establishment
techniques remain experimental.

They have not replaced the production HTTP,
Denon TCP, WS or WSS establishment paths.

The existing Chapter 17 production implementation
remains the operational baseline.

The original intermittent TCP establishment
failure has not been eliminated or conclusively
diagnosed.

Future production integration should initially
target LG WSS, where the potential benefit
is greatest.

Required engineering work includes:

- Explicit pending-connection ownership.
- Cooperative dispatcher continuation.
- Preservation of FIFO execution semantics.
- Original operation deadline enforcement.
- Cancellation during pending TCP establishment.
- Independent resource retirement.
- Failure fingerprint integration.
- Protection against uncertain command replay.
- Deterministic and native regression qualification.
- Extended mixed-adapter battery operation.

Other transport integrations should follow
successful qualification of the initial
production implementation.

The private deployment heap setting remains
unchanged:

`CIRCUITPY_HEAP_START_SIZE = 196608`

The accepted firmware baseline remains
CircuitPython 10.3.1.

Detailed laboratory results are retained in the
[Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md).

**Inspect. Measure. Understand. Optimize. Qualify.**

### 20.18 Chapter 18 cooperative production establishment

The experimental TCP-first establishment mechanism
has been incorporated into the production transport
architecture.

#### Shared TCPConnector

Module:

    clonker/net/tcp.py

TCPConnector owns incomplete TCP establishment.

Its responsibilities include:

- Creating and configuring the raw socket.
- Performing incrementally paced native connect attempts.
- Interpreting qualified native connection-state results.
- Enforcing an absolute establishment deadline.
- Transferring confirmed socket ownership.
- Retiring incomplete or failed connection attempts.

The default native connect retry interval is 10 ms.

Socket writability alone is insufficient evidence
of successful TCP establishment.

The connector does not own an application queue,
retry application commands, or implement equipment
protocols.

LG WebSocket establishment, Denon TCP establishment,
and shared HTTP establishment use this infrastructure.

#### Shared TLSStream

Module:

    clonker/net/tls.py

TLSStream upgrades an already-connected raw TCP
socket using the supplied TLS context.

Encrypted read and write operations can advance
incrementally.

The transport preserves operation deadlines,
pending write buffer identity, partial progress,
readiness information, and native execution timing.

Resource ownership and retirement remain explicit.

TLS context selection and equipment-specific
authentication remain adapter responsibilities.

#### Optional TCPProxy instrumentation

Module:

    clonker/net/tcp.py

Introduced during Chapter 19, TCPProxy provides
optional observation of an established native
TCP socket.

TCPProxy is independent of TCPConnector.

A transport consumer may explicitly wrap a
connected socket:

```python
raw = connector.take_socket()
proxy = TCPProxy(raw)
```

The proxy preserves native return values and
exceptions while recording:

- Native send and receive call counts.
- Transferred byte counts.
- Native exception information.
- Cumulative and individual execution durations.
- Details of the longest send and receive calls.

Diagnostic dictionaries are generated on demand
through snapshot().

The initial implementation does not introduce
automatic retries, pacing, fragmentation,
or recovery policies.

CircuitPython 10.3.1 native SSL successfully
uses the proxy's Python-defined send and
recv_into callbacks.

Native SSL readiness polling, however, requires
a native stream interface that the Python proxy
does not provide.

#### Optional interval-based TLS readiness

TLSStream supports two cooperative readiness modes:

- Native readiness polling (default).
- Interval-based nonblocking I/O attempts.

The alternative mode is selected explicitly:

```python
stream = TLSStream(
    proxy,
    context,
    server_hostname,
    use_native_poll=False
)
```

Interval-based operation retains existing
operation deadlines, partial-write handling,
retry intervals and resource ownership.

Following a retryable native result, TLSStream
yields to its caller and permits another I/O
attempt after the configured retry interval.

No internal sleep, additional scheduler,
or application queue is introduced.

This mode may also be used with an unproxied
native TCP socket.

Neither readiness mode can preempt a native
networking call that has already blocked.

Chapter 19 standalone qualification demonstrated
successful native WSS establishment with both
readiness modes and optional TCPProxy instrumentation.

Measured incremental live Python heap overhead
for TCPProxy was approximately 307 bytes per
connection following garbage collection.

Persistent proxied WebSocket operation was
subsequently qualified through standalone
and integrated Chapter 19 experiments.

Production LG WSS connections now use TCPProxy
instrumentation and interval-based TLS readiness.

Plain WebSocket connections retain their
original native readiness policy.

TCPProxy distinguishes retryable native results
from terminal errors and records native calls
exceeding a configurable stall threshold.

Failure Fingerprinter captures TCPProxy evidence
before failed connection resources are released.

Established LG connections also preserve bounded
diagnostic evidence when a stalled connection
is retired.

#### Shared TCPSendThrottle

Module:

    clonker/net/tcp.py

Introduced during Chapter 19, TCPSendThrottle
provides optional cooperative transmission
admission and pacing.

The throttle is independent of TCPConnector
and TCPProxy.

It does not:

- Own sockets.
- Buffer transmissions.
- Maintain an application queue.
- Sleep or block the dispatcher.
- Perform native networking operations.
- Introduce an independent scheduler.

A participating transport explicitly checks
transmission eligibility through ready() and
updates the throttle through completed().

The first transmission following sufficient
idle time is eligible immediately.

Subsequent transmissions are admitted according
to the configured minimum interval.

Multiple participating connections may share
a throttle instance.

#### Fixed and adaptive throttling

TCPSendThrottle supports two operating modes:

- Fixed minimum transmission interval.
- Adaptive transmission interval.

Adaptive operation doubles the current interval
following reported backpressure and halves it
following a successful outcome.

The interval remains bounded by configurable
base and maximum values.

The calling transport determines which outcomes
constitute backpressure.

The throttle does not independently interpret
native socket errors or transmission durations.

Adaptive relaxation currently depends on
subsequent successful outcomes rather than
elapsed idle time.

#### Current production throttle policy

| Transport | Throttle | Interval | Mode |
| --- | --- | --- | --- |
| Config HTTP Server | Enabled | 50 ms | Fixed |
| LG WSS Control | Enabled | 50 ms | Fixed |
| LG WSS Pointer | Enabled | 50 ms | Fixed |
| LG plain WS | Disabled | — | — |
| Roku HTTP | Disabled | — | — |
| Denon TCP | Disabled | — | — |

The Config Server owns an independent throttle
instance and retains its existing HTTP response
chunking and connection close grace policies.

LG WSS Control and Pointer connections share
one throttle instance.

The Config Server applies completion-to-start
pacing around native TCP send operations.

LG WSS applies start-to-start admission pacing
before native TLS write operations.

LG WSS admission does not individually govern
native TCP sends performed internally by TLS.

Existing Roku volume braking, Denon adaptive
command pacing and Custom Action recipe delays
remain independent of TCPSendThrottle.

Adaptive throttle operation has been qualified
in standalone testing but is not enabled in
production.

The Config Server supplies backpressure feedback.

LG WSS requires additional outcome feedback
before adaptive operation can be meaningfully
enabled.

#### Native TCP Gremlin localization

Chapter 19 TCPProxy instrumentation established
that the approximately ten-second WSS stall
occurs predominantly inside an underlying
native TCP send operation.

Integrated failures have recorded native TCP
send durations of approximately 10004 ms,
including calls reporting successful byte
acceptance upon returning.

Comparable ten-second native send stalls have
also occurred in the plain TCP Config Server.

TLS and LG webOS are therefore not necessary
conditions for the general native TCP stall.

CircuitPython's RP2350 networking implementation
contains a native TCP retry loop whose timing
is consistent with the observed failure.

The exact initiating resource condition and
native execution path remain unconfirmed.

Transmission throttling has demonstrated
successful cooperative admission and improved
observed LG WSS operation, but has not eliminated
the native TCP Gremlin.

Neither throttling nor interval-based readiness
can interrupt an already-blocked native call.

Full power-cycle experiments involving the
Clonker and LG television have produced
successful warm and cold Picture Cycles.

Long-term reliability and the contribution of
accumulated device or networking state remain
under investigation.

#### Native execution boundary

Cooperative transport design does not imply
preemptible native networking.

A native TLS operation may still occupy the
interpreter for an extended interval.

Standalone qualification observed individual
native TLS calls exceeding one second under
deliberate memory pressure.

The original approximately ten-second WSS failure
behavior has also recurred during integrated
operation.

##### Native TLS failure fingerprint

Production Flight Recorder captures established
a remarkably consistent failure signature:

- WSS establishment stage: upgrade_send.
- One native TLS write operation.
- Approximately 10,005.4 ms native execution time.
- One retryable WANT result.
- No intervening cooperative readiness polls.
- No application write progress.
- Raw TCP socket reported writable.
- Wi-Fi remained connected.

The resulting ETIMEDOUT exception is generated by
the Clonker's own expired operation deadline after
the native call returns.

Clonker-generated deadline exceptions include the
CLONKER_DEADLINE marker to distinguish them from
native timeout exceptions.

Representative native execution measurements:

| Flight Recorder | Native TLS I/O |
|---|---:|
| FR 58 | 10,005.464 ms |
| FR 59 | 10,005.464 ms |
| FR 60 | 10,005.372 ms |
| FR 62 | 10,005.400 ms |

The consistency suggests a deterministic native
retry mechanism rather than ordinary variable
network latency.

CircuitPython 10.3.1 source inspection identified
a potentially relevant native TCP send retry loop
in the Raspberry Pi socketpool implementation.

The exact causal path remains unconfirmed.

Similar prolonged native send operations were
previously observed in the unencrypted CONFIG
HTTP server. A common underlying mechanism is
possible but has not been established.

##### The Gremlin Detector™

The LG adapter recognizes the characteristic
prolonged native TLS establishment failure using
the Native Failure Fingerprinter.

GREMLIN_THRESHOLD_MS is 9000 ms.

A newly detected qualifying failure produces the
OLED notification:

    LG: UH OH!
    TRY AGAIN

Detection remains observational and does not
automatically replay the failed command.

The detector records the failure sequence,
endpoint, connection role, occurrence time,
native I/O duration, and cumulative count.

##### Experimental recovery interventions

The LG adapter retains selectable experimental
post-gremlin recovery policies.

| Policy | Behavior |
|---|---|
| none | Unassisted manual retry |
| settle | Cooperative 500 ms delay between confirmed TCP establishment and TLS wrapping |
| tcp | Preliminary raw TCP establishment and clean retirement before normal WSS establishment |

The experimental interventions are armed by a
qualifying gremlin encounter and exercised by
the next manually initiated command.

They remain scoped to the affected LG endpoint.

Successful restoration of the secure control
and pointer connection pair disarms the
intervention.

The First Sledgehammer™ (settle) was successfully
activated but did not prevent recurrence in FR 60.

The Second Sledgehammer™ (tcp) successfully
established and retired both preliminary TCP
connections in FR 62. Both subsequent WSS
attempts nevertheless encountered the same
characteristic native TLS stall.

Neither intervention demonstrated effective
recovery in the captured experiments.

The Chapter 18 production recovery policy is:

    GREMLIN_RECOVERY = 'none'

The detector and experimental mechanisms remain
available without introducing routine additional
network traffic or automatic command replay.

##### Operational recovery and remaining investigation

Repeated operator observations indicate that
rebooting the Clonker can temporarily restore
successful LG WSS operation without rebooting
the television.

The condition has also occurred shortly after
a fresh Clonker startup.

Extended inactivity, delayed manual recovery,
and the relationship between LG service readiness
and CircuitPython native networking state remain
open investigative questions.

A television-side trigger and a client-side
native failure mechanism are not mutually
exclusive explanations.

Future investigation may include:

- Delayed manual recovery without intervention.
- CircuitPython native networking changes.
- Independent LG TLS capability testing.
- Standalone alternative TLS implementations.
- Targeted native networking reset experiments.

No Wi-Fi reset intervention or alternative TLS
implementation is integrated into production.

The precise underlying failure mechanism remains
unresolved.

**Cooperative scheduling cannot preempt a
blocking native operation.**

#### LG session continuation

Runtime control and pointer establishment retain
continuation state across dispatcher opportunities.

Existing authentication, session recovery, pairing,
and bounded acknowledgement responsibilities remain
with the LG adapter.

Independent eligible commands can proceed while
LG establishment is incomplete, subject to native
execution limitations.

Pairing retains its separate CONFIG-mode lifecycle.

Successful pointer transmission does not independently
confirm the resulting visible television behavior.

#### Denon connection continuation

The Denon adapter uses TCPConnector for initial
persistent connection establishment.

Established connection reuse and adaptive command
pacing remain separate adapter policies.

Cancellation of incomplete establishment does not
unnecessarily retire a healthy established connection.

The existing synchronous established-socket send
operation remains a potential native execution
boundary.

FR 43 recorded 150 successful transmissions using
one persistent connection, with no Denon failures.

#### Resource ownership

Shared transport objects do not constitute a
global connection manager.

Each adapter retains responsibility for its
associated connection and protocol lifecycle.

Incomplete transport operations remain associated
with their initiating command or maintenance owner.

**Cooperative concurrency, not parallelism.**

### 20.20 Chapter 20 — Device-Specific Connection Lifecycle Policies

Shared transport mechanisms, device-specific lifecycle policies.

Shared networking modules provide reusable mechanisms without imposing identical connection lifetimes, pacing policies or failure recovery behavior on every device.

Each adapter retains authority over its own connection lifecycle.

#### L1 — WSS connection retention

The LG adapter provides:

    WSS_IDLE_RETIREMENT = False

Healthy WSS control and pointer connections are retained across idle periods.

The configured WSS idle threshold remains 25 seconds but is not enforced while voluntary WSS idle retirement is disabled.

Plain WS retains its existing ten-second idle retirement policy.

Endpoint changes, credential changes, explicit shutdown and legitimate transport failures continue to retire affected resources.

FR78 through FR80 established that voluntary idle retirement and connection establishment are not necessary conditions for the characteristic production Gremlin.

#### L2 — Optional blocking transmission

The shared TCP module provides:

    send_with_timeout(sock, buffer, timeout)

The timeout is expressed in seconds.

A zero timeout preserves ordinary nonblocking transmission.

A positive timeout temporarily selects blocking transmission and restores nonblocking operation afterward.

This helper assumes that the socket normally operates in nonblocking mode.

The optional write timeout is propagated through WebSocketConnector and TLSStream.

The LG adapter currently selects:

    WSS_WRITE_TIMEOUT = 1.0

This policy applies to WSS writes, including background WebSocket protocol responses.

Cooperative TCP establishment and nonblocking receive maintenance remain unchanged.

The existing WSS transmission throttle remains enabled at 50 ms.

The blocking write option is independent of TCPProxy instrumentation and TCPSendThrottle admission policy.

Denon retains its established blocking transmission and temporary nonblocking receive behavior.

Roku and management HTTP retain their existing transmission policies.

A configured timeout does not guarantee an upper bound on native operation duration.

FR81 demonstrated encouraging WSS reliability during the initial L2 regression.

FR82 subsequently recorded the characteristic ten-second native transmission abnormality with blocking writes and throttling enabled.

L2 remains enabled but is not a demonstrated Gremlin correction.

#### D1 — Expanded Denon persistent TCP execution

Chapter 20 expands the existing Denon TCP adapter beyond volume control.

Recognized mute, Quick Select and Movie sound mode commands now use the same persistent connection as volume commands.

The configuration representation remains HTTP-based.

The adapter coordinator transparently selects native TCP for recognized commands.

Unrecognized HTTP commands retain generic HTTP execution.

No new dispatcher, transport implementation or configuration command kind was required.

FR83 recorded 80 successful Denon TCP transmissions, 77 connection reuses, three connection establishments and two intentional receiver-change retirements.

No Denon connection, transmission, receive or close failures were recorded.

The complete D1 functional regression passed.

#### Native execution boundary

CircuitPython native source review identified a TCP send retry path involving up to 200 retries and 50 ms delays following lwIP ERR_MEM conditions.

The resulting nominal ten-second duration is consistent with production Gremlin observations.

A conditional false-success concern was also identified in the native retry implementation.

Neither finding has been conclusively correlated with the production runtime failure through native instrumentation.

Detailed evidence, experimental history and outstanding questions are maintained in:

[TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md)

Nonblocking by default. Blocking by deliberate exception.

Be aggressive about preserving healthy connections. Be meticulous about retiring unhealthy ones.

---

## 21. Regression Tests and Verification

Standalone experiments and regression tests live in:

```text
firmware/tests/
```

They are deployed to:

```text
/tests/
```

on the Pico.

A typical test is launched from the CircuitPython REPL:

```python
exec(open("/tests/test_filename.py").read())
```

The directory includes application regression tests and independent hardware, protocol, and CircuitPython experiments.

Not every test should be run against an active production application.

Persistence tests may require Pico-owned filesystem writes.

### 21.1 Automated regression suites

| Test | Chapter 12 | Chapter 13 |
|---|---:|---:|
| `test_config_validation.py` | 49/49 | 71/71 |
| `test_config_persistence.py` | 56/56 | 56/56 |
| `test_typed_adapters.py` | 56/56 | 85/85 |
| `test_config_activation.py` | 54/54 | 54/54 |
| `test_typed_queue.py` | 92/92 | 153/153 |
| `test_typed_physical.py` | 129/129 | 129/129 |
| **Total** | **436/436** | **548/548** |

Chapter 12 results were implementation-stage runs. All six Chapter 13 suites passed on the physical Pico after LG and Wake-on-LAN integration, before final comment and equivalent editor-label cleanup.

### 21.1.1 Chapter 17 focused qualification

| Test or experiment | Result |
|---|---:|
| Denon receive-maintenance comparison | 5/5 cases |
| `test_denon_switching.py` | 12/12 checks |
| HTTP efficiency laboratory | 80/80 transactions |
| `test_roku_hold_recovery.py` | 24/24 checks |
| `test_http_transport_recovery.py` | 37/37 checks |
| `test_http_transport_live_recovery.py` | 18/18 checks |
| `test_typed_adapters.py` | 162/162 checks |
| `test_http_wss_coexistence.py` | 18/18 LG probes; 168/168 HTTP transactions |
| `test_denon_adaptive_pacing.py` | 15/15 checks |
| `test_failure_diagnostics.py` | 33/33 checks |
| `test_failure_diagnostics_integration.py` | 20/20 checks |
| `test_lg_failure_recovery.py` | 15/15 checks |
| LG natural resource lifecycle laboratory | 2/2 Custom Actions |
| LG-17Q.7 cooperative connection laboratory | 12/12 TCP cases; 4/4 corrected TLS upgrades |
| LG-17Q.8 cooperative transport qualification | 17/17 functional; 17/17 retirement |

The three failure diagnostics and recovery suites
completed a combined 68 deterministic checks.

The final cooperative transport laboratory completed
all seventeen planned functional cases, including
fourteen fully validated WebSocket upgrades and
three controlled termination cases.

All seventeen cases reported successful resource
retirement. Overall collected heap changed by
only -16 bytes.

None of the fourteen complete connection cases
satisfied the experimental 25 ms individual
native-call timing target.

These are focused results from different test
scopes, not a single exhaustive regression run.

Simulated transport failures validate application
cleanup and error propagation. Live laboratories
exercise actual CircuitPython networking.

Battery observations supplement rather than replace
controlled tests.

Extended integrated battery qualification remains
incomplete.

Intermittent production WSS establishment failures,
the underlying TCP establishment investigation,
and CONFIG socket stalls remain open boundaries.

See the [Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md)
for detailed experimental results, qualification
conditions and limitations.

### 21.1.2 Chapter 18 interim focused qualification

| Test or experiment | Result |
|---|---:|
| Shared TCP establishment laboratory | 12/12 cases |
| Initial standalone TLS experiment | 15/15 WebSocket upgrades |
| Shared TLS lifecycle qualification | 17/17 retirement cases |
| Integrated Denon TCP, FR 43 | 150 successful transmissions |
| Cooperative Roku hold operation, FR 46 | 69 admitted detents; 62 successful HTTP requests |
| Individual Roku keypress experiments, FR 47–51 | 487/487 HTTP requests |
| Comparative HTTP throughput laboratory | 160/160 measured transactions |
| Final cooperative HTTP timing policy, FR 51 | 121/121 HTTP requests |
| Deployment integrity audit | 15/15 selected files |

These results represent different focused experiments
and implementation stages.

They must not be interpreted as a single exhaustive
regression suite.

The final HTTP timing policy has completed focused
Sunroom keypress qualification.

Fixed hold qualification is complete.

FR 52 recorded 307 accepted physical dispatches
and 154 successful persistent HTTP transactions
with zero transport failures.

Standalone GET and POST pipelining experiments
completed successfully. Production integration
was declined.

Physical driver refinements were subsequently
qualified in FR 55, with 68 accepted physical
dispatches and 89 successful persistent HTTP
transactions.

Further dispatcher ordering modifications and
physical polling instrumentation are deferred.

Synchronous compatibility paths, mixed-adapter
operation, and extended battery qualification
remain outstanding.

Intermittent WSS establishment failures remain
unresolved and are the next major investigation.

See Chapter 18 in [Development History](DEVELOPMENT_HISTORY.md)
for chronological results and experimental limitations.

### 21.2 Live Chapter 12 regression

Live equipment testing exercised:

- Generic HTTP.
- Denon persistent TCP volume.
- Roku persistent taps.
- Roku explicit button holds.
- Roku encoder-driven volume holds.
- Room selection.
- Independent mute histories.
- Custom Actions.
- Configuration editor operations.
- Repeated configuration saves.
- Management mode transitions.

The five operational execution paths remained functional in the observed tests.

### 21.3 Browser editor verification

Browser tests exercised:

- Registry-driven device selectors.
- Disabled future device types.
- LG configuration fields, subsequently enabled for operational use in Chapter 13.
- Protocol-aware command editing.
- Independent toggle commands.
- Custom Action creation and renaming.
- Stable Custom Action identifiers.
- Step ordering and delays.
- Room removal and recreation.
- Minimum room count.
- Obsolete recipe rejection.
- Valid Config v5 import.
- Persistent changed saves.

Chapter 13 additionally verified LG recipe import, manual key persistence, Wake-on-LAN editing and saves, and live LG and Wake-on-LAN execution. The complete restored everyday mixed configuration has not been independently retested as a whole.

Chapter 15 additionally verified integrated LG pairing through the configuration editor:

- Successful WS and WSS pairing.
- Assisted credential insertion without implicit configuration persistence.
- Previously issued and newly acquired credentials on both tested televisions.
- Television-side rejection.
- Browser cancellation before and after approval.
- Approval timeout and subsequent recovery.
- Invalid endpoint syntax and unavailable destination ports.
- Cleanup when leaving CONFIG mode.
- Expiry of an abandoned browser session.
- Correct pairing outcome and connection setup diagnostic attribution.

The final diagnostic regression is recorded in Flight Recorder 36. See Section 20.8 for implementation details and evidence boundaries.

### 21.4 Persistence endurance

Twenty consecutive changed saves succeeded after the memory-management improvements.

Five consecutive manual page refreshes also succeeded.

A subsequent save completed internally but encountered the unresolved management socket stall.

Management operation recovered without reboot.

Three further changed saves succeeded after temporary memory diagnostics were removed.

### 21.5 Remaining regression boundaries

Further testing remains appropriate for:

- Additional persistence and activation fault injection beyond the passing Chapter 13 suites.
- Interrupted-write recovery scenarios.
- Failures occurring after primary installation.
- Long-duration battery operation.
- Repeated management failure and recovery.
- Exhaustive rotated Flight Recorder retrieval.
- LG actual response-timeout testing, session-transition stress, longer endurance and newer-TV compatibility.
- Extended production operation following the Chapter 16 shared WebSocket refactor.
- Native networking recovery under sustained production memory pressure.
- Additional WebSocket upgrade validation and protocol compatibility testing.
- Final mixed-adapter qualification following the Chapter 18 cooperative transport integration.
- Fixed and adaptive Roku volume hold comparison, release timing, and reversal refinement.
- Cooperative Roku physical holds, cancellation, defensive release, and Test Remote regression.
- Synchronous HTTP compatibility driver qualification.
- Extended everyday operation following cooperative Denon TCP establishment.
- Dispatcher ordering restrictions and continued physical polling-gap observation following the Chapter 18 room-selector optimization.
- Natural LG WSS gremlin recurrence, delayed manual recovery, and future native TLS compatibility experiments.
- Additional native Denon network failure scenarios beyond the completed controlled lifecycle qualification.

Record the scope of each completed test.

Do not convert partial regression coverage into a claim of exhaustive reliability.

---

### 21.1 Manual Recovery — Supervisor Reload

Chapter 20 introduced an optional application
reload mechanism for the manual recovery
handshake.

The implementation resides in:

`firmware/clonker/controls/physical.py`

The current policy is:

```python
USE_SUPERVISOR_RELOAD = True
```

The manual recovery handshake performs a
best-effort Flight Recorder persistence
operation before invoking the selected
recovery mechanism.

When enabled:

```python
supervisor.reload()
```

When disabled:

```python
microcontroller.reset()
```

Supervisor reload restarts the application
through CircuitPython's VM cleanup and reload
mechanism rather than deliberately resetting
the processor.

Processor monotonic uptime is preserved.

The Flight Recorder persistence reason remains
`manual_reboot` for either recovery mechanism.

The software sleep and wake mechanism remains
unchanged.

Supervisor reload has been functionally verified
and appears subjectively faster than a complete
processor reset.

Improved recovery from native networking
degradation remains an investigative observation,
not an established guarantee.

### 21.2 Persistent Boot History

The portable Boot History utility resides in:

`firmware/boot_history/__init__.py`

The utility records startup diagnostics before
the primary Clonker application begins.

Each entry includes:

- Timestamp.
- Processor reset reason.
- Application run reason.
- Safe mode reason.
- USB connection state.
- Serial connection state.
- Automatic reload state.
- Processor monotonic uptime in seconds.
- Free Python heap in bytes.
- Allocated Python heap in bytes.

RTC-derived timestamps are explicitly identified
as unverified unless a trusted timestamp is
supplied by the caller.

History files reside alongside the utility:

- `boot_history.txt`
- `boot_history.old.txt`

Each file is limited to 8192 bytes.

One previous generation is retained through
automatic rotation.

Console reporting is unconditional during
normal utility execution.

File persistence is best effort and remains
subject to filesystem ownership and availability.

Boot History distinguishes application reloads
from processor resets and provides an early
runtime memory reference.

The utility has no external library or
Clonker-specific application dependencies.

HTTP retrieval of Boot History remains deferred.

### 21.3 Platform Qualification Boundary

CircuitPython 11.0.0 is the accepted production
runtime following Chapter 21 qualification.

The production platform remains Raspberry Pi Pico 2 W
with Clonker Config v5.

Replacement Pico hardware was qualified during
Chapter 21.

The characteristic native networking Gremlin
remains observable on the replacement hardware
and CircuitPython 11.0.0.

Earlier CircuitPython 10.3.1 experiments remain
historically relevant but do not describe the
current production runtime.

The accepted private platform memory configuration is:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
CIRCUITPY_PYSTACK_SIZE = 8192
```

The initial GC heap allocation is 192 KiB.
It is not a maximum Python heap size.

The Python execution stack allocation is 8 KiB.
It is independent of the GC heap and native C stack.

The initial heap setting was retained from earlier
qualification. The PYSTACK setting was adopted
following the Chapter 22 GH-22C investigation.

Neither setting constitutes a demonstrated cure
for the original native networking Gremlin.

See CIRCUITPYTHON_PLATFORM_TUNING.md for the
current platform configuration reference.

See DEVELOPMENT.md for deployment and qualification
procedures.

See TCP_GREMLIN_INVESTIGATION.md for detailed native
failure evidence and unresolved hypotheses.

### 21.4 Chapter 21 — Production allocation improvements

Chapter 21 introduced application allocation and
configuration-processing improvements while
preserving the existing configuration schema.

The retained CONFIG server settings include:

| Setting | Production value |
|---|---|
| RUNTIME_REVALIDATION_ENABLED | False |
| JSON_CONFIG_COPY_ENABLED | False |
| REVISION_CACHE_ENABLED | True |
| CONFIG_RESPONSE_CACHE_ENABLED | True |

Validated configuration remains under the existing
configuration lifecycle and ownership boundaries.

The optimized CONFIG response path avoids unnecessary
configuration reconstruction, repeated validation
and serialization where the existing validated
representation can safely be reused.

Revision and response caches remain associated with
the active configuration lifecycle.

Configuration changes must invalidate or replace
dependent prepared data through the established
activation process.

The CONFIG server retains its existing one-second
write timeout and 50 ms send throttle.

These application improvements do not establish
resolution of the native networking Gremlin.

### 21.5 LG configuration-time payload preparation

LGO8 moved additional LG payload preparation away
from runtime command execution.

The retained implementation includes:

- Static registration manifest byte representations.
- Shared registration payload construction for
  runtime registration and assisted pairing.
- Prepared escaped client-key representations.
- Configuration-time preparation of static SSAP
  command payload components.
- Fresh request identifiers for runtime SSAP requests.
- Direct JSON parsing of incoming byte payloads.

Prepared SSAP command data is associated with
the identity of validated configuration objects.

The adapter cache and LG prepared data are built
before configuration activation and published
through the existing configuration lifecycle.

Normal runtime registration uses prepared client-key
data.

Assisted pairing retains the required fallback for
newly obtained client keys.

Incoming JSON parsing still allocates the resulting
Python objects.

The optimization removes unnecessary intermediate
construction; it does not make JSON processing
allocation-free.

### 21.6 Chapter 22 — Demand-driven application receive processing

LG runtime WebSocket receive processing distinguishes
protocol maintenance from application response
processing.

Required WebSocket protocol frames continue to
receive appropriate handling.

Runtime pointer-channel text messages are ignored.

Runtime control-channel JSON parsing is bypassed
when no application response is outstanding.

Registration, discovery, assisted pairing and
outstanding SSAP response processing retain their
required JSON handling.

Flight Recorder request statistics distinguish:

- rx_json_parsed
- rx_json_skipped

The optimization does not suppress required
WebSocket PONG responses.

### 21.7 Adapter-owned WSS resource retirement

The LG adapter owns its runtime control and pointer
connections, associated setup and transmission
operations, pending response metadata and shared
SSL context.

Chapter 22 introduced selective WSS retirement
based on application intent.

The main application communicates the following
information through the existing adapter coordinator:

- Selected room.
- CONFIG operating-mode state.
- CONFIG-entry transition.
- Outstanding queued application work.

The LG adapter evaluates this information through
its maintain_retention() entry point.

The adapter remains responsible for deciding
whether its WSS resources should be retained
or retired.

The dispatcher does not acquire ownership of
adapter sockets or SSL contexts.

No generic resource lease, per-room connection
collection or separate maintenance state machine
is introduced.

#### 21.7.1 Room-departure retirement

During RUN mode, WSS resources may be retired
when the selected room differs from the room
associated with the retained connection.

The owning room is associated with runtime
application execution.

Outstanding application work defers retirement.

The production room-departure retirement switch is:

```python
WSS_ROOM_RETIREMENT = True
```

The corresponding Flight Recorder close reason is:

```text
room_changed
```

Returning to a room does not automatically
establish its WSS connections.

Connection establishment remains demand-driven.

#### 21.7.2 CONFIG-entry retirement

Entering CONFIG may retire retained LG WSS
resources.

The production CONFIG-entry retirement switch is:

```python
WSS_CONFIG_RETIREMENT = True
```

The corresponding Flight Recorder close reason is:

```text
config_entered
```

CONFIG retirement is associated with the operating
mode transition, not continuously enforced while
CONFIG remains active.

A pending retirement request may be deferred
until outstanding application work permits
resource cleanup.

The RUN-exit memory snapshot precedes adapter
retirement.

Test Remote remains permitted to establish
connections during CONFIG operation.

Extended Test Remote regression remains an
outstanding qualification item.

#### 21.7.3 Outstanding-work protection

Selective WSS retirement is deferred while any
of the following conditions exists:

- Outstanding queued application work.
- LG connection setup in progress.
- LG application transmission in progress.
- Outstanding LG application responses.

The queued-work guard is intentionally conservative.

Even unrelated queued application work may delay
WSS retirement.

This avoids introducing a more elaborate
resource-retention ownership mechanism.

Outstanding-work deferral remains subject to
additional functional qualification.

#### 21.7.4 Independent retention policies

The existing WSS time-based idle retirement
remains disabled:

```python
WSS_IDLE_RETIREMENT = False
```

Healthy WSS connections may remain established
while the owning room remains selected and no
other retirement condition applies.

Required WebSocket protocol maintenance
continues while connections remain established.

Ordinary LG WS idle-retirement behavior remains
unchanged.

Denon persistent TCP and Roku bounded persistent
HTTP reuse remain unchanged.

The retirement switches may be disabled
independently for diagnostic comparison or
retained-session stress testing.

### 21.8 Demand-driven WSS receive pacing

The current WSS receive pacing settings are:

```python
WSS_RX_PACING_ENABLED = True
WSS_CONTROL_ACTIVE_RX_NS = 20_000_000
WSS_CONTROL_IDLE_RX_NS = 500_000_000
WSS_POINTER_RX_NS = 500_000_000
```

The control connection uses the active receive
interval while an application response is pending.

Application transmission restores active response
processing when required.

Idle control and pointer connections use their
respective idle receive intervals.

With both connections established and idle, the
nominal scheduled receive-service frequency is
approximately four services per second.

The previous 100 ms idle intervals permitted
approximately twenty scheduled services per second.

The revised intervals therefore reduce nominal
idle receive-service frequency by 80 percent.

This is not necessarily an equivalent reduction
in native socket operations or radio activity.

The active control receive interval remains 20 ms.

Ordinary WS behavior remains unchanged.

Native readiness polling remains disabled for
LG WSS runtime receive processing.

Required protocol responses may be delayed by
the revised idle receive cadence.

The revised pacing passed functional Picture Cycle
and PING/PONG qualification in FR140.

### 21.9 LG WSS idle fast path

The production LG WSS idle fast path is enabled:

```python
WSS_IDLE_FAST_PATH = True
```

The fast path bypasses ordinary runtime maintenance
when all applicable eligibility conditions are met:

- WSS receive pacing is enabled.
- WSS time-based idle retirement is disabled.
- No connection setup is outstanding.
- No application transmission is outstanding.
- No application response is outstanding.
- Each retained connection uses WSS.
- Each retained connection's next receive deadline
  remains in the future.
- Neither retained connection has sufficient buffered
  data to contain a WebSocket frame header.

Absent connections do not require receive maintenance.

Existing receive deadlines and resource state
determine eligibility.

No additional scheduling timer is introduced.

Room-departure and CONFIG-entry retirement are
evaluated independently of this fast path.

A Wi-Fi connectivity change may not be detected
until the next required full maintenance pass.

Flight Recorder statistics distinguish:

- rx_idle_skips: idle fast-path bypasses.
- rx_polls: full runtime maintenance polls.

Earlier returns associated with the absence of
established connections are not included in the
combined fast-path and full-poll count.

FR141 demonstrated successful application and
protocol operation with approximately 99.3 percent
of those combined counted paths using the bypass.

### 21.10 Roku idle fast path

Roku retains independent maintenance responsibilities
for:

- Encoder-driven volume holds.
- Physical button holds.
- Persistent HTTP idle sockets.

The shared persistent HTTP transport exposes:

```python
def has_idle_socket(self):
    return self._socket is not None
```

This predicate reports whether a retained idle
socket exists.

It does not report connection health, socket
readiness or successful communication.

Active HTTP transactions remain owner-driven.

The production Roku idle fast path is enabled:

```python
IDLE_FAST_PATH = True
```

The adapter returns immediately when:

- No volume direction remains tracked.
- No physical button key remains tracked.
- No retained idle HTTP socket exists.

Otherwise, ordinary independent maintenance
responsibilities continue to execute.

Existing exception handling, release retries,
maximum-hold safeguards, braking and HTTP
connection-retirement behavior remain unchanged.

No additional runtime state or per-invocation
idle diagnostic counter is introduced.

FR142 qualified Roku navigation, normal physical
button release, HTTP reuse and idle retirement.

Sunroom Roku volume hold and braking regression
remains deferred.

### 21.11 Denon receive maintenance

The existing Denon persistent TCP implementation
already provides inexpensive maintenance gates.

Receive maintenance returns immediately when:

- No persistent socket exists.
- The next scheduled receive-service deadline
  has not arrived.

The existing receive-service interval is 50 ms.

Receive readiness and receive draining occur
only when the existing maintenance conditions
require them.

No Denon implementation change was required
during Chapter 22.

Persistent TCP eligibility and adaptive volume
pacing remain unchanged.

### 21.12 Current production maintenance summary

| Policy | Production behavior |
|---|---|
| Denon TCP | Persistent connection with scheduled receive maintenance |
| Roku HTTP | Bounded idle reuse with independent hold maintenance |
| LG ordinary WS | Existing time-based idle retirement |
| LG WSS time-based retirement | Disabled |
| LG WSS room-departure retirement | Enabled |
| LG WSS CONFIG-entry retirement | Enabled |
| LG WSS active control receive | 20 ms |
| LG WSS idle control receive | 500 ms |
| LG WSS pointer receive | 500 ms |
| LG WSS idle fast path | Enabled |
| Roku idle fast path | Enabled |
| WSS send throttle | Existing 50 ms interval |
| CONFIG send throttle | Existing 50 ms interval |
| WSS write timeout | Existing one-second policy |
| CONFIG write timeout | Existing one-second policy |

The existing shared cooperative TCP, TLS,
HTTP and WebSocket transport mechanisms
remain in place.

The dispatcher and Dumb Queue remain the
central application execution mechanism.

Adapter maintenance remains independent of
queue depth, subject to application-specific
outstanding-work protection for retirement.

### 21.13 Native networking limitation

Chapter 22 demonstrated that selective resource
retirement and demand-driven maintenance can
improve application resource management without
eliminating the native networking Gremlin.

The characteristic approximately ten-second
native TCP send abnormality remains observable
during both fresh WSS establishment and
established-session application transmission.

Successful Roku communication may coexist
with the WSS failure condition.

Successful Python resource cleanup does not
establish complete native networking recovery.

No additional automatic recovery mechanism
or platform migration was introduced.

The exact underlying native failure mechanism
remains unresolved.

See TCP_GREMLIN_INVESTIGATION.md for the
FR132–142 evidence and continuing investigation.

See DEVICE_ADAPTER_DESIGN.md, Section 17,
for the reference adapter engineering principles.

See DEVELOPMENT.md for current deployment,
qualification and outstanding regression work.

### 21.14 Python execution context and native TLS

The final Chapter 22 laboratory investigation
identified a second native TLS failure fingerprint.

GH-22C demonstrated an immediate native TLS EINVAL
during pointer discovery transmission after successful
control WSS establishment and launcher acknowledgement.

The failure was sensitive to Python execution context
and PYSTACK capacity.

Controlled comparisons produced:

- 2048-byte PYSTACK: FAIL.
- 4096-byte PYSTACK: PASS.
- 2048-byte PYSTACK: FAIL.

The accepted production PYSTACK allocation was
subsequently increased to 8192 bytes.

PYSTACK is an interpreter execution resource
independent of the garbage-collected Python heap
and native C stack.

The exact exception propagation and native TLS
error translation mechanism remains unconfirmed.

The original approximately ten-second native TCP
send abnormality subsequently recurred with the
enlarged PYSTACK.

These failure fingerprints must remain distinct:

| Characteristic | GH-22C | Original TCP Gremlin |
| --- | --- | --- |
| Principal error | EINVAL | ETIMEDOUT |
| Failure duration | Immediate | Approximately ten seconds |
| Execution-context sensitivity | Demonstrated | Not established |
| PYSTACK enlargement | Demonstrated mitigation | Failure subsequently recurred |
| Exact native mechanism | Unresolved | Unresolved |

No shared root cause has been established.

The existing cooperative transport architecture,
dispatcher, Dumb Queue and bounded failure
handling remain unchanged.

See PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
for detailed experimental evidence.

See CIRCUITPYTHON_PLATFORM_TUNING.md for platform
resource configuration and source verification.

---

## 22. Operational Rules Worth Preserving

- Keep management HTTP and outbound equipment transport policies independent.
- Use one shared Dumb Queue™.
- Preserve monotonic timing.
- Validate configuration at trust boundaries.
- Trust already validated configuration through controlled accessors.
- Avoid unnecessary full configuration copies.
- Verify persisted bytes without redundant reconstruction.
- Retain intentional administrative garbage collection boundaries.
- Preserve physical press/release ownership.
- Do not redirect an unavailable room.
- Do not automatically replay uncertain commands.
- Distinguish successful persistence from successful acknowledgment.
- Keep adapter maintenance independent of queue depth.
- Keep credentials out of logs and public recipes.
- Preserve useful standalone experiments.
- Do not confuse temporary allocations with a proven memory leak.
- Do not declare an unresolved socket defect fixed merely because it has temporarily recovered.
- Distinguish transmission, acknowledgement and actual equipment state.
- Keep LG response metadata bounded and separate from queued execution.
- Treat Wake-on-LAN as endpoint-independent transmission, not state confirmation.
- Retain explicit ownership of the underlying raw socket when creating a TLS wrapper.
- Independently retire readiness registrations, TLS wrappers, and raw sockets.
- Preserve the original transport exception when cleanup or diagnostic operations also fail.
- Do not confuse successful wrapper closure with verified native socket retirement.
- Keep network receive-service cadence independent of physical-control responsiveness.
- Distinguish transport liveness from application activity when renewing session-retention deadlines.
- Measure socket availability as well as Python heap recovery when investigating native networking failures.
- Prefer controlled failure injection over speculative production modifications.
- Retire adapter-owned resources when their application purpose ends, subject to outstanding-work protection.
- Distinguish operating-mode transitions from continuously enforced operating conditions.
- Preserve demand-driven connection establishment.
- Return early from adapter maintenance when no resources require attention.
- Reuse existing maintenance deadlines when no work is currently due.
- Preserve required protocol processing independently of application payload processing.
- Expose minimal shared transport resource predicates rather than duplicating resource ownership.
- Do not introduce additional scheduling machinery solely to implement an idle fast path.
- Qualify application efficiency improvements independently of unresolved native networking defects.

**Clonker controls intent. Equipment owns state.**

**One Monster. One Dumb Queue™.**

---

## 23. Related Documents

- [Architecture](ARCHITECTURE.md)
- [Configuration, Persistence & Recovery](CONFIGURATION.md)
- [Configuration Redesign](CONFIGURATION_REDESIGN.md)
- [Cooperative HTTP Server](COOPERATIVE_HTTP_SERVER.md)
- [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md)
- [Clonker Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md)
- [Operating Modes](OPERATING_MODES.md)
- [Hardware Design](HARDWARE_DESIGN.md)
- [Development & Deployment](DEVELOPMENT.md)
- [Development History](DEVELOPMENT_HISTORY.md)
- [TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md)
- [Python Execution Context Investigation](PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md)
- [CircuitPython Platform Tuning](CIRCUITPYTHON_PLATFORM_TUNING.md)
- [Configuration Recipes](../recipes/)

---

**THE CLONKER 10000**  
*Less sleek. More CLONK.*  
**CLONK! ⚡🔩**
