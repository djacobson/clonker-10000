# THE CLONKER 10000 — Development History

**Engineering journal — reconstructed October 19, 2026**  
**Repository:** [djacobson/clonker-10000](https://github.com/djacobson/clonker-10000)  
**Platform:** Raspberry Pi Pico 2 W / CircuitPython 10.3.1

> The Clonker has a memory. Occasionally it remembers the bugs, too.

---

## About This Journal

This document records the development history of The Clonker 10000.

It began as `configuration-testing.md`, a record of XML configuration tests. As the project evolved, it accumulated JSON experiments, browser integration tests, debugging discoveries, and implementation milestones.

It had become an engineering journal without quite realizing it.

This document reorganizes that history chronologically, preserves significant test evidence, and eliminates repetitive explanations better maintained in the project's technical documentation.

### How to interpret historical results

- **PASS:** The described behavior was observed in the Pico REPL, browser, or hardware within the stated test scope.
- **Implemented:** Present in the source code, but not necessarily tested under every condition.
- **Pending:** Not demonstrated at that point in development.
- **Historical:** Correct for that milestone, but possibly superseded by later work.

An earlier statement that JSON v2 was not integrated, for example, remains historically accurate even though integration was completed later.

This journal describes **how we got here**, not necessarily the current state of every feature.

Current documentation:

- [Architecture](ARCHITECTURE.md)
- [Configuration](CONFIGURATION.md)
- [Development & Deployment](DEVELOPMENT.md)
- [Operating Modes](OPERATING_MODES.md)
- [Chapter 2 Handoff](CHAPTER_2_HANDOFF.md)

The original test record and its revisions remain recoverable through Git history.

---

## Milestone Index

| Date | Milestone | Outcome |
|---|---|---|
| Oct 16, 2026 | 1. XML v1 configuration | Browser editing and persistence verified |
| Oct 16, 2026 | 2. JSON v2 persistence engine | Validation, revision, backups, and fallback verified |
| Oct 16, 2026 | 3. JSON v2 browser integration | Browser-to-flash persistence verified |
| Oct 16, 2026 | 4. Defensive browser tests | Stale-revision and no-change behavior verified |
| Oct 16–19, 2026 | 5. Production JSON and toggle schema | Active JSON v2 configuration established |
| Oct 19, 2026 | 6. Browser Test Remote | Fourteen logging-only actions verified |
| Oct 20, 2026 | 7. Dumb Queue and HTTP responsiveness | Logging-only queue validated; HTTP recovery improved |
| Oct 21, 2026 | 8. Outbound HTTP and burst execution | Real Denon/Roku commands verified; five-command burst passed |
| Oct 27, 2026 | 9. Runtime power/mute toggles | Denon/Roku ON/OFF, HDMI-CEC, configuration reset, and independent room histories verified |
| Oct 27, 2026 | 10. Chapter 4 firmware closeout | Toggle negative tests, cooperative scheduler interleaving, and Test Remote regression passed; no code changes required |
| Oct 28, 2026 | 11. Chapter 5 GPIO scheduler foundation | Optional physical-control initialization and polling integrated; both flag settings Pico-tested with successful Roku HTTP execution |
| Oct 28, 2026 | 12. Chapter 5 HTTP scheduler pacing | CONFIG browser responsiveness restored with 1 ms HTTP polling |
| Oct 29, 2026 | 13. Chapter 5 physical switch and button verification | GP17 SERVICE/DEVICE, GP18 CONFIG/RUN, and GP2 debounced events physically verified |
| Oct 31, 2026 | 14. Chapter 5 room selector verification and closeout | Three-position rotary selector mapped, wired to GP3/GP4/GP5, and standalone GPIO-tested; Chapter 6 integration pending |
| Nov 2, 2026 | 15. Chapter 6 physical room selection and Power Toggle | Integrated GP3/GP4/GP5 room selection, safe Room 3 no-op, and GP2 Power ON/OFF verified on actual equipment in Den and Sunroom |
| Nov 2, 2026 | 16. Room selector GPIO reassignment | Moved selector from GP3/GP4/GP5 to GP3/GP6/GP7; all three positions retested successfully; GP4/GP5 reserved for STEMMA QT/I²C |
| Nov 3, 2026 | 17. The Volume Knob Finds Its Voice | Bourns encoder on GP8/GP9 integrated; real Sunroom Denon volume changes verified using persistent TCP and the shared Dumb Queue™ |

**Additional Chapter 4 development records:** Generic-device refactor and the Great Room 3 Eviction are preserved in their original chronological positions between Milestones 8 and 9.

Dates are based on the original test records and Chapter 2 handoff. Changes without individually recorded timestamps are grouped into a period rather than assigned an invented date.

---

# Milestone 1 — The XML Configuration System Comes Alive

**Date:** October 16, 2026  
**Status:** PASS — hardware tested

### Goal

Prove that the Pico could load, display, edit, save, back up, and reload a configuration through a browser.

### Implementation

The initial configuration system used XML.

It supported:

- Three rooms.
- Browser configuration editing.
- HTTP POST configuration saving.
- No-change detection.
- Two generations of backups.
- Active-memory configuration updates.
- Persistence across a CircuitPython soft reboot.

The HTTP server operated on port `9090`.

The development workflow already used Working Copy on iPad, GitHub, GitHub Desktop on Windows, and USB deployment to CIRCUITPY.

### Test evidence

| Test | Result |
|---|---|
| Three-room XML load | PASS |
| Browser configuration display | PASS |
| Browser editing | PASS |
| Browser POST save | PASS |
| No-change save detection | PASS |
| Two-generation backup rotation | PASS |
| Active-memory update | PASS |
| Persistence after Ctrl+D | PASS |
| Chrome and Safari display | PASS |

The backup test performed two saves:

1. `Den` → `Den Test`
2. `Den Test` → `Den`

REPL inspection confirmed:

| Location | Room 1 |
|---|---|
| Primary XML | `Den` |
| `.bak` | `Den Test` |
| `.bak.old` | `Den` |
| Active RAM | `Den` |

Reading a backup did not modify active configuration.

The browser reported successful and unchanged saves appropriately and refreshed after saving.

The original `Den` configuration was restored.

### Important architectural foundation

The GP17 jumper established filesystem ownership:

| GP17 | Mode | Write owner |
|---|---|---|
| Open | SERVICE (USB) | USB host |
| Grounded | DEVICE | Pico firmware |

Changing this mode requires a full power cycle.

A Ctrl+D soft reload is not equivalent.

### Remaining limitations

At this milestone, not all defensive browser tests had been completed.

Outstanding areas included:

- Revision-conflict rejection.
- Invalid configuration rejection through HTTP.
- Read-only save enforcement.
- Interrupted-write recovery.

These were historical pending items, not necessarily current limitations.

### Outcome

**XML v1 configuration was operational on the Pico.**

It established the persistence and browser architecture that JSON v2 would inherit.

**CLONK! The monster has a memory.**

---

# Milestone 2 — JSON v2 Persistence Engine

**Date:** October 16, 2026  
**Status:** PASS — standalone Pico testing

### Goal

Replace the growing complexity of XML parsing with a simpler configuration format shared naturally by CircuitPython and browser JavaScript.

JSON v2 was initially tested independently of the running XML application.

### Implementation

The new `device_config_v2.py` engine provided:

- Schema version 2.
- Three fixed rooms.
- Fourteen fundamental actions per room.
- Deterministic serialization.
- Configuration revision checking.
- No-change detection.
- Verified file writes.
- Backup rotation.
- Validated fallback loading.

Tests used a disposable file:

`/clonker/test_config_v2.json`

### Initial test evidence

| Property | Observed |
|---|---|
| Schema version | 2 |
| Rooms | 3 |
| Actions per room | 14 |
| Total actions | 42 |
| JSON round trip | PASS |
| Stable revision | PASS |
| Initial serialized size | 2,754 bytes |
| Initial revision | `3596587d` |

The disposable file was written, flushed, read back, and validated successfully.

### Bug 1 — CircuitPython is not desktop Python

The initial serialization code attempted to use:

`json.dumps(..., ensure_ascii=...)`

CircuitPython 10.3.1 did not support that argument.

The unsupported argument was removed.

Subsequent serialization and revision tests passed.

**Lesson:** Confirm CircuitPython API compatibility rather than assuming full CPython behavior.

### Bug 2 — The accidental production configuration write

This was a particularly useful discovery.

During the first persistence experiment, changing the module's `CONFIG_FILE` variable did not redirect default filename arguments already bound to `load()` and `save()`.

Consequently, the first test unintentionally changed the production JSON fixture:

`Den` → `Den Test`

Fortunately, the persistence engine had created a valid backup.

The original production configuration was restored successfully.

The XML v1 configuration was unaffected.

### Corrective design

The persistence engine was revised so that:

- `load(path)` binds the active configuration to that path.
- `save()` uses the loaded path.
- An explicitly supplied save path must match the loaded path.
- A mismatch raises `ValueError` before writing.

A wrong-path save was deliberately attempted after loading the disposable configuration.

The Pico rejected it.

**Result: PASS**

All subsequent persistence experiments used the disposable path.

**Lesson:** Test isolation must be enforced by the code, not merely assumed by the developer.

### Configuration save and revision tests

Saved:

`Den` → `Den Test`

Verified:

- `save()` returned `True`.
- Primary file contained `Den Test`.
- Backup contained `Den`.
- Active RAM contained `Den Test`.
- Configuration revision changed.

An unchanged save returned `False`.

A deliberately stale revision, `00000000`, was rejected with:

`ValueError: Configuration revision mismatch`

Primary file, active RAM, and revision remained unchanged.

**Result: PASS**

### Backup rotation

Saved a second change:

`Den Test` → `Den Test 2`

Observed:

| File | Room 1 |
|---|---|
| Primary | `Den Test 2` |
| `.bak` | `Den Test` |
| `.bak.old` | `Den` |

**Result: PASS**

### Corrupted-primary recovery

The disposable primary was deliberately overwritten with invalid JSON.

The engine detected the error and loaded the valid `.bak` file.

Observed fallback:

`Den Test`

After restoring the primary, loading returned:

`Den Test 2`

The fallback process did not silently overwrite the corrupted primary.

**Result: PASS**

### Missing-primary recovery

The disposable primary was temporarily renamed to a `.held` filename.

The engine detected the missing primary and loaded `.bak`.

Observed fallback:

`Den Test`

It did not silently recreate the missing primary.

Restoring the original filename allowed the primary to load again.

**Result: PASS**

### Remaining limitations

This milestone did not prove:

- Atomic behavior during unexpected power loss.
- Recovery after interruption at every write stage.
- Explicit repair of the primary from backup.
- Browser integration.
- Full cold-power-cycle persistence.

Backup rotation involves multiple filesystem operations and is not guaranteed atomic.

### Outcome

**JSON v2's core persistence engine passed its standalone hardware tests.**

The production configuration was restored, and the original XML implementation remained operational.

**CLONK! The monster remembers where it put the file. Now.**

---

# Milestone 3 — JSON v2 Browser Integration

**Date:** October 16, 2026  
**Status:** PASS — browser-to-flash integration

### Goal

Connect the new JSON v2 engine to the Clonker's main application and browser configuration editor.

### Files involved

- `firmware/clonker/main.py`
- `firmware/clonker/web.py`
- `firmware/clonker/www/index.html`
- `firmware/clonker/device_config_v2.py`

The HTTP request allowance increased from 2,048 to 10,240 bytes to accommodate the JSON configuration.

The XML implementation was retained as a rollback reference.

### Bug — Missing EWOULDBLOCK

The first JSON-integrated application startup loaded configuration and started the HTTP listener successfully.

The polling loop then crashed with:

`AttributeError: 'module' object has no attribute 'EWOULDBLOCK'`

CircuitPython 10.3.1 exposed `errno.EAGAIN` instead.

The socket handler was corrected.

The application subsequently started and served the browser interface.

**Result: PASS after correction**

### Browser rendering tests

Verified:

- JSON v2 loaded through the application.
- HTTP server listening on port 9090.
- Three fixed rooms displayed.
- Room names displayed correctly.
- TV, AVR, and streaming endpoints displayed.
- Expandable action editors rendered.
- Fourteen Room 1 actions visible.
- Target, method, and path controls rendered.
- SERVICE mode disabled saving.
- DEVICE mode enabled saving.
- Clock status displayed.

Blank endpoints and command paths remained valid.

### Disposable configuration isolation

The Pico's local `main.py` was temporarily redirected to:

`/clonker/test_config_v2.json`

The browser displayed:

`ROOM-1 — Den Test 2`

This confirmed that the disposable file, rather than production `Den`, was being loaded.

The override was local to the hardware test.

### First JSON browser save

In DEVICE mode, the browser changed:

`Den Test 2` → `Den Test 3`

The browser reported:

`Configuration saved successfully.`

REPL inspection confirmed:

| File | Room 1 |
|---|---|
| Primary | `Den Test 3` |
| `.bak` | `Den Test 2` |

**Result: PASS**

### Reload verification

Entering the REPL restarted the Python runtime and cleared the configuration module's active state.

Calling `cfg.current()` initially raised:

`RuntimeError: Configuration not loaded`

This was expected, not a persistence failure.

Explicitly reloading the disposable configuration returned:

- Room 1: `Den Test 3`
- Revision: `9f3890e8`

**Result: PASS**

### Verified end-to-end path

Browser → HTTP server → JSON validation → Pico flash → backup → reload into RAM.

### Remaining limitations

This milestone did not yet verify all defensive browser behavior, including stale-tab rejection, invalid-value handling, or comprehensive recovery from interrupted saves.

### Outcome

**JSON v2 successfully replaced XML in the operational browser configuration path.**

**CLONK! The browser and the flash drive are on speaking terms.**

---

# Milestone 4 — Defensive Browser Testing

**Date:** October 16, 2026  
**Status:** PASS — selected defensive tests

### Goal

Ensure that ordinary browser operations could not casually overwrite newer configuration or create unnecessary flash writes.

Tests used DEVICE mode and the disposable JSON configuration.

### Test 1 — Two-tab stale revision

Two browser tabs loaded the same configuration.

Tab 1 changed Room 1 to:

`Den Test 5`

The save succeeded.

Tab 2 retained the older revision and attempted:

`Den Test STALE`

The browser rejected the save:

`Save failed: Configuration revision mismatch`

Refreshing Tab 2 displayed:

`Den Test 5`

The newer configuration survived the stale-save attempt.

**Result: PASS**

### Test 2 — No-change save

After refreshing the browser, no fields were changed.

The user clicked Save.

The browser reported:

`No changes to save.`

**Result: PASS — browser behavior**

The engine was designed to avoid backup rotation when the configuration was unchanged.

However, backup files were not separately inspected after this specific browser test.

That distinction is preserved.

### Error-message improvement

The revision error was subsequently improved to:

`Configuration revision mismatch. Changes not saved. Refresh page.`

The revised wording was confirmed in GitHub source.

A second browser test of that exact revised message was not recorded in the original test entry.

### Remaining limitations

At this point, the test record still listed:

- Invalid configuration rejection through the browser.
- HTTP-level SERVICE-mode write rejection.
- Editing and saving device endpoints.
- Editing and saving nonempty action paths.
- Browser clock synchronization.
- Full cold-power-cycle persistence.
- Final production-path restoration.

Some of these were addressed in later development. The original list describes the state of verification at this milestone.

### Outcome

**The browser correctly rejected stale configuration and recognized unchanged saves.**

**CLONK! The monster refuses stale instructions and unnecessary saves.**

---

# Milestone 5 — Production JSON v2 and Toggle Schema

**Period:** October 16–19, 2026  
**Status:** Active configuration established; toggle execution pending

### Goal

Complete the transition to production JSON v2 and prepare the configuration model for real device commands.

### Production-path restoration

The temporary disposable configuration override was removed.

The application returned to:

`/clonker/device_config.json`

A final quick check confirmed that the Den room was visible.

**Result: PASS — limited production-path smoke test**

This did not constitute a complete rerun of every persistence and recovery test.

### Configuration model

The active JSON v2 configuration supports:

- Three fixed room IDs.
- Editable room display names.
- Optional TV, AVR, and streaming endpoints.
- IPv4 addresses with optional ports.
- Fourteen fundamental actions per room.
- Configurable target device.
- HTTP GET or POST.
- Configurable command paths.
- Blank endpoints and paths.
- Reserved custom-action structure.

### Toggle redesign

Two fundamental actions were redesigned:

- `mute-toggle`
- `power-toggle`

Instead of a single `path`, these use:

- `on_path`
- `off_path`

The browser editor and JSON validator were updated to support the revised schema.

This permits devices with separate ON and OFF commands as well as devices with a native toggle command.

### Agreed runtime design

The initial toggle execution policy was defined:

1. Maintain RAM-only last-successful-command history.
2. Track each room and toggle action independently.
3. When history is unknown, attempt ON first.
4. After successful execution, alternate direction.
5. Do not advance after failure or no-op.
6. Allow identical ON/OFF paths.
7. Do not persist command history to flash.
8. Do not mistake command history for actual equipment state.

These were **design decisions**, not implemented runtime behavior at this milestone.

### Important distinction

The configuration schema can describe ON/OFF commands.

That does not mean the dispatcher can yet execute them.

No outbound HTTP transport was operational.

### Outcome

**The configuration model was ready for the next action-dispatch development phase.**

**CLONK! Two paths for power. Zero assumptions about reality.**

---

# Milestone 6 — Browser Test Remote

**Date:** October 19, 2026  
**Status:** PASS — logging-only action dispatch

### Goal

Create a browser-based test remote that exercises the same generic action vocabulary intended for future physical controls.

This allows software behavior to be tested before wiring encoders, buttons, or room selectors.

### Implementation

The following components were integrated:

| File | Purpose |
|---|---|
| `clonker/actions.py` | Shared logging-only dispatcher |
| `clonker/web.py` | HTTP action endpoint |
| `clonker/www/remote.html` | Browser Test Remote |
| `clonker/www/index.html` | Management page and Test Remote entry point |

The browser invokes requests such as:

```text
POST /api/action?room=room-1&action=volume-up
```

The HTTP server validates and parses the request.

It then invokes:

```python
actions.dispatch(room_id, action_id)
```

The dispatcher:

- Validates room and action identifiers.
- Resolves the configured room.
- Resolves the target endpoint.
- Inspects configured command paths.
- Reports whether the action is configured.
- Logs the action.
- Returns structured JSON.

**It does not send an HTTP command to the equipment.**

### Representative response

```json
{
  "ok": true,
  "status": "stub",
  "room": "room-1",
  "room_name": "Den",
  "action": "volume-up",
  "configured": true,
  "message": "STUB: Den / volume-up (logged; no command sent)"
}
```

The response is illustrative of a configured Den action.

`ok: true` means the stub processed the request.

It does not mean the Denon received a command.

### Fundamental action tests

All fourteen browser controls were exercised successfully on the physical Pico.

| Group | Actions tested |
|---|---|
| Volume | `volume-up`, `volume-down`, `mute-toggle` |
| Navigation | `nav-up`, `nav-down`, `nav-left`, `nav-right`, `select` |
| Shortcuts | `back`, `home` |
| Playback | `play-pause`, `skip-back`, `skip-forward` |
| Power | `power-toggle` |

**Result: PASS — logging-only dispatch**

### Room tests

The Test Remote was exercised with:

- Den.
- Sunroom.
- The unconfigured third room.

The dispatcher resolved the selected room and action.

Unconfigured actions were reported without sending commands.

**Result: PASS — logging-only dispatch**

### Browser interface milestone

The Test Remote included:

- Room selection.
- Volume and mute controls.
- Directional navigation.
- Back and Home.
- Playback controls.
- Oversized power control.
- Response/status feedback.
- Illustrative custom-action dropdown.

The management page was updated to provide a Test Remote entry point beside the clock controls.

The interface was reviewed and deployed.

A centered designer attribution was added to both browser pages.

### Custom actions

The browser displayed illustrative options including:

- Movie Mode.
- Stereo Mode.
- Next Audio Mode.

These were interface placeholders.

Custom-action execution was not implemented.

### Architectural significance

The verified action path became:

```text
Browser Test Remote
        |
        v
HTTP action endpoint
        |
        v
Shared action dispatcher
        |
        v
Current JSON configuration
        |
        v
Diagnostic logging
        |
        v
JSON stub response
```

The future outbound transport was deliberately excluded from this milestone.

### Remaining limitations

Not yet implemented:

- Real outbound HTTP GET/POST commands.
- Runtime toggle ON/OFF selection.
- RAM toggle history.
- Physical buttons and encoders.
- Physical room selector.
- Physical CONFIG/RUN switch.
- Custom-action execution.
- OLED integration.
- Audible feedback.

### Outcome

**All fourteen fundamental browser actions successfully reached the logging-only dispatcher.**

The browser, HTTP server, configuration model, and shared action interface were connected.

The next milestone would make those actions control actual equipment.

**CLONK! The monster recognizes its buttons. Next it learns to talk.**

---

# Engineering Lessons Worth Keeping

These discoveries shaped the Clonker's implementation.

| Discovery | Lesson |
|---|---|
| `json.dumps()` lacked `ensure_ascii` | CircuitPython is not full desktop Python |
| `errno.EWOULDBLOCK` was unavailable | Test actual embedded networking APIs |
| Production fixture was accidentally modified | Bind saves to the loaded configuration path |
| Disposable JSON fallback tests succeeded | Recovery should be deliberate and non-destructive |
| REPL restart cleared active configuration | RAM reset is not flash-data loss |
| Two browser tabs produced a revision conflict | Protect newer edits from stale clients |
| Unchanged saves returned no-change | Avoid unnecessary flash writes |
| GP17 mode requires a power cycle | Separate boot-time ownership from runtime reload |
| Toggle ON/OFF paths existed before execution | Configuration capability is not runtime capability |
| Browser actions passed as stubs | Test software plumbing before enabling physical effects |

These are not merely historical curiosities.

They are useful constraints for future development.

---

# Outstanding Verification Ledger

This section summarizes work not conclusively completed in the evidence reviewed through October 19, 2026.

It is not a substitute for current firmware inspection or newly recorded tests.

| Area | Remaining verification |
|---|---|
| Interrupted writes | Failure at individual write and backup-rotation stages |
| Recovery | Explicit primary repair from backup |
| Cold power cycle | Complete persistence scenarios after full hardware restart |
| HTTP validation | Comprehensive malformed-request and invalid-value tests |
| Concurrent modifications | External primary-file modification between load and save |
| Outbound networking | Connection timeouts, partial responses, failures, cleanup |
| Device commands | Actual Denon/Roku command transmission and observed effect |
| Toggle behavior | Last-successful-command state and failure/no-op handling |
| Physical controls | GPIO, encoders, switches, room selection |
| User interface | OLED and audible feedback |
| Hardware | Enclosure, service access, power architecture |

Some SERVICE-mode write protection and browser behaviors were reported as tested in later project documentation. A more precise HTTP-level test trace can be recorded if needed.

Do not mark a test PASS merely because a feature is present in source code.


---

# Milestone 7 — The Dumb Queue Comes Alive

**Date:** October 20, 2026  
**Status:** PASS — logging-only action engine; outbound HTTP pending

### Goal

Replace the immediate logging-only action dispatcher with a bounded, cooperative action queue that supports scheduling, failure cancellation, and eventual outbound device commands.

Verify that the queue operates alongside Clonker's existing browser management interface without compromising responsiveness.

### Implementation

Implemented `firmware/clonker/actions.py` as the shared Dumb Queue engine.

The engine provides:

- `dispatch(room_id, action_id, delay_seconds=0)` for validated action submission.
- `poll()` for execution of at most one eligible task per invocation.
- `clear(reason)` for cancellation of pending work.
- `status()` for lightweight diagnostics.
- A fixed queue capacity of 128 tasks.
- Immediate and delayed task scheduling using `time.monotonic()`.
- Current configuration resolution at execution time.
- Safe no-op behavior for unconfigured commands.
- Rejection of invalid action identifiers and queue overflow.
- Failure handling that discards remaining pending tasks without disabling future dispatch.

Queued tasks retain only room ID, action ID, and due time. They do not retain stale references to configuration objects.

An immediate task may bypass an earlier delayed task. Among eligible tasks, insertion order is preserved.

The browser Test Remote submits actions through the existing `/api/action` endpoint.

A successful browser response means the action was queued, not that an external device executed it.

During this milestone, execution remained logging-only. No actual Denon, Roku, or television commands were transmitted.

### Test evidence

| Test | Result |
|---|---|
| Browser Volume Up submission | PASS |
| Queued action executes through `actions.poll()` | PASS |
| Delayed Home followed by immediate Volume Up | PASS |
| Immediate action bypasses delayed action | PASS |
| Simulated execution failure | PASS |
| Failure discards two pending tasks | PASS |
| Queue fills to 128 tasks | PASS |
| 129th task rejected | PASS |
| Queued tasks drain after deadlines | PASS |
| Browser actions after test-code cleanup | PASS |
| Actual outbound HTTP commands | PENDING |
| Real network failure and timeout handling | PENDING |
| Toggle direction history | PENDING |

The failure test produced the expected cancellation message:

`DUMB QUEUE: FAILED; 2 pending tasks discarded`

The capacity test reported:

`DUMB QUEUE: Full; action rejected`

and confirmed:

`overflow_rejected=True`

The delayed-bypass test demonstrated that Volume Up executed before the earlier-enqueued, future-dated Home command.

### Scheduler responsiveness investigation

Initial integration placed `actions.poll()` inside the unrestricted main loop.

The application subsequently exhibited intermittent management-page delays and difficulty reconnecting the CircuitPython serial console.

Temporarily disabling action polling substantially improved responsiveness.

The scheduler was then changed to use a 10 ms polling interval, improving behavior further.

A 1 ms sleep was added at the end of each main-loop iteration to yield execution time to the CircuitPython runtime.

The resulting development baseline is:

| Setting | Value |
|---|---|
| Action polling interval | 10 ms |
| Management HTTP polling interval | 10 ms |
| Main-loop sleep | 1 ms |

These settings improved observed responsiveness. The tests did not isolate a single definitive cause for the original serial-console instability.

The queue's empty-state poll is inexpensive, so the result should not be interpreted as proof that queue processing itself was computationally expensive.

### HTTP responsiveness investigation

A separate intermittent delay remained when navigating between the browser Configuration and Test Remote pages.

The existing inbound HTTP server handles one active client at a time.

Additional diagnostics identified accepted connections that transmitted no request data before timing out:

`HTTP client timed out: phase=RECEIVING, request_bytes=0`

These connections temporarily occupied the server's only active client slot.

The original four-second client timeout was replaced with separate limits:

| Connection condition | Timeout |
|---|---|
| No request bytes received | 0.5 seconds |
| Active receive or send operation | 4.0 seconds |

The shorter silent-client timeout substantially reduced navigation pauses.

The behavior was observed with Chrome on Windows and Safari on iPad.

Additional request tracing confirmed successful handling of:

- `GET /`
- `GET /remote.html`
- `GET /api/clock`
- `GET /api/config`
- `POST /api/action`

Some idle connections continued to time out, but recovery was much faster.

The evidence is consistent with idle or abandoned browser connections. Their precise origin was not conclusively established.

### Cleanup and final validation

After successful queue testing:

- Removed temporary queue-test helper functions.
- Removed simulated failure injection.
- Removed the temporary `/api/test/queue` diagnostic endpoint.
- Preserved production queue failure handling.
- Preserved the browser `/api/action` endpoint.
- Disabled verbose HTTP tracing with `HTTP_DIAGNOSTICS = False`.
- Retained useful timeout warnings.

A final browser Volume Up test confirmed the normal sequence:

`QUEUED: Den / volume-up (depth 1)`

followed by:

`SIMULATED: Den / volume-up -> avr 192.168.50.44:8080 (no HTTP sent)`

The queue continued operating after diagnostic cleanup.

### Remaining limitations

- Outbound HTTP transport has not been implemented.
- No actual equipment command was transmitted.
- HTTP response handling and real network failure recovery remain untested.
- Toggle ON/OFF history is not implemented.
- Physical GPIO input is not connected.
- Long-duration responsiveness and memory stability have not been characterized.
- A nonempty queue-clear operation after a configuration change was not separately demonstrated during this milestone.
- The exact cause of idle browser connections remains unconfirmed.

### Outcome

**Chapter 3, Phase A completed successfully within its logging-only test scope.**

Clonker now has one shared, bounded action queue with cooperative scheduling and explicit failure policy.

The browser management interface remains usable with the revised scheduler and HTTP timeout settings.

The next milestone is real outbound HTTP transport.

The Dumb Queue has learned to take orders, wait its turn, and cancel everybody's plans when something goes wrong.

It has not yet learned to boss around the Denon.

**CLONK! ⚡🔩**


---

# Milestone 8 — The Clonker Learns to Talk Back

**Date:** October 21, 2026  
**Status:** PASS — outbound HTTP and controlled burst testing

### Goal

Extend the logging-only Dumb Queue into a functioning
network-command execution pipeline.

Prove that the Raspberry Pi Pico 2 W can send configured
HTTP commands to actual home theater equipment without
abandoning the simple cooperative architecture.

### Implementation

Chapter 3 Phase B introduced outbound HTTP execution
using CircuitPython socketpool networking.

The execution path is:

Browser Test Remote
    -> POST /api/action
    -> actions.dispatch()
    -> Dumb Queue
    -> actions.poll()
    -> JSON v2 action resolution
    -> Outbound HTTP transport
    -> Configured equipment

The transport supports the GET and POST commands needed
for the initial Denon and Roku integrations.

The action queue remains separate from the network
transport. It accepts commands independently of the
time required to execute them.

Commands are executed sequentially, with one eligible
queue item processed per poll.

### Network Investigation

Before integrating outbound HTTP into the firmware,
several standalone TCP experiments were performed.

Initial experiments with nonblocking socket connections
encountered CircuitPython-specific behavior, including
OSError(119), subsequent connection errors, and unreliable
immediate sends.

Repeated connect calls were not a dependable method for
determining connection completion.

Blocking connections with explicit socket timeouts
proved more predictable.

Observed successful connection times were generally
around 85–125 milliseconds for reachable equipment.

Unreachable endpoints returned errors within bounded
test intervals.

The resulting transport deliberately accepts a small,
bounded blocking interval rather than introducing a
complex asynchronous connection state machine.

This remains a cooperative scheduling tradeoff, not
a claim that outbound networking is nonblocking.

### Real Equipment Tests

Successful commands were sent to the Sunroom system:

- Denon AVR-X1800H: Volume Up.
- Denon AVR-X1800H: Volume Down.
- Roku: Home.
- Roku: Back.

The Denon returned HTTP 200 responses.

The LG television displayed the expected volume-bar
changes, providing independent visible confirmation
that the receiver commands affected the equipment.

The Roku returned HTTP 200 for tested navigation
commands.

Browser Test Remote buttons successfully submitted
commands through the same action dispatcher used by
the production queue.

### Five-Command Burst Test

A controlled REPL experiment submitted five Sunroom
Volume Up actions without polling between submissions.

All five actions were accepted.

Observed queue state before execution:

- Queue capacity: 128.
- Current depth: 5.
- Peak depth: 5.
- Last error: None.

Five successive calls to actions.poll() each executed
one queued command.

All five returned HTTP 200.

Observed individual execution times:

- 117.2 ms.
- 125.0 ms.
- 85.9 ms.
- 85.9 ms.
- 85.9 ms.

Combined reported execution time was approximately
500 milliseconds.

After execution:

- Queue depth: 0.
- Peak depth: 5.
- Last error: None.
- All five poll calls returned True.

The queue preserved the submitted command sequence and
drained successfully.

### Architectural Significance

**The Dumb Queue gives us a place to absorb commands
arriving faster than the network can process them.**

The queue separates command acceptance from command
execution.

This allows short bursts of incoming actions to be
accepted without attempting simultaneous outbound
network operations.

The approach also provides a foundation for future
physical encoders and buttons, which may generate
events faster than individual HTTP transactions finish.

The queue does not make the network faster. It provides
an orderly place for commands to wait.

### Remaining Limitations

This milestone does not establish:

- Sustained high-rate input performance.
- Responsiveness during prolonged network failures.
- Long-duration memory and socket stability.
- Every HTTP failure and timeout scenario.
- Physical encoder or GPIO input behavior.
- Runtime toggle ON/OFF history.
- Custom action execution.
- Actual device-state synchronization.

The browser acknowledgment reports successful queue
acceptance, not confirmed equipment execution.

HTTP 200 indicates a successful HTTP response; it
does not independently prove every device state change.

### Outcome

**Chapter 3 Phase B passed its initial functional and
controlled burst tests.**

The Clonker has moved beyond simulated action logging.

It now accepts browser commands, resolves configured
actions, queues them, sends real HTTP requests, and
receives successful responses from home theater equipment.

The five-command burst confirmed orderly queue
execution under a controlled backlog.

The Dumb Queue has learned to take orders.

The network transport has learned to deliver them.

And somewhere in the Sunroom, a Denon receiver has
discovered that a tiny Raspberry Pi is giving it
instructions.

**CLONK! ⚡🔩**

---

# Chapter 4 Development Record — The Clonker Learns to Forget What a TV Is

**Date:** October 22, 2026  
**Status:** PASS — Chapter 4, Phase 1 complete

### Goal

Replace the built-in device-category identifiers with generic, stable device-slot identifiers.

Prepare the configuration architecture for future user-defined devices without changing the fundamental-action model or rewriting the Dumb Queue.

### Implementation

The active JSON schema advanced from version 2 to version 3.

Built-in device identifiers changed:

| Previous ID | New ID | Browser label |
|---|---|---|
| `tv` | `device-1` | TV |
| `avr` | `device-2` | AVR |
| `streaming` | `device-3` | Streaming |

The browser retained familiar labels while using generic IDs internally.

Updated components included:

- JSON configuration validator.
- Operational configuration file.
- Readable configuration sample.
- Browser configuration editor.
- Browser schema-version checks.

The configuration engine retained its historical `device_config_v2.py` filename for import stability.

The Dumb Queue and outbound HTTP transport required no redesign.

### Test evidence

Regression testing confirmed:

- Successful JSON v3 startup.
- Correct room and endpoint loading.
- Browser configuration rendering.
- Correct TV, AVR, and Streaming labels.
- Denon volume-up execution.
- Roku Back and Home execution.
- Successful configuration saves.
- Persistence after Pico restart.
- Backup rotation.
- Stale-tab revision rejection.
- Successful save after refreshing a stale tab.

The refactor preserved the operational fundamental-action pipeline.

### Bugs and corrections

Two browser references to configuration version 2 were identified and corrected during integration.

A subsequent startup diagnostic cleanup accidentally removed the local `settings` assignment in `main.py`.

The Pico reported:

```text
NameError: name 'settings' isn't defined
```

Restoring:

```python
settings = device_config.load()
```

resolved the startup failure.

The correction was tested and pushed.

This was a useful reminder that even a comment-oriented cleanup can introduce an executable-code regression.

### Documentation consolidation

The configuration and architecture references were subsequently updated to describe the active JSON v3 implementation.

The configuration reference now separates current schema rules from historical JSON v2 development.

The architecture reference documents the planned custom-device and compound-action extensions while preserving the existing execution boundaries.

No firmware behavior changes were required for this documentation work.

### Remaining limitations

This milestone did not implement:

- Custom device definitions.
- Custom action execution.
- Compound command sequences.
- Runtime toggle direction history.
- Physical control integration.
- Additional equipment protocols.

The active validator still requires `custom_actions` to be empty and does not accept a `custom_devices` collection.

### Outcome

**Chapter 4, Phase 1 passed.**

The Clonker now identifies its built-in destinations without insisting that they be a television, receiver, or streaming device.

Its browser can still call them TV, AVR, and Streaming.

Its firmware no longer has to believe those labels.

The Dumb Queue remains blissfully indifferent.

**The Clonker has learned an important lesson: a device is a destination, not a personality.**

**CLONK! ⚡🔩**

---

# Chapter 4 Development Record — The Great Room 3 Eviction

**Date:** October 22, 2026  
**Status:** PASS — Chapter 4, Phase 2 complete

### Goal

Make room configuration optional while preserving the existing room identities, fundamental actions, and browser configuration safeguards.

Remove the unused third room from the operational configuration without removing support for it from the firmware.

### Implementation

JSON v3 remains the active schema.

The firmware continues to recognize three stable room IDs:

- `room-1`
- `room-2`
- `room-3`

The configuration validator now accepts any nonempty subset of these IDs.

Named constants define the minimum and maximum room counts.

The operational configuration now contains only:

- `room-1` — Den
- `room-2` — Sunroom

The browser configuration editor renders only rooms present in the active configuration.

The existing fourteen fundamental actions remain required within each configured room.

No dynamic Add Room or Delete Room controls were introduced.

### Startup correction

Initial testing exposed a remaining assumption in `main.py`.

The configuration validator correctly loaded two rooms, but startup diagnostics attempted to access `room-3` unconditionally.

This produced:

```text
KeyError: room-3
```

The diagnostic loop was corrected to skip absent rooms.

The startup message was also updated to report the actual configured-room count instead of assuming three rooms.

The corrected firmware started successfully.

### Regression testing

Live Pico testing confirmed:

- Successful JSON v3 startup with two rooms.
- Correct Den and Sunroom endpoint loading.
- No Room 3 displayed in the browser editor.
- HTTP management service startup.
- Successful Sunroom Denon volume-up command with HTTP 200.
- Successful browser configuration save.
- Configuration persistence across Pico restart.
- Configuration-change queue clearing.
- Successful stale-tab revision rejection after another tab saved a newer configuration.

The Sunroom name was restored after the test.

### Architectural outcome

The change required no redesign of:

- The fourteen fundamental actions.
- The Dumb Queue.
- Outbound HTTP transport.
- Configuration revision protection.
- Existing backup and persistence mechanisms.

Room identities remain stable, but unused rooms no longer occupy operational JSON space.

This establishes a foundation for future dynamic room editing without introducing that feature prematurely.

### Remaining work

Custom devices and compound actions remain the next major development objectives.

Additional optional-room validation edge cases and backup-rotation regression testing may be performed as needed.

The Clonker can still support Room 3.

It simply no longer insists that Room 3 pay rent.

**Chapter 4, Phase 2 passed.**

**The Great Room 3 Eviction is complete.**

**CLONK! ⚡🔩**

---

# Maintaining This Journal

Future milestones should be appended using a consistent structure.

```markdown
---

# Milestone N — Descriptive Title

**Date:** YYYY-MM-DD
**Status:** PASS / PARTIAL / FAILED / IMPLEMENTED

### Goal

What we intended to accomplish.

### Implementation

What changed in code, configuration, or hardware.

### Test evidence

What was actually tested and observed.

### Bugs and corrections

Unexpected behavior and how it was resolved.

### Remaining limitations

What this milestone did not prove.

### Outcome

The significance of the completed work.
```

Not every milestone needs an enormous report.

A small, well-tested improvement may deserve only a few paragraphs.

A major architectural change or difficult bug may deserve several pages.

The guiding rules:

- Record meaningful changes.
- Preserve actual observations.
- Preserve significant failures and corrections.
- Include exact error messages when useful.
- Avoid repeating entire specifications.
- Link to the current technical documentation.
- Distinguish completed work from plans.
- Do not retroactively rewrite earlier test outcomes.

Git history preserves the exact evolution of source files.

This journal preserves the engineering reasoning and test evidence that commit messages alone may not capture.

---

# Historical Snapshot — Where the Story Stood on October 22, 2026

**As of October 22, 2026 — Chapter 4, Phase 2 Complete**

The Clonker 10000 has crossed two important thresholds.

First, it learned to communicate with real home theater equipment.

Then, it learned that a device doesn't need to be called a television, receiver, or streaming player to receive a command.

What began as a collection of beautiful metallic knobs, ambitious ideas, and a mildly unreasonable desire to reinvent the remote control is now a functioning, configurable network control system.

The Raspberry Pi Pico 2 W is running CircuitPython 10.3.1 with:

- A validated JSON v3 configuration system.
- One to three configured rooms, with three generic built-in device slots per room.
- Fourteen configurable fundamental actions per room.
- Browser-based configuration editing and persistence.
- Revision checking, backup rotation, and recovery safeguards.
- Stale-browser-tab conflict protection.
- A browser Test Remote.
- A cooperative action scheduler.
- The magnificent, deliberately uncomplicated Dumb Queue™.
- Working outbound HTTP communication with Denon and Roku equipment.
- Real-device command execution confirmed through HTTP responses and observed equipment behavior.

Chapter 3 established the complete browser-to-equipment command pipeline.

Chapter 4 began by separating device identity from device category.

The original configuration identifiers:

```text
tv
avr
streaming
```

have become:

```text
device-1
device-2
device-3
```

The browser retains the familiar TV, AVR, and Streaming labels.

The firmware no longer depends on those labels to understand where commands belong.

This refactor was completed without redesigning the queue or outbound transport.

That is exactly the kind of architectural stability we want.

## The Dumb Queue Has Earned Its Name

One of the most important architectural decisions was also one of the simplest.

**The Dumb Queue gives us a place to absorb commands arriving faster than the network can process them.**

It doesn't attempt to understand the home theater.

It doesn't predict what the user wants.

It doesn't maintain an elaborate model of equipment state.

It accepts commands, remembers their order, and executes them when eligible.

Future-dated work does not prevent unrelated immediate commands from executing.

Network failures cancel pending work without permanently disabling the remote.

And future compound actions will use this same queue rather than creating an entirely separate execution system.

Sometimes the smartest component is the one that knows exactly how little it needs to know.

## What Comes Next

The next development phase introduces **user-defined custom devices**.

The objective is to extend each room beyond its three built-in device slots while preserving the existing fundamental-action model.

After that, custom and compound actions will allow named sequences of HTTP commands.

The agreed architecture uses:

- Stable custom-device identities.
- Ordered command steps.
- Post-completion waits.
- Lightweight predecessor dependencies.
- Independent command interleaving.
- All-or-nothing queue admission.
- Existing queue-wide failure cancellation.

The initial implementation will deliberately avoid loops, nested macros, conditional scripting, and unnecessary execution frameworks.

Other important work remains:

- Runtime ON/OFF toggle command history.
- Additional network failure and recovery testing.
- Physical rotary encoder integration.
- Tactile buttons and room selection.
- Hardware CONFIG/RUN switching.
- OLED status feedback.
- Audible CLONK effects.
- Power management and enclosure construction.
- Future Apple TV compatibility.

The Clonker still has no magnificent enclosure.

Its beautiful knobs are still waiting for their moment.

The guarded SYSTEM MASTER switch has yet to receive its ceremonial assignment.

And the marketing department remains permanently disbanded.

But something fundamental has changed.

**The Clonker no longer merely knows what it wants to do.**

**It can actually do it.**

And now we're teaching it how to do more without making it unnecessarily complicated.

---

# Milestone 9 — Runtime Power/Mute Toggles Come Alive

**Date:** October 27, 2026  
**Status:** PASS — implemented and hardware-tested

## Goal

Complete runtime ON/OFF direction selection for the existing `power-toggle` and `mute-toggle` fundamental actions without introducing equipment-state polling or a separate execution framework.

## Implementation

The shared dispatcher in `firmware/clonker/actions.py` now maintains a small, volatile direction-history dictionary keyed by room ID and action ID.

- Unknown history initially selects ON.
- Direction is selected when a queued action executes.
- Successful HTTP execution advances ON → OFF or OFF → ON.
- Failed requests, missing endpoints, and blank selected paths do not advance history.
- Different rooms and toggle actions maintain independent histories.
- A firmware restart resets volatile history.
- A successful changed configuration save clears pending queue work and resets all toggle histories.
- An unchanged configuration save preserves history.

The existing HTTP transport, configuration schema, and Dumb Queue™ remain the execution foundation.

This is deliberately **command history**, not authoritative knowledge of equipment state.

## Hardware verification

The browser Test Remote exercised real equipment through the Pico.

| Test | Result |
|---|---|
| Sunroom Denon X1800H mute ON (`MUON`) | PASS — HTTP 200 |
| Sunroom Denon X1800H mute OFF (`MUOFF`) | PASS — HTTP 200 |
| Repeated mute ON/OFF alternation | PASS |
| Sunroom Roku Home command | PASS — HTTP 200 |
| Sunroom Roku PowerOff command | PASS — HTTP 200 |
| LG G1 / Denon X1800H HDMI-CEC power chain | PASS — observed power ON/OFF |
| Changed configuration save resets histories | PASS |
| First mute after changed save selects ON | PASS |
| Den room history independent of Sunroom | PASS — HTTP 200 |

Observed HTTP transaction times were approximately 100–125 ms for Denon mute and 145–188 ms for Roku power commands.

## Verification boundaries

The following remain untested as deliberate negative scenarios:

- Failed HTTP requests preserving toggle history.
- Blank ON/OFF command paths.
- Missing destination endpoints.
- High-rate physical input during toggle execution.

Successful HTTP execution does not prove the resulting equipment state, especially when external remotes or HDMI-CEC participate.

## Architectural significance

Runtime toggles required no new network protocol, no equipment-state database, and no second command scheduler.

The existing dispatcher now handles ordinary fundamental actions, custom multi-step actions, and power/mute direction selection through the same execution path.

Physical buttons, rotary encoders, and the guarded SYSTEM MASTER remain future hardware work.

**The Clonker can now remember which command direction comes next, without pretending it knows whether the television is actually on.**

---

# Milestone 10 — Chapter 4 Firmware Closeout

**Date:** October 27, 2026  
**Status:** PASS — negative tests, scheduler interleaving, and browser regression verified

## Goal

Complete the remaining focused Chapter 4 firmware tests before beginning physical-control development in Chapter 5.

The existing Pico 2 W / CircuitPython 10.3.1 firmware was tested without introducing new features or changing the execution architecture.

## Toggle failure and no-op verification

| Test | Observed result |
|---|---|
| Unreachable Sunroom Denon endpoint | HTTP connection failure reported as `OSError(119,)` |
| Repeated request after failure | Selected `MUON` again; direction history preserved |
| Failure recovery | Dumb Queue accepted the subsequent request |
| Blank toggle ON path | Two successive presses produced `NO-OP` |
| Missing device endpoint | Two successive presses produced `NO-OP` |
| Restore original Denon endpoint and paths | `MUON` and `MUOFF` both returned HTTP 200 |
| Restored direction alternation | ON → OFF → ON confirmed |

The unreachable endpoint was `192.168.50.250:8080`. Both failed connection attempts completed in approximately 500 ms.

The tests demonstrated that unsuccessful requests and unconfigured fundamental toggle actions do not advance volatile command-direction history.

After restoring the Sunroom Denon endpoint to `192.168.50.40:8080`, successful mute ON/OFF requests completed in approximately 109 ms and 106 ms.

## Cooperative scheduler verification

The existing Sunroom **Movie** custom action was used:

1. Roku Home via HTTP POST.
2. Cooperative wait of 3000 ms.
3. Denon Quick Select 1 via HTTP GET.

During the wait, an independent Sunroom Volume Up action was requested.

Observed execution order:

| Event | Approximate REPL timestamp | Result |
|---|---|---|
| Roku Home completed | +6853.0 s | HTTP 200 |
| Independent Volume Up completed | +6854.8 s | HTTP 200 |
| Denon Quick Select 1 completed | +6856.1 s | HTTP 200 |
| Custom action completed | +6856.1 s | PASS |

Volume Up executed during the custom action's wait, approximately 1.3 seconds before Quick Select 1.

This verified that a waiting custom action does not prevent the shared dispatcher from executing another eligible fundamental action.

## Browser Test Remote regression

The Sunroom Movie custom action remained selected and its Run button remained enabled after execution.

Switching from Sunroom to Den and back also left Movie selected and Run enabled.

Because Movie was the first available custom action, these observations do not establish selection preservation among multiple custom actions. No demonstrated defect justified a JavaScript change.

## Chapter 4 outcome

**No firmware changes were required during these closeout tests.**

The verified baseline includes:

- Runtime fundamental HTTP actions.
- Volatile per-room/action power and mute direction history.
- Successful-command-only toggle advancement.
- Failed-request recovery and unconfigured toggle no-ops.
- Executable multi-step custom actions.
- Cooperative queue interleaving during custom waits.
- Working browser Test Remote behavior for the tested configuration.

## Remaining boundaries

The following are not claimed as fully verified:

- Sustained queue pressure and long-duration Wi-Fi outages.
- Malformed device responses across all failure conditions.
- Extended memory and uptime stability.
- High-rate physical encoder and button events.
- Browser selection preservation with multiple custom actions.
- Physical GPIO integration and hardware power management.

These remain future engineering or regression tasks, not Chapter 4 firmware blockers.

**Chapter 4 closes with a working, tested firmware foundation. The next challenge is to give the monster physical controls.**

---

# Milestone 11 — Chapter 5: The Monster Gets Its Nervous System

**Date:** October 28, 2026  
**Status:** PASS — empty physical GPIO subsystem integrated and Pico-tested.

Chapter 5 began with the physical-control framework rather than immediately connecting switches.

### Firmware changes

- Added `firmware/clonker/controls/physical.py` with one-time initialization and an empty polling interface.
- Added `PHYSICAL_CONTROLS_ENABLED` in `firmware/clonker/main.py`.
- Integrated physical initialization into application startup.
- Added physical polling ahead of Dumb Queue execution in the cooperative scheduler.
- Preserved browser CONFIG mode, simulated CONFIG/RUN selection, and outbound HTTP independently of the physical-control flag.

The initial physical polling interval is 10 ms, subject to blocking network operations.

The subsystem does not yet assign GPIO pins, decode encoders, debounce switches, or dispatch physical actions.

### Pico verification

**Platform:** Raspberry Pi Pico 2 W / CircuitPython 10.3.1.

| Test | Observed result |
|---|---|
| `PHYSICAL_CONTROLS_ENABLED = False` | Brain-only startup confirmed |
| CONFIG listener, controls disabled | Operational |
| Sunroom Roku Home, controls disabled | HTTP 200 |
| `PHYSICAL_CONTROLS_ENABLED = True` | Startup successful; no GPIO initialization errors |
| CONFIG listener, controls enabled | Operational |
| Sunroom Roku Home, controls enabled | HTTP 200 |
| Unexpected physical actions | None observed |

Both configurations were deployed to the Pico and tested through the browser Test Remote.

The result establishes the scheduler integration and preserves the working network-action baseline. Actual GPIO input behavior remains untested.

### Next boundary

Physical controls will initialize once at startup. Hot-plug detection and automatic reinitialization are not requirements; changing hardware connections may require an application restart.

Future work includes button events, rotary encoder decoding, debounce handling, room selection, physical CONFIG/RUN switching, and resilience to individual input failures.

**The Monster has a nervous system. Actual nerve endings are still pending.**

---

# Milestone 12 — Chapter 5: HTTP Pacing and Browser Responsiveness

**Date:** October 28, 2026  
**Status:** PASS — scheduler adjustment tested in Chrome and Safari

### Problem

During physical-control development, the CONFIG interface became intermittently slow or incomplete. Windows Chrome exhibited delayed page loading, unfinished requests, `ERR_EMPTY_RESPONSE`, and HTTP response timeouts.

The new GPIO subsystem was initially suspected. Disabling physical controls, however, did not eliminate the symptoms.

### Investigation

The inbound HTTP server advances a bounded amount of work per `web.poll()` call. A large response may require many individual send operations.

With a 512-byte transmission chunk, a roughly 40 KB response requires at least 80 successful send operations. At a 10 ms HTTP polling interval, those operations alone could consume approximately 800 ms of scheduler time, excluding network delays and competing work.

Diagnostics confirmed that some responses began transmitting but timed out before completion.

### Correction

The management HTTP polling interval in `firmware/clonker/main.py` changed from:

```python
WEB_POLL_INTERVAL = 0.01
```

to:

```python
WEB_POLL_INTERVAL = 0.001
```

Physical-input and action-queue polling remained at 10 ms.

### Verification

Repeated CONFIG page refreshes completed promptly in Windows Chrome and iPad Safari. Physical controls were subsequently re-enabled, and GP2 press/release logging continued while the browser interface remained responsive.

The final browser test also passed with inbound HTTP diagnostics disabled.

### Engineering conclusion

The original 10 ms HTTP polling interval was a significant contributor to the observed delays. The 1 ms interval is the tested working baseline, not proof of optimal scheduler design.

The exact reason the issue became prominent during Chapter 5 remains unproven.

**The Monster wasn't necessarily thinking too slowly. We simply weren't letting it answer the door often enough.**

---

# Milestone 13 — Chapter 5: Physical Switches and First Button Events

**Date:** October 29, 2026  
**Status:** PASS — GP17, GP18, and GP2 physically verified; equipment-action dispatch pending

### Goal

Move beyond the empty GPIO framework and demonstrate actual physical inputs without disturbing the working configuration, browser, queue, or HTTP subsystems.

### GP17 — SERVICE / DEVICE

A maintained physical switch was connected to GP17 using the internal pull-up.

| Switch condition | Observed boot mode |
|---|---|
| OFF / open / HIGH | SERVICE (USB) |
| ON / grounded / LOW | DEVICE |

The boot diagnostics confirmed:

```text
CLONKER BOOT: SERVICE (USB) mode (switch OFF)
CLONKER BOOT: DEVICE mode (switch ON)
```

SERVICE allows the USB host to own filesystem writes. DEVICE allows firmware-side writes, including browser configuration persistence.

The selection occurs during `boot.py`; changing it requires a complete power cycle.

### GP18 — CONFIG / RUN

The guarded maintained CONFIG/RUN switch was physically connected to GP18, also using an internal pull-up.

| Switch condition | Application mode | Management listener |
|---|---|---|
| OFF / open / HIGH | RUN | Stopped |
| ON / grounded / LOW | CONFIG | Enabled |

The firmware reported the application-mode source as `PHYSICAL` and logged CONFIG/RUN transitions.

Unlike GP17 filesystem ownership, GP18 application-mode switching operates live without rebooting.

The action queue remains available in both application modes.

### GP2 — First momentary button

The momentary power-toggle button was connected to GP2.

The reusable button-input subsystem initialized the control and produced debounced press/release events in serial diagnostics.

This established physical input detection and event reporting through the cooperative scheduler.

**Important boundary:** The GP2 button did not yet send a power command or invoke `actions.dispatch()`. The physical button name identifies its intended function, not a completed equipment-control integration.

### Firmware responsibilities

The Chapter 5 physical-input implementation now uses:

- `controls/pins.py` for central GPIO assignments.
- `controls/buttons.py` for reusable button handling and debounce.
- `controls/physical.py` for input initialization, polling, and event reporting.
- `controls/switches.py` for CONFIG/RUN selection.
- `main.py` for cooperative scheduling and management-listener lifecycle.
- `boot.py` for SERVICE/DEVICE filesystem ownership.

Unassigned optional buttons are skipped. Individual button initialization failures are logged rather than treated as reasons to abandon the entire application.

### Verified versus pending

**Verified:**

- GP17 boot-time filesystem mode selection.
- GP18 live application-mode selection.
- Management listener responding to CONFIG/RUN state.
- GP2 debounced button press/release reporting.
- Continued operation of the established browser/network action pipeline.

**Pending:**

- Physical room selector integration.
- Mapping GP2 events to room-aware `power-toggle` dispatch.
- Navigation, Home, Back, and other physical buttons.
- Volume and custom-action encoder integration.
- Measurements of input capture during blocking outbound HTTP.
- OLED, audio feedback, battery, and enclosure integration.

### Engineering conclusion

Chapter 5 now has physically verified mode controls and its first working button-input events. These are meaningful hardware milestones, but they do not yet constitute a fully operational physical remote.

**The Monster has nerve endings. Next, we teach them which muscles to move.**

---

# Milestone 14 — Chapter 5 Room Selector Hardware Verification

**Date:** October 31, 2026  
**Status:** PASS — physical hardware and standalone GPIO test

### Goal

Characterize and electrically verify a three-position rotary room selector before integrating it into the Clonker's running application.

### Hardware discovery

The selector arrived without a usable terminal diagram. Its contacts were identified through multimeter continuity testing.

One pole was mapped successfully:

- Common terminal: 9 o'clock, viewed from the rear.
- LEFT position: common connected to 6 o'clock.
- MIDDLE position: common connected to 5 o'clock.
- RIGHT position: common connected to 4 o'clock.

The common terminal was connected to ground through the prototype WAGO distribution.

Three position contacts were wired to the Pico:

| Position | Wire | GPIO |
|---|---|---|
| LEFT | Yellow | GP3 |
| MIDDLE | Green | GP4 |
| RIGHT | Blue | GP5 |

The assignments were added to `firmware/clonker/controls/pins.py`.

### Verification

A standalone CircuitPython test monitored all three GPIO inputs using internal pull-up resistors.

The test was launched through the REPL:

```python
exec(open("/tests/test_room_selector.py").read())
```

Rotating the selector produced the expected LEFT, MIDDLE, and RIGHT readings, including reverse transitions.

**Result: PASS.**

The selector's electrical behavior and Pico GPIO connections were successfully verified.

### Chapter 5 closeout

Chapter 5 established:

- A working physical GPIO initialization and polling foundation.
- A verified GP2 momentary power-button input.
- A verified GP17 SERVICE/DEVICE boot-mode switch.
- A verified GP18 CONFIG/RUN application-mode switch.
- A verified three-position rotary room selector using GP3, GP4, and GP5.
- Continued browser responsiveness alongside physical-input handling.

The room selector has not yet been integrated into the running Clonker application.

The next chapter will begin with permanent selector-terminal soldering and insulation, followed by application-level room-selection integration.

Detailed wiring and terminal mapping are maintained in [Hardware Design](HARDWARE_DESIGN.md).

### Engineering conclusion

The Monster now has working physical switches, a button, and a three-position sense of direction.

It still needs to learn what to do with that information.

**Chapter 5 complete. Chapter 6 awaits.**

---

# Milestone 15 — Chapter 6 Physical Room Selection and Power Toggle

**Date:** November 2, 2026  
**Status:** PASS — integrated GPIO, shared action dispatch, and actual equipment operation

### Goal

Connect the verified three-position physical room selector and GP2 momentary Power Toggle to Clonker's existing action dispatcher, without introducing device-specific commands into the GPIO subsystem.

Prove that physical input can select a room, enqueue a generic action, and operate real home-theater equipment.

### Room selector integration

A new `firmware/clonker/controls/selectors.py` module was integrated into the application.

The selector uses three active-low inputs with internal pull-ups:

| Position | GPIO | Wire | Room |
|---|---|---|---|
| LEFT | GP3 | Yellow | `room-1` — Den |
| MIDDLE | GP4 | Green | `room-2` — Sunroom |
| RIGHT | GP5 | Blue | `room-3` — Reserved |

The selector's common terminal connects to the WAGO ground distribution.

A valid reading requires exactly one grounded input.

Zero or multiple grounded inputs are treated as transitional or invalid, preserving the last valid selection.

A changed position must remain stable for 50 ms before acceptance.

The module provides initialization, polling, current room selection, and cleanup without performing any network operations.

### Runtime room-selection verification

The integrated application initialized the selector and reported room changes through PuTTY.

Representative diagnostics:

```text
Room selector initialized; selected = room-1
ROOM SELECTED: room-2
ROOM SELECTED: room-3
ROOM SELECTED: room-1
```

All three positions were recognized.

**Result: PASS — physical room selection operational in the running application.**

### Shared physical-action dispatch

`controls/physical.py` was extended to translate debounced physical button presses into generic action IDs.

The GP2 button maps to `power-toggle`.

The shared helper `dispatch_selected(action_id)`:

1. Reads the current physical room selection.
2. Verifies that the room exists in the active configuration.
3. Logs a safe no-op when the room is unavailable.
4. Invokes `actions.dispatch(room_id, action_id)` for configured rooms.
5. Allows the existing Dumb Queue™ and HTTP transport to execute the action.

No Roku or Denon command paths were added to GPIO modules.

The physical controls and browser Test Remote now use the same dispatcher.

### Reserved Room 3 safety test

The physical selector supports a third position even though the current configuration contains only Den and Sunroom.

With Room 3 selected, pressing GP2 produced:

```text
PHYSICAL NO-OP: room-3 / power-toggle (room unavailable)
```

No equipment command was queued or transmitted.

The system did not fall back to another room.

**Result: PASS — unconfigured physical room selection safely ignored.**

### Actual equipment verification

The GP2 Power Toggle was tested with the selector positioned for each configured room.

| Selected room | Physical action | Result |
|---|---|---|
| Room 2 — Sunroom | Power ON | PASS |
| Room 2 — Sunroom | Power OFF | PASS |
| Room 1 — Den | Power ON | PASS |
| Room 1 — Den | Power OFF | PASS |

These were actual equipment observations, not merely HTTP 200 responses.

PuTTY diagnostics confirmed physical button events, action queue admission, execution, and toggle-direction behavior.

Independent volatile power-toggle histories were observed for both rooms.

As established in earlier milestones, these histories represent successfully transmitted command directions, not authoritative equipment-state feedback.

### Architecture verified

```text
Physical room selector
         |
         v
  selectors.py
         |
         v
GP2 Power Toggle press
         |
         v
    buttons.py
         |
         v
    physical.py
         |
         v
dispatch_selected()
         |
         v
 actions.dispatch()
         |
         v
    Dumb Queue
         |
         v
 Outbound HTTP
         |
         v
 Denon / Roku / CEC
         |
         v
 Actual equipment
```

This completed the first verified end-to-end physical hardware-to-equipment command path.

### Hardware and encoder direction

The prototype uses the Pico Cowbell Terminal board for screw-terminal GPIO connections and WAGO connectors for common-ground distribution.

The room selector and Power Toggle are working, but final enclosure wiring, strain relief, and mounting remain ongoing tasks.

The volume and custom-action controls will use two **Bourns PEC11R-4215F-S0024** rotary encoders.

The earlier Grayhill volume-encoder plan was superseded.

The custom-action Bourns encoder has undergone standalone electrical and mechanical testing, but neither encoder is yet integrated into the production physical-control scheduler.

### Remaining technical question

Outbound HTTP remains synchronous and blocking.

The physical scheduler targets approximately 10 ms polling, but this is not a guaranteed maximum interval.

The tested momentary button and maintained selector operate successfully.

Fast quadrature encoder movement may generate transitions while the cooperative loop is blocked by HTTP.

Encoder capture reliability must therefore be measured before selecting a more elaborate polling, buffering, or hardware-assisted strategy.

### Engineering conclusion

Chapter 6 established:

- Integrated physical room selection.
- Debounced, valid-only selector state.
- Room-aware physical action dispatch.
- Safe no-op behavior for reserved Room 3.
- Actual Power ON/OFF operation in both configured rooms.
- Independent per-room power-toggle command histories.
- Reuse of the existing dispatcher, Dumb Queue™, and HTTP transport.

**The Clonker no longer merely senses its physical controls. It uses them to operate real equipment.**

The next development objective is integrating the two Bourns rotary encoders, beginning with reliable movement detection and volume control.

**The Monster has learned which room it's in. And how to turn the lights on. Well, the television, anyway.**

---

# Milestone 16 — Room Selector GPIO Reassignment

**Date:** November 2, 2026  
**Status:** PASS — hardware retested

### Goal

Preserve the Pico Cowbell Terminal board's STEMMA QT/I²C connection for future peripherals, particularly the planned OLED status display, without sacrificing the operational three-position room selector.

### Implementation

The original room-selector assignments were GP3, GP4, and GP5.

The green and blue selector wires were relocated to GP6 and GP7 on the Cowbell screw terminals. The yellow wire remained on GP3, and the black common remained connected to the WAGO ground bus.

The resulting assignments are:

| Position | Wire | GPIO | Room |
|---|---|---|---|
| LEFT | Yellow | GP3 | `room-1` — Den |
| MIDDLE | Green | GP6 | `room-2` — Sunroom |
| RIGHT | Blue | GP7 | `room-3` — Reserved |

`firmware/clonker/controls/pins.py` was updated:

```python
ROOM_SELECTOR_A_PIN = 3
ROOM_SELECTOR_B_PIN = 6
ROOM_SELECTOR_C_PIN = 7
```

No changes were required in `selectors.py`, `physical.py`, or the action dispatcher.

GP4 and GP5 are now reserved for the Cowbell's STEMMA QT/I²C connector. The OLED remains a planned peripheral, not an installed device.

### Verification

After reconnecting the Pico, the room selector was tested with its new GPIO assignments.

**Result: PASS — all three positions operated correctly.**

The reassignment preserved the existing room-selection behavior.

### Engineering conclusion

The working room selector now uses GP3/GP6/GP7, while GP4/GP5 remain available for future I²C peripherals.

This was a small hardware change made early enough to avoid more disruptive rewiring during enclosure assembly.

**Two wires moved. Three rooms still recognized. The Monster barely noticed.**

---

# Milestone 17 — The Volume Knob Finds Its Voice

**Date:** November 3, 2026  
**Chapter:** 6 — Physical controls  
**Status:** PASS — physical volume encoder and real Denon volume control exercised

### Goal

Integrate the first rotary encoder into the production physical-control scheduler and verify that turning a physical knob produces room-aware volume commands on real equipment, without creating a second command execution system.

### Implementation

The volume control uses a **Bourns PEC11R-4215F-S0024** quadrature encoder, replacing the earlier Grayhill volume-encoder plan. Its A/B signals are assigned to **GP8/GP9** in `firmware/clonker/controls/pins.py`.

The encoder is initialized and polled through the existing `clonker/controls/physical.py` integration. Its decoded movement is translated into the configured `volume-up` and `volume-down` fundamental actions for the room selected by the physical three-position selector. The path continues through the existing action dispatcher and shared **Dumb Queue™**, rather than bypassing application action handling.

The existing room selector remains on **GP3/GP6/GP7**, with GP4/GP5 reserved for the Cowbell STEMMA QT/I²C connection. GP2 remains the room-aware momentary Power Toggle. The third selector position remains reserved for an unconfigured room and must not silently fall back to Den or Sunroom.

### Denon transport improvement

Repeated HTTP volume requests exposed a practical performance limitation for rotary control. A dedicated Denon adapter now recognizes configured fundamental volume actions using the standard Denon HTTP volume command signatures and sends the corresponding **`MVUP`** / **`MVDOWN`** commands over a persistent **TCP connection on port 23**.

The adapter enforces a **50 ms minimum command interval**. It is selected through the existing device-adapter resolution mechanism; other commands continue to use the established bounded HTTP GET/POST transport. The queue remains the single command-execution path, even when its work is delivered over different transports.

This is **not** a general replacement of Denon HTTP commands with TCP, nor a new standalone volume queue. See [Firmware, Network & Clock](FIRMWARE_NETWORK.md) for current transport selection, scheduling, and failure semantics.

### Verification

The Bourns encoder was bench-tested, integrated, and then exercised against the **Sunroom Denon AVR-X1800H**. Physical rotation produced actual receiver volume changes through the shared action pipeline and Denon TCP adapter.

**Result: PASS — working physical volume knob on real equipment.**

The earlier Chapter 6 Power Toggle and room-selection tests remain valid: both configured rooms responded to physical Power ON/OFF commands, and the unconfigured third room remained a safe no-op.

These results establish an operational physical volume-control path, **not** an exhaustive stress test of rapid quadrature movement, missed edges, network failures, or long-duration operation. A 1 ms cooperative physical poll target is not a guaranteed worst-case input latency; blocking network operations can still delay polling.

### Remaining boundaries

- Test rapid and sustained encoder rotation, including direction reversals, under representative network load.
- Integrate the second Bourns encoder for custom-action selection and press-to-run behavior.
- Integrate remaining navigation, Back, Home, and encoder push-button controls.
- Complete enclosure wiring, strain relief, OLED feedback, audio, and power-management experiments.
- Preserve the distinction between the **GP2 equipment Power Toggle** and any future guarded system ignition/sleep control.

### Engineering conclusion

The Clonker now has two independently useful physical capabilities: it can select a room and toggle its equipment power, and it can turn a real receiver's volume up or down with a real knob. Both use the same application-level action machinery as the browser Test Remote.

**One knob. One queue. Two transports. Still one Monster.**

---

# Milestone 18 — The Monster Learns to Speak Roku

**Date:** November 3, 2026  
**Chapter:** 6 — Physical Controls  
**Status:** PASS — Roku held-volume control, mixed adapters, and physical push-to-mute verified on real equipment

### Goal

Extend the physical volume-control architecture beyond Denon's persistent TCP protocol without hardcoding room identities, introducing a second command queue, or sacrificing the responsiveness of the rotary encoder.

The intended result was a single physical volume control that could operate different equipment through different protocols, based entirely on the configured fundamental actions.

### Device adapter architecture

The device-adapter layer recognizes supported command signatures and selects the appropriate transport.

Three execution paths are now available:

- **Denon TCP:** Recognized Denon fundamental volume commands use persistent TCP port 23 with a 50 ms minimum command interval.
- **Roku held-volume:** Recognized Roku ECP fundamental volume commands use HTTP keydown/keyup with a locally maintained hold.
- **Generic HTTP:** Other configured commands continue through the bounded HTTP GET/POST transport.

Adapter resolution is based on the configured method and path, not room names or fixed device positions.

The existing Dumb Queue™ remains the sole action execution pipeline. Physical controls dispatch fundamental actions without knowing which device protocol will execute them.

The adapter layer owns transport-specific execution and lifecycle coordination.

### Roku held-volume implementation

The new `firmware/clonker/devices/roku.py` module implements time-based volume holds.

The configured fundamental commands are:

| Action | Method | Configured path |
|---|---|---|
| Volume Up | POST | `/keypress/VolumeUp` |
| Volume Down | POST | `/keypress/VolumeDown` |

The adapter recognizes these signatures and substitutes the appropriate Roku ECP keydown/keyup operations.

On the first detent, it sends a keydown request. Additional same-direction detents refresh the hold deadline without additional HTTP requests.

The implemented timing parameters are:

| Parameter | Value |
|---|---|
| Idle release | 250 ms |
| Maximum continuous hold | 2 seconds |
| Failed-release retry interval | 500 ms |

A direction reversal releases the previous key before starting the opposite direction.

A failed release retains local held-key state and blocks new keydowns until release succeeds. Retry attempts are paced rather than repeated continuously.

A held key can also be released during queue cancellation, command failure, configuration replacement, or application shutdown.

Operation-specific HTTP diagnostics now identify the Roku command path, endpoint, and underlying exception representation.

The design does not automatically retry uncertain keydown requests.

### Refactoring and regression

The adapter execution boundary was consolidated in `device_adapters.py`.

The Dumb Queue now delegates device execution to the adapter layer instead of directly implementing individual transport decisions.

An initial refactoring mistake accidentally removed part of the fundamental-action execution branch in `actions.py`, producing a local-variable exception.

The missing fundamental-action handling was restored, including power/mute toggle path selection and unconfigured-command no-op handling.

Subsequent regression testing confirmed:

- Denon volume worked in both configured rooms.
- The physical encoder continued operating correctly.
- The physical Power Toggle worked.
- The CONFIG/RUN switch worked.
- The configuration management interface loaded.
- No queue warnings appeared during the final Denon smoke test.

Occasional browser-client idle timeout messages had been observed during earlier configuration navigation; they were not established as a regression caused by the adapter work.

### Real Roku equipment verification

The Sunroom configuration was changed to route volume through its Roku Ultra using Roku ECP. The Den room retained its Denon TCP volume mapping.

Adapter-cache inspection confirmed:

| Room | Volume adapter |
|---|---|
| Den | `denon-tcp` |
| Sunroom | `roku-hold` |

The Sunroom Roku controlled the connected Denon AVR-X1800H volume through the equipment's HDMI-CEC path.

Observed tests included:

1. A single clockwise detent increased receiver volume by 0.5 dB.
2. Five steady clockwise detents increased volume from -35.0 dB to -33.5 dB.
3. Clockwise/counterclockwise reversals produced commands in both directions.
4. Fast clockwise and counterclockwise twists produced one keydown followed by multiple locally handled hold extensions.
5. Approximately three seconds of continuous clockwise rotation produced a smooth, steady volume increase.
6. The receiver stopped changing volume after rotation stopped, with only very slight observed overshoot.

The sustained-rotation logs showed a fresh keydown after an extended hold, consistent with the two-second maximum-hold restart behavior.

Fast and sustained tests were conducted in RUN mode, with the configuration HTTP server inactive.

The physical feel was reported as smooth, with a small but acceptable delay in the receiver's displayed volume bar.

### Network error and recovery

One transient `OSError(119)` was observed during a direction-reversal experiment.

The exact failing HTTP operation was not identified at the time.

The receiver volume stopped changing, and a subsequent VolumeDown detent worked normally.

Later reversal, fast-rotation, and sustained-rotation tests showed no additional visible errors.

Operation-specific error diagnostics were added afterward to improve future troubleshooting.

This does not establish that all network failure conditions are solved. In particular, a successful HTTP acknowledgment does not independently prove a receiver volume change or confirm every remote key-release state.

### Jason Bourne gets a mute button

The Bourns PEC11R volume encoder's separate momentary pushbutton was connected to GND and GP10.

`VOLUME_ENCODER_BUTTON_PIN = 10` was enabled in `controls/pins.py`.

No changes were required to the generic button driver or physical action dispatcher because `physical.py` already mapped `VOLUME_MUTE` to the `mute-toggle` fundamental action.

Sunroom mute was configured as:

| Field | Value |
|---|---|
| Target | Streaming (`device-3`) |
| Method | POST |
| On path | `/keypress/VolumeMute` |
| Off path | `/keypress/VolumeMute` |

The identical paths are intentional because Roku's VolumeMute command toggles mute.

The mute command uses generic HTTP, not the Roku held-volume adapter.

Physical push-to-mute and push-to-unmute were successfully tested on both rooms:

- **Sunroom:** Roku ECP HTTP VolumeMute controlled the Denon through the Roku equipment path.
- **Den:** Existing Denon HTTP mute commands controlled the Den receiver.

PuTTY confirmed stable button presses, successful command execution, and independent per-room toggle direction history.

### Verified physical controls at Chapter 6 closeout

| Control | GPIO | Status |
|---|---|---|
| Power Toggle | GP2 | Operational |
| Room selector — Den | GP3 | Operational |
| Room selector — Sunroom | GP6 | Operational |
| Room selector — reserved Room 3 | GP7 | Operational selection; safe no-op |
| Bourns volume encoder A/B | GP8/GP9 | Operational |
| Bourns encoder push-to-mute | GP10 | Operational in both rooms |
| SERVICE / DEVICE | GP17 | Operational |
| CONFIG / RUN | GP18 | Operational |
| Custom-action encoder | Unassigned | Pending |
| Navigation, Home, Back | Unassigned | Pending |
| OLED I²C | GP4/GP5 reserved | Pending |

### Remaining boundaries

- Roku held-volume behavior remains dependent on network responsiveness and the connected equipment's CEC implementation.
- One transient socket error was observed; future errors should be evaluated using the new operation-specific diagnostics.
- Slight volume overshoot and display lag were observed but considered acceptable in initial testing.
- Maximum-hold restart behavior was observed indirectly through logs and receiver response, not through a dedicated keyup trace.
- Fast Roku rotation under simultaneous CONFIG-mode browser activity has not been equivalently stress-tested.
- The custom-action encoder, remaining buttons, OLED, audio feedback, enclosure, and power-management work remain ahead.

### Engineering conclusion

Chapter 6 established that one physical rotary encoder and pushbutton can operate two rooms through different device protocols, using the same configured fundamental actions and shared Dumb Queue™.

The system now supports Denon persistent TCP volume, Roku ECP held-volume, and generic HTTP commands without embedding equipment identities in the physical-control drivers.

The result is more than a working command path: the Roku-controlled volume knob demonstrated smooth, practical behavior during fast twists, reversals, and sustained rotation.

**One knob. Two rooms. Three transport strategies. One Dumb Queue™.**

**Jason Bourne is licensed to mute.**

---

# Milestone 19 — The Monster Gets More Fingers

**Date:** November 4–7, 2026  
**Chapter:** 7 — Physical Controls and Performance  
**Status:** PASS — navigation, playback buttons, Roku physical holds, and three-room selection verified

### Goal

Expand the Clonker's physical controls beyond the operational room selector, Power Toggle, volume encoder, and push-to-mute.

Integrate navigation and playback buttons while preserving the existing fundamental-action vocabulary, shared Dumb Queue™, and protocol adapter architecture.

Improve CONFIG-mode browser responsiveness without introducing threads, another command queue, or unnecessary architectural complexity.

### Expanded physical GPIO integration

Chapter 7 assigned and integrated the remaining navigation and playback inputs.

| Control | GPIO |
|---|---|
| Navigation Up | GP14 |
| Navigation Down | GP15 |
| Navigation Left | GP16 |
| Navigation Right | GP19 |
| Select / OK | GP20 |
| Back | GP21 |
| Home | GP22 |
| Skip Back | GP26 |
| Play/Pause | GP27 |
| Skip Forward | GP28 |
| Custom-action encoder A/B | GP11/GP12 |
| Custom-action encoder pushbutton | GP13 |

Existing assignments remained unchanged:

- GP2 — Power Toggle.
- GP3/GP6/GP7 — three-position room selector.
- GP8/GP9 — volume encoder.
- GP10 — volume push-to-mute.
- GP17 — SERVICE/DEVICE.
- GP18 — CONFIG/RUN.
- GP4/GP5 — reserved I²C.

The physical action mapping remains centralized in `controls/physical.py`, with GPIO assignments defined separately in `controls/pins.py`.

The reusable button and encoder drivers remain independent of equipment protocols.

### Physical-button hold architecture

Six physical buttons gained explicit press-and-release behavior:

- Navigation Up.
- Navigation Down.
- Navigation Left.
- Navigation Right.
- Skip Back.
- Skip Forward.

Unlike ordinary momentary actions, these buttons must distinguish a held press from a release.

The implementation extends the existing execution pipeline:

1. `controls/buttons.py` detects debounced press/release events.
2. `controls/physical.py` identifies hold-capable buttons and remembers their press context.
3. `actions.dispatch_hold()` admits hold events to the existing Dumb Queue™.
4. `device_adapters.execute_hold()` validates supported Roku ECP commands.
5. `devices/roku.py` sends `/keydown/` and `/keyup/` requests.

The physical coordinator preserves the room, endpoint, and command associated with each press.

A release therefore targets the original device even if the room selector changes while the button is held.

No separate hold queue, background thread, or independent command pipeline was introduced.

### Roku ECP button holds

The recognized physical hold commands are:

| Fundamental action | Roku key |
|---|---|
| `nav-up` | `Up` |
| `nav-down` | `Down` |
| `nav-left` | `Left` |
| `nav-right` | `Right` |
| `skip-back` | `Rev` |
| `skip-forward` | `Fwd` |

The configured command paths use Roku's ordinary `/keypress/` form, while physical hold execution translates press/release events into `/keydown/` and `/keyup/`.

Physical-button holds have a 30-second maximum-hold safety limit.

This is separate from the two-second maximum used by encoder-driven Roku held-volume.

Adapter cancellation and shutdown paths attempt best-effort cleanup of outstanding holds.

The implementation cannot guarantee key release when network connectivity is unavailable.

### Physical verification

All six Roku hold-capable buttons were exercised using actual physical controls.

Testing covered:

- Button press detection.
- Queue admission.
- Roku keydown execution.
- Physical hold behavior.
- Button release detection.
- Roku keyup execution.

A defective Skip Back tactile switch was identified during testing and replaced.

The completed tests established practical operation of the six held-button controls.

They do not establish exhaustive recovery from every possible network interruption or application shutdown.

### CONFIG-mode responsiveness

Chapter 7 also investigated slow browser page loads and occasional Test Remote timeouts.

The investigation focused on competition among:

- Frequent GPIO polling.
- Cooperative HTTP management.
- Synchronous outbound network operations.
- Diagnostic logging.
- Other scheduler work.

Adjustments reduced unnecessary polling and diagnostic overhead while retaining the cooperative scheduler.

Subsequent Safari and Chrome tests showed substantially improved Config page and Test Remote responsiveness.

The firmware remains cooperative and uses synchronous outbound network operations.

The improvements do not guarantee a fixed maximum input latency during blocking socket calls.

### Three-room configuration and selector repair

The development installation was expanded from two configured rooms to three using Config v4.

The rooms are:

| Room | Configuration |
|---|---|
| `room-1` | Den — operational equipment |
| `room-2` | Sunroom — operational equipment |
| `room-3` | Room 3 — configured placeholder with blank endpoints and command paths |

No Config v4 schema change was required.

The third selector position was already supported electrically and logically.

During initial testing, moving the selector to Room 3 did not produce the expected `ROOM SELECTED: room-3` log.

Inspection revealed that the GP7 wire had pulled out of the Pico Cowbell terminal.

Reseating the connection restored normal room-selection behavior.

**Result: PASS — Room 3 selector operation verified after correcting the loose connection.**

The failure was physical wiring, not a firmware mapping defect.

### Blank-command execution boundary

Config v4 permits blank device addresses and ordinary fundamental command paths.

Ordinary fundamental actions treat these as intentional no-ops.

Explicit physical-button holds currently require a valid endpoint, POST method, and recognized Roku command path.

Consequently, the configured blank Room 3 placeholder is not yet guaranteed to be harmless for every held-button action.

Blank-command protection for physical holds remains a small but important follow-up.

This distinction should not be confused with the earlier Chapter 6 behavior, when Room 3 was unconfigured and rejected before queue admission.

### Documentation consolidation

Following the Chapter 7 implementation work, the documentation was updated to reflect the current baseline.

The updated references include:

- `HARDWARE_DESIGN.md` — physical wiring, controls, GPIO assignments, and verification.
- `ARCHITECTURE.md` — action routing, shared queue, physical holds, and adapter responsibilities.
- `FIRMWARE_NETWORK.md` — execution mechanics, Roku holds, scheduler behavior, and diagnostics.
- `CONFIGURATION.md` — three-room installation and blank-command semantics.

The README remains the public-facing introduction; detailed implementation and historical evidence belong in the dedicated documents.

### Engineering conclusion

Chapter 7 expanded the Clonker from a physical power-and-volume controller into a substantially more complete tactile remote.

The same fundamental actions now support browser commands, rotary volume, momentary buttons, and physical Roku holds.

The existing queue and adapter architecture accommodated the new behavior without requiring a second execution system.

CONFIG-mode responsiveness improved, and the three-position selector now operates with three configured room entries.

The remaining work includes completing the custom-action rotary experience, OLED feedback, enclosure integration, and additional reliability testing.

**One Monster. Two knobs. Three rooms. More buttons than good judgment.**

**Less sleek. More CLONK.**

## Chapter 7 Addendum — Physical Polling Performance Investigation

**Date:** November 8, 2026  
**Status:** Investigation ongoing; Chapter 8 handoff pending  
**Platform:** Raspberry Pi Pico 2 W / CircuitPython 10.3.1

### Objective

Investigate occasional 40–50 ms execution spikes inside `physical.poll()` during sustained volume encoder activity.

The goal was to distinguish ordinary blocking network delays from unexpected time spent executing the physical input coordinator, without unnecessarily redesigning the cooperative scheduler or the working control system.

### PERF infrastructure

Introduced `clonker/system/perf.py` as a shared performance measurement helper.

The helper supports named measurements, elapsed-time recording, sample counts, average and maximum durations, slow-operation counts, snapshots, and resets.

Scheduler instrumentation was consolidated around this helper, replacing much of the earlier ad hoc performance bookkeeping.

Relevant measurements include:

- `physical.gap` — elapsed time between physical polling opportunities.
- `physical.exec` — complete physical polling execution.
- `queue.exec` — shared action queue processing.
- `adapter.exec` — device adapter maintenance.
- `loop.exec` — overall cooperative scheduler iteration.
- Optional internal physical measurements for scanning, events, volume handling, and dispatch.

Periodic reports retain useful context such as free memory, OLED refresh count, and management HTTP polling.

### Physical instrumentation refactor

Detailed measurements were added to `controls/physical.py` to isolate input scanning, event handling, and action dispatch.

Initial instrumentation measured individual GPIO operations. This was subsequently simplified to reduce repeated statistics updates.

A module-level diagnostic switch was then introduced:

`PHYSICAL_PERF_ENABLED = False`

The physical polling routine was refactored so that scan, event, and volume timing are conditionally bypassed when diagnostics are disabled.

Individual diagnostic flags were also introduced for future targeted investigation.

**Current baseline:** Internal physical instrumentation disabled; scheduler-level PERF remains enabled.

The dispatch and hold diagnostic flags are declared but are not yet independently wired into their respective helpers.

### Observed idle behavior

Repeated RUN-mode tests demonstrated consistently fast physical polling while idle.

In the latest Sunroom baseline:

| Measurement | Result |
|---|---:|
| GPIO gap average | 2.34 ms |
| GPIO gap maximum | 7.93 ms |
| Physical execution average | 0.82 ms |
| Physical execution maximum | 5.66 ms |
| Physical executions over 20 ms | 0 |

This establishes that the normal idle GPIO polling path is responsive.

### Observed volume activity

Sustained Sunroom volume encoder tests produced intermittent physical execution spikes.

Latest results after simplifying the physical instrumentation:

| Measurement | Result |
|---|---:|
| GPIO gap average | 2.77 ms |
| GPIO gap maximum | 237.00 ms |
| Physical execution average | 1.02 ms |
| Physical execution maximum | 46.68 ms |
| Physical executions over 20 ms | 55 |
| Queue executions over 20 ms | 10 |
| Adapter executions over 20 ms | 7 |
| Main loop maximum | 235.93 ms |

The Roku held-volume implementation includes blocking HTTP keydown operations, observed around 115–117 ms in this test.

These network operations explain substantial cooperative scheduler gaps, but do not by themselves explain why an individual `physical.poll()` call sometimes measures approximately 45 ms.

### Diagnostic experiments and findings

**Physical event logging**

Disabled detailed physical event logging during performance testing.

The physical execution spikes persisted.

**Internal PERF instrumentation**

Disabled the physical module's detailed statistics collection, initially through a no-op PERF interface and subsequently through conditional timing paths.

The spikes persisted near their previous magnitude.

A representative earlier maximum was 46.02 ms; the latest refactored implementation reached 46.68 ms.

This weakens the hypothesis that internal PERF bookkeeping is the primary cause.

**Explicit garbage collection**

An earlier controlled explicit-GC experiment was performed. Its diagnostic switch remains available in `main.py` as `GC_TEST_ENABLED`, currently set to `False`.

The investigation did not establish garbage collection as the cause of the spikes.

Automatic CircuitPython garbage collection remains a possible contributor, but has not been conclusively isolated.

Do not repeat the existing explicit-GC experiment without identifying what additional evidence a new test would provide.

**Source review**

Reviewed the scheduler, physical coordinator, button handling, encoder decoding, and PERF helper.

The scheduler's `physical.exec` measurement correctly surrounds `physical.poll()` and does not intentionally include subsequent queue or adapter execution.

The encoder and button drivers are nonblocking.

Previously measured individual dispatch operations were substantially shorter than the observed 40–50 ms physical execution spikes.

No obvious blocking 45 ms operation was identified in the normal volume input path.

### Conclusions

**Confirmed:**

- Idle physical polling is fast and consistent.
- Volume input and real equipment control remain operational.
- Blocking network operations contribute to long GPIO polling gaps.
- Physical execution spikes persist after disabling logging and most internal instrumentation.
- The outer scheduler timing boundary is correctly placed.

**Not established:**

- The exact cause of the 40–50 ms physical execution spikes.
- Whether automatic garbage collection accounts for some or all of the unexplained duration.
- Whether event-path allocations, runtime scheduling, or another interaction is responsible.
- Whether the spikes materially affect user-perceived input responsiveness.

The investigation should distinguish measured facts from hypotheses.

### Chapter 8 investigation guidance

Begin by reviewing the latest source and this diagnostic history before proposing changes.

Recommended priorities:

1. Preserve the working physical controls, action queue, and network adapters.
2. Avoid repeating previously inconclusive experiments.
3. Identify the remaining unmeasured portions of the active volume event path.
4. Investigate allocation pressure and automatic runtime pauses only with a clearly defined diagnostic hypothesis.
5. Prefer one reversible change and one controlled test at a time.
6. Avoid adding substantial instrumentation overhead to the hot GPIO polling loop.
7. Consider whether the remaining spikes warrant further optimization based on actual missed detents or responsiveness problems.

Do not confuse long cooperative scheduler gaps during blocking Roku requests with the separate physical execution spike investigation.

### Engineering status

The PERF helper and scheduler diagnostics are operational.

The physical coordinator has a lean production polling path and optional targeted diagnostics.

The approximately 45 ms physical execution anomaly remains unresolved.

**Chapter 7 leaves a working Clonker, a substantially cleaner diagnostic system, and one stubborn gremlin for Chapter 8.**

Less guessing. More measuring. More CLONK.

## Chapter 7 Closeout — November 8, 2026

Chapter 7 concludes with the Clonker's physical controls assembled, connected, and operational.

### Completed

- Physical controls mounted, soldered, wired, secured, and strain-relieved.
- Both Bourns encoders integrated: volume/mute and room-aware custom-action selection/execution.
- Navigation, playback, and Roku physical-button holds operational.
- SH1106 OLED integrated with initial custom-action feedback.
- Shared PERF instrumentation implemented for scheduler and physical polling diagnostics.
- CONFIG-mode browser responsiveness substantially improved.
- Architecture, hardware, and firmware documentation updated.

### Remaining work

- Investigate occasional 40–50 ms `physical.exec` spikes if further testing establishes a meaningful responsiveness problem.
- Continue OLED interface and feedback improvements.
- Evaluate battery packs, charging, and power management.
- Address remaining blank-command safety behavior for the unused third room.
- Preserve working network adapters and the Dumb Queue™ while refining performance.

**Chapter 7 status: COMPLETE.**

The Monster has buttons, knobs, a screen, and a nervous system.

Chapter 8 gets to teach it some manners.

Less sleek. More CLONK.

## Chapter 8 — Physical Polling Performance Resolution — November 8, 2026

### Investigation

Chapter 8 continued the investigation of recurring 40–50 ms `physical.exec` spikes during volume encoder activity.

Targeted PERF instrumentation separated GPIO scanning, complete physical polling, volume event handling, and action dispatch. Additional experiments included explicit garbage collection at 30-second and 2-second intervals.

The spikes persisted during those GC experiments. GPIO scanning and measured action dispatch remained comparatively fast.

### Root cause

Source inspection revealed that `controls/physical.py` checked room availability using:

```python
room_id not in device_config.current()["rooms"]
```

However, `device_config.current()` calls `validate_config(_current)`, constructing a validated configuration copy on every invocation.

This expensive operation ran for each physical action and occurred **before** the `physical.dispatch` timer started.

The existing dispatch measurements therefore excluded the very operation responsible for the delay.

### Fix

Added `device_config.has_room(room_id)`, a lightweight internal convenience function that checks room membership directly against the already-validated `_current` configuration.

Updated `dispatch_selected()` to use this function.

The implementation follows the established fast-access pattern of `action_details()` and `custom_action_details()`.

The public `current()` behavior remains unchanged. No changes were required to the action queue, network adapters, or physical control mappings.

### Verification

After deploying the fix, a controlled idle/volume test showed:

| Measurement | Before fix | After fix |
|---|---|---|
| Maximum physical execution | Approximately 48 ms | Approximately 8 ms |
| Physical polls exceeding 20 ms | Approximately 50 during activity | 0 during activity |
| GPIO scanning | Fast | Fast |
| Action dispatch | Fast | Fast |

The result strongly implicates repeated configuration validation as the cause of the previously observed physical polling spikes.

The observed worst-case physical execution time improved by approximately 84%. Additional repetitions may further establish consistency.

Longer cooperative scheduler gaps associated with blocking network requests remain a separate architectural consideration.

### Lessons learned

- Measure complete operations, including preparation, lookups, and cleanup.
- Treat unexplained time between nested timers as an investigation priority.
- Inspect inexpensive-looking convenience functions for hidden validation, copying, allocation, or I/O.
- Revisit previously identified architectural risks before expanding experimental instrumentation.
- Use already-validated internal configuration accessors on frequent execution paths, without exposing mutable configuration unnecessarily.
- Preserve historical test results while clearly documenting later resolutions.

### Closeout

The fast room-membership check is retained as a permanent optimization.

Performance instrumentation remains available for future diagnostics, with normal-operation flags disabled after testing.

**Chapter 8 performance investigation: RESOLVED, with strong initial before-and-after verification.**

The Dumb Queue™ was innocent. The configuration paperwork department was not.

Less validation. More CLONK.

## Chapter 8 — OLED Feedback and Configuration Access Improvements — November 8, 2026

### Configuration access improvements

Following the physical polling performance investigation, additional configuration lookups were reviewed for unnecessary validation overhead.

Added `device_config.custom_actions_for_room(room_id)` to provide fast, read-only access to the ordered Custom Actions of an already-validated room configuration.

Updated `controls/physical.py` to use this accessor rather than repeatedly calling `device_config.current()`.

The custom-action encoder previously triggered configuration validation during selection and execution, potentially more than once per detent.

Also replaced the remaining `device_config.current()` room-membership check in the physical hold-button path with `device_config.has_room()`.

These changes preserve the existing configuration safety model without repeatedly copying and validating the active configuration during physical interactions.

### OLED volume feedback

Extended the existing SH1106 OLED integration to provide simple volume-direction feedback.

The volume encoder now displays:

- `VOL UP +` for clockwise rotation.
- `- VOL DOWN` for counterclockwise rotation.

The messages intentionally indicate direction rather than attempting to track receiver volume levels.

The OLED module gained two lightweight helpers:

- `is_showing_or_pending(message)` checks whether a message is already displayed or awaiting refresh.
- `touch()` extends the display activity timeout without rendering text or performing I2C operations.

Repeated detents in the same direction therefore do not request additional text rendering. Direction changes, display wakeups, and replacement of another message trigger normal deferred updates.

The existing OLED refresh limiter and 15-second idle timeout remain in place.

### OLED mute feedback

Added `MUTE ON` and `MUTE OFF` messages after successful mute command transmission.

Mute feedback is generated in `actions.py`, using the toggle direction already maintained by the action dispatcher.

No independent mute-state tracking was added to the physical controls or OLED module.

The displayed state represents Clonker's successfully transmitted command, not independently queried receiver state.

Failed or pending commands do not generate a completed mute message.

### Display design principles

The OLED remains a lightweight, event-driven output device.

- The SH1106 controller maintains displayed pixels without continuous framebuffer updates.
- Text requests do not perform immediate I2C transfers.
- Actual display updates occur through the existing cooperative OLED poller.
- Repeated volume events extend activity without requesting redraws.
- The latest relevant interaction replaces the previous display message.
- The OLED automatically switches off after approximately 15 seconds of inactivity.
- No continuous blinking, animation, or additional periodic display workload was introduced.

Standalone experiments in `firmware/tests/test_oled.py` remain the reference for SH1106 hardware capabilities, including display persistence, inversion, contrast, and display on/off behavior.

Future display ownership or notification-priority features may be considered if additional requirements justify them.

### Hardware verification

The updated firmware was deployed to the Pico 2 W and tested with the physical controls.

All reported functional tests passed:

- Clockwise volume rotation displayed `VOL UP +`.
- Counterclockwise volume rotation displayed `- VOL DOWN`.
- Volume encoder press displayed `MUTE ON`.
- Subsequent mute press displayed `MUTE OFF`.
- Custom-action encoder selection correctly displayed the selected Custom Action.
- Custom-action messages replaced previous volume or mute messages.
- The OLED switched off after approximately 15 seconds of inactivity.

The custom-action encoder remained operational following the fast configuration accessor changes.

The display implementation avoids repeated same-direction text requests by design. Additional I2C instrumentation was not required for this functional verification.

### Chapter 8 checkpoint

The physical polling performance investigation is resolved.

Additional unnecessary configuration validation has been removed from physical control paths.

Volume, mute, and custom-action OLED feedback are operational and hardware-tested.

The Dumb Queue™, network adapters, and existing physical control behavior remain intact.

**Chapter 8 OLED feedback checkpoint: COMPLETE.**

The Monster has learned to speak, without becoming a chatterbox.

Less rendering. More CLONK.

## Chapter 8 — Room-Aware OLED and Custom Action Acknowledgment — November 9, 2026

### Objective

Extend the operational SH1106 OLED beyond volume, mute, and basic Custom Action selection while preserving the cooperative scheduler's responsiveness.

The design goals were:

- Provide useful room-selection feedback.
- Support both single-line and two-line text layouts.
- Distinguish Custom Action selection from execution.
- Avoid unnecessary framebuffer redraws and I2C traffic.
- Reuse existing display timing and idle behavior.

### Room-selector integration

The physical room selector now requests a two-line OLED message when the selected room changes.

The first line identifies the room position. The second line displays the configured room name or `UNASSIGNED`.

The two-line layout uses a smaller heading and enlarged main text.

Room changes continue to reset the Custom Action selection index without executing an action.

Physical hardware testing confirmed the room display, including the unconfigured third selector position.

### Custom Action execution acknowledgment

The Custom Action encoder now has two visually distinct states:

1. Rotation selects an action and displays its name normally.
2. Pressing the shaft dispatches the action and requests an inverted OLED acknowledgment after successful dispatch.

The SH1106 supports hardware inversion through controller commands `0xA7` and `0xA6`.

This avoids modifying or retransmitting the framebuffer merely to change the visual acknowledgment state.

The acknowledgment remains inverted until another message, an explicit reset, or the existing idle timeout.

No additional timer, animation, or blocking delay was introduced.

### Same-text acknowledgment reset

A subtle case was identified: selecting an action again may need to clear an acknowledgment even when the displayed action name is unchanged.

The OLED API therefore gained:

    show_text(message, second_line=None, reset_ack=False)

The optional `reset_ack=True` clears the inversion acknowledgment independently of text rendering.

Hardware testing verified that resetting acknowledgment for identical text restored normal display mode without incrementing the framebuffer refresh count.

### Deferred execution and display behavior

The physical Custom Action handler now:

1. Dispatches the selected action through the existing action system.
2. Requests the selected name on the OLED after successful dispatch.
3. Requests hardware inversion through `oled.acknowledge()`.

The OLED poller remains responsible for actual I2C operations.

The acknowledgment is visual feedback for successful dispatch, not proof that every step of a potentially asynchronous Custom Action has completed.

The shared Dumb Queue™ and network adapters were not modified.

### Hardware verification

The following behaviors were successfully exercised on the Pico 2 W:

| Test | Result |
|---|---|
| Two-line room display | PASS |
| Unconfigured room indication | PASS |
| Single-line display after two-line message | PASS |
| Automatic OLED idle-off | PASS |
| Hardware inversion and restoration | PASS |
| Same-text acknowledgment reset | PASS |
| Reset without framebuffer redraw | PASS |
| Physical Custom Action execution acknowledgment | PASS |

The complete Custom Action encoder acknowledgment interaction was reported to work beautifully during live hardware testing.

Additional unusual-state and rapid-interaction testing remains ongoing.

### Chapter 8 checkpoint

Room-aware OLED feedback and persistent Custom Action execution acknowledgment are operational.

The design retains deferred display updates, hardware-assisted inversion, the existing refresh limiter, and automatic idle-off.

Further physical-button feedback will be evaluated individually. Persistent inversion is particularly appropriate for the Custom Action encoder's two-stage select-and-execute interaction; ordinary navigation and playback controls may require only brief messages or no display feedback.

**Chapter 8 OLED acknowledgment milestone: COMPLETE.**

The Monster now knows the difference between *choosing* something and *CLONKing* it into action.

Less redraw. More CLONK.

### Chapter 8 — Complete Physical-Control OLED Feedback — November 9, 2026

OLED feedback was extended to the remaining physical controls and verified on the assembled Clonker.

- Navigation: directional labels with custom arrowhead glyphs.
- Home, Back, and Select: direct button labels.
- Skip Back / Forward: directional playback labels.
- Play/Pause: `PLAY/PAUSE`, without assuming playback state.
- Power toggle: `POW!`, without assuming equipment power state.
- Volume and Mute: existing feedback retained, including `MUTE ON` and `MUTE OFF`.
- Room selection and Custom Actions: existing two-line display and execution acknowledgment retained.

Physical testing confirmed the new button messages displayed correctly. The navigation group was also tested for normal hold behavior.

The OLED font gained custom arrowheads, an exclamation mark, and experimental `:)` / `:(` glyphs. The emoticons were tested on hardware but proved insufficiently legible at 5×7 resolution. Their temporary button messages were reverted; larger icons remain a possible future enhancement.

All primary physical controls now provide OLED feedback. Display requests remain nonblocking, and persistent inversion remains reserved for Custom Action execution.

**Chapter 8 physical-control OLED feedback milestone: COMPLETE.**

Less guessing. More `POW!`.

### Chapter 8 — CONFIG HTTP Resilience and Recovery — November 10, 2026

Chapter 8 returned to the CONFIG management server after intermittent Chrome stalls and a real `MemoryError` exposed weaknesses in its handling of large responses and exceptional network conditions.

The objective was not to build a more elaborate web server. It was to make the existing cooperative, single-client server more predictable, reduce memory pressure, and prevent management HTTP failures from terminating the physical remote.

The work proceeded in four stages.

#### B1 — Bounded static HTML streaming

The original static-page response path could temporarily hold several large copies of an HTML response in memory: the file contents, encoded response body, and combined HTTP response.

A previously observed allocation failure involved a 13,824-byte allocation.

Static HTML delivery was changed to stream directly from flash in 512-byte chunks. The implementation retains a small response header and one file chunk instead of constructing the complete response in RAM.

Dynamic API response construction was left unchanged.

Live Chrome testing included repeated Configuration ↔ Test Remote navigation and aggressive refreshes.

Observed successful responses included:

| Request | Response size |
|---|---:|
| Configuration HTML | 40,679 bytes |
| Test Remote HTML | 13,806 bytes |
| Configuration API | Approximately 5,399 bytes |
| Clock API | Approximately 181 bytes |

The tested requests completed without observed zero-byte sends or browser stalls.

A memory-monitor checkpoint showed approximately 321,744 bytes free initially and 307,984 bytes after extended navigation, a decrease of 13,760 bytes. This was not sufficient evidence to establish a memory leak.

**B1 result:** Streaming implementation operational and verified under repeated browser navigation. The original cause of every historical stall was not conclusively established.

#### B2 — MemoryError recovery

The main scheduler gained a `MemoryError` exception boundary around `web.poll()`.

The recovery path uses `web.abort_low_memory()` to discard active request, response, file, client, and diagnostic state without ordinary diagnostic formatting, followed by garbage collection.

A temporary `MemoryError` injection on the Test Remote route exercised this path.

The application logged the allocation failure, discarded the affected client, and continued serving subsequent Configuration and API requests without restarting the Pico.

The temporary injection was removed after testing.

**B2 result:** Simulated allocation-failure recovery passed. Genuine severe heap exhaustion remains a distinct condition that was not deliberately reproduced.

#### B3 — Unexpected network OSError recovery

The inbound HTTP exception boundary was extended to handle unexpected `OSError` conditions escaping `web.poll()`.

Client cleanup was hardened so that connection state is cleared before resource closure, and ordinary diagnostic failures do not prevent cleanup.

A temporary `OSError(104)` injection on the Test Remote route exercised the recovery path.

The application logged the injected `ECONNRESET`, discarded the affected connection, and subsequently served Configuration and API requests successfully.

The temporary injection was removed.

**B3 result:** Simulated unexpected network-error recovery passed.

The later B4 implementation refined the policy for an `OSError` escaping `web.poll()`: such errors now trigger listener teardown and delayed restart, rather than only discarding the client.

#### B4 — Listener failure detection and restart

Listener cleanup was hardened to clear listener state before closing the socket.

Unexpected `accept()` errors now propagate to the main scheduler, while expected nonblocking `EAGAIN` conditions remain normal control flow.

The scheduler gained a configurable listener-retry interval:

```python
WEB_LISTENER_RETRY_NS = 5_000_000_000  # 5 seconds
```

Startup failures are logged and retried after the configured interval while CONFIG mode remains selected.

Unexpected errors escaping management polling cause listener teardown and a delayed restart.

Switching to RUN stops the listener and resets the retry deadline, allowing the next CONFIG entry to attempt startup immediately.

Normal Chrome navigation and physical CONFIG → RUN → CONFIG switching passed before fault injection.

Two separate controlled failures were then tested:

| Failure injected | Observed recovery |
|---|---|
| `OSError(104)` during listener accept | Listener stopped, restarted approximately 5.0 seconds later, and served both browser pages |
| `OSError(104)` during first listener startup | Startup failure logged, listener started approximately 5.0 seconds later, and subsequent browser/API requests completed |

Both temporary injections were removed and the production `web.py` was verified clean in GitHub.

**B4 result:** Listener startup and accept-failure recovery passed simulated-failure tests.

#### Diagnostics and conclusions

`web_diag.py` provided connection-level measurements including request and response sizes, response preparation time, send attempts, `EAGAIN` events, zero-byte sends, and connection closure reasons.

Successful responses consistently reported `close=complete` in the observed post-change tests, with `send_zero=0`.

The work preserved the existing cooperative scheduler, single-client management model, shared Dumb Queue™, and CONFIG/RUN operating modes. No threads, second queue, or general-purpose HTTP framework were introduced.

The distinction between demonstrated recovery and guaranteed recovery remains important:

- Controlled fault injection verified application exception handling, cleanup, and retry timing.
- It did not establish recovery from every genuine Wi-Fi radio failure, persistent socket-stack fault, or severe heap-exhaustion condition.
- Long-uptime behavior and concurrent high-rate physical/network activity remain worthwhile future investigations.

**Chapter 8 CONFIG HTTP resilience milestone: COMPLETE.**

The Monster can now lose a browser connection, discard a failed HTTP transaction, and resurrect its CONFIG listener without deliberately taking the physical remote down with it.

*Less panic. More CLONK.*

---

## Chapter 9 — Portable Power Comes Alive

**November 12, 2026 — Battery-powered operation demonstrated**

Chapter 9 continued the reliability work with a practical question:

Could THE CLONKER 10000 operate independently of a computer, powered by its own rechargeable batteries?

The first bench tests answered that question: **yes**.

### Battery hardware

The portable power configuration used:

- DFRobot DFR0969 dual-18650 battery module.
- Two rechargeable 18650 lithium-ion cells.
- Inline Color TFT USB power tester.
- USB-A to Micro-USB cable connecting the module to the Pico 2 W.

Both new cells measured approximately **3.560 V** individually before installation.

The DFRobot module was tested with its HOLD/NORMAL selector in HOLD.

### Establishing the USB power baseline

Before switching to battery power, the Clonker was operated from a Lenovo laptop through the inline USB tester.

The USB tester passed through the USB data connection successfully:

- Windows recognized the Pico.
- The CircuitPython filesystem remained accessible.
- PuTTY serial communication worked.
- The Clonker application started normally.

This established that the tester could be used for electrical measurements without preventing the normal USB development workflow.

Typical observed current consumption was approximately 34–35 mA at 5.01 V.

The tester's current graph also responded to physical and software activity:

- Volume encoder detents produced visible current changes.
- Operating the CONFIG/RUN switch produced a current transient.
- Loading the Configuration and Test Remote browser pages produced visible current peaks.

These observations demonstrated that the tester could reveal small changes in the controller's electrical load.

### First battery-powered operation

The laptop was disconnected from the Clonker power path.

The DFRobot battery module supplied the Pico through its regulated USB output, with the USB tester remaining inline.

The Clonker booted and operated successfully.

Initial observed measurements:

| Measurement | Approximate result |
|---|---:|
| USB output voltage | 5.12 V |
| Typical idle current | 33–37 mA |
| Typical idle power | 0.17–0.19 W |
| CircuitPython and application startup | 10–12 seconds |

The physical controls and OLED continued operating normally.

The measurements represent USB-side electrical consumption, not direct battery-cell current. Battery conversion efficiency and practical runtime remain unmeasured.

### Startup READY feedback

A small application enhancement was introduced during testing.

After initialization, the OLED displays a brief READY indication and then clears it automatically.

This provides confirmation that the Clonker has started successfully even when no computer or serial console is attached.

During battery testing, the READY indication appeared approximately 10–12 seconds after power was applied.

The behavior was successfully tested after deploying the updated application.

### Results and next steps

**Established:**

- The battery module can power the complete Clonker prototype.
- CircuitPython and the application start successfully.
- The OLED and physical controls remain operational.
- The USB tester provides useful voltage, current, power, and activity measurements.
- The existing USB development workflow works through the inline tester.

**Not yet established:**

- Total battery runtime.
- Discharge behavior near battery depletion.
- Charging and simultaneous charging/load behavior.
- Long-term reliability under battery power.
- Permanent module mounting and internal cable routing.
- Future sleep/wake implementation.

An extended battery-powered observation period was started, but its final endurance result had not yet been recorded at this milestone.

**Chapter 9 portable-power milestone: INITIAL BENCH TEST PASSED.**

The Monster has officially learned to roam without its USB umbilical cord.

*Less tethered. More CLONK.*

## Chapter 9 — Software Sleep and Wake

**November 13, 2026 — Software-managed sleep operational**

Following the first successful battery-powered operation, Chapter 9 introduced an inactivity-based software sleep state.

The objective was to reduce battery consumption without sacrificing reliable physical wake controls, while preserving an architecture that could eventually support hardware light sleep or deep sleep.

### Sleep architecture

CircuitPython 10.3.1 on the Raspberry Pi Pico 2 W does not provide the required `alarm` support for the planned hardware sleep experiments.

The initial implementation therefore uses **software-managed sleep**:

- The CPU remains running.
- Physical controls continue being polled.
- Wi-Fi is disabled.
- The OLED is shut down and its I²C interface released.
- Action-queue processing is suspended.
- Device-adapter maintenance is suspended.
- OLED polling and periodic memory monitoring are suspended.
- The CONFIG web listener is prevented from starting during sleep.
- The scheduler uses a longer delay between iterations.

This is not hardware deep sleep. Its power savings come from disabling peripherals and reducing application activity.

### Sleep manager

`firmware/clonker/system/sleep_manager.py` owns inactivity tracking, sleep transitions, hardware shutdown, and wake policy.

Developer settings include:

- `SLEEP_ENABLED`
- `SLEEP_DRY_RUN`
- `SLEEP_IDLE_TIMEOUT_S`
- `SLEEP_FAREWELL_S`

The implementation was first validated in dry-run mode before enabling actual Wi-Fi and OLED shutdown.

The sleep manager also tracks physical CONFIG-switch transitions.

### Entering sleep

Clonker enters software sleep when:

- Sleep is enabled.
- The application is in RUN mode.
- The inactivity timeout has elapsed.
- No queued actions remain.

CONFIG mode inhibits sleep.

During real sleep entry, the OLED briefly displays:

**Going Zzzz!**

The farewell remains visible for approximately 1.5 seconds before the OLED closes and Wi-Fi is disabled.

If hardware shutdown raises an exception, Clonker attempts a recovery reboot rather than continuing with an uncertain hardware state.

### Wake behavior

While sleeping:

| Input | Behavior |
|---|---|
| Momentary pushbutton | Wake and reboot |
| CONFIG switch transition | Wake and reboot |
| Volume encoder rotation | Ignored |
| Custom-action encoder rotation | Ignored |
| Room selector movement | Ignored |

The first wake-eligible input is consumed; it must not dispatch an equipment command.

Wake uses `microcontroller.reset()` to restore normal CircuitPython initialization and Wi-Fi connectivity.

The CONFIG switch is transition-sensitive: movement in either direction is considered wake-eligible. Following reboot, its current position determines the operating mode.

The existing CONFIG/room-selector reboot handshake remains separate from ordinary sleep/wake behavior.

### Scheduler optimization

The normal application scheduler retains its existing responsiveness.

During software sleep, the main-loop delay increases from 1 ms to 25 ms.

This reduces scheduler activity without altering normal awake-mode timing.

Physical controls remain polled during sleep. Short presses, including the volume encoder's MUTE pushbutton, were successfully tested.

### Power-management experiments and design decisions

Several experiments informed the Chapter 9 software-sleep design.

#### Wi-Fi shutdown and recovery

Disabling the Wi-Fi radio using `wifi.radio.enabled = False`
provided a way to reduce power consumption while sleeping.

However, experiments with turning the radio off and back on
did not consistently restore stable network operation.

Wi-Fi reconnection also required approximately four seconds,
making this an unattractive recovery mechanism for a physical
remote control.

The chosen solution is to disable Wi-Fi when entering sleep
and perform a full `microcontroller.reset()` on wake.

This sacrifices a few seconds of wake-up time in exchange for
a predictable initialization path through the existing startup
logic. The triggering wake input is consumed rather than sent
to the controlled equipment.

#### CircuitPython Wi-Fi power management

Experiments with `wifi.radio.power_management` did not produce
the expected reduction in current consumption.

Observed Wi-Fi behavior instead appeared less favorable, with
the radio seemingly operating hotter rather than saving power.

These were experimental observations, not a quantified thermal
study or proof of a CircuitPython defect.

The final implementation does not rely on this API.

#### Hardware sleep and future CircuitPython versions

CircuitPython 10.3.1 on the Raspberry Pi Pico 2 W does not
provide the `alarm` module needed for the planned hardware
sleep/wake implementation.

RP2350 alarm support has appeared in CircuitPython 11.x alpha,
making a future stable release worth investigating.

Hardware sleep could potentially reduce consumption beyond
the current software-sleep implementation, which continues
running the CPU and polling physical inputs.

Actual sleep current, supported wake sources, wake latency,
and network recovery will all require testing on the eventual
stable CircuitPython release.

The current software-sleep implementation remains the
functional baseline until a better approach is demonstrated.

#### Awake current observations

Additional measurements showed that normal idle RUN current
often settles around 33–35 mA, although approximately 38 mA
was also observed.

Control actions can briefly increase current into the
50 mA range before it settles again.

The approximately 24 mA software-sleep measurement therefore
represents a reduction of roughly 27–37% compared with the
observed 33–38 mA awake range.

All measurements were taken at the Pico's USB input, not at
the battery cells. DFRobot converter losses, indicator LEDs,
and other module consumption are not included.

### Electrical measurements

Measurements were taken using an inline Color TFT USB tester at approximately 5 V.

| Operating condition | Approximate current |
|---|---:|
| Normal RUN, awake | 38 mA |
| Software sleep, original scheduler | 25 mA |
| Software sleep, 25 ms scheduler delay | 24 mA |
| Software sleep, OLED and memory polling suspended | 24 mA |

The final measured reduction was approximately **14 mA, or 37%**, relative to the observed awake baseline.

The 1 mA difference between the initial and optimized sleep readings is small enough that repeated measurements would be needed to establish its significance.

These are USB-side measurements. They do not include the DFRobot boost converter's losses or its own indicator and control circuitry when powered separately.

### Battery-powered verification

The DFRobot DFR0969 module, using two 18650 cells, successfully powered Clonker independently of the laptop.

Tests confirmed:

- Entry into software sleep while battery-powered.
- Continued power availability after the inactivity timeout.
- Successful wake using the HOME pushbutton.
- Reboot and OLED READY feedback.
- Successful recognition of a subsequent HOME press.

The DFRobot module was operated in HOLD mode.

Four illuminated LEDs remained visible during battery operation. The module's double-click power-button behavior was also investigated; this controls board output power rather than providing a documented LED-only shutdown feature.

### Overnight endurance test

An overnight battery-powered software-sleep endurance test began
on November 13, 2026.

Test configuration:

- Two rechargeable 18650 cells.
- DFRobot DFR0969 module in HOLD mode.
- No external charging or laptop power.
- No inline USB power meter.
- 60-second inactivity timeout (development setting).
- 25 ms software-sleep scheduler delay.
- Real Wi-Fi and OLED shutdown.
- Wake by physical pushbutton.

**Result: PASSED — November 14, 2026.**

After approximately 12 hours on battery power, the DFRobot
indicated three solid battery LEDs out of four.

A physical pushbutton successfully woke Clonker, triggering
the expected microcontroller reboot. The OLED subsequently
displayed `CLONKER READY!`.

One battery cell measured approximately 3.814 V after the test.

This established that the software-sleep implementation could
remain battery-powered and wake-responsive overnight.

The test was deliberately ended so the cells could be recharged
and enclosure work could continue.

It was not a full-discharge endurance test. The battery LEDs
are approximate indicators, not calibrated runtime measurements.

A longer, fully charged battery-runtime test remains future work.

### Practical sleep settings and secret override

Following the initial power-management experiments, the default
inactivity timeout was increased from 60 seconds to 600 seconds
(10 minutes).

The developer setting in
`firmware/clonker/system/sleep_manager.py` remains:

`SLEEP_ENABLED = True`

Changing this flag to `False` disables automatic sleep at startup.

A runtime sleep toggle was also implemented using the existing
physical room selector.

With the physical CONFIG switch enabled, the sequence:

`1 -> 2 -> 1 -> 2 -> 1 -> 2`

completed within 10 seconds toggles sleep availability.

The OLED confirms the resulting state with:

- `SLEEP OFF`
- `SLEEP ON`

Both toggle directions were successfully tested on the assembled
Clonker on November 14, 2026.

The override is volatile: rebooting restores the developer's
configured startup default.

Re-enabling sleep resets the inactivity timer, providing a fresh
10-minute interval.

The existing secret reboot handshake remains separate:

`2 -> 3 -> 2 -> 3 -> 2 -> 3`

Both handshakes require the physical CONFIG switch.

The sleep override is useful when Clonker is being operated
continuously, particularly while connected to external charging
power, without repeatedly entering software sleep.

### DFRobot charging and power-transition experiments

The DFRobot DFR0969 battery module was evaluated with two
rechargeable 18650 cells and an inline Color TFT USB tester,
informally nicknamed "SparkFun."

The module was tested both while powering Clonker and separately
with only the USB tester connected to its USB-A output.

#### Battery to external charging power

Connecting the USB-C charging input while Clonker was operating
on battery power did not interrupt normal operation.

Clonker remained awake and responsive.

This established a successful battery-to-charger transition
under the tested conditions.

#### External charging power to battery

Disconnecting the USB-C charging cable while Clonker was
operating caused the Pico to restart.

The normal startup sequence subsequently completed, taking
approximately 11 seconds.

To isolate the cause, Clonker was disconnected and the USB
tester was attached directly to the DFRobot's USB-A output.

Removing external charging power caused the USB tester itself
to reboot.

The behavior was reproduced after the battery module indicated
four solid charge LEDs.

The experiment was then repeated in NORMAL mode rather than
HOLD mode, with the same result.

| Mode | Charger connected | Battery-only output | Charger removal |
|---|---:|---:|---|
| HOLD | 5.040 V | 5.129 V | USB tester rebooted |
| NORMAL | 4.999 V | 5.121 V | USB tester rebooted |

These are representative steady-state readings taken with no
external load beyond the USB tester.

In NORMAL mode, another charger-connected reading of 5.050 V
was observed before the charging indicator settled.

The four battery indicator LEDs remained solid after the
charger was disconnected in the fully charged tests.

**Conclusion:** Under the tested conditions, the DFRobot
supports an uninterrupted battery-to-charger transition,
but removing charging power produces an interruption or
sufficiently deep voltage dip to restart the connected device.

This behavior occurs in both HOLD and NORMAL modes and does
not originate in Clonker's application software.

The exact transient voltage and interruption duration have
not been measured with an oscilloscope.

HOLD remains the intended operating mode because it has
already supported the low-current software-sleep experiments.

The brief reboot on charger removal is considered acceptable
for the current design.

#### Charging-input observations

Charging-input measurements were also made with the USB
tester placed between the external 5 V supply and the
DFRobot's USB-C charging input.

Observed examples included:

- Approximately 4.780 V at 1.221 A using a 5 V / 1 A adapter,
  exceeding that adapter's rated output current.
- Approximately 4.864 V at 1.624 A using a power-strip USB port.
- Approximately 4.895 V at 1.824 A during another charging
  observation.

These are charging-input measurements, not direct battery-cell
charging currents.

A suitably rated, reputable 5 V supply is preferred for
continued charging tests.

The USB-C PD charger compatibility experiment was inconclusive:
one USB-C charger did not power the inline tester through the
tested cable arrangement.

### Enclosure and charging integration

A panel-mounted USB-C charging port was fitted to the side
of Clonker's enclosure.

The DFRobot battery module and two 18650 cells remain part
of the planned internal power installation.

Final internal mounting, wiring, cable strain relief, and
thermal verification remain to be completed.

### Remaining work

- Verify CONFIG-switch wake during real battery-powered sleep.
- Conduct a longer fully charged battery-runtime test.
- Complete safe internal mounting of the DFRobot module and cells.
- Verify charging and power transitions after final assembly.
- Update architectural, operating-mode, and hardware documentation.
- Revisit hardware light/deep sleep when suitable stable
  CircuitPython support becomes available.

**Chapter 9 software-sleep milestone: FUNCTIONAL TESTS PASSED.**

Overnight battery-powered sleep and wake have been demonstrated.
The manual sleep override works in both directions, and the
DFRobot's asymmetric charging-power behavior has been isolated.

The Monster can now decide when bedtime is appropriate.

*Less awake. More Zzzz. Still CLONK.*

---

## Chapter 10 — The Monster Goes Heavyweight
### November 14–15, 2026 — Installed battery endurance and charging

The fully assembled Clonker completed an extended battery-only
endurance test using the internally installed DFRobot DFR0969
module and two 18650 cells.

The test began November 14 at approximately 1:00 PM with all
four battery indicator LEDs solid. The Clonker operated in
RUN mode with software sleep enabled and its normal 10-minute
inactivity timeout.

Observed checkpoints:

- **November 14, 1:47 PM:** Four solid LEDs; no noticeable
  enclosure warmth; sleep behavior confirmed by inactive
  rotary encoders.
- **November 14, 6:00 PM:** Four solid LEDs; HOME button
  successfully woke the Clonker, displaying `READY!`.
  No noticeable warmth.
- **November 14, 8:40 PM:** Four solid LEDs; MUTE button
  successfully woke the Clonker in approximately 11 seconds.
  No noticeable warmth.
- **November 15, 8:26 AM:** Two solid LEDs; physical-button
  wake successful.

**Battery-only endurance demonstrated: approximately 19 hours
26 minutes**, predominantly in software sleep. This was not
a full-discharge runtime test.

External USB charging was then connected while the Clonker
was running. The Pico remained operational without rebooting,
and the DFRobot began indicating charging.

By approximately 10:00 AM, all four battery LEDs were
illuminated, with LED 1 still slowly blinking. Full-charge
termination had not yet been confirmed.

No noticeable enclosure warmth was detected during the
reported battery-operation or charging checks. These were
external touch observations, not instrumented internal
temperature measurements.

The previously identified charger-removal reboot remains
an accepted characteristic of the current DFRobot installation.

**Result:** Extended installed-system battery operation,
software sleep/wake, and the battery-to-charger transition
passed their observed functional checks. Full-discharge
runtime and complete recharge duration remain unmeasured.

### November 15, 2026 — Operation Catch the Gremlin

The Monster developed an unsettling personality trait.

After extended use of the Denon's volume encoder, ordinary
physical buttons could mysteriously stop responding. Navigation,
Home, Back, and even OLED feedback could disappear, while other
controls continued working.

It looked suspiciously like a physical-control or scheduler
problem.

Naturally, we went hunting.

#### Building the trap

Chapter 10 introduced a flight recorder: a small in-memory
history of recent activity that could be written to the
filesystem through a secret physical reboot handshake.

No continuous flash writes. No elaborate new diagnostics
framework. Just enough evidence to investigate a misbehaving
Monster after the fact.

The recorder helped establish the diagnostic approach, but
the decisive breakthrough came from targeted memory testing.

#### Following the disappearing memory

During aggressive Denon volume activity, free memory could
collapse from hundreds of kilobytes to approximately 25 KB.

Garbage collection didn't explain the disappearance.

A standalone test reproduced the problem using only the
Denon TCP connection and repeated volume commands.

Then came the revealing experiment: closing the socket
immediately restored the missing memory.

The investigation shifted away from buttons and toward the
persistent network connection.

#### The Denon was talking back

The Denon receiver sends status information over the same
TCP connection used for volume commands.

We were sending commands, but not consistently reading
the replies.

Those unread messages accumulated in the socket's receive
buffers, consuming memory until the application became
unreliable.

A second standalone test explicitly drained incoming data.
Across three cycles, it consumed 2,569 bytes in 354 reads
without reproducing the progressive memory collapse.

Mr. Gremlin had finally shown his face.

#### A surprisingly small correction

The production Denon adapter gained a bounded, nonblocking
receive-drain function, `poll_rx()`.

Rather than inventing another scheduler, the correction
reused the existing `device_adapters.poll()` maintenance
hook alongside Roku's held-button management.

This also revealed an important timing detail: draining
immediately after sending wasn't sufficient, because the
receiver's responses could arrive later.

Regular polling solved that problem while preserving the
fast persistent TCP connection.

#### Back to the Den

Aggressive full-application testing showed stable memory,
responsive physical controls, and Denon command execution
remaining around 2–3 milliseconds.

The Clonker returned to battery-powered operation in the
Den, where initial real-world testing showed no noticeable
performance problems with aggressive volume changes,
navigation, or Select.

The correction remains subject to longer-term observation,
but the initial results are encouraging.

Two useful regression tests now live in `firmware/tests/`:

- `test_denon_memory.py`
- `test_denon_memory_drain.py`

The flight recorder remains available should another
gremlin appear.

For measurements, implementation details, and evidence
limits, see
[Network Firmware — Chapter 10](FIRMWARE_NETWORK.md#november-1415--chapter-10-operation-catch-the-gremlin).

**Chapter 10 lesson:** When a microcontroller seems to be
losing its mind, make sure the equipment isn't filling
its ears with unread TCP messages.

*The Monster learned to listen. Mr. Gremlin lost his lease.*

**Less sleek. More CLONK.**

### November 15–16, 2026 — The CONFIG Gremlin Strikes Back

Just when the Denon memory gremlin appeared defeated,
another intermittent problem emerged in CONFIG mode.

During Safari configuration saves and page reloads,
the Clonker occasionally became unresponsive for
approximately 10 seconds. The management web server,
physical controls, and OLED feedback could all stall.

The flight recorder and targeted HTTP diagnostics
identified a blocking socket-send operation in
`firmware/clonker/net/web.py`.

Despite the accepted client socket being configured
with `settimeout(0)`, individual `_client.send(chunk)`
calls repeatedly took approximately 10,005 milliseconds.

The stall affected both large GET responses and a
small POST success response. Importantly, configuration
persistence could succeed even when the browser
subsequently reported a failure.

A standalone reproducer and several targeted experiments
failed to reproduce or eliminate the production stall.
Battery versus USB power was not established as the
cause.

The investigation also produced a useful improvement:
successful saves of changed configurations now display
`CONFIG` / `SAVED!` on the OLED, independently of the
browser response.

**Status:** The HTTP stall remains unresolved. Later
configuration saves succeeded, but that does not
establish a fix.

For the technical evidence, experiments, and current
investigation starting point, see
[Network Firmware — CONFIG HTTP Stall](FIRMWARE_NETWORK.md#november-1516--config-http-the-10-second-socket-send-stall).

**Chapter 10 lesson:** A browser error doesn't
necessarily mean a failed save, and a nonblocking
socket setting doesn't guarantee every operation
will return promptly.

*One gremlin evicted. Another still has a key.*

**Less sleek. More CLONK.**

### November 21–22, 2026 — Recipes and the Returning Gremlin

Chapter 11 introduced a GitHub-hosted Configuration Recipe Library. Its first example contains the maintainer's complete Roku/Denon configuration. The embedded editor gained recipe browsing and local JSON import, with explicit review and save rather than automatic installation.

The intermittent CONFIG HTTP stall subsequently reappeared during battery-only operation. Flight Recorder evidence showed repeated approximately ten-second socket-send stalls while transmitting configuration GET responses after a successful save.

A browser-side configuration GET watchdog and bounded retry mechanism were implemented. A forced 100 ms timeout verified failure handling; the production setting was restored to 6 seconds. The watchdog improves browser failure reporting but does not resolve the underlying socket stall.

The issue remains open, with CircuitPython 10.3.1 socket behavior a leading hypothesis rather than a confirmed root cause. Further investigation is deferred pending a suitable stable CircuitPython update.

### November 17, 2026 — The Monster Refuses to Sleep

The fully assembled Clonker completed its first extended
awake-mode battery endurance test.

From approximately 7:40 PM on November 15 to 1:00 AM
on November 17, it operated continuously on its two
installed 18650 batteries, with software sleep disabled.

**Demonstrated runtime: 29 hours and 20 minutes.**

The DFRobot battery indicator declined from four solid
LEDs to one during the test. The Clonker remained
responsive, with only slight enclosure warmth reported.
Connecting external charging power did not interrupt
operation.

The test ended voluntarily, before battery exhaustion.
Maximum runtime remains unknown.

For the complete checkpoints and engineering caveats,
see [Hardware Design — Chapter 10](HARDWARE_DESIGN.md#chapter-10--awake-endurance-and-dfrobot-low-load-behavior).

*Apparently, the Monster doesn't believe in bedtime.*

**Less sleek. More CLONK.**

### November 18, 2026 — The Monster Learns to Sprint

Rapid physical navigation exposed an important distinction
between correct command execution and responsive remote-control
behavior.

The initial Roku implementation opened a fresh TCP connection
for each ordinary HTTP command. This worked reliably, but
repeated navigation taps incurred unnecessary connection overhead.

#### The experiments

Standalone Roku ECP tests demonstrated that multiple HTTP/1.1
requests could share one TCP connection.

Additional tests explored connection survival after idle periods:

- Short idle intervals, including 0.1 and 0.5 seconds, succeeded.
- Three-second reuse sometimes succeeded.
- Four- and five-second idle intervals produced connection failures.

The tests established that short-term reuse was practical, but
that longer-lived connections could become stale.

A conservative one-second reuse window was selected.

#### Implementation

The Roku adapter gained persistent HTTP support using a
monotonic timestamp, endpoint matching, and explicit connection
cleanup.

Ordinary Roku commands can reuse the connection when eligible.

The physical navigation coordinator also distinguishes quick
taps from sustained presses using a 250 ms threshold.

The existing Dumb Queue™, generic HTTP transport, Denon TCP
adapter, and Roku held-button semantics remain separate.

#### Hardware verification

Live testing on the Sunroom Roku demonstrated:

- First requests around 135–146 ms.
- Reused requests generally around 34–43 ms.
- Repeated HTTP 200 responses during rapid navigation.
- Successful sustained keydown/keyup behavior.
- Responsive physical controls without an action-queue redesign.

The user reported that rapid navigation now felt like the
original Roku remote.

**Status: PASS — persistent Roku HTTP and tap/hold regression
verified on real hardware.**

#### Engineering lesson

Sometimes the fastest queue optimization is not changing
the queue at all.

*The Monster still CLONKs. It just gets there faster.*

**Less sleek. More CLONK.**

### November 24, 2026 — The Monster Speaks webOS

Chapter 11 expanded device protocol experimentation to
LG webOS televisions using native WebSocket connections
from CircuitPython.

Standalone laboratory tests successfully demonstrated:

- TV pairing and reusable client-key registration.
- SSAP commands for audio control and application launching.
- Navigation through a separate pointer input WebSocket.
- Persistent connection reuse with inactivity-based cleanup.
- Cooperative, nonblocking receive processing.
- Multiple outstanding SSAP requests with response correlation.

The experimental knowledge was consolidated into a standalone
draft device adapter:

`firmware/clonker/devices/lg_webos.py`

The draft includes transport lifecycle management, command
handling, pairing helpers, temporary development credentials,
and diagnostics. It remains intentionally disconnected from
production device routing.

Detailed experiments and protocol examples are retained in
the `firmware/tests/test_lg_webos_*.py` laboratory scripts.

**Status:** Initial protocol feasibility established on real
hardware. Combined adapter testing and production integration
remain pending.

The experiments also motivated a broader configuration
redesign based on explicitly typed devices rather than
command-pattern-based adapter selection. This will be
undertaken before integrating LG webOS into the running
application.

*The Monster is learning another language.*

**Less sleek. More CLONK.**

### Chapter 12 — The Monster Gets Organized

**November 24, 2026**

The LG webOS experiments exposed an architectural limitation
in the existing configuration model.

Device identity was largely inferred from configured HTTP
command patterns. That approach had served the Clonker well,
but authenticated devices and additional command protocols
deserved a more explicit foundation.

Rather than force LG webOS into the existing configuration
model, Chapter 12 reorganized the model first.

The objective was not to reinvent the Clonker.

It was to prepare the Monster for additional equipment
without sacrificing the simplicity, responsiveness, and
reliability of its existing controls.

#### Clonker Config v5

The configuration redesign introduced:

- Explicitly typed device records.
- A centralized device-type registry.
- Protocol-aware command objects.
- Independent ON and OFF command definitions.
- Stable room, device, and Custom Action identifiers.
- Device-specific configuration attributes.
- Configuration support for future authenticated protocols.

The familiar TV, AVR, and Streaming labels were retained
as organizational roles rather than device-type restrictions.

A television can control volume. A streaming device can
control equipment power. The configuration determines
the destination, not the physical control or its label.

The active configuration engine became:

`firmware/clonker/device_config.py`

Schema versioning remains explicit in the configuration,
but active Python module filenames no longer require
version-number suffixes.

The new device registry and adapter coordinator reside in:

- `firmware/clonker/devices/device_types.py`
- `firmware/clonker/devices/device_adapters.py`

The registry describes device capabilities without importing
operational protocol implementations or establishing network
connections.

Detailed design decisions are retained in
[Configuration Redesign](CONFIGURATION_REDESIGN.md).

*Apparently, even Monsters benefit from a little organization.*

---

### Chapter 12 — One Monster. Still One Dumb Queue™

The configuration redesign was integrated incrementally.

Existing Roku, Denon, and generic HTTP behavior was preserved
while the dispatcher and physical coordinator transitioned
to typed devices and protocol-aware commands.

No second execution queue was introduced.

#### Configuration activation

A changed configuration save now coordinates:

- Preparation of replacement adapter selections.
- Verified configuration persistence.
- Retirement of existing adapter sessions.
- Publication of the new validated configuration.
- Invalidation of obsolete physical hold gestures.
- Cancellation of pending actions.
- Reset of volatile toggle histories.

An unchanged save preserves existing operational state.

Physical hold events retain the validated device and command
associated with their original press.

Changing rooms while holding a button must not redirect
its eventual release.

#### Focused automated verification

Six standalone regression suites were developed and
executed on the Pico during implementation.

| Test | Result |
|---|---:|
| `test_config_validation.py` | 49/49 |
| `test_config_persistence.py` | 56/56 |
| `test_typed_adapters.py` | 56/56 |
| `test_config_activation.py` | 54/54 |
| `test_typed_queue.py` | 92/92 |
| `test_typed_physical.py` | 129/129 |
| **Total** | **436/436** |

These results describe the initial implementation-stage
tests, not a complete rerun following every subsequent
optimization.

All six tests are retained in `firmware/tests/`.

#### Live equipment regression

The new configuration and adapter architecture was
subsequently exercised on the actual Den and Sunroom
equipment.

All five operational execution paths were demonstrated:

- Generic HTTP.
- Denon persistent TCP volume.
- Roku persistent button taps.
- Roku explicit physical-button holds.
- Roku encoder-driven volume holds.

Representative execution measurements included:

| Operation | Observed duration |
|---|---:|
| Generic HTTP Roku power | 144.2 ms |
| Roku navigation, new connection | 140.8 ms |
| Roku navigation, reused connection | 38–39 ms |
| Roku hold start | 12.5 ms |
| Roku volume hold extension | 0.7–0.8 ms |
| Denon volume, initial connection | 103.8 ms |
| Denon volume, reused connection | 2.7 ms |

Room selection, independent mute histories, and Custom
Actions were also exercised successfully.

The Sunroom Movie Custom Action continued to execute
its Roku command, cooperative three-second wait, and
Denon Quick Select command.

No corrective changes to the established outbound
transport timing policies were required.

**Status: PASS — typed configuration and operational
adapter regression verified within the tested scope.**

#### Engineering lesson

An architectural redesign does not necessarily require
reinventing the mechanisms that already work.

**One Monster. One Dumb Queue™.**

---

### Chapter 12 — The Monster Gets a Makeover

The embedded configuration editor received a substantial
redesign to support Config v5.

The editor now obtains device-type metadata directly
from the firmware registry.

It no longer independently defines the supported device
architecture.

#### Editor improvements

- Registry-driven device-type selectors.
- Compact device configuration rows.
- Conditional device-specific attributes.
- Protocol-aware command editors.
- Independent ON and OFF command editing.
- Automatically generated, read-only Custom Action IDs.
- Ordered Custom Action steps with configurable delays.
- Room creation and removal without renumbering.
- Configuration recipe browsing and JSON import.
- Revision-protected persistent saves.

Changing a device type does not silently rewrite existing
commands.

Incompatible mappings remain visible and require deliberate
correction before saving.

#### Preparing for LG webOS

LG webOS can now be configured using:

- A typed device record.
- An endpoint.
- An editable client key.
- SSAP command URIs.
- Optional JSON payloads.
- Pointer button commands.

A conditional pairing button is present but disabled.

Apple TV and Amazon Fire TV appear as unavailable future
device types.

The experimental LG adapter remains intentionally
disconnected from operational dispatch.

Configuration support is not a claim of runtime support.

#### Recipe import

The editor can load a Config v5 JSON recipe into its
editable configuration model.

Import does not immediately persist the configuration.

The user can inspect and modify the imported recipe before
explicitly saving it.

Obsolete Config v4 recipes are rejected rather than
silently migrated.

Published recipes must exclude private authentication
credentials.

A placeholder such as:

`PASTE_OR_PAIR_CLIENT_KEY_HERE`

can preserve the intended configuration structure without
publishing a real LG client key.

The hosted recipe library requires corresponding Config v5
updates.

#### Verification

Browser testing demonstrated device-type selection,
protocol-aware editing, independent toggle definitions,
Custom Action identity preservation, step reordering,
room removal and recreation, minimum room enforcement,
obsolete recipe rejection, and valid Config v5 import.

Persistent browser saves were subsequently exercised
during the configuration memory investigation.

**Status: PASS — Config v5 editor behavior verified
within the tested scope.**

*The Monster is becoming suspiciously civilized.*

---

### Chapter 12 — The Monster Cleans Up After Itself

Repeated configuration saves exposed another important
memory-management problem.

The earlier Chapter 8 investigation had demonstrated
that repeatedly validating trusted configuration could
severely degrade physical-control responsiveness.

Chapter 12 encountered a related problem in the
configuration persistence pipeline.

#### The symptom

After several successful configuration saves, another
save failed during allocation-intensive processing.

The failure occurred before the existing primary
configuration had been loaded for comparison.

The previous successfully persisted configuration
remained intact.

Temporary memory diagnostics were added to identify
allocation pressure at individual save boundaries.

#### The findings

One subsequent save entered the pipeline with only
32160 bytes of free heap.

Explicit garbage collection increased available heap
to 243808 bytes.

A second collection, following incoming configuration
validation and serialization, reclaimed another
39456 bytes.

The observations demonstrated substantial reclaimable
temporary allocation.

They did not establish a persistent memory leak in
CircuitPython or its JSON library.

#### The solution

The save pipeline was reorganized to avoid redundant
reconstruction of already validated configuration.

The revised implementation:

- Validates the proposed configuration once.
- Serializes the validated configuration directly.
- Loads and validates the existing primary for comparison.
- Compares validated objects for consistency and changes.
- Prepares replacement adapter selections.
- Preserves verified temporary-file persistence.
- Preserves backup rotation.
- Verifies installed bytes using bounded comparisons.
- Activates the replacement configuration.

Two intentional garbage collection boundaries remain:

1. At save entry.
2. After incoming validation and serialization, before
   loading the existing primary.

Verification of already validated serialized bytes no
longer requires another complete JSON reconstruction.

The temporary and installed files are compared using
bounded 512-byte reads.

#### Repeated-save endurance

Twenty consecutive changed browser saves succeeded
without rebooting.

The test used successive Room 3 names, beginning with
Save Test 8 and ending with Save Test 27.

Selected free-heap observations:

| Checkpoint | Save 8 | Save 13 | Save 20 | Save 27 |
|---|---:|---:|---:|---:|
| After first GC | 243808 | 235072 | 236400 | 236416 |
| After second GC | 230016 | 221280 | 222608 | 222624 |
| After activation | 142048 | 133376 | 134752 | 134784 |

After the initial variation, equivalent memory checkpoints
remained comparatively stable.

The experiment did not exhibit progressive heap depletion
across the sampled saves.

#### Production cleanup

Temporary `SAVE MEM` instrumentation was removed.

Both explicit garbage collection boundaries were retained,
along with useful `CONFIG PERF` timing.

Three additional changed saves were successfully completed
after deploying the cleaned-up implementation.

| Save | Configuration processing |
|---|---:|
| Save Test 30 | 1321.6 ms |
| Save Test 31 | 1294.7 ms |
| Save Test 32 | 1435.2 ms |

All three saves completed without allocation failures
or slow socket sends.

Subsequent configuration GET requests completed in
approximately 400 ms.

#### Engineering lesson

The Chapter 8 and Chapter 12 investigations established
a recurring architectural principle:

**Validate at trust boundaries, not repeatedly throughout
the application.**

Already validated data should not be reconstructed merely
to inspect, serialize, compare, or verify it.

Explicit garbage collection can be appropriate at
allocation-intensive administrative boundaries.

It should not be introduced indiscriminately into
latency-sensitive physical-control paths.

**Status: PASS — repeated-save allocation behavior
substantially improved under the tested conditions.**

Exhaustive interrupted-write testing and rerunning the
earlier persistence suites against the final optimized
implementation remain separate verification tasks.

*Even a Monster needs to take out the garbage.*

---

### Chapter 12 — The Ten-Second Gremlin

The intermittent management HTTP socket-send problem
survived the configuration redesign and memory improvements.

This problem is distinguishable from the configuration
allocation failures described above.

#### The recurring signature

Individual socket sends occasionally required approximately
ten seconds to return despite intended nonblocking operation.

The failure occurred during ordinary configuration GET
requests and static HTML delivery, as well as during
configuration saves.

Both Safari and Chrome exhibited the problem.

Typical individual send durations were remarkably
consistent, around 10004–10005 ms.

Small clock responses sometimes continued working while
larger responses failed.

Stopping and restarting the management listener did not
reliably clear the condition.

#### The standalone pacing laboratory

A new standalone experiment was developed:

`firmware/tests/socket_send_pacing.py`

The laboratory provides a separate HTTP listener on
port 9091 and permits adjustment of response size,
send chunk size, send pacing, connection cooldown,
and repeated request count.

The experiment does not use the production configuration
editor or perform configuration flash writes.

| Response body | Chunk | Delay | Result |
|---|---:|---:|---:|
| 8700 bytes | 128 | 0 ms | 20/20 |
| 37500 bytes | 128 | 0 ms | 20/20 |
| 37500 bytes | 128 | 5 ms | 20/20 |
| 37500 bytes, two browsers | 128 | 0 ms | 40/40 |
| **Total** | | | **100/100** |

One response encountered 384 EAGAIN events and still
completed successfully in approximately 882 ms.

No ten-second send stall was reproduced.

The experiment demonstrated that response size and
concurrent browser demand alone were insufficient
to reproduce the production failure.

It did not establish equivalence between the laboratory
and production networking environments.

#### Production chunk-size adjustment

Management send chunks were increased from 128 to
512 bytes.

This reduced the number of socket calls required for
ordinary page delivery.

The intermittent stall nevertheless returned.

The outbound equipment transport settings were left
unchanged.

#### Save Test 28

Following twenty successful changed saves and additional
normal physical operation, another management HTTP
failure occurred.

The configuration processing log established that
Save Test 28 had successfully completed validation,
persistence, installed-file verification, and activation.

The subsequent HTTP acknowledgment consisted of only
188 bytes.

Its socket send took approximately 10004 ms.

The browser could not reliably determine the save outcome.

Subsequent HTML and configuration GET requests also
experienced ten-second stalls.

This established two important facts:

- A large response is not necessary to trigger the stall.
- Successful configuration persistence does not guarantee
  successful delivery of its HTTP acknowledgment.

The configuration memory improvements remained effective
during this incident.

#### The Monster keeps CLONKing

The browser tabs were closed and the physical controls
were exercised without rebooting the Clonker.

Successful operations included:

- Generic HTTP Roku Home.
- Persistent Roku navigation.
- Roku volume holds.
- Denon TCP volume.
- The Sunroom Movie Custom Action.

Outbound operation remained responsive between failed
management requests.

Physical responsiveness during an individual blocking
socket call was not established.

#### Unexpected recovery

Management HTTP subsequently recovered without rebooting
or explicitly restarting the listener.

Successful configuration GET requests completed in
approximately 406–420 ms.

The recovered configuration confirmed that Save Test 28
had persisted.

Save Test 29 subsequently succeeded.

The exact recovery mechanism was not isolated.

Elapsed time, browser disconnection, outbound socket
activity, and underlying connection-state expiration
remain possible contributors.

None has been established as the cause.

#### Engineering conclusion

The management socket stall remains an open investigation.

The available evidence does not conclusively establish
a CircuitPython, CYW43, or lwIP defect.

The successful configuration memory improvements
should remain intact.

Working outbound transport policies should remain intact.

The standalone pacing laboratory and production
connection diagnostics should be preserved.

Future investigations should isolate one meaningful
variable at a time.

An uncertain configuration POST must not be automatically
replayed. Reload the active configuration and revision
when management communication becomes available.

Detailed measurements and a proposed next-recurrence
procedure are retained in
[Firmware, Network & Clock](FIRMWARE_NETWORK.md).

**Status: OPEN — intermittent management socket-send
stall remains unresolved.**

*The Monster has apparently acquired a Gremlin.*

---

### Chapter 12 — Engineering Summary

Chapter 12 established the Config v5 operational baseline
without replacing the Clonker's fundamental execution model.

| Workstream | Result |
|---|---|
| Typed configuration | Implemented |
| Device registry | Implemented |
| Protocol-aware commands | Implemented |
| Adapter coordinator | Integrated |
| Configuration activation | Verified |
| Automated implementation tests | 436/436 |
| Live operational adapter paths | 5/5 exercised |
| Configuration editor | Verified |
| Repeated changed saves | 20 consecutive successes |
| Production cleanup regression | 3/3 changed saves |
| Management socket stall | Open |
| LG configuration support | Implemented |
| LG runtime integration | Deferred |
| LG pairing integration | Deferred |

The principal architectural and engineering lessons were:

- Explicit device identity is preferable to inferring
  identity from command syntax.
- New protocols should extend the existing execution
  architecture rather than create parallel command queues.
- Configuration activation must invalidate obsolete
  routing and physical gesture state.
- Validation belongs at trust boundaries.
- Temporary allocation pressure is not proof of a leak.
- Persistence and acknowledgment are separate events.
- Management networking and outbound equipment networking
  deserve independent transport policies.
- An unresolved failure must not be declared fixed merely
  because it has temporarily recovered.

### Chapter 12 — Final Browser and Recipe Regression

The Test Remote received a small configuration-aware
update before Chapter 12 closeout.

The previously hardcoded room selector now uses the
saved configuration returned by the existing
`GET /api/config` request.

- Room names reflect the saved configuration.
- Rooms appear in physical selector order.
- Missing rooms are omitted without renumbering.
- Custom Actions remain associated with their room.
- Execution controls remain disabled until configuration
  loading succeeds.
- Room switching is disabled during action submission.
- Selected Custom Actions survive fundamental and
  Custom Action submissions.

No additional API endpoints, HTTP requests, Python
modules, or execution paths were introduced.

Live Safari testing confirmed room population, room-specific
Custom Action lists, empty Custom Action handling,
fundamental command execution, Custom Action execution,
and selection retention.

Renamed or removed rooms and configuration-fetch failure
handling were reviewed in source but not separately
exercised in the live Test Remote.

#### Hosted recipe library

The GitHub-hosted recipe library was updated to Config v5.

The original Roku and Denon starter recipe was replaced
with a human-readable export of the working configuration,
preserving all three rooms, 42 fundamental actions,
seven Custom Actions, device endpoints, stable identifiers,
command definitions, and step delays.

The recipe catalog, website instructions, and recipe
documentation were updated accordingly.

Two automatic GitHub Pages deployments failed during
the final deployment step. A fresh manual workflow
execution against `main` succeeded.

No workflow changes were required. The original deployment
failure cause was not established.

End-to-end testing confirmed:

- Updated Config v5 website and catalog.
- Configuration JSON preview.
- Recipe JSON download.
- Import into the Clonker configuration editor.
- Correct room, device, and Custom Action population.

The recipe was imported for inspection without requiring
a configuration save.

The browser Test Remote and hosted recipe library are
verified against the Chapter 12 Config v5 baseline.

The LG webOS draft remains available for future integration.

Its configuration foundation is now in place.

The Monster is ready to learn another language without
forgetting how to speak the ones it already knows.

**Less sleek. More CLONK.**

---

## November 25, 2026

### Chapter 13 — The Monster Learns Another Language

Chapter 12 reorganized the Monster's configuration model
in anticipation of additional equipment protocols.

Chapter 13 put that architecture to work.

The objectives were to connect the experimental LG webOS
adapter to operational dispatch, preserve the existing
execution architecture, and verify the integration against
actual television hardware.

The Raspberry Pi Pico 2 W and CircuitPython 10.3.1
remained the development platform.

Clonker Config v5 remained the configuration schema.

No additional command execution queue was introduced.

### Chapter 13 — Teaching the Monster webOS

The existing LG laboratory experiments provided the
foundation for the production adapter.

These experiments had established authenticated WebSocket
registration, SSAP requests, pointer connections, pairing,
session reuse, and asynchronous response processing.

The production integration removed experimental command
tables and development credential fallbacks in favor of
configuration-owned device and command records.

The adapter was connected to:

- The device-type registry.
- The typed adapter coordinator.
- The shared action dispatcher.
- Cooperative scheduler maintenance.
- Configuration activation and session retirement.
- Flight Recorder diagnostics.

LG webOS became an operational device type.

The configuration editor enabled normal LG device
selection and manual client-key entry.

Integrated pairing remained deliberately deferred.

The existing standalone pairing procedure and separate
pairing and runtime manifests were retained.

#### Initial development equipment

The Sunroom LG G1 became the initial operational test
television.

An unsuccessful pairing attempt revealed that the
television's previously documented IP address had changed.

The correct endpoint was established as:

`192.168.50.20:3000`

Standalone pairing succeeded, and the resulting client
key was entered into the configuration editor.

The endpoint and credential survived a configuration
save and subsequent reboot.

Both development LG televisions received DHCP address
reservations.

No actual client keys were included in published recipes
or diagnostic documentation.

### Chapter 13 — Transmit and Continue

The LG integration required an explicit decision about
asynchronous command completion.

The chosen approach was deliberately simple:

**Transmit the command and continue.**

Successful transmission advances the shared dispatcher.

For SSAP requests, the adapter retains bounded response
metadata containing the information needed to associate
subsequent responses with transmitted requests.

This metadata is not another command execution queue.

The adapter's readiness checks prevent transmission when
pending capacity or session-transition requirements
make another command inappropriate.

Custom Action waits begin after successful transmission.

Applicable power and mute toggle histories also advance
at that boundary.

A later asynchronous failure:

- Retires the failed LG session.
- Reports the failure through the adapter coordinator.
- Invokes the dispatcher's asynchronous failure handler.
- Cancels remaining pending queue work.

Previously transmitted commands are not replayed.

Previously advanced toggle histories are not rolled back.

An asynchronous failure may be detected after additional
commands have already been transmitted.

This limitation was accepted rather than introducing
transactional equipment control or another execution
scheduler.

The existing Dumb Queue™ remained the single owner of
queued execution.

### Chapter 13 — The First Native LG CLONKs

The initial LG integration passed all six focused
regression suites on the physical Pico.

| Regression suite | Assertions passed |
|---|---:|
| Configuration validation | 49 |
| Configuration persistence | 56 |
| Typed adapters | 68 |
| Configuration activation | 54 |
| Typed queue | 121 |
| Typed physical controls | 129 |
| **Total** | **477** |

No assertion failures were reported.

Live Sunroom G1 testing then verified:

- Native SSAP volume up and down.
- Independent mute-on and mute-off payloads.
- Physical volume encoder push-to-mute.
- Pointer navigation and selection.
- Home and Back commands.
- Rapid successive pointer commands.
- Session retirement and reconnection.
- Ordered Custom Action execution.
- Configured waits between SSAP and pointer commands.

Representative observed command execution durations:

| Operation | Duration |
|---|---:|
| Initial SSAP volume command | 139.6 ms |
| Warm SSAP volume commands | 6.2–20.2 ms |
| Warm pointer navigation | 5.2–5.7 ms |
| Warm mute commands | 6.7–7.0 ms |
| Pointer reconnection after idle | 384.9 ms |

These are observed dispatcher execution durations,
not comprehensive equipment-response latency measurements.

Native LG pointer hold and release behavior was not
implemented.

#### Network failure and recovery

Disconnecting the television from the network produced
a bounded LG transmission failure.

The dispatcher reported the failure and cleared pending
work.

After network restoration, another Home command
successfully established a new session.

No Clonker reboot was required.

#### Asynchronous rejection experiment

A temporary Custom Action was configured with:

1. An intentionally invalid SSAP URI.
2. A three-second wait.
3. A valid pointer RIGHT command.

The invalid request was successfully transmitted.

The subsequent LG response produced an asynchronous
request failure before the scheduled pointer step.

The dispatcher reported one pending task discarded.

The pointer step did not execute.

A subsequent manually requested RIGHT command succeeded
without rebooting the Pico.

This established the live asynchronous rejection,
queue cancellation, and recovery path.

An actual SSAP response-timeout experiment remains
outstanding.

### Chapter 13 — The Flight Recorder Speaks LG

The LG transport registered a dedicated Flight Recorder
provider named `lg_transport`.

A diagnostic snapshot following approximately 25 minutes
of development testing recorded:

| Measurement | Observed value |
|---|---:|
| SSAP requests transmitted | 20 |
| SSAP requests acknowledged | 19 |
| SSAP requests abandoned | 1 |
| Pointer commands transmitted | 103 |
| Transport failures | 2 |
| Response timeouts | 0 |
| Pending SSAP responses | 0 |
| Control session opens | 20 |
| Pointer session opens | 15 |
| Control session reuses | 103 |
| Pointer session reuses | 88 |
| Idle session retirements | 19 |

The two transport failures were consistent with the
intentional network-disconnection and invalid-request
experiments.

Both LG connections were inactive at snapshot time.

No client key was exposed in the transport diagnostics.

Periodic heap measurements remained reasonably stable
during the observed operating interval.

Configuration processing and Flight Recorder generation
produced additional temporary allocation pressure.

The measurements did not establish a memory leak.

Longer LG transport and battery endurance testing
remained appropriate.

### Chapter 13 — Picture Cycle

With native LG pointer commands operational, attention
turned to a practical everyday Custom Action.

The original LG remote was used to investigate the
television's Quick Settings menu.

The resulting sequence was implemented entirely through
configuration:

| Step | Pointer command | Wait after command |
|---|---|---:|
| 1 | MENU | 500 ms |
| 2 | RIGHT | 250 ms |
| 3 | ENTER | 250 ms |
| 4 | RIGHT | 500 ms |
| 5 | MENU | 0 ms |

The sequence opens Quick Settings, selects the picture
mode control, advances the picture mode, and dismisses
the menu.

The configured waits total 1,500 milliseconds.

Repeated physical Custom Action encoder tests
successfully cycled the G1 picture mode.

Typical complete execution took approximately
1.6 seconds, with additional cold-session setup time
when required.

The sequence assumes the expected initial television
menu state.

It does not query the current picture mode or maintain
a separate menu-state model.

No additional firmware changes were necessary.

This was a particularly satisfying demonstration of
configuration-driven equipment automation.

### Chapter 13 — The Monster Wakes the Television

The LG pointer POWER command initially appeared capable
of both turning the television off and waking it.

Further testing revealed an important limitation.

The command worked during short standby intervals,
but eventually the television stopped accepting ordinary
webOS network connections.

The television's Quick Start+ and mobile wake settings
were enabled.

A standalone Wake-on-LAN experiment was developed in:

`firmware/tests/test_lg_webos_wake.py`

The Pico constructed a standard 102-byte magic packet
and transmitted it to the development LAN broadcast
address using UDP port 9.

The initial standalone transmission took approximately
0.7 milliseconds.

The television awakened after ordinary pointer
communication had already failed.

Additional testing established that Wake-on-LAN:

- Awakened the television during short standby.
- Awakened it after ordinary webOS connectivity ceased.
- Left an already powered-on television powered on.

The SSAP command:

`ssap://system/turnOff`

successfully turned the television off.

This provided distinct wake and shutdown commands
suitable for the existing independent Power Toggle
directions.

### Chapter 13 — A New Transport, Not a New Queue

Wake-on-LAN was implemented as a reusable command kind
rather than a special case inside the LG adapter.

Config v5 was extended without changing its version.

The command record contains:

- `kind`: `wake-on-lan`
- `mac`: destination MAC address
- `broadcast`: IPv4 broadcast destination
- `port`: UDP destination port

The command kind is available for Power Toggle directions
and Custom Action steps across operational device types.

It is not available for unrelated fundamental actions.

The UDP port is configurable, with port 9 as the
configuration editor's default.

The transport implementation resides in:

`firmware/clonker/net/wake_on_lan.py`

It constructs one magic packet, creates a temporary
UDP socket, transmits the packet, and closes the socket.

No persistent session, response tracking, automatic
retry, or equipment-state polling was introduced.

Wake-on-LAN does not require the selected device's
ordinary endpoint or authentication credential.

The typed adapter coordinator routes it by command kind.

Successful transmission advances the existing dispatcher
and applicable toggle history.

Transmission does not prove that the television or
other equipment actually awakened.

The configuration validator, editor, adapter coordinator,
dispatcher, and regression suites were extended to
support the new command kind.

Physical controls required no manufacturer-specific
changes.

### Chapter 13 — The Extended Standby Test

The Sunroom G1 Power Toggle was configured with:

- ON: Wake-on-LAN.
- OFF: SSAP `ssap://system/turnOff`.

Physical Power Toggle testing verified:

- Wake-on-LAN while the television was already on.
- SSAP shutdown.
- Wake-on-LAN after short standby.
- Another SSAP shutdown.
- Wake-on-LAN after extended standby.

During the extended standby test, an ordinary pointer
command failed after the television ceased accepting
webOS connections.

The subsequent physical Power Toggle successfully
awakened the television approximately 11 minutes and
18 seconds after shutdown.

Observed production Wake-on-LAN execution durations
were approximately 2.4–2.6 milliseconds.

The successful wake required no Clonker reboot.

A separate TV Wake Custom Action also demonstrated
Wake-on-LAN outside the fundamental Power Toggle.

The existing remembered toggle-direction model was
retained.

External equipment power changes can still cause the
remembered direction to differ from actual equipment
state.

### Chapter 13 — Regression Expansion

Following Wake-on-LAN integration, all six focused
regression suites were rerun on the physical Pico.

| Regression suite | Chapter 12 | LG integration | LG + WOL |
|---|---:|---:|---:|
| Configuration validation | 49 | 49 | 71 |
| Configuration persistence | 56 | 56 | 56 |
| Typed adapters | 56 | 68 | 85 |
| Configuration activation | 54 | 54 | 54 |
| Typed queue | 92 | 121 | 153 |
| Typed physical controls | 129 | 129 | 129 |
| **Total passed** | **436** | **477** | **548** |

All 548 assertions passed with zero failures.

The final total represented 112 additional assertions
over the Chapter 12 implementation-stage baseline.

Coverage included:

- LG device availability and adapter selection.
- Missing and placeholder client-key handling.
- Independent SSAP toggle payloads.
- LG readiness and queue ordering.
- Immediate and asynchronous failure cancellation.
- Recovery without automatic replay.
- Wake-on-LAN field validation.
- Endpoint-independent execution.
- Mixed Wake-on-LAN and SSAP power commands.
- Wake-on-LAN Custom Action ordering.
- Transport failure and subsequent recovery.

Final comment and equivalent editor-label cleanup
followed these successful regression runs.

The results do not constitute exhaustive protocol,
persistence, or long-duration reliability testing.

### Chapter 13 — The Windows Time Machine

While preparing a public LG configuration recipe,
a discrepancy appeared between the browser's active
configuration and the JSON file retrieved through
the Windows-mounted CIRCUITPY filesystem.

The retrieved file did not contain the latest
Wake-on-LAN configuration changes.

Browser inspection, save diagnostics, and OLED
Custom Action selection indicated that the newer
configuration was active.

A deliberate Custom Action rename was saved and
observed through the running application.

A subsequent cold reboot into SERVICE (USB) mode
and fresh filesystem mount exposed the expected
updated configuration file.

The observations strongly suggested a stale host
filesystem view.

The precise underlying cause was not established.

No firmware persistence change was made in response.

The incident also prompted a useful development
workflow improvement:

`GET /api/config`

can provide the active configuration directly from
the running Clonker.

The response includes additional management metadata
that must be removed when producing a reusable recipe:

- `filesystem_writable`
- `revision`
- `device_types`

The API represents active RAM configuration.

It is not independent verification of persisted bytes.

Private credentials and equipment MAC addresses must
be sanitized before publication.

### Chapter 13 — The Other LG

Attention briefly turned to the newer Den LG C6H.

The development endpoint was:

`192.168.50.52`

Standalone pairing attempts from the Pico failed
before WebSocket registration.

Windows TCP connectivity tests succeeded against
both ports 3000 and 3001.

A standalone Pico test was developed in:

`firmware/tests/test_lg_webos_tcp.py`

The Pico produced a different result:

| Television | TCP 3000 | TCP 3001 |
|---|---|---|
| Sunroom G1 | Success | Success |
| Den C6H | Failure | Success |

The C6H port 3000 failure was reproducible.

The test was extended to investigate secure
WebSocket connectivity on port 3001.

TLS socket wrapping succeeded on both televisions,
but connection establishment failed certificate
verification before WebSocket upgrade.

The experiments did not establish whether the
newer television requires secure WebSockets.

They also did not establish that the television
is incompatible with the Clonker.

The investigation was deliberately shelved.

Future experiments may examine certificate trust,
the differing TCP behavior, and secure WebSocket
registration.

No production transport changes were made for
the C6H investigation.

### Chapter 13 — Recipes for a More Multilingual Monster

The hosted configuration recipe library was updated
to reflect the operational integrations.

#### David's LG webOS Starter

A focused single-room Sunroom recipe demonstrates:

- Native LG SSAP volume and mute commands.
- Pointer navigation.
- Wake-on-LAN power ON.
- SSAP power OFF.
- Picture Cycle.
- TV Wake.

Unassigned media transport commands remain blank.

The recipe contains a placeholder client key and
synthetic MAC addresses.

It requires installation-specific values before
authenticated operation and Wake-on-LAN can work.

#### David's Roku + Denon + LG Setup

The existing everyday development recipe was updated
without replacing its established Roku and Denon
command mappings.

All three room records, 42 fundamental action
definitions, and seven original Custom Actions
were preserved.

The Sunroom Picture Cycle Custom Action was added.

Both LG television records were defined.

The Den C6H record has no assigned LG commands
while its connectivity investigation remains open.

The Sunroom configuration retains its established
Roku-centric equipment control behavior while
adding native LG picture-mode automation.

The recipe contains eight Custom Actions and two
active rooms, with the third room unconfigured.

The complete restored mixed-device configuration
was not separately certified through a full
end-to-end regression sequence during this chapter.

The recipe catalog and instructions were updated
to describe the new capabilities and credential
replacement requirements.

### Chapter 13 — The Gremlin Is Still in There

The intermittent management HTTP socket-send stall
from Chapter 12 remains unresolved.

Chapter 13 observations suggested that the stall
had occurred during configuration editor activity,
but had not yet been observed on the browser
Test Remote page.

A source comment was added near the affected
socket send call to preserve this observation.

Browser request patterns, JavaScript fetch behavior,
and CircuitPython socket handling remain possible
investigation areas.

None was established as the root cause.

The successful LG and Wake-on-LAN integrations
must not be confused with a resolution of this
independent management networking issue.

### Chapter 13 — Engineering Summary

Chapter 13 established operational LG webOS control
on the Sunroom G1 and introduced a reusable
Wake-on-LAN transport.

The Config v5 architecture accommodated both
integrations without another schema version,
another execution queue, or manufacturer-specific
physical control logic.

The final implementation retained:

- One Dumb Queue™.
- Explicit typed device and command records.
- Configuration-owned equipment commands.
- Independent power and mute toggle directions.
- Controlled configuration activation.
- Adapter-owned transport resources.
- Bounded asynchronous response metadata.
- Queue-wide failure cancellation.
- No automatic replay of uncertain commands.

All six focused regression suites passed,
comprising 548 assertions.

The chapter also established practical everyday
LG picture-mode automation and extended-standby
television wake behavior.

The remaining development boundaries include:

- Integrated LG pairing and credential handoff.
- Pairing and runtime manifest consolidation.
- Newer LG television connectivity.
- Secure WebSocket and certificate trust.
- WebSocket upgrade and registration validation.
- Native LG pointer hold and release.
- Actual SSAP response-timeout testing.
- Longer transport, memory, and battery endurance.
- The intermittent management HTTP socket gremlin.

Current operational specifications belong in the
configuration, architecture, firmware networking,
and development reference documents.

The laboratory scripts remain in the Clonker Test
Kitchen Sink™ for future investigations.

The Monster learned another language.

It also learned how to wake a sleeping television.

And it still has only one Dumb Queue™.

**Less sleek. More CLONK.**

---

## Chapter 14 — The Monster Versus the Gremlin

November 26–27, 2026

### Objective

Investigate the recurring ten-second management HTTP
socket stall while improving the Monster's ability
to survive unexpected network failures.

The objective was not to replace CircuitPython's
networking stack or build a general-purpose web server.

### Following the evidence

The gremlin continued to appear during repeated
configuration saves and page reloads.

Experiments demonstrated that:

- Aggressive browser reloads were not required
  to reproduce the failure.
- Small HTTP responses could succeed while larger
  responses repeatedly stalled.
- Outbound Roku communications could deteriorate
  alongside inbound management HTTP.
- Restarting the management listener did not
  reliably restore networking.
- Extended idle periods did not guarantee recovery.

Inspection of CircuitPython 10.3.1 source code
identified a native TCP send retry loop consistent
with the observed ten-second stalls.

The precise underlying resource condition remains
unconfirmed.

### Making the Monster more resilient

The investigation produced several improvements
worth retaining independently of the gremlin:

- Reduced temporary HTTP request allocations.
- Reusable receive storage.
- Improved socket ownership and cleanup.
- More informative allocation-failure diagnostics.
- Bounded Roku key-release recovery.
- Serialized browser initialization requests.
- Cooperative send pacing and connection close grace.

The bounded Roku release behavior was particularly
important.

A failed remote key release must not become an
endless maintenance task that compromises the
application's ability to process physical controls.

The Monster must remain in control of itself,
even when it cannot control the equipment.

### One more unnecessary allocation

Flight Recorder evidence captured a failed allocation
of 9,476 bytes during HTTP response construction,
despite substantial reported free Python memory.

The existing implementation constructed a JSON
string, encoded it into bytes, and then allocated
another complete response containing the HTTP
header and encoded payload.

The final optimization eliminated that combined
response allocation.

Dynamic responses now transmit separate header
and payload buffers through the existing cooperative
HTTP response machinery.

No new transport architecture was required.

### Final regression — Experiment E

The revised firmware passed:

- Cold startup and physical-control verification.
- Configuration loading, saving, and readback.
- Test Remote commands in the Den and Sunroom.
- Ten additional consecutive configuration saves.
- Ten consecutive full configuration page reloads.
- Final physical navigation taps, holds, and releases.

The five-minute memory checkpoint retained
approximately 99.18 percent of the boot free-memory
baseline.

No memory allocation failures or slow socket sends
were observed during the final regression.

### Engineering conclusion

The gremlin has not been conclusively eliminated.

However, the Monster is now more memory-efficient,
more diagnosable, and better equipped to survive
network failures than it was before this investigation.

The current implementation is accepted as the
working baseline.

Further speculative networking workarounds and
repetitive stress testing are deferred.

CircuitPython 10.3.1 remains the production runtime.
Relevant future stable releases may provide an
opportunity to revisit the investigation.

Detailed technical findings and operational recovery
guidance reside in [Firmware Networking](FIRMWARE_NETWORK.md).

The Monster does not need to solve CircuitPython
in order to be a good remote control.

**The gremlin hunt is suspended. The CLONKing continues.**

### Part II — The Other LG

With the gremlin investigation suspended, attention
returned to the newer LG television in the Den.

The two televisions presented different transport
requirements:

- Sunroom: 2021 LG G1, webOS 6, WS on port 3000.
- Den: 2026 LG C6H, webOS 26, WSS on port 3001.

#### Secure WebSocket experiments

Standalone experiments on CircuitPython 10.3.1
established the following:

- Successful TLS certificate validation using the
  LG SSG Intermediate CA certificate.
- Successful secure WebSocket upgrades.
- Successful television pairing and client-key reuse.
- Successful SSAP requests.
- Successful simultaneous control and pointer
  WSS connections.
- Successful interactive pointer button commands.

Both televisions presented the same server
certificate. Certificate validation therefore does
not uniquely authenticate an individual television.

The expanded registration manifest included the
additional permissions necessary for pointer access.

No custom CircuitPython firmware was required.

#### Production integration

The LG adapter was extended to support WSS while
preserving its existing WS behavior.

Control transport selection is inferred from the
configured port. Pointer transport selection follows
the scheme returned by the television.

A new two-room LG recipe provided an isolated
environment for production regression testing.

Configuration import and save continued to work
nicely during these experiments.

#### Sunroom regression

The existing WS implementation passed functional
regression testing, including the Picture Cycle
Custom Action.

Typical reused pointer command execution times
were approximately 5–6 milliseconds.

One isolated transmission failure was observed,
followed by successful subsequent commands.

The ten-minute memory checkpoint retained
approximately 98 percent of the startup free heap.

#### Den regression

The WSS control path successfully executed:

- Volume up and down.
- Mute and unmute.
- Persistent connection reuse.
- Cooperative receive polling.
- Asynchronous SSAP acknowledgement matching.

All four transmitted SSAP commands were acknowledged.

Initial control connection establishment took
approximately 659 milliseconds in the first test.
Subsequent SSAP command execution typically took
approximately 8 milliseconds.

However, production pointer connection
establishment failed consistently.

Flight Recorder captures 8 and 9 established that:

- The initial WSS control connection succeeded.
- No pointer connection was successfully established.
- No pointer command was transmitted.
- Subsequent WSS control connection attempts also
  failed after the initial pointer failure.
- A cold-start HOME command reproduced the failure
  before any cooperative receive polling occurred.
- Failure durations closely matched the configured
  WSS connection and setup timing limits.

Memory measurements varied considerably between
the two captures. The second experiment retained
approximately 97.4 percent of startup free heap
at RUN exit.

Persistent Python heap leakage has not been
established, and transient memory pressure or
native socket resource retention remain possible.

#### Back to the Test Kitchen Sink

Rather than introduce speculative changes into
the production adapter, the investigation will
return to the standalone LG experiments under
`firmware/tests/`.

The existing nonblocking receive, socket lifecycle,
and burst-request experiments will be extended
and exercised with WSS.

Particular attention will be given to:

- Nonblocking secure socket behavior.
- Timeout transitions.
- Simultaneous secure socket operation.
- SSL context reuse.
- Connection retirement and reestablishment.
- Failed connection cleanup.
- Memory consumption and recovery.

Production adapter changes are deferred until
the relevant behavior is understood.

LG button repeat, the pairing UI, and the Den
Picture Cycle Custom Action remain deferred.

The Monster speaks both WS and WSS.

It just needs a little more practice with WSS.

### Part III — The Curious Case of 196608

**November 28–29, 2026**

The Monster could speak secure WebSockets.

The Test Kitchen Sink could speak secure WebSockets.

Unfortunately, the Monster could not always speak
secure WebSockets when it was actually being the Monster.

And so began another gremlin hunt.

#### Back to the laboratory

The standalone experiments were expanded to investigate:

- Cooperative secure socket receive polling.
- Asynchronous SSAP response matching.
- Repeated connection establishment and retirement.
- Simultaneous control and pointer connections.
- Artificial Python heap pressure.
- Shared versus independent SSL contexts.
- Direct exercise of the production LG adapter.

The laboratory repeatedly succeeded, including when
artificial memory allocations reduced available Python
heap to levels comparable to the production application.

Sharing an SSL context between the control and pointer
connections reduced measured Python heap consumption
by approximately 2,224 bytes.

The production adapter adopted shared context ownership.

Nevertheless, the production connection failure persisted.

#### Making failure less destructive

The WSS failure occasionally left the networking
environment sufficiently degraded that subsequent
ordinary WS connections also failed.

Additional production safeguards were introduced:

- Garbage collection before WSS socket setup.
- Explicit shared SSL context ownership and release.
- Independent WS and WSS setup-failure records.
- Session cleanup following operational failure.
- Post-failure garbage collection.
- Detailed recovery memory checkpoints.

These changes improved failure containment.

The Clonker could again communicate with the Sunroom
following a failed Den connection attempt.

However, the Den failure itself remained.

Increasing the WSS connection timeout from three to
six seconds merely made the failure take longer.

The original timeout was restored.

#### The battery was innocent

An apparent distinction between successful USB-powered
operation and unsuccessful battery-powered operation
initially suggested an environmental dependency.

Further controlled testing reproduced the failure using:

- Standalone battery power.
- A USB wall charger.
- A connected development computer without a serial reload.
- A connected development computer with an active serial
  terminal but without a serial reload.

The significant distinction was eventually identified.

Successful development-computer experiments had commonly
included Ctrl+C followed by Ctrl+D to observe startup
messages.

The Clonker was being tested after a CircuitPython
soft reload rather than an uninterrupted cold startup.

Deliberate serial soft reloads reproduced successful
production WSS operation.

An experimental early application-triggered soft reload
did not eliminate the failure.

That experimental code was removed.

The original application entry point was restored.

#### Looking beneath the Python heap

Attention turned to CircuitPython's memory architecture.

Inspection of the CircuitPython 10.3.1 source established
that the Python garbage-collected heap can grow through
additional allocations from the underlying native allocator.

Free Python heap and available native allocation space
are therefore different measurements.

The order, size and history of allocations may matter
even when substantial free Python heap is reported.

The investigation identified a supported CircuitPython
setting that controls the initial Python heap allocation:

```toml id="jbxrm9"
CIRCUITPY_HEAP_START_SIZE = 196608
```

The selected value establishes an initial heap of 192 KiB.

It is not a maximum heap size.

The value was chosen as a practical experimental starting
point, not as a calculated optimum.

No custom CircuitPython build was required.

#### The Heap Gremlin™ reveals itself

The first standalone battery-powered cold-start experiment
with the new setting succeeded.

A second experiment succeeded.

The setting was then deliberately removed.

The gremlin returned.

The setting was restored.

The gremlin disappeared again.

| Flight Recorder | Initial heap setting | Den HOME |
|---|---|---|
| FR 28 | 192 KiB | PASS |
| FR 29 | 192 KiB | PASS |
| FR 30 | Default | FAIL |
| FR 31 | 192 KiB | PASS |

The intervention, negative control and restored intervention
produced reproducible results without further production
adapter changes.

The successful runs also reproduced identical startup
and pre-pointer garbage-collection memory fingerprints.

Interestingly, the successful configuration reported
slightly more total Python heap at startup, not less.

This was not simply a matter of reducing the total
Python heap to leave more memory for networking.

The exact native allocation mechanism remains unconfirmed.

#### The Monster speaks WSS

The successful cold-start experiments produced the
following Den HOME execution times:

| Flight Recorder | Execution duration |
|---|---:|
| FR 28 | 3,047.5 ms |
| FR 29 | 2,831.0 ms |
| FR 31 | 2,801.7 ms |

All three experiments also successfully exercised
ordinary Sunroom WS connections before and after
the secure Den connection.

Control and pointer connections retired cleanly.

No LG transport failures were recorded in these
three successful experiments.

The 192 KiB initial heap setting was accepted as
part of the working deployment baseline.

Existing production recovery mechanisms were retained.

The setting was added to `firmware/settings.example.toml`
and documented in the deployment, networking and
architecture references.

#### More than another television

The LG integration represents a significant expansion
of the Clonker's operational protocol capabilities.

The existing architecture now accommodates:

- Persistent TCP communication.
- Persistent HTTP communication.
- Native protocol-specific hold state.
- Stored authentication credentials.
- Ordinary and secure WebSockets.
- Multiple cooperating protocol connections.
- Shared encryption context ownership.
- Asynchronous command responses.
- Bounded cooperative maintenance.
- Protocol-specific failure recovery.

All of this operates through the same dispatcher,
cooperative scheduler and Dumb Queue™.

The LG adapter provides a useful design precedent
for future complex authenticated device integrations.

It does not justify building a universal protocol
framework before another adapter demonstrates
a genuine need for shared infrastructure.

KISS remains the rule.

#### Chapter 14 closeout

The initial heap investigation is complete.

Extended everyday operation of the two-room LG recipe
continues.

Further CONFIG server stress testing is deferred.
The earlier CONFIG optimizations remain in place,
and their practical reliability has substantially improved.

Whether the initial heap setting also affects the
original CONFIG socket gremlin remains unknown.

An occasional missing OLED acknowledgment during
cold WSS setup was observed, but subsequent display
behavior was satisfactory.

No OLED modification is currently warranted.

The next LG development priorities are:

- Physical-button hold and repeat behavior.
- A simple integrated pairing mechanism.
- Den Picture Cycle Custom Action verification.
- Continued operational endurance testing.

The precise native allocation mechanism and the
possibility of a useful upstream CircuitPython
issue report remain open engineering questions.

The Monster has learned another language without
requiring another nervous system.

And the most memorable addition to its configuration
turned out to be a single integer.

**196608 — The Gremlin Slayer™**

The CLONKing continues.

---

## Chapter 15 — The Monster Gets a Grip

### November 29–30, 2026 — The Clonker Assisted Paste Utility™

Chapter 15 began with a working production LG adapter,
supporting both ordinary and secure WebSockets.

The validated Chapter 14 deployment baseline remained
unchanged:

- Raspberry Pi Pico 2 W.
- CircuitPython 10.3.1.
- Config v5.
- A 192 KiB initial Python heap allocation.
- One cooperative scheduler.
- One shared dispatcher.
- One Dumb Queue™.

Physical LG button holds were among the next intended
development tasks.

However, another opportunity presented itself.

The Monster needed a better way to introduce itself
to a television.

### A surprisingly simple idea

Previous LG pairing experiments required standalone
CircuitPython scripts to obtain a client key.

The resulting credential was manually transferred
into the Clonker's configuration editor.

The editor already understood device-specific attributes
and pairing capability through its device-type registry.

The proposed improvement was intentionally modest:

- Provide a Pair button beside the editable client-key field.
- Use the destination currently entered in the editor.
- Open a reusable pairing dialog.
- Initiate pairing through the device's own adapter.
- Display the television's actual responses.
- Ask the user to approve the television's pairing request.
- Offer to transfer the acquired client key into the editor.
- Leave configuration saving entirely up to the user.

In other words, an assisted paste operation.

Not an automatic provisioning system.
Not a new configuration architecture.
Not a universal authentication framework.

The Clonker Assisted Paste Utility™ was born.

### The implementation

Four existing production components received targeted
extensions:

| Component | Contribution |
|---|---|
| `devices/lg_webos.py` | Temporary pairing connection, cooperative approval processing, bounded response retention and credential handoff |
| `devices/device_adapters.py` | Registry-aware pairing adapter selection |
| `net/web.py` | Generic temporary pairing session and HTTP management interface |
| `www/index.html` | Reusable pairing dialog and assisted credential insertion |

The existing device-type registry already declared
LG pairing capability.

No schema changes were required.

The management interface introduced four operations:

- Begin pairing.
- Retrieve pairing status.
- Retrieve the acquired credential.
- Cancel and release the session.

The browser polls the management interface sequentially.

The management interface cooperatively polls the
device-specific adapter.

The adapter owns the connection, registration message,
approval processing and credential extraction.

The temporary pairing session never enters the
Dumb Queue™.

### Two deadlines, two responsibilities

The LG adapter allows 45 seconds for television approval.

The management layer retains the temporary pairing
session for a maximum of 60 seconds after initiation.

These deadlines are deliberately independent.

The television interaction may have completed successfully
while the browser has not yet retrieved the credential.

The management deadline ensures that unclaimed credentials
and temporary response text are eventually discarded,
even if the browser disappears.

Only one management pairing session is permitted at a time.

Configuration saves are rejected while a pairing session
remains active.

No additional scheduler or thread was required.

### The first little oversight

The first integrated pairing attempt exposed an omission
in the existing HTTP request completion logic.

The management server recognized a request body for
configuration POST requests but did not yet recognize
pairing POST request bodies.

The request parser was corrected to support the pairing
routes with a separate 512-byte body limit.

Integrated pairing subsequently operated successfully.

The defect did not require a change to the pairing
protocol, configuration schema or browser workflow.

### Two generations of LG

The first successful integrated pairing experiments
were conducted on the Sunroom LG G1.

The same interface was subsequently exercised on the
newer Den LG C6H.

| Television | Generation | Transport | Port |
|---|---|---|---:|
| Sunroom LG G1 | 2021 | WS | 3000 |
| Den LG C6H | 2026 | WSS | 3001 |

Both televisions displayed their approval prompts.

Both returned successful registration responses.

Both supplied credentials through the same browser
pairing dialog.

The Den's secure pairing connection used the existing
bundled certificate trust material.

No additional configuration attributes or modifications
to the validated initial heap setting were necessary.

The published Roku + Denon starter recipe was also
corrected to use port 3001 for the Den LG destination.

### The old keys still worked

An interesting equipment behavior was observed.

Both LG televisions issued new client keys during
forced pairing.

However, their previously issued client keys continued
to establish authenticated runtime connections.

The original and newly acquired credentials were
exercised through normal television control.

This established credential coexistence on the two
tested televisions.

It did not establish a general guarantee that all
LG televisions preserve previously issued credentials
following another pairing operation.

### An isolated WSS connection failure

During testing of the original Den credential,
one HOME command encountered a secure connection timeout.

Flight Recorder 34 placed the failure in the connection
setup stage, before registration.

The evidence did not indicate credential rejection.

The recorded connection stage lasted approximately
3.1 seconds.

The next HOME command using the same credential
succeeded without a reboot or configuration change.

Memory recovery completed and connection resources
were retired without recorded cleanup errors.

The event was classified as an isolated, recoverable
connection failure of unknown origin.

The Heap Gremlin™ was not declared to have returned.

Connection timeouts, heap configuration and existing
production recovery mechanisms were left unchanged.

Extended everyday WSS operation remained an appropriate
verification task.

### Trying to break the Assisted Paste Utility™

Positive-path operation was only the beginning.

The pairing interface was deliberately exercised
through unsuccessful and interrupted interactions.

| Test | Observed outcome |
|---|---|
| Integrated WS pairing | PASS |
| Integrated WSS pairing | PASS |
| Assisted client-key insertion | PASS |
| Original credential survival on both televisions | PASS |
| Newly acquired credential activation on both televisions | PASS |
| Television-side rejection | PASS |
| Browser cancellation before approval | PASS |
| Browser cancellation after approval | PASS |
| Approval timeout | PASS |
| Invalid destination syntax | PASS |
| Unavailable destination port | PASS |
| Leaving CONFIG during pairing | PASS |
| Abandoned browser session | PASS |

An invalid IPv4 destination was rejected by the editor
before opening the pairing dialog.

A syntactically valid destination using an unavailable
port produced a controlled connection failure.

Television-side rejection displayed the returned error
response and did not enable credential retrieval.

Cancelling an outstanding approval request dismissed
the television prompt.

Cancelling after approval left the existing editable
client-key field unchanged.

Leaving CONFIG mode retired the temporary pairing
connection and allowed normal remote operation to resume.

An approved pairing session was also deliberately
abandoned by closing the browser tab without retrieving
the credential or cancelling the operation.

Following management session expiry, the configuration
page could be reopened and another pairing session
initiated without a reboot.

The previously configured credential remained unchanged.

The Clonker, rather than the browser, owned eventual
session cleanup.

### The Flight Recorder checks the paperwork

Flight Recorder 35 captured the accumulated pairing
lifecycle tests.

Twelve pairing attempts were recorded during that boot:

| Outcome | Count |
|---|---:|
| Approved | 2 |
| Failed | 5 |
| Cancelled | 4 |
| Timed out | 1 |

These counters included intentional negative-path tests.

The final snapshot reported:

- No available temporary client key.
- No active LG runtime control or pointer connection.
- No pending LG requests.
- An empty Dumb Queue™.
- No runtime LG transport failures.
- No recorded connection cleanup errors.

The retained management HTTP log showed successful
configuration reloads and pairing transactions following
the abandoned browser session.

No slow sends, zero-byte sends or EAGAIN events were
reported in that retained portion of the log.

However, Flight Recorder 35 revealed two diagnostic
bookkeeping defects.

#### An outcome that forgot what happened

Management session cleanup could overwrite a completed
pairing outcome with `cancelled`.

Consequently, an approved, failed or timed-out session
could lose its original terminal state during cleanup.

The cleanup function was corrected to preserve completed
protocol outcomes while continuing to discard temporary
credentials and response text.

Cancelling an outstanding approval request still records
a cancelled outcome.

Discarding a credential following successful approval
does not change the fact that the television approved
the pairing request.

#### A connection that apparently took thirteen minutes

Some recorded setup durations were clearly inconsistent
with the actual pairing interaction.

Flight Recorder 35 reported a failed setup duration
of 802,272 milliseconds.

The failed connection stage itself lasted only
107 milliseconds.

Source inspection established that temporary pairing
connections were using the shared connection setup
function without initializing its diagnostic context.

This allowed the timing, connection role and transport
identity from an earlier operation to contaminate
pairing setup diagnostics.

The standalone credential verification helper exhibited
the same initialization omission.

Both helpers were corrected.

The existing diagnostic structure now distinguishes
four connection setup roles:

- Runtime control.
- Runtime pointer.
- Temporary pairing.
- Standalone credential verification.

The existing independent WS and WSS failure records
were retained.

No additional diagnostic framework was introduced.

### Flight Recorder 36 — Accurate bookkeeping

The final targeted regression consisted of one successful
Sunroom pairing and assisted credential retrieval,
followed by one deliberate pairing connection failure
using an unavailable destination port.

Both browser operations behaved as expected.

Flight Recorder 36 confirmed:

| Diagnostic | Result |
|---|---|
| Pairing attempts | 2 |
| Approved | 1 |
| Deliberately failed | 1 |
| Final pairing state | failed |
| Temporary credential available | False |
| Failed setup role | pairing |
| Failed setup transport | ws |
| Failed setup stage | connect |
| Total failed setup duration | 129 ms |
| Failed connection stage duration | 107 ms |
| Error code | 104 |
| Runtime transport failures | 0 |
| Connection cleanup errors | 0 |

The deliberate failure populated the WS setup-failure
record without populating the WSS record.

The implausible setup duration and incorrect runtime
connection attribution were eliminated.

The recorded free heap at the RUN-exit checkpoint
was 241,824 bytes.

The final snapshot reported 241,856 bytes free.

The nearly identical measurements were encouraging
evidence of effective cleanup during this test sequence.

They were not considered proof of exhaustive
memory endurance or the absence of every possible
resource leak.

The final snapshot directly verified preservation of
the failed terminal pairing outcome.

Preservation of the approved terminal outcome and
the standalone credential verification diagnostic
changes were source-reviewed but were not independently
demonstrated by this final snapshot.

No additional firmware changes were considered necessary.

### Pairing accepted as operational

Integrated pairing was accepted as operational on
both tested LG television generations.

The configuration editor, management session and
adapter interface provide a reusable foundation
for future devices with compatible pairing requirements.

The browser remains an editor.

The management service remains a cooperative
management interface.

The device adapter remains responsible for
device-specific protocol behavior.

The configuration engine remains responsible for
validation, persistence and activation.

The Dumb Queue™ remains responsible for equipment
command execution.

The following remained unchanged:

- Config v5 schema.
- Physical control behavior.
- Existing runtime command vocabulary.
- WS/WSS transport settings.
- Validated initial heap setting.
- Configuration save and activation semantics.
- Shared dispatcher and action queue.

### Documentation and remaining work

The pairing milestone was incorporated into:

- `README.md`
- `docs/CONFIGURATION.md`
- `docs/ARCHITECTURE.md`
- `docs/FIRMWARE_NETWORK.md`
- `docs/DEVELOPMENT_HISTORY.md`

Remaining LG development priorities include:

- Physical navigation and skip button hold behavior.
- Investigation of native LG pointer hold/release support.
- Cooperative repeat behavior if native holds are unavailable.
- Den Picture Cycle Custom Action verification.
- Extended everyday mixed WS/WSS operation.
- Additional equipment and certificate compatibility testing.

Native hold behavior must be established experimentally,
rather than inferred from the Roku implementation.

The standalone protocol experiments remain in
`firmware/tests/`, the Clonker Test Kitchen Sink™.

The original CONFIG Socket Gremlin™ remains a separate
unresolved investigation.

The Monster now knows how to introduce itself.

And it still asks permission before changing
its configuration.

**The Clonker Assisted Paste Utility™**

A surprisingly successful application of KISS.

The CLONKing continues.

### The Monster wants a different picture

With integrated pairing operational, attention returned
to the newer Den LG C6H and its Picture Cycle Custom Action.

The older Sunroom LG G1 already supported a reliable
five-step pointer navigation sequence.

The newer television proved less cooperative.

Its Quick Settings interface could present different
navigation behavior depending on whether the television
was displaying an HDMI input or its own Home interface.

Simply reproducing the older television's command
sequence was not sufficient.

The Monster needed a more predictable starting point.

### Exploring the SSAP command vocabulary

Several alternative approaches were investigated:

- Candidate dedicated picture-mode pointer buttons.
- Direct picture settings application launches.
- Direct picture-mode reads and writes.
- Expanded LG pairing manifest permissions.
- Explicit Quick Settings application launches.

The candidate dedicated picture-mode pointer buttons
did not provide a usable solution.

Launching the full Picture settings interface worked,
but its mode-selection list did not provide the desired
simple wrapping cycle behavior.

The investigation therefore continued through direct
SSAP experimentation.

A standalone interactive laboratory was added:

`firmware/tests/test_lg_webos_ssap.py`

The laboratory supports ordinary volume queries,
picture settings queries, picture-mode write attempts,
application launches and arbitrary SSAP URI/payload
experiments.

It remains part of the Clonker Test Kitchen Sink™,
outside the production application.

### Permission to look, but not to touch

The original pairing manifest permitted ordinary
equipment control but did not permit direct picture
settings access on the newer Den television.

Both picture settings reads and writes initially
returned insufficient-permission errors.

An experimental pairing manifest added:

- `READ_SETTINGS`
- `WRITE_SETTINGS`

A new client key was obtained through forced pairing.

The expanded permissions enabled successful picture
settings reads, including the current picture mode.

A multi-key settings query also returned brightness,
contrast, sharpness and color values.

Direct picture-mode writes continued to return
insufficient-permission errors.

The experimental result was therefore:

| Operation | Result |
|---|---|
| Ordinary volume query | Successful |
| Picture settings read, original permissions | Rejected |
| Picture settings write, original permissions | Rejected |
| Picture settings read, expanded permissions | Successful |
| Picture settings write, expanded permissions | Rejected |
| Settings application launch | Successful |

The two additional permissions were tested together.

The minimum permission set required for successful
picture settings reads was not independently established.

No expanded permissions were added to the production
pairing manifest.

The experiments established useful capabilities and
limitations without requiring changes to the operational
LG adapter.

### Finding the right door

The useful breakthrough was discovering the actual
Quick Settings application identifier:

`com.webos.app.quicksettings`

The SSAP endpoint:

`ssap://system.launcher/launch`

could explicitly launch this application.

The launch provided a more consistent starting point
from both the Roku HDMI input and the LG Home interface.

Attempts to pass a picture-mode target directly to
the Quick Settings application did not establish
a useful navigation shortcut.

Ordinary pointer navigation remained necessary.

The resulting Den Picture Cycle evolved into a
seven-step Custom Action:

| Step | Command | Wait afterward |
|---:|---|---:|
| 1 | SSAP Quick Settings launch | 750 ms |
| 2 | DOWN | 250 ms |
| 3 | DOWN | 250 ms |
| 4 | ENTER | 500 ms |
| 5 | RIGHT | 750 ms |
| 6 | BACK | 250 ms |
| 7 | BACK | 0 ms |

The revised sequence allowed additional television
response time and replaced the original final MENU
command with two explicit BACK commands.

The existing Sunroom Picture Cycle remained unchanged.

Both implementations were incorporated into the
LG-only and ordinary Roku + Denon configurations.

The fundamental physical controls did not need to change.

No specialized picture-mode firmware feature was added.

This was another useful demonstration of Config v5:
the same user-facing action can accommodate different
equipment generations through configuration alone.

Successful command transmission does not guarantee
successful television menu navigation.

The revised Den sequence remains subject to everyday
operational verification.

### The return of the occasional gremlin

Repeated WSS testing exposed several intermittent
symptoms:

- Connection-establishment failures.
- Apparent unexpected restarts.
- Persistent Custom Action encoder sluggishness.

The symptoms were difficult to reproduce consistently.

Flight Recorders 45 and 46 documented local-control
sluggishness without LG command execution, pairing
activity or established LG transport connections
during those boots.

A standalone rotaryio experiment demonstrated
apparently normal encoder operation.

Subsequent controlled configuration comparisons
failed to reproduce the persistent sluggishness.

The ordinary Roku + Denon configuration remained
responsive.

The LG-only configuration also remained responsive
after activation and a subsequent cold boot.

Ordinary WSS navigation, HOME commands and repeated
Picture Cycle execution were then reintroduced.

PERF instrumentation was temporarily enabled to
observe physical polling, queue execution, main-loop
behavior and available heap.

No encoder implementation changes were introduced.

### Flight Recorder 47 — A graceful failure

The final controlled endurance session ran for
approximately 21 minutes.

Repeated mixed SSAP/pointer Custom Actions eventually
reproduced a WSS pointer connection-establishment
failure.

The failure signature was substantially similar
to the earlier Flight Recorder 37 observation:

- WSS pointer connection setup.
- Failure during the connect stage.
- OSError 119.
- Approximately three seconds spent in the failed
  connection stage.
- Remaining overall connection setup budget.

The Dumb Queue™ abandoned the unfinished Custom Action.

The LG adapter retired its connection resources and
performed recovery garbage collection.

All successfully opened control and pointer connections
were accounted for.

SSL context creation and release counts were balanced.

No connection cleanup errors were recorded.

Available heap recovered substantially.

Physical controls remained responsive.

The application continued operating until the
intentional manual reboot used to capture FR47.

This was not evidence that the intermittent WSS
failure had been eliminated.

It was evidence that the observed failure was
successfully contained.

The detailed diagnostic record is preserved in
Section 20.9 of FIRMWARE_NETWORK.md.

### Could the gremlin live beneath the Monster?

One proposed explanation for the earlier intermittent
sluggishness and apparent restarts is resource
retention somewhere beneath the application layer.

CircuitPython, lwIP and mbedTLS participate in the
WSS connection lifecycle.

Balanced application-level resource accounting does
not independently establish that every underlying
runtime resource was released.

Particular connection or TLS error paths might
behave differently under certain failure conditions.

Severe runtime memory pressure might also contribute
to unexpectedly slow operation or eventual failure.

These remain hypotheses, not established diagnoses.

The final endurance test demonstrated substantial
memory recovery following the observed WSS failure.

The earlier local-control sluggishness without LG
transport activity complicates any attempt to
attribute all symptoms to one WSS-related cause.

Further investigation should examine the actual
CircuitPython 10.3.1 source and relevant underlying
networking and TLS error paths.

Speculative changes to production transport settings,
timeouts, encoder behavior and the validated initial
heap setting were deliberately avoided.

### The Flight Recorder that might save itself

The existing Flight Recorder is particularly useful
when the Monster remains responsive enough to accept
its secret manual reboot sequence.

But what if the runtime is approaching a failure
that prevents the user from requesting a snapshot?

A possible future enhancement is emergency evidence
capture when sustained memory pressure is detected.

Ordinary instantaneous heap fluctuations must not
trigger unnecessary emergency captures.

A candidate design would distinguish transient
allocation pressure from critically low available
heap following garbage collection.

If the condition persists, a lightweight emergency
Flight Recorder snapshot could be attempted before
the runtime becomes unresponsive.

The investigation must account for:

- Allocation requirements during capture.
- Filesystem write ownership and availability.
- Preservation of existing diagnostic evidence.
- Bounded capture frequency.
- Reset-reason and previous-boot information.
- The possibility that the runtime has already
  become incapable of recording its own failure.

An emergency snapshot is a diagnostic proposal,
not a guaranteed crash-recovery mechanism.

Automatic reboot behavior is not part of the
initial proposal.

No emergency capture feature was implemented
during Chapter 15.

### Chapter 15 — Final operational disposition

The Monster returned to its ordinary Roku + Denon
configuration with Picture Cycle Custom Actions
available in both rooms.

Integrated LG pairing remained operational.

The production Config v5 schema, dispatcher,
Dumb Queue™, transport policies and physical
control behavior remained intact.

PERF instrumentation was temporarily left enabled
for continued everyday observation.

The final documentation updates were incorporated into:

- `README.md`
- `docs/CONFIGURATION.md`
- `docs/FIRMWARE_NETWORK.md`
- `docs/DEVELOPMENT_HISTORY.md`

The architecture documentation had already been
updated during the integrated pairing milestone.

No further architecture changes were necessary.

### Chapter 16 — The unfinished grip

The original physical-button hold objective was
deferred rather than rushed into the final stages
of Chapter 15.

The next chapter should consider:

- Experimental verification of native LG pointer
  hold/release capabilities.
- Cooperative repeat behavior if native holds
  are unavailable.
- Preservation of press/release ownership,
  cancellation behavior and bounded queue depth.
- Continued everyday Den Picture Cycle verification.
- CircuitPython WSS/TLS connection failure and
  resource-cleanup source review.
- Sustained post-GC memory-pressure diagnostics.
- Potential lightweight emergency Flight Recorder
  capture.
- Reset-reason and previous-boot diagnostics.
- Additional code-review ideas as they arise.

The original CONFIG Socket Gremlin™ remains
a separate unresolved investigation.

The existing standalone experiments remain in
`firmware/tests/`, the Clonker Test Kitchen Sink™.

The validated private initial heap setting remains
unchanged.

CircuitPython 10.3.1 remains the operational baseline.

One Monster. One Dumb Queue™.

Chapter 15 taught the Monster how to introduce itself,
ask permission, and change the picture.

It also demonstrated that an occasional network
failure need not bring the entire Monster down.

As for getting a grip...

There is always another chapter.

**CLONK!**

---

## Chapter 16 — The Monster Learns to Recover

**November–December 2026**

**Platform:** Raspberry Pi Pico 2 W  
**Runtime:** CircuitPython 10.3.1  
**Configuration:** Clonker Config v5

> A successful conversation is important.
> Knowing what to do when the conversation fails
> is considerably more important.

### Chapter 16 — A change of priorities

Chapter 16 originally anticipated implementation
of LG physical-button hold and repeat behavior.

However, the increasingly complex LG integration
presented a more fundamental engineering opportunity.

The newer Den LG required secure WebSocket
communication, native TLS negotiation, certificate
trust, authentication and multiple concurrent
network connections.

Earlier Flight Recorder observations included
intermittent WSS connection failures, substantial
temporary memory pressure, unexplained sluggishness
and occasional unexpected restarts.

Before adding more application behavior, the
decision was made to investigate and strengthen
the underlying transport architecture.

The chapter's priorities became:

- Native CircuitPython TLS error-path investigation.
- Defensive LG adapter resource ownership.
- Reusable WebSocket transport mechanisms.
- Reduced network receive-maintenance overhead.
- Controlled transport failure and recovery testing.
- Experimentally supported engineering guidelines.

LG button holds, emergency Flight Recorder capture
and management HTTP hardening were deliberately
deferred.

The original CONFIG Socket Gremlin™ remained
a separate unresolved investigation.

### Chapter 16 — Establishing engineering principles

A new architectural reference was introduced:

[Device Adapter Design & Engineering Guidelines](DEVICE_ADAPTER_DESIGN.md)

The document established principles for future
complex device adapters, including:

- Explicit resource ownership.
- Independent resource retirement.
- Preservation of primary failures.
- Best-effort diagnostics.
- Bounded recovery.
- Credential-safe operation.
- Cooperative execution.
- No automatic replay of uncertain commands.
- Controlled failure qualification.

The objective was not simply to improve the
LG adapter.

The objective was to establish reusable engineering
patterns without increasing complexity throughout
the rest of the Clonker.

**Encapsulate the complexity, not multiply it.**

### Chapter 16 — Into the native networking stack

The investigation extended below the Python
application into the CircuitPython 10.3.1
native networking implementation.

Relevant layers included:

- CircuitPython socketpool.
- CircuitPython SSL bindings.
- mbedTLS.
- lwIP.
- Native socket registration and retirement.
- Garbage collection.

Inspection of `shared-module/ssl/SSLSocket.c`
identified a specific difference between ordinary
SSL socket closure and terminal TLS handshake
failure cleanup.

Ordinary closure explicitly closes the underlying
socket and releases the associated mbedTLS
structures.

The terminal handshake error path marks the
SSL wrapper closed and releases its mbedTLS
structures without explicitly closing the
underlying raw socket.

A subsequent wrapper close can therefore return
immediately because the wrapper is already
marked closed.

This established a concrete source-supported
resource-cleanup concern.

It did not yet establish whether the omission
produced persistent resource retention on the
actual Pico hardware.

That question would eventually become the
subject of a dedicated comparative experiment.

### Chapter 16 — Defensive LG adapter hardening

The initial production changes retained explicit
ownership of the underlying raw socket during
secure connection establishment.

Failed setup could therefore attempt retirement
of both the SSL wrapper and the raw socket.

Subsequent changes strengthened:

- Local ownership during partial initialization.
- Publication of successfully initialized sessions.
- Independent pointer and control retirement.
- Shared SSL context retirement.
- Pending-response cleanup.
- Temporary pairing connection retirement.
- Credential-verification cleanup.
- Preservation of original transport exceptions.
- Best-effort failure diagnostics.
- Timeout restoration following receive failures.

The application was deliberately prevented from
depending on successful diagnostic allocation
before attempting resource cleanup.

The LG adapter's failure recovery was incrementally
qualified on the actual Sunroom and Den televisions.

Flight Recorders captured naturally occurring
connection failures and successful subsequent
operation.

These observations were encouraging, but they
did not establish that every earlier symptom
had been explained or eliminated.

### Chapter 16 — The 60-second conversation

Secure WebSocket connection establishment was
substantially more expensive than transmission
through an established connection.

The LG adapter's original ten-second idle
retirement policy was therefore reconsidered.

The revised policy retained:

- Ordinary WS connections for 10 seconds.
- Secure WSS connections for 60 seconds.

Successful WSS pointer commands also renewed
the lifetime of their dependent control session.

An interesting observation followed.

Secure sessions sometimes remained active well
beyond the intended idle interval.

The television's periodic WebSocket PING messages
were receiving automatic PONG responses, and
those responses were renewing application activity.

The transport was alive, but the application
was no longer using it.

The distinction was corrected.

WSS protocol-maintenance responses no longer
renew the application idle interval merely
because a PONG was transmitted.

PING and PONG diagnostic counters were added.

Subsequent hardware testing confirmed that
protocol maintenance continued while the
connections were active, and that unused
secure sessions eventually retired.

This established another reusable engineering
principle:

**Transport liveness is not application activity.**

### Chapter 16 — The unnecessary receive

Attention then shifted to the frequency of
network receive operations.

The LG adapter participated in the Clonker's
high-frequency cooperative application loop.

However, the physical controls' timing
requirements did not necessarily justify
attempting a network receive on every pass.

A standalone experiment was introduced:

`firmware/tests/test_lg_webos_polling.py`

The experiment compared direct nonblocking
receives, readiness checks and independently
paced receive-maintenance intervals.

Both ordinary WS and secure WSS were tested
against the actual televisions.

Extended qualification produced:

| Measurement | Result |
|---|---:|
| Successful responses | 64/64 |
| Readiness checks | 11593 |
| Actual receive attempts | 176 |
| Empty-receive exceptions | 0 |

Approximately 98.5 percent of readiness checks
avoided an actual receive attempt.

A 20 ms readiness-based receive-service
interval was selected for both transports.

The physical controls, outbound commands,
Custom Action timing and shared dispatcher
retained their established timing.

The experiments supported independent network
maintenance cadence without introducing another
execution engine or scheduler.

### Chapter 16 — A shared network nervous system

The LG adapter had accumulated several reusable
WebSocket mechanisms.

Rather than continue expanding the proprietary
device adapter, the shared mechanisms were
extracted into:

`firmware/clonker/net/websocket.py`

The extraction proceeded incrementally, with
integrated hardware qualification between
development stages.

The shared transport assumed responsibility for:

- TCP and optional TLS connection establishment.
- HTTP WebSocket upgrade.
- Masked client-frame transmission.
- Frame decoding.
- Bounded receive buffering.
- Readiness-based receive maintenance.
- PING, PONG and peer-close handling.
- Explicit connection resource ownership.
- Defensive resource retirement.

The LG adapter retained:

- SSAP command behavior.
- Pointer commands and endpoint acquisition.
- Authentication and registration.
- Integrated pairing.
- Certificate trust and context reuse policy.
- Application activity and session retention.
- Pending-response correlation.
- Adapter-specific diagnostics.

The shared `WebSocketConnection` class provided
reusable transport behavior.

The LG-specific subclass added application
activity tracking and adapter diagnostics.

The transport factory supported optional TLS
context providers, connection subclasses and
diagnostic callbacks.

Ordinary WS operation did not require
LG-specific configuration or callbacks.

The transport was not a new device adapter,
command queue or general-purpose networking
framework.

The original architecture remained intact.

**One Monster. One Dumb Queue™.**

### Chapter 16 — Refining resource retirement

As the shared transport evolved, explicit
ownership was extended beyond connection setup
to the entire connection lifetime.

Established secure connections retained both
their SSL wrapper and underlying raw socket.

The shared retirement mechanism independently
attempted:

1. Readiness poller unregistration.
2. Socket or SSL wrapper closure.
3. Distinct underlying raw-socket closure.

Partially initialized connections reused
the same retirement machinery.

A cleanup failure could not prevent subsequent
cleanup attempts.

Diagnostic callbacks were guarded so that
secondary failures would not replace the
primary connection exception.

An unnecessary diagnostic callback allocation
during established-session cleanup was removed.

Bounded retirement diagnostics were added
to distinguish:

- Idle expiration.
- Parent-session expiration.
- Endpoint or credential changes.
- Pairing initiation and completion.
- Setup failures.
- Runtime failures.
- Explicit retirement.

These were latest-event observations rather
than an unrestricted connection history.

The final architectural cleanup simplified
the shared connection factory and removed
unnecessary LG-specific transport dependencies.

The production refactor was complete.

But the native TLS resource-cleanup question
still deserved direct experimental verification.

### Chapter 16 — The Clonker Transport Failure & Recovery Laboratory™

A dedicated experimental laboratory was
established within the Clonker Test Kitchen Sink™.

The laboratory separated deterministic
software-level failures from actual native
networking failures.

Its purpose was to break transport operations
deliberately and verify that the next valid
connection could still succeed.

The laboratory did not require actual LG
equipment, production credentials or changes
to the active configuration.

#### LAB-16A — Controlled software failures

`test_websocket_failures.py`

Simulated sockets, TLS contexts and readiness
pollers exercised the production shared
WebSocket transport.

The experiment verified Python-level resource
ownership, partial-initialization cleanup
and exception preservation.

**Result: 30/30 test cases passed.**

#### LAB-16B.1 — Actual TCP and WebSocket failures

`test_websocket_native.py`

A dedicated desktop WebSocket fault server
provided controlled native network behavior.

The experiments exercised:

- Successful WebSocket establishment.
- TCP connection failure.
- WebSocket upgrade rejection.
- Upgrade receive timeout.
- Unexpected peer disconnection.
- Subsequent successful recovery connections.

Four laboratory runs completed successfully.

**Result: 36/36 test cases passed.**

An initial approximately 4096-byte heap
reduction was observed.

Subsequent runs did not demonstrate continuing
reductions of that magnitude.

The precise allocation remained unidentified.

#### LAB-16B.2 — Actual native TLS failures

`test_websocket_tls_native.py`

The desktop laboratory was extended with
a dedicated local TLS certificate and
controlled secure connection failures.

The generated private key remained on the
desktop and was not part of the production
firmware or public repository.

The experiments exercised:

- Successful trusted WSS establishment.
- TCP failure through a TLS wrapper.
- Invalid TLS records.
- Stalled TLS negotiation.
- Certificate verification failure.
- Encrypted WebSocket upgrade rejection.
- Unexpected encrypted peer disconnection.
- Successful subsequent WSS connections.

Four laboratory runs completed successfully.

**Result: 52/52 test cases passed.**

All 24 designated WSS recovery connections
succeeded.

An initial 592-byte heap reduction did not
accumulate during subsequent runs.

No progressive recovery degradation was
apparent under the tested conditions.

### Chapter 16 — Revisiting the mysterious 119

Earlier production Flight Recorders 48 and 63
recorded secure pointer connection failures
with OSError 119 after approximately 3006 ms.

The native TLS laboratory deliberately
attempted a connection through an SSL wrapper
to an unavailable TCP endpoint.

The result was OSError 119 after approximately
3009 ms.

This was particularly useful evidence.

The production diagnostic stage named
`connect` included both underlying TCP
connection establishment and TLS negotiation.

An error reported through an SSL wrapper
was therefore not necessarily a TLS
handshake failure.

The laboratory demonstrated that an underlying
TCP connection failure could produce the
same error and nearly identical timing.

This provided a plausible explanation for
the earlier production observations.

It did not conclusively identify their cause.

### Chapter 16 — The curious case of the missing sockets

The native source investigation had identified
a specific TLS handshake cleanup omission.

The next question was whether successful
SSL wrapper closure actually retired the
underlying raw socket on the Pico.

A comparative experiment was introduced:

`test_websocket_retirement.py`

**LAB-16C**

Three strategies were evaluated using the
same deliberately invalid TLS handshake.

#### Strategy A — Wrapper closure only

Three failed handshakes were induced.

The SSL wrappers were closed, but references
to the underlying raw sockets were retained.

Every wrapper close reported success.

Available socket allocation capacity fell
from seven to four.

One available socket slot was lost for
each deliberately induced failure.

Explicit safety cleanup restored all
seven available slots.

A subsequent trusted WSS connection succeeded.

#### Strategy B — Explicit dual retirement

The experiment was repeated while explicitly
closing both the SSL wrapper and the
underlying raw socket.

The raw references remained retained.

Available socket capacity remained seven
throughout the comparison.

A subsequent trusted WSS connection succeeded.

The defensive production ownership policy
had now received direct experimental support.

#### Strategy C — Letting garbage collection intervene

The final comparison released the raw
references after wrapper closure and
performed garbage collection.

Three failed handshakes were exercised.

All seven available socket slots recovered
after every iteration.

Each subsequent trusted WSS connection
succeeded.

Post-GC free heap remained 382800 bytes
after each failure.

The complete comparative laboratory began
and ended with 382864 bytes of measured
free heap.

No net measured Python heap reduction
remained.

#### The conclusion

| Retirement strategy | Available socket capacity |
|---|---|
| Wrapper closure, raw references retained | 7 -> 4 |
| Explicit dual closure, raw references retained | 7 -> 7 |
| Reference release followed by GC | 7 -> 7 |

The native TLS handshake cleanup omission
was no longer merely a source-code concern.

Its resource-retention consequence had
been reproduced on the actual hardware.

The explicit dual-retirement workaround
preserved socket availability.

Garbage collection also compensated for
the omission following reference release
under the controlled test conditions.

This distinction was important.

The experiment demonstrated a native
resource-cleanup omission.

It did not demonstrate a permanent
CircuitPython memory leak.

The capacity probe measured available
socket allocation capacity, not every
internal native networking resource.

Socket allocation could itself trigger
garbage collection.

The earlier CONFIG Socket Gremlin,
unexplained physical sluggishness and
spontaneous restarts were not conclusively
attributed to this native behavior.

The Monster had learned something useful
without pretending to have solved every
mystery.

### Chapter 16 — Laboratory qualification summary

| Laboratory | Result |
|---|---|
| LAB-16A | 30/30 |
| LAB-16B.1 | 36/36 |
| LAB-16B.2 | 52/52 |
| LAB-16C | Comparative qualification passed |

The first three laboratories completed
118 successful test executions.

LAB-16C established comparative resource
ownership and recovery behavior separately.

No further production transport changes
were required following the final
comparative experiment.

The laboratory was retained for future
CircuitPython qualification and development
of additional complex device adapters.

Detailed reproduction instructions and
experimental results were recorded in:

[Clonker Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md)

### Chapter 16 — Integrated hardware qualification

Integrated hardware testing continued
throughout the incremental production
refactor.

Verified paths included:

- Sunroom LG ordinary WS operation.
- Den LG secure WSS operation.
- Physical navigation.
- SSAP command execution.
- Generation-specific Picture Cycle
  Custom Actions.
- Endpoint transitions.
- Integrated pairing.
- Pairing cancellation and timeout.
- Idle session retirement.
- Subsequent cold reconnection.
- Configuration management.
- Recovery from observed connection failures.

The established Roku and Denon execution
paths were intentionally left unchanged.

The final production implementation was
retained following successful incremental
integration testing.

Rather than repeat the complete integration
checklist unnecessarily, extended everyday
battery-powered operation was selected as
the next qualification activity.

Long-duration reliability remained under
observation.

No claim of exhaustive production
reliability was made.

### Chapter 16 — Final operational disposition

The Clonker retained:

- Raspberry Pi Pico 2 W.
- CircuitPython 10.3.1.
- Config v5.
- The shared dispatcher and Dumb Queue.
- Existing physical-control behavior.
- Existing Roku and Denon adapters.
- Integrated LG pairing.
- Generation-specific LG Picture Cycle
  Custom Actions.
- The new shared WS/WSS transport.

The validated private initial heap setting
remained unchanged:

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
```

PERF instrumentation remained available
for continued observation.

The production transport explicitly
retired both socket layers rather than
depending on eventual garbage collection.

No new configuration schema was required.

No additional execution queue was introduced.

The Chapter 16 documentation closeout
included:

- `README.md`
- `docs/ARCHITECTURE.md`
- `docs/FIRMWARE_NETWORK.md`
- `docs/DEVICE_ADAPTER_DESIGN.md`
- `firmware/tests/TRANSPORT_FAILURE_LAB.md`
- `docs/DEVELOPMENT_HISTORY.md`

The engineering principles, production
implementation, laboratory reproduction
instructions and chronological investigation
were deliberately documented separately.

### Beyond Chapter 16 — Still more CLONK

Several worthwhile objectives remain.

#### LG physical-button holds

Investigate native pointer hold and release
capabilities before implementing cooperative
application-managed repetition.

Preserve captured device ownership,
bounded queue depth and existing physical
control timing.

#### Emergency Flight Recorder capture

Investigate lightweight diagnostic capture
under sustained critical post-GC memory
pressure.

Preserve filesystem ownership boundaries
and existing diagnostic evidence.

An emergency snapshot remains a diagnostic
proposal, not a guaranteed crash-recovery
mechanism.

Automatic reboot behavior is not part of
the initial proposal.

#### Management HTTP defensive hardening

Revisit the management server's partial
initialization, independent resource
retirement and low-memory cleanup paths.

Preserve the substantial reliability
improvements established during Chapter 14.

The CONFIG Socket Gremlin remains a
separate unresolved investigation.

#### Existing transport maintenance

Consider whether the measured benefits of
readiness-based receive maintenance apply
to the Roku and Denon adapters.

Evaluate those adapters independently.

Do not refactor working transports merely
for architectural symmetry.

#### Future CircuitPython qualification

The new transport laboratory provides
an experimental baseline for evaluating
future runtime releases.

Review native source changes and repeat
controlled failure and recovery experiments
before changing the production runtime.

### Chapter 16 — Closing thought

Chapter 15 taught the Monster how to
introduce itself, ask permission and
change the picture.

Chapter 16 taught it that conversations
sometimes fail.

It learned to keep track of the resources
it acquired, to clean up after itself,
and to distinguish a successful cleanup
attempt from actual resource recovery.

It also acquired its own laboratory
for deliberately breaking conversations.

Not bad for a battery-powered Monster
with a single Dumb Queue.

As for getting a grip...

There is always another chapter.

**Explicit ownership. Independent retirement. Measured recovery.**

**CLONK!**

---

## Chapter 17 — The Monster Gets a Tune-Up

**Date:** December 2026  
**Platform:** Raspberry Pi Pico 2 W / CircuitPython 10.3.1  
**Status:** Denon milestone complete; Roku investigation pending

Chapter 16 established a collection of valuable engineering
principles while developing and qualifying the LG webOS
adapter and its shared WebSocket transport.

Chapter 17 began with a considerably different question:

Could those same principles improve the Clonker's existing,
already-working device adapters?

The Denon and Roku adapters were operational, responsive
and reasonably well understood.

The objective was not to repair broken implementations,
but to investigate whether unnecessary work, avoidable
allocations or insufficiently defensive resource ownership
remained hidden inside successful ones.

The Denon persistent TCP adapter became the first subject
of this investigation.

### DEN-17A — Inspect the working implementation

Source inspection established that the Denon adapter
maintained one persistent receiver connection, enforced
50 ms command pacing and drained incoming receiver data
using a bounded receive buffer.

The existing implementation had served the Clonker well.

However, receive maintenance was invoked on every awake
application iteration and immediately following successful
volume transmission.

Even when no incoming data was available, the adapter
changed the socket timeout, attempted a nonblocking receive,
handled the expected empty-receive exception and restored
the original timeout.

Because the connection could remain open for hours,
the cumulative cost of this otherwise inexpensive
operation was potentially substantial.

A representative battery-powered production session
established the original performance baseline.

The session completed 56 successful volume transmissions
using one persistent connection, with no transport failures.

Representative application loop execution was approximately
2.20–2.28 ms, with physical polling gaps of approximately
3.52–3.54 ms.

The investigation therefore began with a successful
implementation rather than an operational defect.

### DEN-17B — Review ownership and failure paths

The Denon adapter's connection establishment, transmission,
receive maintenance and retirement paths were examined
against the defensive engineering principles established
during Chapter 16.

Several opportunities were identified:

- Acquire connection resources locally before publishing
  active ownership.
- Detach active ownership before attempting retirement.
- Retire socket and readiness resources independently.
- Perform cleanup before failure diagnostics.
- Separate successful transmission from receive maintenance.
- Avoid repeatedly parsing an unchanged endpoint.
- Reuse preallocated volume command payloads.

The established persistent connection behavior and
50 ms command pacing were deliberately preserved.

No requirement for a new shared TCP transport module
had been demonstrated.

### DEN-17C — Measure before modifying

A new standalone experiment joined the Clonker Test
Kitchen Sink:

`firmware/tests/test_denon_rx_maintenance.py`

Five receive-maintenance strategies were evaluated
using an actual Denon receiver.

| Case | Strategy |
|---|---|
| A | Direct nonblocking receive on every maintenance call |
| B | Readiness check on every maintenance call |
| C | Readiness check at 10 ms intervals |
| D | Readiness check at 20 ms intervals |
| E | Readiness check at 50 ms intervals |

All five cases completed successfully.

During the 30-second idle phase, the original-style
direct receive strategy performed 9201 receive attempts,
generated 9201 empty-receive exceptions and changed
the socket timeout 18402 times.

The 50 ms readiness-based strategy performed none
of those unnecessary operations.

| Measurement | Direct receive | 50 ms readiness |
|---|---:|---:|
| Idle maintenance time | 1328.16 ms | 380.80 ms |
| Active receive attempts | 936 | 22 |
| Active empty-receive exceptions | 914 | 0 |
| Successful volume transmissions | 20 | 20 |

Measured idle maintenance overhead was reduced by
approximately 71%.

Active receive attempts were reduced by approximately 98%.

The readiness-based strategies also demonstrated lower
transient Python heap pressure.

The 50 ms receive-maintenance strategy was selected
for production.

Its interval was chosen independently of the existing
50 ms command-pacing interval.

The successful 20 ms WebSocket maintenance interval
was not automatically imposed on the Denon transport.

Different protocols have different requirements.

### DEN-17D — Production optimization

The production `clonker/devices/denon.py` adapter was
replaced with a defensively hardened implementation.

The updated adapter introduced:

- Explicit socket and readiness-poller ownership.
- Independent resource retirement.
- Readiness-based receive maintenance.
- Independent command and maintenance deadlines.
- Preallocated volume command payloads.
- Efficient unchanged-endpoint reuse.
- Expanded transport diagnostics.

The original persistent connection policy, native
TCP port, socket timeout, command pacing and shared
execution architecture remained unchanged.

The Roku and LG adapters were not modified.

The everyday configuration remained unchanged.

No additional shared TCP module was introduced.

The Denon adapter benefited from the Chapter 16
engineering work without becoming a derivative of
the LG webOS implementation.

### The volume knob gets another tune-up

Two battery-powered production regression sessions
exercised the optimized adapter.

The first also exercised LG WSS control and idle
session retirement.

The second included extended operation and coexistence
with the Roku adapter.

Combined Denon observations included:

| Measurement | Result |
|---|---:|
| Successful volume transmissions | 82 |
| Readiness checks | 13006 |
| Successful receives | 570 |
| Empty-receive exceptions | 0 |
| Transport failures | 0 |
| Connection retirements | 0 |

Representative Denon transmission-path measurements
were approximately 0.90–0.92 ms, excluding independent
receive maintenance.

The second session recorded an average application
loop execution time of approximately 1.68 ms and
an average physical polling gap of approximately
2.90 ms.

The representative application execution measurement
was approximately 25% lower than the original baseline.

These were not identical controlled application workloads.

Nevertheless, the user immediately reported noticeably
improved volume knob responsiveness.

The Monster had become more responsive by doing less.

### DEN-17E — Connection lifecycle qualification

The everyday recipe uses native Denon TCP volume in
the Den and Roku volume control in the Sunroom.

Ordinary room switching therefore exercised adapter
coexistence, but did not qualify replacement of one
Denon receiver connection with another.

Rather than modify the everyday recipe, the earlier
standalone receiver-switching experiment was modernized:

`firmware/tests/test_denon_switching.py`

The experiment directly exercised the production
Denon adapter against both receivers.

| Qualification | Result |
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

**12/12 passed.**

The controlled send failure deliberately invalidated
the underlying socket.

The controlled receive failure temporarily replaced
the readiness helper with one that raised an exception.

Both failures exercised production retirement behavior.

Subsequent explicitly requested volume commands
successfully established fresh connections.

Five connections were established and all five were
retired.

No socket close errors or poller unregister errors
were recorded.

Recovery transmissions completed in approximately
103 ms, consistent with ordinary fresh connection
establishment.

No reboot, automatic command replay or additional
explicit garbage collection was required during
recovery.

The controlled qualification demonstrated the tested
cleanup and recovery behavior without claiming
exhaustive native networking failure coverage.

### The familiar 4096-byte visitor

Both Denon laboratory experiments exhibited residual
heap differences close to 4096 bytes.

| Experiment | Initial heap | Final heap | Difference |
|---|---:|---:|---:|
| Receive-maintenance comparison | 381808 | 377424 | -4384 |
| Connection lifecycle qualification | 382304 | 378160 | -4144 |

An isolated 4096-byte difference had appeared before
the final comparative case's idle measurement phase.

Similar allocation-sized discrepancies had been
observed during earlier CircuitPython networking
investigations.

The observations did not establish a common cause,
permanent resource retention or progressive memory loss.

Having already invested considerable effort in native
networking and memory investigations during Chapter 16,
the decision was made to record the discrepancy rather
than immediately pursue another extended investigation.

Further evidence of progressive degradation or actual
operational consequences would justify revisiting it.

The Monster has learned that not every curious
measurement requires an immediate expedition.

### Denon milestone — Engineering disposition

The Denon optimization was completed with:

- Five successful comparative laboratory cases.
- One production adapter replacement.
- Two successful battery-powered regression sessions.
- Twelve successful connection lifecycle tests.
- No corrective production patches following deployment.

The existing production configuration and CircuitPython
runtime were retained.

The established initial heap setting of 196608 bytes
remained unchanged.

The Denon adapter now complements the LG webOS adapter
as a reference implementation for simpler persistent
TCP command transports.

Detailed implementation and experimental records:

- [Firmware, Network & Clock](FIRMWARE_NETWORK.md), Section 9.
- [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md).
- [Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md).

The principal engineering lesson was not that every
adapter should use the same transport implementation.

It was that successful engineering principles can
transfer between substantially different protocols.

**Inspect. Measure. Understand. Optimize. Qualify.**

**Reuse the lessons. Share the code when it makes sense.**

### Next on the operating table — Roku

The Roku adapter remains operational and unchanged
at the Denon milestone.

Its persistent HTTP connections, encoder-driven volume
holds, physical-button holds and release-recovery
behavior present a different set of transport
requirements.

The next investigation will examine those requirements
independently.

No particular shared abstraction, maintenance interval
or optimization strategy has been predetermined.

Chapter 17 continues.

**One Monster. One Dumb Queue. Less unnecessary work.**

**More CLONK.**

### December 2–3, 2026 — The Monster learns to share HTTP

The Roku investigation began with an operational adapter,
not a broken implementation requiring replacement.

The objective was to identify unnecessary transport work,
improve responsiveness, strengthen failure recovery and
extract genuinely reusable networking mechanisms.

The existing Roku behavior included:

- Persistent HTTP connections.
- Encoder-driven native volume holds.
- Physical navigation and skip-button holds.
- Bounded held-key release recovery.
- Independent one-shot HTTP commands.

Unlike Denon TCP, Roku HTTP requires a complete response
transaction before a connection can safely be reused.

The Denon readiness-based receive-maintenance strategy
therefore was not transplanted indiscriminately into Roku.

The engineering principles transferred.

The protocol implementation remained protocol-specific.

### Comparative HTTP transport investigation

The HTTP efficiency laboratory completed all 80
transactions successfully.

The investigation supported consolidation of outbound
HTTP networking into a shared transport module:

`clonker/net/http_transport.py`

The shared implementation provides:

- Bounded one-shot GET and POST requests.
- Buffered response status processing.
- Explicit persistent connection ownership.
- Complete bounded persistent response processing.
- Connection reuse and endpoint replacement.
- Idle and disconnected-network retirement.
- Defensive failure cleanup.
- Aggregate transport performance instrumentation.

The shared transport does not know about rooms, physical
controls, device action identities or the Dumb Queue.

The Roku adapter retains ownership of ECP command
selection, transport policy and held-key behavior.

The embedded CONFIG HTTP server remains a separate
implementation with different responsibilities.

No global outbound connection manager was introduced.

### The Monster learns not to forget a keyup

The Roku adapter's held-key recovery behavior received
additional defensive attention.

A failed keydown transmission does not necessarily
establish that the remote equipment failed to receive it.

The adapter now preserves sufficient local hold ownership
information to attempt bounded release recovery following
an uncertain keydown outcome.

Volume hold maintenance, physical-button hold maintenance
and persistent connection maintenance are independently
protected.

A failure in one maintenance path must not prevent
another path from performing necessary cleanup.

The existing maximum release-attempt count and paced
retry behavior were preserved.

The encoder-driven volume idle-release interval remained
250 ms.

These changes improve failure containment without
automatically replaying uncertain commands.

A release recovery operation is not a replay of the
original user action.

### HTTP and Roku laboratory qualification

The Clonker Transport Failure & Recovery Laboratory
expanded to include the shared HTTP transport and
production Roku hold behavior.

| Experiment | Result |
|---|---:|
| Comparative HTTP efficiency | 80/80 transactions |
| Deterministic Roku hold recovery | 18/18 checks |
| Controlled HTTP transport recovery | 37/37 checks |
| Live HTTP connection recovery | 18/18 checks |

The deterministic experiments exercised partial
transmissions, fragmented responses, malformed response
framing, deadline enforcement, connection failures,
uncertain held-key state and defensive retirement.

The live experiment used two actual Roku endpoints.

It verified connection establishment, reuse, endpoint
replacement, independent one-shot requests, idle
retirement and explicit recovery following rejection.

Representative live request measurements:

| Connection behavior | Mean duration |
|---|---:|
| Fresh connection | 136.7 ms |
| Reused connection | 36.2 ms |

Connection reuse reduced measured mean transaction
duration by approximately 73.5 percent.

Avoiding repeated TCP connection establishment saved
approximately 100 ms per reused transaction in this
sampled workload.

The experiments qualified the tested behavior without
claiming exhaustive native networking failure coverage.

### An unwelcome visitor from the WSS department

Integrated production regression exposed intermittent
secure WebSocket connection failures involving the newer
LG television.

The failures appeared during some mixed Roku and LG
workloads.

Some Picture Cycle Custom Actions failed to begin.
Others partially completed and left the television
within its settings interface.

Isolated LG operation, Denon activity, ordinary one-shot
HTTP requests and persistent Roku taps produced
successful comparison runs.

Some workloads involving Roku volume or physical-button
holds preceded intermittent WSS failures.

The observations suggested useful experimental
directions but did not establish Roku as the cause.

Failures occurred even after the preceding Roku
persistent connection had been retired.

The Picture Cycle Custom Action also depends upon the
television beginning in the expected interface state.

A partially completed sequence may therefore require
manual restoration of that state before another attempt.

### HTTP and WSS coexistence laboratory

A dedicated standalone experiment was developed:

`firmware/tests/test_http_wss_coexistence.py`

The laboratory exercised six preceding workloads:

- No HTTP activity.
- Generic HTTP taps.
- Persistent HTTP taps.
- Direct persistent keydown and keyup.
- Production Roku physical-button hold helpers.
- Production Roku encoder-driven volume hold helpers.

Each workload was followed by secure LG control and
pointer connection probes.

The initial experiments completed:

- 12 successful WSS probes.
- 120 successful HTTP transactions.

A subsequent experiment used a temporary allocation to
reduce available Python heap toward production levels.

That experiment completed:

- 6 successful WSS probes.
- 48 successful HTTP transactions.

Combined results:

| Measurement | Result |
|---|---:|
| WSS probes | 18/18 |
| HTTP transactions | 168/168 |
| Reproduced intermittent WSS failures | 0 |

The production failure was not reproduced.

The laboratory demonstrated successful coexistence
under its controlled conditions.

It did not reproduce the complete production scheduler,
native allocator history or LG Custom Action sequence.

Reduced Python heap availability alone was insufficient
to reproduce the observed failure.

The investigation remained open.

### Revisiting the Curious Case of 196608

Alternative initial Python heap settings were evaluated
during the integrated WSS investigation.

Both smaller and larger settings produced less favorable
observed behavior than the established deployment
baseline.

The private deployment setting was restored:

`CIRCUITPY_HEAP_START_SIZE = 196608`

The experiments reinforced the practical value of the
existing setting.

They did not establish the precise native networking
allocation mechanism responsible for the differences.

The recurring allocation-sized heap discrepancies
remained recorded observations rather than confirmed
progressive memory leaks.

### Giving WSS another chance

Increasing the WSS connection timeout to eight seconds
did not eliminate the intermittent connection failure.

The subsequent experiment instead permitted one fresh
connection attempt following a qualifying initial
secure connection-stage failure.

The retained experimental policy uses:

- A ten-second total WSS setup budget.
- A four-second connection timeout.
- At most one replacement connection attempt.
- Successful reported retirement of the failed setup.
- Sufficient remaining original setup budget.
- A 500 ms settling interval before replacement.
- Garbage collection before replacement establishment.

Replacement eligibility is restricted to the applicable
initial WSS connection-stage errors.

The original setup deadline remains in effect.

Registration and application commands are not replayed
following uncertain delivery.

No additional execution queue or temporary dispatcher
operating mode was introduced.

The existing synchronous setup operations remain
bounded but can temporarily delay cooperative
application servicing.

Two initial production regression sessions completed
14 Picture Cycles and 98 LG commands without exercising
the replacement-attempt branch.

Those successful sessions therefore did not establish
that the experimental recovery mechanism worked.

Two subsequently observed replacement attempts failed.

The failures were contained without recorded cleanup
errors, and ordinary Sunroom WS operation remained
available.

The connection timeout was subsequently adjusted from
three seconds to four seconds.

Qualification of that latest timing adjustment remained
outstanding at this documentation checkpoint.

The distinction between successful operation and
successful recovery was deliberately preserved.

### The pairing department gets its own office

The LG adapter had accumulated substantial temporary
pairing and credential-verification implementation
alongside its authenticated runtime control behavior.

The device-specific pairing implementation was extracted
into:

`clonker/devices/lg_webos_pairing.py`

The helper owns temporary pairing state, approval
processing, bounded response handling, credential
extraction and pairing lifecycle bookkeeping.

The LG adapter retains its public pairing interface,
runtime registration policy, certificate trust policy
and transport establishment responsibilities.

The existing CONFIG management interface and Clonker
Assisted Paste Utility remain unchanged.

The registration manifest naming was clarified to
distinguish the standard runtime manifest from the
extended manifest used for pairing and WSS registration.

The tested permission contents were preserved.

The extraction reduced the main LG adapter by
approximately 267 lines, or 20 percent.

This was an organizational improvement, not a
demonstrated runtime memory optimization.

Subsequent pairing tests successfully completed approval
on both the ordinary WS and secure WSS televisions.

The Flight Recorder recorded two approvals without
pairing failures, timeouts or cleanup errors.

No active runtime sessions remained at completion.

Post-extraction cancellation, rejection, timeout and
complete new-credential activation qualification
remained outstanding.

### Ordinary Roku taps join the persistent party

Following the shared HTTP transport qualification,
persistent HTTP eligibility was expanded to recognized
fundamental Roku keypresses:

- Home.
- Back.
- Select.
- Play/Pause.
- Mute.

These commands use the ordinary Roku tap execution path.

They do not acquire physical-button hold behavior.

Power commands, unrecognized command mappings and
configured HTTP Custom Action steps retain their
one-shot HTTP execution path.

The typed adapter coordinator recognizes eligible
commands using the configured device type, fundamental
action identity, HTTP method and ECP command path.

The configuration schema, action queue and gesture
timing remain unchanged.

The expanded typed adapter regression completed:

**162/162 assertions passed.**

Initial and final measured free heap were identical:

284688 bytes.

### Battery-powered Roku production regression

A subsequent battery-powered session exercised the
expanded persistent HTTP command eligibility.

The Flight Recorder recorded:

| Measurement | Result |
|---|---:|
| Accepted physical dispatches | 66/66 |
| Successful persistent HTTP transactions | 58 |
| New connections | 22 |
| Reused connections | 36 |
| Connection reuse proportion | 62.1 percent |
| Idle retirements | 22 |
| Persistent HTTP failures | 0 |
| Cleanup errors | 0 |

The retained event history included successful Back
execution through the new ordinary Roku tap path.

Representative reused navigation transactions completed
in approximately 34–40 ms.

The mean physical polling gap during RUN operation was
approximately 2.99 ms.

The operator reported excellent Roku button
responsiveness.

Neither Denon TCP nor LG activity occurred during this
particular session.

The finite Flight Recorder event history did not retain
every individual physical action.

The session qualified the observed Roku workload rather
than complete mixed-adapter operation.

The expanded persistent eligibility was retained.

### Chapter 17 — Documentation checkpoint

The Monster now has three substantially different
operational device adapters demonstrating common
engineering principles:

- Denon persistent TCP command transmission.
- Roku HTTP transactions and native held-key behavior.
- LG authenticated WS and WSS sessions.

The shared outbound HTTP and WebSocket modules provide
reusable transport mechanisms where demonstrated
requirements justify extraction.

Device-specific behavior remains within its respective
adapter.

The documentation was updated to reflect the current
implementation, experimental findings, qualification
boundaries and remaining investigations.

The principal references are:

- [Architecture](ARCHITECTURE.md).
- [Firmware, Network & Clock](FIRMWARE_NETWORK.md).
- [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md).
- [Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md).

The Chapter 17 results supplement rather than replace
the earlier Chapter 16 qualification.

Different categories of laboratory transactions,
software assertions and production observations remain
distinct evidence.

### Beyond the original tune-up

The original Chapter 17 objectives concentrated on
improving the already-operational Denon and Roku
device adapters.

The transport improvements were successful.

However, the improved responsiveness exposed another
interesting opportunity: adapting the behavior of the
volume encoder to actual human rotary gestures.

The Monster was about to acquire a somewhat more
sophisticated relationship with its magnificent
metallic volume knob.

### Adaptive rotary volume control

The existing volume encoder controls two fundamentally
different equipment mechanisms.

Roku implements native held-key repetition.

Denon receives individual volume commands over a
persistent TCP connection.

Applying an identical adaptive algorithm to both
devices would ignore these fundamental differences.

Instead, the shared execution architecture was
extended to convey the original accepted encoder
event observation timestamp.

The individual device adapter interprets that timing
according to its own interaction requirements.

The shared dispatcher remains unaware of the
device-specific adaptation algorithms.

No additional application command queues were introduced.

### Roku — The Attack Zone™

The initial Roku volume behavior used a fixed
idle-release duration.

Although effective, this could produce perceived
volume overshoot, particularly when the operator
slowed or stopped rotating the encoder.

Several timing strategies were evaluated through
actual battery-powered operation.

A shorter fixed minimum improved some interactions
but made other gestures feel less natural.

The final nonlinear algorithm adapts native hold
duration according to observed detent intervals.

For a valid observed interval x in milliseconds:

    duration = 1.5 * x - max(0, 80 - x)^2 / 100

The result is bounded between 60 and 200 ms.

The initial detent uses a conservative 100 ms
idle-release duration.

Rapid rotation enters the nonlinear Attack Zone.

Progressive deceleration permits longer hold
extensions without retaining unnecessary gesture
history after release.

The existing maximum continuous volume hold and
bounded release recovery mechanisms remain intact.

The algorithm does not directly control the
equipment-native repeat rate.

The original observation timestamp reduces the
distortion that would otherwise result from
variable queue and transport execution delays.

Actual hold extension deadlines remain relative
to adapter execution time.

Direction reversal, release and retirement reset
the applicable gesture observation history.

### Roku adaptive qualification

The expanded deterministic hold recovery laboratory
completed:

**24/24 checks passed.**

| Measurement | Result |
|---|---:|
| Initial free heap | 356752 bytes |
| Final free heap | 356704 bytes |
| Heap delta | -48 bytes |

A subsequent production battery session recorded:

| Measurement | Result |
|---|---:|
| Accepted physical dispatches | 124/124 |
| Successful persistent HTTP transactions | 114 |
| New connections | 5 |
| Reused connections | 109 |
| Connection reuse | 95.6 percent |
| Minimum adaptive hold duration | 60 ms |
| Maximum adaptive hold duration | 200 ms |
| Transport failures | 0 |
| Cleanup errors | 0 |

The operator reported that the resulting rotary
behavior was approximately as good as could be
expected from the Roku native hold mechanism.

The nonlinear adaptive algorithm was retained.

### Denon — A different kind of Attack Zone

The Denon adapter does not require inferred
native key-hold duration.

Instead, the opportunity was to adapt individual
volume command transmission pacing.

The existing nominal 50 ms command interval
provided a conservative operational baseline.

The new nonlinear pacing policy progressively
reduces that interval during rapid rotation.

For a valid observed detent interval x between
20 and 80 milliseconds:

    interval = 50 - 25 * ((80 - x) / 60)^2

The resulting command interval is bounded
between 25 and 50 ms.

| Parameter | Value |
|---|---:|
| Nominal command interval | 50 ms |
| Minimum command interval | 25 ms |
| Attack threshold | 80 ms |
| Gesture inactivity reset | 200 ms |

The adapter retains one explicit volume command
per accepted encoder detent.

No synthetic volume increments or momentum
commands are generated.

Direction reversal, inactivity and invalid
observation timing restore conservative pacing.

Transmission eligibility remains governed by
the adapter's monotonic deadline.

The next transmission deadline is established
following successful transmission.

Receive maintenance retains its independent
50 ms scheduling interval.

The theoretical maximum command transmission
rate increases from 20 to 40 commands per second.

This is an adapter pacing limit, not a guarantee
of receiver processing capacity.

### The Curious Case of Missing Acceleration™

Initial production testing did not exhibit the
expected adaptive Denon behavior.

The algorithm appeared correct.

The adapter was operational.

The volume commands were being transmitted.

However, the expected observation timestamps
were missing.

Temporary instrumentation traced the event
timestamp through the execution architecture.

The investigation identified a deployment
inconsistency: an older deployed action module
was not forwarding the observation timestamp.

Redeploying the correct module restored the
expected adaptive behavior.

The temporary instrumentation was subsequently
removed.

This reinforced an important development rule:

Repository correctness and deployed firmware
correctness are separate qualification concerns.

A successful source update does not establish
that every corresponding file has reached the
target device.

### Denon adaptive qualification

The deterministic adaptive pacing laboratory
completed:

**15/15 checks passed.**

| Measurement | Result |
|---|---:|
| Initial free heap | 340176 bytes |
| Final free heap | 339760 bytes |
| Heap delta | -416 bytes |

Qualification included:

- Initial detent behavior.
- Slow rotation.
- Nonlinear attack.
- Progressive deceleration.
- Direction reversal.
- Gesture inactivity reset.
- Missing and invalid timestamps.
- Transmission deadline enforcement.
- Independence from transport execution timing.
- Sustained acceleration.
- Failure containment without command replay.
- Retirement and adaptive diagnostics.

A subsequent production battery session recorded:

| Measurement | Result |
|---|---:|
| Successful TCP volume commands | 116 |
| New connections | 1 |
| Reused connections | 115 |
| Connection reuse | 99.1 percent |
| Adaptive pacing samples | 68 |
| Minimum observed pacing | 25 ms |
| Final observed pacing | 50 ms |
| Mean transmission time | 0.49 ms |
| Maximum transmission time | 0.61 ms |
| Receive operations | 160 |
| Empty receive exceptions | 0 |
| Transport failures | 0 |
| Peak queue depth | 6 |
| Final queue depth | 0 |

The operator reported noticeably improved
responsiveness during rapid rotation while
retaining precise slow-detent control.

The adaptive Denon pacing algorithm was retained.

### Fast to Adapt. Fast to Forget.

The two rotary algorithms establish a common
interaction philosophy without imposing a
common device-specific implementation.

Respond promptly to intentional acceleration.

Retain conservative behavior for precise
individual movements.

Discard gesture history when it no longer
represents the current interaction.

A physical button hold has an explicit release.

A rotary encoder gesture generally requires
inferred termination.

These remain distinct interaction models.

**Fast to Adapt. Fast to Forget.**

**Designed for human gestures, not laboratory rotation.**

**Standardize the plumbing. Personalize the behavior.**

### The Monster stops contemplating its navel

A subsequent code review examined frequently
executed scheduler and physical-control paths.

The objective was to identify meaningful
unnecessary processing and allocation rather
than indiscriminately optimize ordinary Python
language operations.

The action queue previously constructed a
diagnostic status snapshot when the scheduler
only needed to know whether work was pending.

An inexpensive pending-work query was added.

Disabled sleep-management behavior is now
guarded before its operational evaluation.

Inactive physical hold and pending-release
collections are checked before unnecessary
timestamp reads or temporary collection
construction.

These changes reduce avoidable work without
altering the existing execution architecture.

Detailed diagnostics remain available for
their intended observational purposes.

The changes were retained following regression
operation.

No causal relationship between these unnecessary
allocations and the intermittent WSS establishment
failure was established.

Additional defensive review opportunities were
identified in the management HTTP server and
application shutdown paths.

Those opportunities remain separate future
development tasks.

### Meanwhile, the WSS gremlin returns

Intermittent connection establishment failures
continued to affect the newer Den LG television.

The Sunroom LG uses ordinary WebSockets.

The Den LG uses secure WebSockets.

Both operate through the same shared WebSocket
transport machinery, but the secure connection
requires additional native TLS resources and
negotiation.

The Den Picture Cycle Custom Action provided
a useful integrated test because it requires
both authenticated SSAP communication and
pointer navigation.

A partially completed action could leave the
television's Quick Settings interface open.

Subsequent warm actions frequently completed
successfully.

The failures appeared particularly interesting
following connection retirement and extended
inactivity.

However, no single workload or memory condition
consistently reproduced every observed failure.

### HTTP and WSS coexistence investigation

The expanded Roku HTTP implementation initially
appeared to be a possible contributing factor.

A standalone coexistence laboratory exercised
production HTTP and LG transport mechanisms
under controlled workloads.

The experiments included:

- No concurrent HTTP activity.
- Generic one-shot HTTP commands.
- Persistent HTTP commands.
- Native keydown and keyup operations.
- Physical hold behavior.
- Encoder-driven volume holds.
- Reduced available Python heap.

The combined laboratory results were:

| Measurement | Result |
|---|---:|
| Successful LG establishment probes | 18/18 |
| Successful HTTP transactions | 168/168 |

The experiments did not reproduce the intermittent
production failure.

This does not establish that concurrent HTTP
activity can never contribute to native networking
resource pressure.

It does establish that the tested HTTP workloads
were compatible with successful WSS establishment
under the controlled conditions.

A simple direct causal relationship between the
expanded Roku HTTP implementation and the
intermittent WSS failure was not demonstrated.

### WSS establishment recovery

The secure WebSocket establishment policy was
extended with a bounded replacement attempt
following eligible native connection failures.

Recovery eligibility considers:

- The transport type.
- The actual failure stage.
- The native exception identity.
- Successful resource retirement.
- The remaining original operation budget.
- Whether application command delivery has occurred.

The replacement attempt does not renew the
original operation deadline.

A qualified establishment failure may permit
replacement before application transmission.

An uncertain application command is not replayed.

Subsequent observations demonstrated that
replacing only an individual pointer connection
was not always sufficient.

The recovery mechanism was therefore extended
to permit reconstruction of the associated
LG runtime session.

This may include retirement of both connections,
TLS context release, garbage collection, a bounded
settling interval, fresh control registration and
fresh pointer discovery.

Successful production runtime session recovery
was subsequently observed.

Other attempts failed.

The recovery mechanism improves the opportunity
for successful completion but does not eliminate
the underlying establishment failure.

### LG pairing department reorganization

The LG pairing implementation was extracted
into a dedicated device-specific helper:

`clonker/devices/lg_webos_pairing.py`

The primary LG adapter retains its existing
public pairing interface.

The pairing helper owns the device-specific
pairing lifecycle and credential acquisition
behavior.

The browser configuration interface retains
the generic assisted credential-entry mechanism.

Successful pairing approvals were reconfirmed
on both tested LG television generations.

The Clonker Assisted Paste Utility remains
operational.

The extraction was undertaken for maintainability
and clearer responsibility boundaries.

It was not presented as a demonstrated memory
optimization.

### The Natural Resource Lifecycle Laboratory™

The configured Picture Cycle Custom Action
was exercised outside the full production
application using actual adapter and queue
execution mechanisms.

Earlier controlled cases explicitly retired
the runtime connections between experiments.

The natural lifecycle experiment instead
allowed the existing idle retirement policy
to operate during a 300-second serviced
inactivity interval.

Both configured Custom Actions completed
successfully.

The experiment observed:

- Natural control and pointer retirement.
- TLS context release.
- Automatic garbage collection.
- Subsequent cold connection establishment.
- Successful application command completion.

Raw free heap exhibited repeated allocation
and collection cycles.

The laboratory itself performs allocations
and does not reproduce every production
scheduler activity.

The observed heap fluctuations do not
independently establish a memory leak.

### A successful recovery in the wild

A subsequent production Flight Recorder capture
preserved an especially useful WSS recovery event.

The cold Picture Cycle established its SSAP
control connection successfully.

The pointer connection subsequently failed
during establishment with:

    OSError: 119
    EINPROGRESS

The retained raw polling evidence reported
writable status.

The runtime session recovery mechanism
retired and reconstructed the applicable
connections.

The replacement session succeeded.

The original Picture Cycle continued to
completion without replaying an uncertain
application command.

Representative measurements:

| Measurement | Result |
|---|---:|
| Initial pointer connect failure | Approximately 4006 ms |
| Session recovery duration | Approximately 3477 ms |
| Complete cold Picture Cycle | Approximately 11.9 seconds |
| Subsequent warm Picture Cycle | Approximately 3 seconds |

The cold action remained noticeably slow.

Nevertheless, the recovery mechanism had
demonstrated its intended behavior during
actual production operation.

Unfortunately, another interesting failure
had occurred earlier in the same session.

An initial Roku operation appeared to have
failed, but subsequent activity had already
overwritten its detailed rolling log evidence.

This suggested another useful shared
diagnostic mechanism.

### The Native Failure Fingerprinter™

The Flight Recorder preserves a bounded
rolling history of runtime events.

Ordinary activity can overwrite the most
valuable evidence associated with an
intermittent native transport failure.

Chapter 17 introduces:

`clonker/net/failure_diagnostics.py`

The Native Failure Fingerprinter preserves
bounded native transport failure evidence
independently of the rolling logger history.

Captured evidence may include:

- Transport category.
- Connection role.
- Failure sequence and uptime.
- Endpoint and failure stage.
- Native exception identity.
- Numeric errno and recognized symbolic name.
- Bounded exception argument representation.
- Available Python heap.
- Elapsed time and remaining operation budget.
- Wi-Fi connection and signal information.
- Raw socket polling evidence.
- Associated recovery attempt and outcome.

The mechanism does not retain native
exception or socket objects.

It does not own transport resources.

It does not execute recovery.

It requires no periodic polling or
independent filesystem writes.

Diagnostic capture remains best-effort.

Failure to capture diagnostics must not
replace the primary exception or prevent
resource retirement.

### Native error identity

The runtime errno dictionary remains the
primary source of symbolic error names.

Unknown numeric values are preserved.

Supplemental symbolic names require
appropriately qualified evidence.

CircuitPython exception attributes do not
necessarily behave identically to those
of desktop Python implementations.

Deterministic testing identified an
important example: an OSError constructed
with a text argument may expose a textual
errno attribute.

The error identity extractor was hardened
to accept only appropriately typed numeric
values as native errno evidence.

Exception argument formatting was also
bounded to avoid arbitrary object
representation and excessive diagnostic
allocation.

### Failure evidence retention

The fingerprint store retains bounded
initial and recovery records by transport
category.

A new initial failure may replace the
previous retained record for that category.

Successful operations do not automatically
erase retained failure evidence.

Recovery outcomes are associated with
the applicable initial failure sequence.

The Flight Recorder registers the
snapshot provider under:

`native_failure_fingerprints`

This permits important failure evidence
to survive rolling log overwrite.

It does not create an unlimited failure
history or automatically persist evidence
across reboot.

A Flight Recorder capture remains necessary
for persistence across runtime termination.

### Native Failure Fingerprinter qualification

Three focused deterministic laboratories
qualified the new mechanism.

| Laboratory | Passed |
|---|---:|
| test_failure_diagnostics.py | 33/33 |
| test_failure_diagnostics_integration.py | 20/20 |
| test_lg_failure_recovery.py | 15/15 |
| Total | 68/68 |

Qualification included:

- Bounded failure evidence retention.
- Native error identity extraction.
- Bounded exception argument formatting.
- Repeated capture and replacement.
- Snapshot isolation.
- HTTP establishment and response failures.
- WebSocket establishment failures.
- Independent raw and wrapped socket retirement.
- Preservation of primary exceptions.
- Injected diagnostic allocation failures.
- Recovery eligibility and outcome association.
- Flight Recorder retention after rolling log overwrite.

The integration laboratories exercised actual
production transport and recovery code using
controlled simulated dependencies.

They do not establish exhaustive native
network failure coverage or actual
out-of-memory reliability.

The mechanism was integrated into the
shared HTTP and WebSocket establishment
paths and LG recovery reporting.

The Denon TCP diagnostic category remains
reserved for possible future integration.

### The extended battery qualification

Following deterministic qualification,
production firmware was frozen for extended
mixed-adapter battery operation.

The intended qualification included Roku
navigation and volume, Denon volume, room
transitions and cold and warm LG Picture
Cycle Custom Actions.

The session was interrupted when the Den
Picture Cycle failed.

Rather than continue and risk replacing
the newly retained evidence, the operator
captured the Flight Recorder.

The resulting investigation redirected
attention toward native TCP establishment
rather than treating the failure solely
as a TLS problem.

Extended integrated battery qualification
remains incomplete.

### From the WSS gremlin to the TCP Gremlin™

Review of the CircuitPython 10.3.1 native
implementation established an important
distinction.

The conventional SSL connect operation
combines underlying TCP establishment
with TLS negotiation.

An exception reported by this operation
does not necessarily originate in the
TLS negotiation itself.

The native Raspberry Pi socket implementation
can report EINPROGRESS when a finite
connection wait expires while the connection
remains in progress.

The observed approximately four-second
failure duration was consistent with
the configured connection timeout.

This motivated a more direct investigation
of native TCP connection behavior.

It did not establish the ultimate cause
of the intermittent failure.

No network packet capture was available
to independently identify the exact
network-level event.

### LG-17Q.6 — Native TCP Establishment Laboratory

Standalone experiments separated raw
TCP establishment from SSL negotiation.

Successful blocking raw TCP connect calls
consistently returned after approximately
100.6 ms.

This was consistent with the native
implementation's connection wait cadence.

It was not a direct measurement of TCP
handshake duration on the network.

Nonblocking connection initiation returned
in approximately one millisecond or less.

Repeated native connection calls exposed
an observable connection-state progression.

| Numeric error | Observed interpretation |
|---|---|
| 119 | EINPROGRESS |
| 120 | EALREADY |
| 127 | Connected-state guard |

The public runtime errno interface did not
expose a symbolic EISCONN constant.

Numeric error 127 was calibrated against
a known-connected socket.

The resulting interpretation is specific
to the tested native implementation.

It must not be assumed portable without
qualification.

### The curious case of the writable socket

The native connection laboratory also
demonstrated that a newly allocated socket
could report writable polling status before
any connect call had occurred.

Writable status could also be observed
during and after connection establishment.

Consequently, POLLOUT alone is insufficient
to establish successful TCP connection
completion on the tested implementation.

This finding also clarified an important
limitation of the raw polling evidence
retained by the Native Failure Fingerprinter.

Readiness evidence remains valuable.

Its meaning depends on the native socket
state and implementation.

### LG-17Q.7 — Cooperative Connection Laboratory

The next laboratory investigated whether
native TCP establishment could be observed
through short, scheduled calls without
discarding the original socket.

The experimental progression was:

    Allocate raw socket
             |
             v
    Initiate nonblocking connect
             |
             v
    EINPROGRESS
             |
             v
    Observe pending connection
             |
             v
    EALREADY while pending
             |
             v
    Calibrated connected-state guard
             |
             v
    Established original socket

Six conventional and six cooperative TCP
establishment cases completed successfully
across the Den LG and Roku endpoints.

A subsequent HTTP transaction over the
original cooperatively established Roku
socket returned HTTP 200 successfully.

The original socket remained usable.

No replacement connection was required.

This demonstrated the functional feasibility
of separating connection initiation from
connection completion observation.

It also demonstrated an opportunity to
service other application responsibilities
between connection-state observations.

### Separating TCP from TLS

The next question was whether the original
established raw socket could be used for
secure WebSocket communication.

Four experimental establishment paths
were investigated.

| Case | Establishment method |
|---|---|
| E0 | Conventional SSL connect |
| E1 | Preconnected TCP, wrap, SSL connect, then I/O |
| E2 | Preconnected TCP, wrap, then I/O only |
| F | Nonblocking SSL connect and subsequent I/O |

Initial laboratory failures exposed incorrect
assumptions concerning the available native
SSL interface and certificate hostname
configuration.

The laboratory was corrected to retain the
existing production LG certificate policy.

Certificate verification was not disabled.

All four corrected experiments successfully
received HTTP 101 Switching Protocols
responses.

All four reported successful resource
retirement.

The E2 technique was particularly interesting.

### E2 — No SSL connect required

The E2 establishment sequence was:

1. Allocate a raw TCP socket.
2. Initiate nonblocking TCP establishment.
3. Observe successful TCP completion.
4. Wrap the original established socket.
5. Initiate encrypted application I/O.
6. Allow implicit native TLS negotiation.
7. Receive the WebSocket upgrade response.

The SSL connect operation was never called.

Representative E2 measurements:

| Measurement | Result |
|---|---:|
| Initial TCP connect call | 0.702 ms |
| Total TCP observation | 15.900 ms |
| Longest connection observation call | 0.275 ms |
| TLS wrapping | 7.080 ms |
| Encrypted upgrade operation | 451.172 ms |

These are individual experimental observations,
not statistically qualified benchmarks.

The experiment demonstrated that TCP
establishment could be separated from
TLS resource allocation and negotiation.

This potentially permits:

- Independent TCP establishment deadlines.
- Cooperative application service during
  pending TCP establishment.
- Deferred allocation of TLS resources.
- More precise failure-stage classification.
- Continued observation of an original
  pending connection.
- Reusable establishment infrastructure
  for future device transports.

The initial experiment validated the HTTP
101 response status.

Complete WebSocket upgrade validation
remained a final qualification objective.

### LG-17Q.8 — The Cooperative Transport Qualification Laboratory™

The final exploratory laboratory of
Chapter 17 investigated the E2 technique
under repeated establishment, reduced
available heap, controlled termination
and extended inactivity.

Laboratory:

`firmware/tests/test_cooperative_transport.py`

The experiment compared blocking and
nonblocking encrypted I/O after cooperative
raw TCP establishment.

| Parameter | Setting |
|---|---:|
| TCP establishment budget | 6000 ms |
| TLS and upgrade budget | 6000 ms |
| Observation interval | 10 ms |
| Reduced free heap target | 240 KiB |
| Individual native call timing target | 25 ms |
| Extended inactivity interval | 300 seconds |

The reduced-heap experiments approximate
production memory availability without
reproducing production allocation history
or fragmentation.

The 25 ms timing target was an experimental
engineering criterion.

It was not a production real-time guarantee.

### Final cooperative qualification results

| Phase | Functional | Retirement | Timing target |
|---|---:|---:|---:|
| A - Blocking TLS I/O | 3/3 | 3/3 | 0/3 |
| B - Nonblocking TLS I/O | 3/3 | 3/3 | 0/3 |
| C - Reduced-heap blocking TLS | 3/3 | 3/3 | 0/3 |
| D - Reduced-heap nonblocking TLS | 3/3 | 3/3 | 0/3 |
| E - Cancellation and deadline | 3/3 | 3/3 | 3/3 |
| F - Extended inactivity | 2/2 | 2/2 | 0/2 |
| Total | 17/17 | 17/17 | 3/17 |

All fourteen complete connection cases
validated the WebSocket upgrade response.

Validation included:

- HTTP 101 status.
- Upgrade header.
- Connection header.
- Sec-WebSocket-Accept value.
- Rejection of unrequested extensions
  and protocols.

No LG registration or control commands
were transmitted.

The controlled termination cases exercised:

- Cancellation after TCP establishment
  and before TLS allocation.
- Deadline expiration before encrypted I/O.
- Cancellation following an actual pending
  SSL write.

All three completed successfully.

Cancellation of a still-pending raw TCP
connection was not independently qualified.

The laboratory did not establish the
ability to interrupt an already-blocked
native operation.

### Final resource qualification

| Measurement | Result |
|---|---:|
| Initial free heap | 364192 bytes |
| Final free heap | 364176 bytes |
| Overall heap delta | -16 bytes |
| Successful retirement | 17/17 |
| Individual case heap delta | -192 bytes |

Every individual case reported the same
heap delta.

After releasing retained laboratory
objects, the overall collected free heap
remained essentially unchanged.

No significant cumulative Python heap
loss was observed during this run.

These results do not establish the
absence of native resource leakage under
every possible failure condition or
extended production workload.

### Nonblocking SSL does not necessarily mean cooperative SSL

The final laboratory produced an important
functional success and an equally important
timing limitation.

All fourteen complete connection cases
successfully established encrypted
WebSocket communication.

However, none satisfied the experimental
25 ms individual native-call timing target.

This included the nonblocking TLS cases.

The final blocking reference case reported
a maximum simulated service gap of
approximately 482.3 ms.

The retained summary did not identify the
specific longest native operation in
each nonblocking TLS case.

Consequently, fully cooperative TLS
negotiation was not demonstrated.

A nonblocking socket configuration does
not guarantee that every higher-level
native operation returns promptly.

A Python deadline cannot necessarily
interrupt a native call that is already
blocked.

Nevertheless, separating TCP establishment
from TLS remains a potentially substantial
architectural improvement.

The Monster does not necessarily need to
eliminate every blocking operation to
benefit from avoiding multi-second
blocking TCP establishment waits.

### Chapter 17 — Final production baseline

The following production capabilities
were established or improved during
Chapter 17:

- Readiness-based Denon TCP receive
  maintenance.
- Independent Denon command and receive
  scheduling.
- Explicit Denon connection ownership
  and retirement.
- Shared one-shot and persistent HTTP
  transport machinery.
- Expanded persistent Roku command
  eligibility.
- Bounded Roku native hold recovery.
- Adapter-specific nonlinear adaptive
  rotary volume behavior.
- Original event observation timestamps
  conveyed through queued execution.
- Reduced unnecessary idle-loop work.
- Dedicated LG pairing helper.
- Bounded LG WSS establishment recovery.
- Bounded LG runtime session reconstruction.
- Native Failure Fingerprinter with
  Flight Recorder snapshot integration.

The following remain experimentally
demonstrated alternatives rather than
production features:

- Cooperative raw TCP establishment.
- Original pending socket observation.
- Calibrated native connection completion
  interpretation.
- TCP-first TLS establishment.
- Implicit TLS negotiation during
  encrypted application I/O.

The existing production transport
implementation remains the operational
baseline.

### Chapter 17 — Qualification summary

| Laboratory or experiment | Result |
|---|---:|
| Denon receive-maintenance comparison | 5/5 cases |
| Denon connection lifecycle | 12/12 checks |
| HTTP efficiency | 80/80 transactions |
| Roku hold and adaptive recovery | 24/24 checks |
| HTTP deterministic recovery | 37/37 checks |
| HTTP live recovery | 18/18 checks |
| Typed adapter regression | 162/162 checks |
| Denon adaptive pacing | 15/15 checks |
| HTTP/WSS coexistence | 18/18 LG probes; 168/168 HTTP transactions |
| LG natural resource lifecycle | 2/2 Custom Actions |
| Native Failure Fingerprinter | 33/33 checks |
| Failure diagnostics integration | 20/20 checks |
| LG failure recovery | 15/15 checks |
| Cooperative connection laboratory | 12/12 TCP cases; 4/4 corrected TLS upgrades |
| Cooperative transport qualification | 17/17 functional; 17/17 retirement |

These results represent different
qualification scopes.

They must not be combined into an
undifferentiated assertion total or
presented as one exhaustive regression
run.

Deterministic simulation, live equipment
experiments, production Flight Recorder
observations and subjective interaction
assessment provide complementary evidence.

Extended integrated battery qualification
remains incomplete.

### Chapter 17 — Final documentation closure

The final documentation pass updates:

- [Transport Failure & Recovery Laboratory](../firmware/tests/TRANSPORT_FAILURE_LAB.md).
- [Firmware, Network & Clock](FIRMWARE_NETWORK.md).
- [Device Adapter Design](DEVICE_ADAPTER_DESIGN.md).
- [Architecture](ARCHITECTURE.md).
- [README](../README.md).
- Development History.

The documentation distinguishes production
implementation from experimental feasibility
and future engineering objectives.

No additional production firmware changes
are required by this documentation pass.

The experimental laboratories are retained
for comparative qualification of future
CircuitPython releases.

### Chapter 18 — Engineering handoff

The next development chapter should
investigate production integration of
cooperative TCP establishment, initially
targeting LG WSS.

The experimentally demonstrated E2
technique provides a candidate foundation.

It is not yet a selected or qualified
production architecture.

The initial implementation review should
consider:

- Explicit pending raw socket ownership.
- Connection initiation and observation.
- Native connection-state interpretation.
- Monotonic establishment deadlines.
- Cancellation during pending establishment.
- Independent resource retirement.
- Transfer of established socket ownership.
- Deferred TLS resource allocation.
- Independent TCP and TLS failure stages.
- Native Failure Fingerprinter integration.
- Residual native TLS blocking.
- Preservation of original recovery budgets.
- Protection against uncertain command replay.

The shared dispatcher must retain its
ordered execution responsibilities.

Physical event observation and independent
maintenance should remain serviceable
while TCP establishment is pending.

Later application commands must not
overtake an action awaiting establishment.

No additional device command queues
are required.

The exact continuation interface and
shared transport boundaries remain
implementation decisions for Chapter 18.

Avoid introducing a generalized asynchronous
networking framework without demonstrated
requirements.

Initially qualify the mechanism where
its potential value is greatest.

Consider extending it to Roku HTTP,
Denon TCP and future device adapters
only after successful initial production
qualification.

### Remaining development boundaries

The following investigations remain open:

- The underlying intermittent native TCP
  establishment failure.
- Fully cooperative TLS negotiation.
- Extended mixed-adapter battery operation.
- Cancellation during pending TCP
  establishment.
- LG physical navigation button holds.
- Further WebSocket protocol validation.
- Remaining pairing lifecycle regression.
- Emergency Flight Recorder persistence
  under critical memory pressure.
- Defensive management HTTP server cleanup.
- Independent application shutdown cleanup.
- The intermittent CONFIG socket gremlin.
- Qualification of future CircuitPython
  releases.

These are separate engineering objectives.

No common root cause has been established
for all observed networking failures.

### Preserved operational foundation

| Component | Baseline |
|---|---|
| Controller | Raspberry Pi Pico 2 W |
| Runtime | CircuitPython 10.3.1 |
| Configuration | Config v5 |
| Private deployment heap setting | CIRCUITPY_HEAP_START_SIZE = 196608 |
| Execution architecture | One shared dispatcher and Dumb Queue |
| Everyday configuration | Roku and Denon recipe with LG Picture Cycle |
| Roku transport | Shared HTTP with persistent connection reuse |
| Denon volume transport | Persistent TCP |
| LG transport | Authenticated SSAP and pointer WS/WSS |
| Pairing | Integrated Assisted Paste Utility |
| Diagnostics | Flight Recorder and Native Failure Fingerprinter |

The private deployment settings remain
outside the public configuration recipes.

The existing operational firmware remains
the starting point for subsequent work.

### Chapter 17 — The Monster Gets a Tune-Up

December 2-3, 2026.

Chapter 17 began with a relatively modest
objective.

Improve two already-working device adapters
using the lessons learned from the more
complicated LG webOS implementation.

The Monster acquired more efficient
transport mechanisms.

Then it acquired a more responsive
volume knob.

Then it learned to remember important
native failures.

And finally, while investigating a
particularly stubborn network gremlin,
it discovered an alternative way to
establish secure network connections.

The original gremlin has not been evicted.

Fully cooperative TLS remains unqualified.

But the Monster now has considerably
better tools with which to investigate
both problems.

Perhaps the most satisfying outcome
was that none of these developments
required abandoning the original
execution philosophy.

The Monster still has one nervous system.

The individual adapters remain responsible
for their respective equipment behavior.

Shared infrastructure exists where
demonstrated requirements justify it.

The Dumb Queue remains deliberately dumb.

**Inspect. Measure. Understand. Optimize. Qualify.**

**Standardize the plumbing. Personalize the behavior.**

**Fast to Adapt. Fast to Forget.**

**Designed for human gestures, not laboratory rotation.**

**One Monster. One Dumb Queue.**

**Chapter 17 complete.**

The Monster is ready for its next adventure.

**Less unnecessary work. More CLONK.**

---

## Chapter 18 — The Monster Learns to Multitask… Without Growing Another Brain

December 3–4, 2026.

*Interim engineering checkpoint. Chapter remains open.*

Chapter 17 left the Monster with an intriguing
experimental discovery.

TCP connections could be established cooperatively,
and an already-connected TCP socket could subsequently
be upgraded to TLS.

The next question was considerably more ambitious.

Could these discoveries be incorporated into the
production architecture without introducing another
execution engine, another command queue, or a
complicated orchestration mechanism?

The answer became the guiding principle of Chapter 18:

**Cooperative concurrency, not parallelism.**

### The Monster still has one brain

The original architectural constraints remained:

- One CircuitPython interpreter.
- One application dispatcher.
- One Dumb Queue.
- No additional threads.
- No separate network command scheduler.
- No automatic replay of failed application commands.

Pending network operations should be advanced
incrementally while other eligible work continues.

Independent commands may complete in a different
order from their original admission order.

Ordering restrictions should exist only where
demonstrated protocol, resource ownership, or
application dependencies require them.

The dispatcher should nurse pending operations
along rather than wait unnecessarily for them.

### 18B — The Shared Shared Transport™

The experimental cooperative TCP establishment
mechanism from Chapter 17 became a shared production
transport:

    clonker/net/tcp.py

The TCPConnector owns an incomplete TCP connection
until establishment has been confirmed or the
connection attempt has been retired.

Important characteristics include:

- Nonblocking native connection attempts.
- Explicit connection-state interpretation.
- An absolute establishment deadline.
- Independently paced native connection attempts.
- Explicit socket ownership transfer.
- Deterministic resource retirement.

Socket writability alone is not treated as proof
of successful TCP establishment.

The RP2350 connection-state behavior observed
during Chapter 17 remains part of the qualified
platform-specific implementation.

#### TCP-18B.1 qualification

| Measurement | Result |
|---|---:|
| Laboratory cases passed | 12/12 |
| Longest observed native connect call | 1.404 ms |
| Collected heap change across suite | -48 bytes |

The suite exercised LG and Roku endpoints,
ownership transfer, pending cancellation,
deadline expiration, repeated retirement,
and interleaved connection establishment.

This established a useful foundation for
subsequent transport integration.

### 18C–18E — Cooperative LG establishment

The shared WebSocket transport was migrated
to use TCPConnector.

The LG adapter acquired explicit continuation
state for incomplete control and pointer
connection establishment.

The existing WSS recovery policies,
authentication, pairing, and application
command semantics were preserved.

Pairing remained a separate CONFIG-mode
operation using the shared establishment
infrastructure.

The dispatcher was modified to permit an
incomplete operation to remain queued while
independent eligible commands proceed.

An operation requiring continuation retains
ownership of its associated transport resources.

The existing queue task provides command identity.

No second application queue was introduced.

### 18F — Initial integrated hardware qualification

Initial Roku and Denon regression testing
was successful.

The Sunroom LG WS implementation successfully
executed its Picture Cycle custom action.

The Den LG WSS implementation remained more
complicated.

Successful protocol transmission did not always
correspond to the expected visible television
behavior.

Subsequent failures occurred during WSS upgrade
transmission, including approximately ten-second
timeout behavior after raw TCP establishment.

These findings demonstrated that cooperative
TCP establishment alone was insufficient to
guarantee cooperative TLS execution.

### 18H — The Monster investigates TLS

The CircuitPython 10.3.1 SSL and RP2350 socket
implementation was investigated.

Important observations included:

- TLS wrapping does not necessarily complete
  the handshake immediately.
- Encrypted reads and writes can advance
  TLS negotiation.
- TLS operations can request additional
  read or write servicing.
- Nonblocking socket configuration does not
  guarantee a bounded native execution duration.
- Certain native TCP send resource-exhaustion
  paths can continue retrying despite
  nonblocking configuration.

The native source observations identified
plausible explanations for previous failures,
but did not establish their definitive cause.

The shared TLS transport was introduced:

    clonker/net/tls.py

TLSStream provides incremental encrypted
read and write operations, explicit ownership,
deadline enforcement, and resource retirement.

The implementation preserves pending write
buffer identity and progress across retryable
native operations.

#### Standalone TLS qualification

The initial comparative TLS experiment
completed 15 successful WebSocket upgrades.

Pending cancellation and deadline expiration
also passed.

Subsequent shared TLS qualification included
interleaved operations and deliberate heap
pressure.

| Measurement | Result |
|---|---:|
| Successful WebSocket upgrades | 15/15 |
| Total retirement cases passed | 17/17 |
| Collected heap change across suite | -32 bytes |
| Longest observed native TLS I/O call | 1537.8 ms |

The results supported the shared TLS lifecycle
design but explicitly did not demonstrate
bounded native TLS execution.

TLS remains capable of temporarily occupying
the interpreter.

#### Integrated WSS observations

The shared WebSocket establishment path
was migrated to the new TLS transport.

FR 41 documented encouraging production
behavior with successful LG control and
pointer transmission alongside Roku and Denon
activity.

FR 42 subsequently documented another
approximately ten-second WSS upgrade-send failure.

Resource recovery remained encouraging,
but the original intermittent WSS gremlin
has not been eliminated.

Additional failed-stream TLS diagnostics
were introduced to help distinguish prolonged
native calls from repeated cooperative attempts.

Final diagnostic and endurance qualification
remains outstanding.

### 18J — Existing adapters join the cooperative party

The Denon and Roku adapters already worked
reasonably well.

The objective was not to replace their
equipment-specific behavior.

The objective was to share the improved
transport infrastructure and eliminate
unnecessary synchronous waiting.

**Standardize the plumbing. Personalize the behavior.**

#### Cooperative Denon establishment

The Denon adapter was migrated to TCPConnector.

Its established persistent TCP connection,
adaptive transmission pacing, and existing
volume control behavior were retained.

Pending connection establishment can now
be cancelled independently of established
connection maintenance.

FR 43 recorded:

| Measurement | Result |
|---|---:|
| Successful Denon transmissions | 150 |
| Persistent connection reuses | 149 |
| New connections | 1 |
| Longest latest native connect call | 0.916 ms |
| Denon failures | 0 |

The persistent connection remained active
for approximately 311 seconds during the test.

The user reported excellent volume responsiveness.

#### Shared cooperative HTTP

The outbound HTTP implementation was consolidated
around HTTPTransaction and PersistentConnection.

The transport now provides:

- Cooperative TCP establishment.
- Incremental request transmission.
- Incremental response reception.
- Bounded response parsing.
- Persistent socket ownership transfer.
- Independent inactivity and overall deadlines.
- Synchronous compatibility drivers.
- No automatic request replay.

The inbound CONFIG management HTTP server
remains a separate responsibility.

The shared outbound transport does not know
about rooms, action identifiers, encoder
detents, or the Dumb Queue.

#### Cooperative Roku command execution

Ordinary Roku commands, simulated volume holds,
physical navigation and skip holds, and their
associated releases were migrated to the
cooperative HTTP execution path.

The existing release recovery policy was
deliberately retained.

An uncertain keydown delivery still warrants
a matching defensive keyup.

Queue cancellation retires unfinished
command-owned transactions and marks recorded
holds for release.

Maintenance operations advance those releases
without requiring a second application queue.

Explicit adapter shutdown retains a bounded,
best-effort synchronous release path.

FR 46 recorded 69 accepted volume detents,
62 successful HTTP transactions, no network
failures, and no remaining holds or releases.

The user reported improved responsiveness,
excellent individual detent accuracy, and
relatively small remaining skid.

### The Great Roku Volume Experiment™

An interesting comparison with the physical
Roku remote inspired a reconsideration of
the original encoder-driven volume design.

The simulated volume hold algorithm had
been developed partly to compensate for
the expense of individual HTTP commands.

Since those early experiments, the underlying
transport had changed considerably.

Perhaps the original assumptions deserved
another examination.

Three experimental control strategies are
now available through internal adapter settings:

| Volume mode | Brake | Behavior |
|---|---|---|
| keypress | Not applicable | One HTTP keypress per admitted detent |
| hold | fixed | Simulated hold with a fixed release delay |
| hold | adaptive | Simulated hold with nonlinear adaptive braking |

The existing adaptive algorithm remains intact.

The initial hold delay is 100 ms.

Adaptive extensions use a bounded 60–200 ms
release delay derived from observed detent
intervals, with additional nonlinear braking
during faster rotation.

The experimental switches do not alter the
configuration schema or require different
configuration recipes.

The same persistent cooperative HTTP transport
supports all three strategies.

#### Individual keypress observations

Slow rotation and individual detents were
particularly satisfying.

Rapid rotation revealed a different form
of skid.

Instead of waiting for a simulated held
button to be released, the Monster continued
executing previously admitted volume commands.

FR 50 captured this behavior explicitly.

Volume-down commands entered the queue while
previous volume-up transactions continued
to complete.

The queue was faithfully preserving the
requested command sequence.

Unfortunately, the user's hand had already
changed direction.

Hold-related skid had become queue-related skid.

### The Curious Case of main.py

During HTTP optimization, the intended
dispatcher interval and PERF settings did
not agree with the running interpreter.

Windows displayed the expected source,
while direct Pico filesystem reads and
runtime inspection revealed older settings.

A standalone deployment integrity checker
was developed to compare selected deployed
files against authoritative GitHub fingerprints.

A clean directory deployment produced a
successful 15-file integrity audit.

The actual deployment mistake was eventually
identified:

    /main.py          Incorrect deployment destination
    /clonker/main.py  Correct application module

The repository does not contain a firmware
root-level main.py.

The root code.py imports clonker.main.

An incorrectly placed main.py therefore
does not replace the intended application.

Earlier suspicions involving Windows caching,
filesystem synchronization, and maintenance
switch ownership were not established.

The Lenovo was formally acquitted.

The deployment integrity checker nevertheless
proved to be a useful development utility.

### 18J.9 — HTTP performance optimization

The original dispatcher interval was 10 ms.

This was reduced to 2 ms to provide more
frequent cooperative continuation opportunities.

HTTP retry timing was separated from TCP
establishment timing.

PERF collection was enabled, and an optional
periodic reset policy allowed cumulative
measurements to survive until Flight Recorder
capture.

Reducing HTTP retry timing from 10 ms to 2 ms
did not demonstrate a substantial improvement
during the integrated volume experiments.

The response phase continued to dominate
measured HTTP transaction duration.

A standalone comparative benchmark was
therefore developed to isolate the shared
HTTP implementation from the production
application workload.

### The Great HTTP Speed Test™

The standalone experiment compared five
execution strategies using warm persistent
connections to the Sunroom Roku.

Each strategy completed 32 measured
transactions across two rounds, with
the second round reversing test order.

Volume commands alternated direction.

All 160 measured transactions succeeded.

| Execution strategy | Mean transaction | Mean first-response-byte interval |
|---|---:|---:|
| Raw blocking socket | 35.66 ms | 32.57 ms |
| Shared synchronous driver | 37.99 ms | 32.99 ms |
| Cooperative, 10 ms retry | 42.18 ms | 37.15 ms |
| Cooperative, 2 ms retry | 38.61 ms | 33.58 ms |
| Cooperative, 0 ms retry | 37.26 ms | 32.28 ms |

The fastest cooperative strategy completed
transactions within approximately 1.60 ms
of the raw blocking reference.

The longest observed native call was
approximately 36.87 ms for raw blocking
execution and 0.98 ms for the cooperative
zero-retry variant.

The cooperative implementation therefore
preserved opportunities for other work
while approaching the observed underlying
connection performance.

The approximately 32 ms first-response-byte
interval persisted even in the raw reference.

This experiment did not distinguish Roku
processing latency from native networking
latency.

Nor did it establish an absolute throughput
limit for other devices or network environments.

It did establish a practical comparative
baseline for the tested connection.

### HTTP optimization disposition

The shared HTTP engine was updated to
select retry timing per transaction.

| Timing policy | Interim production value |
|---|---:|
| Action dispatcher interval | 2 ms |
| Cooperative HTTP retry delay | 0 ms |
| Synchronous HTTP retry delay | 2 ms |
| TCP establishment retry interval | 10 ms |
| HTTP inactivity timeout | 500 ms |
| HTTP overall timeout | 1500 ms |
| Roku persistent connection reuse window | 1000 ms |

Zero cooperative HTTP retry delay means
no additional transport-imposed waiting.

The existing dispatcher continues to
control servicing opportunities.

Synchronous compatibility drivers retain
explicit retry pacing.

#### Integrated HTTP qualification

| Flight Recorder | Successful keypress transactions | HTTP failures |
|---|---:|---:|
| FR 47 | 70 | 0 |
| FR 48 | 95 | 0 |
| FR 49 | 91 | 0 |
| FR 50 | 110 | 0 |
| FR 51 | 121 | 0 |
| Total | 487 | 0 |

FR 47 and FR 48 used the original
10 ms dispatcher interval.

FR 49 established the verified 2 ms
dispatcher baseline.

FR 50 evaluated the 2 ms HTTP retry policy.

FR 51 qualified the final zero-additional-delay
cooperative retry policy in the Sunroom.

| Measurement | FR 50 | FR 51 |
|---|---:|---:|
| Average HTTP response phase | 43.70 ms | 45.40 ms |
| Average total transaction | 52.15 ms | 50.43 ms |
| Peak queue depth | 4 | 3 |
| Successful transactions | 110 | 121 |

These were manual hardware exercises,
not identical controlled input sequences.

They support the reliability of the
tested execution path but do not establish
a statistically controlled performance
improvement between every policy.

The standalone benchmark remains the
stronger comparative timing experiment.

Individual keypress mode continued to
exhibit substantial skid during rapid
rotation.

The existing adaptive hold strategy
therefore remains a particularly interesting
candidate for further refinement.

All three volume strategies will be retained.

### Chapter 18 — Outstanding investigations

The following items remain open:

- Fixed hold hardware qualification.
- Adaptive hold braking refinement.
- Precise hold release and reversal timing.
- Mixed-adapter cooperative regression testing.
- Physical navigation and skip hold qualification.
- Cancellation and defensive release qualification.
- CONFIG and Test Remote regression testing.
- Synchronous HTTP compatibility qualification.
- Intermittent LG WSS establishment failures.
- Extended battery-powered coexistence testing.
- Occasional extended physical polling gaps.
- Final PERF and scheduler policy selection.

#### Dispatcher ordering review

The current per-pass device-type blocking
mechanism remains deliberately conservative.

Its necessity and scope should be revisited.

Independent commands should not be subjected
to unnecessary ordering restrictions merely
because their adapters share a device type.

Resource ownership during an incomplete
transaction remains a genuine dependency.

Prefer eliminating unnecessary restrictions
over introducing more sophisticated
ordering machinery.

#### Hardware maintenance observation

An intermittent CONFIG switch transition
was associated with the physical battery
assembly contacting switch terminals.

This is a hardware maintenance item.

No software workaround is planned for
the observed electrical contact problem.

#### Diagnostic interpretation

Uncollected free-heap measurements alone
do not establish a persistent memory leak.

Native TLS execution remains capable of
extended interpreter occupancy.

Successful protocol transmission does not
universally establish visible equipment
behavior.

These distinctions remain important during
subsequent qualification.

### 18J.10 — The Great Roku Volume Experiment concludes

Three volume-control strategies were evaluated:

- Individual HTTP keypress commands.
- Native holds with adaptive braking.
- Native holds with fixed braking.

Individual keypress commands exhibited noticeable
backlog and reversal latency during rapid rotation.

Native holds with a fixed 100 ms brake provided
the preferred balance of responsiveness, stopping
behavior, and implementation simplicity.

FR 52 recorded:

- 307 accepted physical dispatches.
- 154 successful persistent HTTP transactions.
- Zero transport failures.
- Peak queue depth of two.
- Complete queue drainage.

Fixed braking is the production preference.

Individual keypress and adaptive braking remain
available as developer-selectable experimental
strategies.

The physical Roku remote still exhibits a faster
volume repeat rate than the tested ECP strategies.

### 18K — The Great HTTP Pipelining Experiment

Two standalone experiments investigated Roku
HTTP/1.1 pipelining:

- test_http_pipelining.py
- test_http_volume_pipelining.py

#### 18K.1 — Read-only query pipelining

The Sunroom Roku successfully returned complete,
correctly ordered responses to pipelined GET
requests.

| Requests | Sequential | Pipelined |
|---|---:|---:|
| 2 | 27.86 ms | 19.01 ms |
| 4 | 98.91 ms | 35.92 ms |
| 8 | 207.43 ms | 62.10 ms |

The eight-request batch achieved approximately
129 responses per second.

#### 18K.2 — The Roku Volume Drag Race

Twenty consecutive VolumeUp commands and twenty
consecutive VolumeDown commands were tested using
both sequential and pipelined HTTP POST requests.

All eighty commands received successful HTTP
responses.

| Batch | Sequential | Pipelined |
|---|---:|---:|
| VolumeUp x20 | 680.08 ms | 580.87 ms |
| VolumeDown x20 | 678.89 ms | 565.46 ms |

Pipelining improved measured command throughput
from approximately 29.45 to 34.90 commands/sec.

The Pico transmitted each pipelined batch in
approximately 1.5 ms, but Roku required nearly
580 ms to finish returning the responses.

Visible volume changes did not approach the
repeat rate of the physical Roku remote.

These findings indicate that the equipment's
command-processing path, rather than client-side
HTTP response waiting alone, accounts for much
of the remaining latency.

The precise internal Roku mechanism is unknown.

Production pipelining integration is declined.

Its modest benefit does not justify outstanding
request tracking, partial-batch failure handling,
or additional stopping and reversal uncertainty.

Preserve both experiments in the Test Kitchen Sink.

**Optimize what we control. Measure what we don't.
Know when to stop.**

### 18L — Dispatcher ordering review

Reviewed the per-pass device-type blocking
mechanism and explicit operation ownership.

The existing barrier remains useful for:

- Denon pacing and incomplete TCP establishment.
- Roku maintenance-owned hold releases.
- LG readiness and session establishment.

Removing the barrier could permit competing
Denon receiver connections to repeatedly cancel
one another.

This is a source-derived risk, not an observed
production failure.

Existing measurements did not demonstrate
significant congestion attributable to the barrier.

Further ordering modifications are officially
deferred. Retain the existing implementation.

### 18M — Physical polling investigation

Repeated Flight Recorder measurements identified
occasional physical polling gaps approaching
160 ms, despite satisfactory everyday operation.

#### 18M.1 — PERF and scheduler isolation

Compared periodic reporting and dispatcher
interval configurations:

| FR | Dispatcher | Reporting | Maximum gap |
|---|---:|---|---:|
| 52 | 2 ms | ON | 159.36 ms |
| 53 | 2 ms | OFF | 159.03 ms |
| 54 | 10 ms | OFF | 163.09 ms |

PERF measurement remained enabled throughout.

Neither periodic reporting nor the faster
dispatcher interval is necessary for the
observed long polling gaps.

Introduced PERF_REPORT_ENABLED to independently
control periodic reporting.

Restored the 2 ms production dispatcher interval
and retained silent, cumulative PERF measurement.

#### 18M.2A/B — Physical driver refinements

Source analysis identified unnecessary work
during normal idle physical polling.

Updated controls/buttons.py:

- Read GPIO state before acquiring a timestamp.
- Avoid timestamps for unchanged stable inputs.
- Preserve existing press and release debounce.

Updated controls/selectors.py:

- Eliminate temporary room-selection lists.
- Avoid unnecessary timestamps for unchanged
  stable or invalid readings.
- Preserve unique-grounding and debounce rules.

Nanosecond timing precision remains unchanged.

Both modifications were deployed and successfully
exercised on the physical Clonker.

FR 53 versus FR 55:

| Measurement | Before | After |
|---|---:|---:|
| Average physical execution | 0.906 ms | 0.609 ms |
| Average physical gap | 2.732 ms | 2.413 ms |
| Average loop execution | 1.630 ms | 1.309 ms |
| Effective physical polling | 366 Hz | 414 Hz |

Observed average physical execution improved
by approximately 32.8 percent.

FR 55 recorded 68 accepted physical dispatches,
89 successful persistent HTTP transactions,
zero transport failures, and a peak queue depth
of one.

These are observational comparisons rather than
strictly controlled performance benchmarks.

The long polling interruptions remain unresolved.
FR 55 recorded a maximum physical gap of 156.71 ms.

#### 18M.2C — The Great Poller Strip-Down Experiment™

December 5, 2026.

Six developer subsystem isolation switches were
introduced in main.py, allowing progressive
restoration of scheduler functionality.

Extensive USB-connected testing failed to reproduce
the characteristic 125–160 ms interruptions.
Battery operation reproduced them, even with
serial logging disabled.

The breakthrough came when deliberate room
selector activity reproduced the problem on USB.

The culprit was device_config.room(), which
revalidated and reconstructed the entire active
configuration merely to retrieve the room name
for the OLED.

A lightweight room_name() accessor eliminated
this unnecessary work. Room-selection logging
was also enhanced to include the configured name.

Hardware comparison:

| Measurement | Before | After |
|---|---:|---:|
| Maximum physical execution | 126.89 ms | 51.33 ms |
| Maximum physical gap | 156.37 ms | 53.19 ms |
| Slow physical executions per 10,000 polls | 4.89 | 0.23 |

The original timing signature was eliminated
during focused hardware testing. Occasional
smaller interruptions remain possible.

All production polling switches were restored.
The isolation switches were retained and the
reusable procedure documented in DEVELOPMENT.md.

The Great Config Gremlin strikes again.

Inspect. Measure. Understand. Optimize. Qualify.

#### 18M.3 — The Monster Remembers™

December 6, 2026.

Introduced a portable CircuitPython Boot History
utility under firmware/boot_history.

The utility executes from code.py independently
of the Clonker application and has no Clonker
module dependencies.

Hardware testing verified:

- Read-only filesystem failure handling.
- Persistent history creation and appending.
- Interpreter reload identification.
- Programmatic reset identification.
- Cold power-cycle persistence.
- Repeated size-based log rotation.

Production retention is two 8 KB files.

Boot History complements the Flight Recorder
by preserving startup evidence across reboots.

No networking or recurring scheduler work
is introduced.

The utility is intended for reuse in other
CircuitPython projects.

### 18N — The Great TLS Gremlin Investigation™

December 6–7, 2026.

The remaining intermittent LG WSS establishment
failure became the subject of focused native
transport investigation.

#### 18N.1 — Improved native failure identification

Extended TLS failure diagnostics to preserve
individual native operation timing, WANT results,
readiness polling, and partial write progress.

Clonker-generated deadline exceptions received
the CLONKER_DEADLINE marker to distinguish them
from native timeout exceptions.

FR 58 established that the characteristic
ten-second failure occurred within a single
native TLS write operation.

Representative measurements:

| Capture | Native TLS I/O |
|---|---:|
| FR 58 | 10,005.464 ms |
| FR 59 | 10,005.464 ms |
| FR 60 | 10,005.372 ms |
| FR 62 | 10,005.400 ms |

The measured spread was approximately
92 microseconds.

CircuitPython 10.3.1 source inspection identified
a potentially relevant native TCP send retry
loop in the Raspberry Pi socketpool implementation.

The underlying causal mechanism remains
unconfirmed.

#### 18N.2 — The Great LG Gremlin Hunting Laboratory™

Introduced the standalone investigation utility:

    firmware/tests/test_lg_gremlin_hunt.py

The laboratory exercises secure control and
pointer establishment without issuing visible
television commands.

Initial standalone testing completed eight
sessions and sixteen secure WebSocket
establishments without reproducing the
characteristic ten-second stall.

One trial exhibited substantially extended
cooperative handshake waiting, but not the
characteristic native blocking signature.

The laboratory was retained for future
controlled investigation.

Further attempts to artificially reproduce
the intermittent condition were deprioritized
in favor of natural production encounters.

#### 18N.3 — The Great Clonker Gremlin Ambush™

Rather than continually attempting to manufacture
the failure, the Clonker was equipped to recognize
and investigate naturally occurring encounters.

The Gremlin Detector™ identifies qualifying
native TLS establishment failures and displays:

    LG: UH OH!
    TRY AGAIN

The operator initiates any subsequent retry.

No automatic application command replay,
background LG probes, or additional independent
scheduler was introduced.

FR 59 verified natural detection and recurrence.

#### 18N.3B — The First Sledgehammer™

Introduced an optional cooperative 500 ms
settling interval between confirmed TCP
establishment and TLS wrapping.

The intervention was armed following a
qualifying gremlin encounter.

FR 60 verified successful activation of the
intervention, followed by recurrence of the
characteristic native TLS failure.

The mechanism was retained as an experimental
option.

#### 18N.3C — The Second Sledgehammer™

Introduced an optional preliminary raw TCP
connection and clean retirement before normal
secure WebSocket establishment.

The existing shared TCPConnector was reused.

FR 62 verified:

- Three natural gremlin detections.
- Two successful preliminary TCP connections.
- Two successful preliminary socket retirements.
- Two subsequent gremlin recurrences.
- Zero successful WSS recoveries.
- Zero reported socket cleanup errors.

The latest preliminary TCP operation completed
in 21.3 ms.

Successful raw TCP establishment and retirement
did not prevent the subsequent native TLS stall.

Neither experimental intervention demonstrated
effective recovery in the captured trials.

#### 18N.4 — Operational disposition

Repeated operator observations indicated that
a Clonker software reboot could temporarily
restore successful LG WSS operation without
rebooting the television.

The condition also occurred shortly after
a fresh Clonker startup.

A television-side trigger and a client-side
native networking failure remain compatible
hypotheses.

Delayed manual recovery remains an open
investigative opportunity.

A Wi-Fi radio reset intervention was considered
but not implemented.

Production policy:

    GREMLIN_RECOVERY = 'none'

Both experimental sledgehammers remain available.

The Gremlin Detector remains operational.

The failure is now positively recognizable
rather than inferred from equipment response
delay.

#### 18N.5 — LG firmware baseline

Both televisions were checked for available
firmware updates on December 6, 2026.

| Equipment | Den | Sunroom |
|---|---|---|
| Model | LG C6H OLED | LG G1 OLED |
| Screen size | 77 inches | 65 inches |
| Firmware | 43.21.98 | 03.53.45 |
| Firmware update available | No | No |
| Automatic updates | Disabled | Disabled |
| Runtime transport | WSS | WS |
| Port | 3001 | 3000 |
| Characteristic TLS gremlin | Observed | Not observed |

Pending Den webOS application updates were
installed. Television firmware was unchanged.

The two televisions provide useful comparative
platforms, but differences in hardware generation,
firmware, and encryption requirements prevent
a strictly controlled comparison.

#### 18N.6 — Alternative TLS investigation

Preliminary research identified several
alternative TLS implementations:

- TLS Lite NG.
- TinyTLS.
- BearSSL.
- wolfSSL.

TinyTLS was identified as a particularly
interesting standalone feasibility candidate
because of its small Python implementation
and stated MicroPython support.

Its TLS 1.3-only implementation, restricted
cipher support, and authentication limitations
require further investigation.

CircuitPython compatibility has not been
established.

LG platform documentation indicates TLS 1.3
support on recent webOS generations, but
compatibility of the local secure WebSocket
listener remains unverified.

An alternative TLS implementation would
still potentially encounter the same underlying
native TCP socket limitations.

No alternative TLS implementation was
integrated into production.

### Chapter 18 — Final architectural disposition

The Monster has acquired shared cooperative
TCP, TLS, WebSocket, and HTTP infrastructure.

Existing equipment-specific control behavior
has largely been preserved.

The Great HTTP Speed Test is complete.

The Great Roku Volume Experiment and HTTP
Pipelining Experiment are complete.

Roku native holds with fixed braking remain
the preferred everyday volume strategy.

Denon persistent TCP and adaptive pacing
remain operational.

Physical driver refinements and room-selection
optimization have been hardware verified.

The Great Poller Strip-Down Experiment is
complete.

The Monster Remembers portable Boot History
utility has been implemented and qualified.

Further dispatcher ordering modifications
remain deferred.

The TLS Gremlin is positively identifiable
but its underlying cause remains unresolved.

Extended integrated regression and everyday
battery-powered qualification remain ongoing.

Chapter completion does not imply exhaustive
regression coverage or elimination of all
native networking defects.

### Chapter 19 — Proposed investigation

**The Monster Gets a TLS Transplant?**

Initial investigation will remain standalone
and independent of production integration.

Proposed sequence:

1. Determine the Den LG secure listener's
   actual TLS protocol and cipher capabilities.
2. Investigate TinyTLS dependencies and
   CircuitPython compatibility.
3. Attempt standalone TLS establishment
   on the Raspberry Pi Pico 2 W.
4. Measure memory requirements, native
   execution boundaries, and cooperative
   operation.
5. Attempt standalone secure WebSocket
   establishment if feasible.
6. Evaluate security and authentication
   requirements before considering any
   production integration.

The existing production transport architecture
provides a natural boundary for future TLS
implementation experiments.

No production TLS replacement is assumed.

### Chapter 18 — Closing philosophy

Optimize what we control.

Measure what we don't.

Know when to stop.

**Cooperative concurrency, not parallelism.**

**Inspect. Measure. Understand. Optimize. Qualify.**

**Standardize the plumbing. Personalize the behavior.**

**Fast to Adapt. Fast to Forget.**

**One Monster. One Dumb Queue.**

### Chapter 18 — Completion

December 7, 2026.

Chapter 18 is formally closed.

The production architecture and experimental
findings are documented.

The deployment integrity utility remains
available, but refreshing its reference hashes
has been deliberately deferred.

Its existing reference set must not be treated
as the final Chapter 18 deployment baseline.

Extended everyday qualification continues.

The unresolved native TLS failure and standalone
alternative TLS investigation carry forward
into Chapter 19.

**The Monster Learns to Multitask...
Without Growing Another Brain.**

**Chapter 18 complete.**

---

## Chapter 19 — The Monster Gets a TLS Transplant?

**December 7–8, 2026**

### Alternative TLS investigation

TinyTLS was investigated as a potential
alternative to CircuitPython's native TLS
implementation.

Standalone experiments were conducted before
considering production integration.

The investigation subsequently shifted toward
the underlying native TCP transport.

Standalone TCP pressure experiments reproduced
short native transmission stalls resembling
some characteristics of the production failure.

These observations became informally known
as the Baby Gremlin.

The complete production failure signature
was not conclusively reproduced.

### TCP observation and throttling

A shared TCP proxy was introduced to improve
visibility into native socket behavior.

An optional TCP send throttle was implemented
as a reusable transport mechanism.

Fixed transmission pacing improved some
production WSS behavior but did not eliminate
the underlying intermittent failure.

Adaptive throttling was implemented as an
available policy but was not enabled in the
production baseline.

The production throttle policy ultimately
used a fixed 50 ms interval for:

- LG secure WebSocket transmission.
- CONFIG server response transmission.

Denon and Roku retained their independent
application-level pacing policies.

### Chapter 19 outcome

TinyTLS replacement was deferred.

The production transport architecture remained
intact.

The investigation increasingly focused on
native TCP behavior, resource availability
and connection lifecycle management.

---

## Chapter 20 — Hunting the TCP Gremlin

**December 8–9, 2026**

### Standalone investigation

The E10 experimental series investigated
native TCP behavior independently of the
production Clonker application.

Experiments examined:

- Concurrent TCP connections.
- Receiver backpressure.
- Bidirectional traffic.
- Receive-side pressure.
- Connection termination.
- Repeated connection creation and retirement.
- Recovery of existing and newly created sockets.

The E10.7 experimental baseline was preserved.

Intermittent connection termination anomalies
were observed, but the complete production
ten-second Gremlin was not conclusively
reproduced in isolation.

The detailed experimental record resides in:

[TCP Gremlin Investigation](TCP_GREMLIN_INVESTIGATION.md)

### Native CircuitPython source investigation

Source inspection identified a native RP2
TCP transmission retry loop capable of
producing approximately ten seconds of
execution delay.

The loop contains up to 200 retry iterations
with 50 ms delays.

Production Flight Recorder observations
exhibited a remarkably consistent native
send duration of approximately 10004 ms.

A conditional false-success defect was also
identified through source inspection.

The relationship between these source-level
findings and the observed production failures
remains unconfirmed by native instrumentation.

The underlying resource-pressure trigger
remains unresolved.

### Production transport experiments

#### L1 — WSS connection retention

Voluntary idle retirement of healthy WSS
connections was disabled experimentally.

The policy remains enabled.

The production Gremlin remained possible
without voluntary idle connection retirement.

#### L2 — The Monster Takes Its Time

Optional blocking transmission was introduced
through the shared TCP, TLS and WebSocket
transport mechanisms.

The production WSS write timeout was set
to one second.

Initial qualification produced encouraging
results, including extended successful
Picture Cycle operation.

Subsequent failures established that the
characteristic native stall remains possible
with blocking transmission enabled.

The experimental policy remains enabled.

#### D1 — The Denon Gets Promoted

Recognized Denon HTTP command representations
were translated internally into native
persistent TCP commands.

Extended native command support includes:

- Volume.
- Mute.
- Quick Select.
- Supported sound mode selection.

Existing configuration and recipe compatibility
was preserved.

Unrecognized HTTP commands retain their
existing HTTP execution path.

Functional regression testing passed.

The extended Denon TCP policy remains enabled.

### Runtime recovery investigation

Identical TCP module replacement through
the USB deployment workflow was followed
by successful Picture Cycle operation.

The cause of that recovery was not established.

The observation motivated further examination
of application reload, processor reset and
native networking cleanup behavior.

#### R3 — The Monster Reboots Without Rebooting

The manual recovery handshake gained an
optional supervisor.reload() execution path.

The supervisor reload policy was enabled
and functionally verified.

The existing Flight Recorder persistence
operation remains part of the handshake.

The software sleep and wake mechanism
remains unchanged.

Persistent Boot History was extended with
USB state, serial state, automatic reload
state, processor uptime and Python heap
diagnostics.

These additions confirmed the distinction
between processor reset and application reload.

Superior long-term recovery reliability
has not been established.

### Platform considerations

Alternative microcontroller runtimes and
Linux-based hardware were considered as
potential future development directions.

The existing architecture was judged worth
preserving independently of the underlying
runtime.

Migration was not authorized.

The project remains committed to simple
product behavior, bounded complexity and
shared transport mechanisms with appropriate
device-specific policies.

### Chapter 20 — Completion

December 9, 2026.

Chapter 20 is formally closed.

The production Gremlin remains unresolved
but substantially better characterized.

The successful production improvements,
standalone experiments, diagnostic findings
and unresolved questions are preserved.

Further CP 10-specific investigation is
suspended pending CircuitPython 11
qualification.

The production baseline remains:

- Raspberry Pi Pico 2 W.
- CircuitPython 10.3.1.
- Clonker Config v5.
- Initial heap setting of 196608 bytes.
- Shared cooperative transport architecture.
- One dispatcher and one Dumb Queue.
- Fixed WSS and CONFIG transmission throttling.
- WSS connection retention.
- Optional blocking WSS transmission.
- Extended Denon native TCP execution.
- Supervisor reload manual recovery.
- Flight Recorder and Failure Fingerprinter.
- Extended persistent Boot History.

The deployment integrity reference hashes
have not been refreshed as part of this
chapter closeout.

**Chapter 20 complete.**

---

## Chapter 21 — The Monster Gets a New Brain

**Immediate development priority — December 9, 2026**

CircuitPython 11.0.0 qualification takes
precedence over further CP 10-specific
networking experimentation.

The initial qualification strategy is:

1. Perform a source-level compatibility audit.
2. Establish a complete and reversible
   CP 10.3.1 deployment baseline.
3. Install CircuitPython 11 for Pico 2 W.
4. Attempt to operate the existing Clonker
   application without modification.
5. Perform integrated functional regression
   testing.
6. Perform extended networking reliability
   qualification.
7. Reassess existing transport accommodations
   only after establishing the new baseline.

Existing configuration, libraries, pairing
credentials, transport policies and diagnostics
should be preserved wherever compatible.

The new runtime must not be presumed to
correct the unresolved production Gremlin.

Alternative platform migration and further
native CP 10 experiments remain deferred.

No application refactoring is implied by
the platform upgrade.

### CircuitPython 11 — Initial qualification

December 9, 2026.

CircuitPython 11.0.0 was installed on the
existing Raspberry Pi Pico 2 W.

A complete CP 10.3.1 deployment backup
was established and verified before
the platform upgrade.

The source-level compatibility audit
identified changes to the CYW43 driver,
Pico SDK, native socket handling, TLS
cleanup and runtime lifecycle behavior.

The pinned lwIP and mbedTLS revisions
remain unchanged between the two
qualified runtime versions.

The existing production architecture
and transport policies were preserved.

The private initial heap setting of
196608 bytes remains in use.

The native CircuitPython web workflow
remains explicitly disabled.

The existing Clonker boot.py, configuration,
pairing credentials and diagnostic
mechanisms were retained.

#### Application compatibility

One application compatibility modification
has been required to date.

The persistent HTTP response header parser
was converted to byte-oriented parsing
after the existing latin-1 encoding
operations failed under CircuitPython 11.

No device-specific protocol changes
or architectural refactoring were required.

#### Functional qualification

Successful functional testing includes:

- SERVICE and DEVICE boot behavior.
- Wi-Fi association and hostname configuration.
- Persistent Boot History.
- Physical buttons and rotary encoders.
- Room selection and OLED operation.
- Roku persistent HTTP execution.
- Roku native navigation and volume holds.
- Denon persistent TCP execution.
- Denon volume, mute and Custom Actions.
- Sunroom LG unencrypted WebSocket execution.
- Den LG encrypted WebSocket execution.
- Entertainment system power transitions.
- Clonker CONFIG server operation.
- Configuration persistence.
- Manual supervisor reload handshake.
- Flight Recorder persistence and download.

Functional compatibility has been
demonstrated.

Extended networking reliability
qualification remains incomplete.

#### The Gremlin survives

The characteristic native TCP transmission
stall remains reproducible under
CircuitPython 11.

Flight Recorder captures 88 through 95
substantially expanded the investigation.

The failure was observed in:

- Established LG WSS transmission.
- WSS control connection establishment.
- WSS pointer connection establishment.
- CONFIG HTTP GET response transmission.
- CONFIG HTTP POST response transmission.

CONFIG-only testing reproduced the
characteristic failure following a
physical power cycle without LG, Roku
or Denon communication.

TLS and WebSocket activity are therefore
not necessary prerequisites for reproduction.

Native TCP transmission durations remain
remarkably consistent at approximately
ten seconds.

Source inspection identified a native
CircuitPython TCP send retry loop that
permits up to 200 iterations with
50 millisecond delays following lwIP
resource allocation failures.

A potential false-success return path
was also identified.

These findings provide a plausible
explanation for the observed failure
signature but do not establish the
underlying trigger.

#### Recovery qualification

The following recovery levels were defined:

1. Retire the affected connection.
2. Reinitialize the affected transport.
3. Reinitialize the Wi-Fi interface.
4. Reload the application supervisor.
5. Perform a physical power cycle.

Existing CONFIG connection retirement
and complete transport restart were
tested without successful recovery.

Supervisor reload has demonstrated
inconsistent recovery effectiveness.

Physical power cycling has restored
operation in observed tests.

Wi-Fi interface reinitialization
remains unqualified.

No additional automatic recovery
mechanisms were introduced.

#### Hardware qualification

The possibility of an individual
Pico 2 W hardware defect has not
been eliminated.

The native software failure signature
may represent the response to an
underlying hardware, electrical or
software condition.

A replacement Raspberry Pi Pico 2 W
was ordered to permit controlled
hardware comparison.

The replacement board will be designated:

- Hostname: clonker-pico2.
- Independent DHCP address reservation.
- CircuitPython 11.0.0.
- Identical Clonker application.
- Identical configuration and transport policies.
- Existing Clonker battery and peripherals.

The original Pico will be retained
without modification to permit
straightforward hardware rollback.

No additional application changes
are planned before this comparison.

#### CP 11 deployment baseline

A complete CP 11.0.0 deployment backup
was established on the development
workstation.

Backup verification results:

- 173 files.
- 18 directories.
- Zero SHA256 file mismatches.
- Persistent SHA256 manifest.
- Preserved CP 11.0.0 UF2 image.

The existing CP 10.3.1 rollback
baseline remains intact.

The CP 11 backup preserves the
original hostname and configuration.

The replacement hostname will be
assigned during deployment to the
replacement hardware.

### Chapter 21 — Replacement hardware qualification

December 9–10, 2026.

The replacement Pico 2 W was deployed
with CircuitPython 11.0.0 and the
existing Clonker application.

The original Pico and verified CP 10
and CP 11 deployment backups remain
available for rollback.

The replacement board uses hostname
`clonker-pico2`.

Initial Roku, Denon and physical
control qualification was successful.

The production CONFIG Gremlin was
subsequently reproduced on the
replacement board under both battery
and USB-only operation.

This substantially weakens the
individual defective Pico and battery
power supply hypotheses.

Shared platform, software, electrical
and network conditions remain possible.

### Chapter 21 — CONFIG blocking-write experiment

C1 introduced optional blocking writes
to the CONFIG server using the existing
shared TCP send helper.

Both nonblocking and one-second
blocking writes reproduced the full
Gremlin.

FR99 and FR100 retained the
characteristic approximately
10-second native TCP send stall.

Blocking writes did not eliminate
the failure.

The CONFIG write timeout remains
at 1.0 seconds for subsequent
controlled experiments.

### Chapter 21 — Systematic subtraction

Previous standalone networking tests
had not reliably reproduced the
complete production Gremlin.

The investigation therefore shifted
toward subtracting production
configuration processing while
preserving the network workload.

Permanent developer isolation controls
were introduced.

Load and save validation remain
mandatory.

#### S1 — Runtime revalidation

Repeated validation of the active
configuration was disabled.

FR101 recorded 39 successful manual
CONFIG refreshes before failure.

#### S2 — JSON-free configuration copying

The JSON serialization/deserialization
round trip used to copy the active
configuration was replaced with
recursive Python container copying.

Independent configuration copies
remain mandatory.

FR102 recorded 100 successful manual
CONFIG refreshes without failure.

#### Automated CONFIG workload

A reusable workstation utility was
introduced:

`firmware/tests/host/config_refresh_test.py`

The utility repeatedly requests:

- GET /
- GET /api/clock
- GET /api/config

Each response is checked for HTTP
success, complete body length and,
where applicable, valid JSON.

The utility supports configurable
iteration counts and pauses.

Testing stops on the first failure.

The sequential request workload is
an approximation of a browser refresh,
not an exact browser simulation.

Automated reproduction of the full
production Gremlin was established.

#### JSON copying reversal experiments

FR103:

- JSON copying disabled.
- 73 successful automated refreshes.
- Failure on refresh 74.

FR104:

- JSON copying enabled.
- 100 successful automated refreshes.
- No observed failure.

FR105:

- JSON copying enabled.
- 300-refresh target.
- 12 successful automated refreshes.
- Failure on refresh 13.

The substantial run-to-run variability
demonstrated that a single successful
100-refresh experiment was insufficient
to establish a correction.

JSON copying is neither necessary
nor sufficient to produce the observed
failure.

#### S3 — Configuration revision caching

The active configuration revision
was cached.

The existing canonical serialization
and FNV-1a revision algorithm were
preserved.

The cache is invalidated when a new
active configuration is published.

Explicit revision calculations for
supplied configurations remain
independent.

FR106:

- 62 successful automated refreshes.
- Failure on refresh 63.
- Average retained successful CONFIG
  construction time approximately
  62.6 milliseconds.

The Gremlin survived despite a
substantial reduction in runtime
configuration processing.

#### S4 — Serialized CONFIG payload caching

The encoded CONFIG response payload
was cached in web.py.

Cache validity depends upon the
active configuration revision and
filesystem writability.

The cache is released before
configuration saves and when the
CONFIG server stops.

Existing HTTP transmission behavior,
chunk sizes, pacing and socket
timeout settings were retained.

FR107:

- 300 successful automated refreshes.
- 900 successful HTTP transactions.
- Zero observed refresh failures.
- Test duration 1789.5 seconds.
- CONFIG response size 10310 bytes.
- Normal CONFIG send count 11.
- Retained CONFIG construction times
  approximately 1.1–1.2 milliseconds.

This represents the strongest
successful CONFIG stress test
recorded to date.

#### Configuration processing results

Observed representative successful
CONFIG response construction times:

| Experiment | Build time |
| --- | ---: |
| S1 — JSON copying | 431.5 ms |
| S2 — Recursive copying | 365.0 ms |
| S3 — Cached revision | 62.6 ms |
| S4 — Cached payload | 1.2 ms |

S4 reduced observed construction
time by approximately 99.7 percent
relative to S1.

These optimizations provide
independent architectural value
regardless of the eventual Gremlin
root cause.

The successful S4 run does not
establish a permanent correction.

### Chapter 21 — Production checkpoint

The production application is
provisionally frozen at S4.

Current isolation controls:

- RUNTIME_REVALIDATION_ENABLED = False
- JSON_CONFIG_COPY_ENABLED = False
- REVISION_CACHE_ENABLED = True
- CONFIG_RESPONSE_CACHE_ENABLED = True

The CONFIG write timeout remains
at 1.0 seconds.

Production regression testing of
configuration saves, revision-conflict
protection, cache invalidation,
device adapters and battery operation
is deferred.

The LG WSS Gremlin remains unresolved.

Deployment integrity reference hash
updates remain deferred.

### Chapter 21 — Standalone investigation

The next investigation will examine
the relationship between persistent
storage I/O, memory allocation and
native TCP transmission.

A standalone test independent of
the Clonker application is proposed.

Four workload modes:

- A: Stream a fixed file from flash
  using a reusable read buffer.
- B: Cache the file in RAM once and
  repeatedly transmit it.
- C: Reload the entire file into a
  new buffer before each transmission.
- D: Allocate and populate a new
  payload from a RAM-resident source.

The test will use identical payload
content and controlled transmission
parameters across modes.

An independent workstation receiver
will verify actual delivered data
rather than relying exclusively on
native socket send return values.

No JSON, HTTP, TLS or Clonker
application imports are required.

The objective is a minimal,
repeatable standalone reproduction
suitable for external CircuitPython
developer investigation.

S5 elimination of the remaining
runtime clock JSON serialization
is deferred.

### Chapter 21 — E12 standalone TCP investigation

The standalone receiver verified delivered payloads independently of the Pico's socket send return values. Four workload modes were exercised without the production application, HTTP, TLS or JSON.

| Mode | Workload | Result |
| --- | --- | --- |
| B | Cached RAM payload | 1,000 / 1,000 |
| A | Flash streaming | 1,000 / 1,000 |
| C | Whole-file allocation | 1,000 / 1,000 |
| D | Fresh RAM payload copy | 776 / 1,000; EINPROGRESS |
| D repeat | Same workload without reboot | 1,000 / 1,000 |

Across these runs, 4,776 connections delivered 48,676,992 verified bytes in 47,760 sends. The classic approximately ten-second native TCP Gremlin was not reproduced. The isolated EINPROGRESS error was not classified as the Gremlin.

The second S4 production stress run also completed 300 CONFIG refreshes. FR107 and FR108 together represent 600 successful refreshes and 1,800 HTTP requests with performance instrumentation enabled. This supports retaining the cached CONFIG response, but does not prove the underlying transport defect is corrected.

### Chapter 21 — LG runtime allocation and polling optimizations

The investigation shifted toward reducing avoidable runtime allocations and native socket activity in the LG adapter and shared WebSocket transport.

- LGO1: Cache resolved LG device information instead of repeatedly resolving and validating it.
- LGO2: Cache bounded pointer button payloads (32 entries).
- LGO3: Initially cache registration payload components; subsequently superseded by LGO8.
- LGO4: Initially cache static SSAP command suffixes; subsequently superseded by configuration-time preparation in LGO8.
- LGO5A/B: Avoid incomplete frame parsing and redundant socket timeout configuration on TLS reads.
- LGO5C/D: Pace WSS receive polling at 20 ms for active control requests and 100 ms for idle control and pointer connections, with immediate polling when a request becomes pending.
- LGO7A: Reduce WebSocket upgrade response copying and release temporary request and header buffers earlier.

FR114–116 showed a reduction from approximately 282 empty receive exceptions per 1,000 LG polls to approximately 58–60, or roughly 79 percent. Successful Picture Cycles continued on both LG transports. The receive pacing changes were retained.

FR109, FR112 and FR113 demonstrated that the Gremlin can occur during WSS upgrade transmission, before runtime LG JSON registration or SSAP command construction. FR109 followed a cold battery idle period. FR110 and FR111 completed their corresponding immediate and delayed tests successfully. Idle time alone is therefore not a sufficient trigger.

Occasional visually silent LG operations were also observed without a recorded transport failure. SSAP acknowledgments and successful pointer sends do not independently establish that the television performed the intended UI action. Further first-runtime-SSAP diagnostics remain deferred.

### Chapter 21 — Native heap investigation (N1 / E13)

CircuitPython 11 source inspection established that the private CIRCUITPY_HEAP_START_SIZE setting specifies the initial VM heap allocation, not a hard upper bound. Additional VM heap areas can be allocated from the native heap. Entirely empty additional areas may subsequently be released.

The automatic split-heap allocator may request a new area comparable to the existing heap size, subject to the largest available native allocation. On this build, gc.mem_free() includes existing GC free space plus the maximum new split allocation. It must not be interpreted as a direct measurement of contiguous Python heap space or native networking headroom.

The RP2350 port uses an outer native allocator for VM heap areas and dynamic lwIP allocations. Native allocation pressure is therefore a plausible interaction, but no direct measurement established that it caused the Gremlin.

E13.1–E13.3 explored heap growth and staged release through the REPL. One manual allocation sequence retained an expanded combined heap signature until the remaining allocations were released. Automated E13.4 and E13.4B did not reproduce that retention pattern and each completed 70 verified TCP transfers.

E13.5 tested fresh TCP connections with three initial heap settings, using a controlled receiver and 1,024-byte payloads:

| Initial heap | Verified transfers | Maximum send time |
| --- | --- | --- |
| 196,608 bytes | 30 / 30 | 0.732 ms |
| 131,072 bytes | 30 / 30 | 0.732 ms |
| 262,144 bytes | 30 / 30 | 0.702 ms |

E13.4/B and E13.5 together completed 230 verified transfers (235,520 bytes) without a classic Gremlin. E13.5D was not performed. The production initial heap setting was restored to 196608 and the board physically restarted.

These results did not establish a preferred alternative heap size or a standalone reproduction. Native allocator instrumentation in a custom CircuitPython build remains a possible future investigation.

### Chapter 21 — CONFIG allocation failure isolation (R-series)

A separate CONFIG failure emerged after successful Den WSS activity. The failure was investigated independently of the classic native send stall.

| Test | Result |
| --- | --- |
| R1 | CONFIG only: 100 / 100 refreshes |
| R2 | Den WSS followed by CONFIG: first refresh allocation failure (FR118) |
| R3 | Sunroom WS followed by CONFIG: 100 / 100 refreshes |
| R4 | Disable LGO3 registration cache: first refresh allocation failure (FR119) |
| R5 | Separate JSON build stages: native TCP stall after successful serialization (FR120) |
| R5B | JSON serialization allocation failure isolated (FR121) |

FR117–119 recorded CONFIG allocation failures requesting approximately 8–10 KB. FR121 isolated the failure to GET_CONFIG_JSON_DUMPS, requesting 9,824 bytes, while both WSS connections remained healthy. Reported free memory was 97,596 bytes before exception cleanup and 116,416 bytes afterward. These values do not establish the availability of a sufficiently large contiguous allocation at the point of failure.

FR120 was a different failure: the 10,310-byte CONFIG response was successfully constructed before the native send stalled for approximately ten seconds.

The CONFIG allocation failure and the native TCP Gremlin must therefore remain distinct failure classifications. A relationship through memory pressure is possible but unproven. A targeted pre-serialization GC experiment (R6) was deferred in favor of removing unnecessary LG runtime allocations.

### Chapter 21 — LGO8 configuration-time preparation

LGO8A replaced runtime registration manifest serialization with static byte representations. FR122 subsequently completed six CONFIG refreshes before a native WSS control send stalled; no JSON allocation failure was recorded.

LGO8B consolidated the static registration manifest representation, shared the registration builder with assisted pairing, and removed JSON serialization of controlled ASCII request identifiers. Pairing retained its existing extended manifest behavior.

FR123 completed 100 / 100 CONFIG refreshes in 602.6 seconds after a successful Den Picture Cycle, with both WSS connections retained throughout. All 18 PING/PONG exchanges completed. No native send fingerprint, timeout or CONFIG allocation failure was recorded.

Observed run-exit free-memory readings increased from 41,040 bytes in FR121 to 71,184 in FR122 and 104,144 in FR123. These are useful observations, not controlled measurements of memory saved by the manifest changes; allocation history and GC timing differ between runs.

LGO8C/E moved static SSAP command preparation and escaped client-key preparation to configuration load/save. The adapter cache and LG prepared data are built before activation and published together through the existing configuration lifecycle. Runtime SSAP requests retain fresh request identifiers. Commands are looked up by the identity of their validated configuration objects. The normal runtime registration path uses prepared client-key bytes; assisted pairing retains its fallback for newly obtained keys.

LGO8D passes incoming byte payloads directly to json.loads(), eliminating an unnecessary explicit decode. This was verified on CircuitPython 11.0.0. JSON parsing still allocates the resulting Python objects.

No new heap setting, forced GC policy or runtime pacing change was introduced by LGO8C/D/E.

### Chapter 21 — Final production qualification

The final LGO8 configuration was retained following these tests:

| Test | Result |
| --- | --- |
| A — Sunroom WS | Passed |
| B — Den WSS | Two successful Picture Cycles; third interrupted by native pointer send stall (FR124) |
| C — Den WSS plus CONFIG | 66 successful refreshes; refresh 67 timed out during native WSS pointer PONG stall (FR125) |
| D — Assisted pairing | Both LG televisions successfully paired after retry |
| E — Changed configuration activation | Both new client keys saved and used successfully |
| F — Normal operation | Both rooms tested successfully; intermittent WSS Gremlin remains |

FR124 recorded a 5,199.28 ms native pointer send and subsequent TLS timeout. The Dumb Queue abandoned the affected Picture Cycle and both WSS connections were closed. The shorter stall did not trigger the classic Gremlin classification.

FR125 recorded a 9,997.68 ms native pointer send during protocol PONG processing, with a TLS timeout and no failed user command. The last completed CONFIG response was 10,310 bytes, built from the cache in approximately 1.2 ms. The WSS stall coincided with the failed host refresh and is the likely explanation for it, rather than a demonstrated CONFIG allocation failure. Both WSS connections were closed during recovery.

FR123 and FR125 together completed 166 CONFIG refreshes without a recorded JSON allocation failure. This is substantial improvement over the first-refresh allocation failures, not proof that those failures can never recur.

The initial Den pairing load failed (FR126); subsequent pairing succeeded. FR127 captured another Den Picture Cycle interruption after successful pairing and Test Remote activity. Both televisions were ultimately paired, their new keys saved, and normal operation verified in both rooms. The user reported no other types of timeout during the final normal-operation testing.

### Chapter 21 — Final production baseline and disposition

- Raspberry Pi Pico 2 W; CircuitPython 11.0.0; configuration schema v5.
- CIRCUITPY_HEAP_START_SIZE = 196608.
- Existing shared cooperative TCP, TLS, HTTP and WebSocket transports; one dispatcher and one Dumb Queue.
- Roku persistent HTTP and Denon persistent TCP retained.
- LG WS/WSS with assisted pairing, prepared runtime payload components, receive pacing and bounded recovery retained.
- S1–S4 CONFIG optimizations retained; CONFIG write timeout remains 1.0 seconds.
- Existing WSS/CONFIG send throttling and WSS retention policy retained pending separate review.
- Flight Recorder, Failure Fingerprinter and manual recovery retained.

CircuitPython 11 migration and functional qualification are complete. The classic native TCP Gremlin persists, most visibly in Den LG WSS operation. Earlier CONFIG-only native stalls remain part of the evidence; the final observations do not establish that the underlying issue is exclusive to WSS.

The approximately ten-second native stall remains consistent with the previously identified CircuitPython lwIP send retry loop. The actual native error sequence and any false successful-send return remain hypotheses pending direct instrumentation. Replacement hardware, heap-size experiments and standalone TCP workloads did not establish a root cause.

The production improvements are retained for their independent performance and allocation benefits. Chapter closeout is not a declaration that the Gremlin has been fixed.

### Chapter 22 — Carry-forward agenda

- Review connection retention on room changes: retire connections belonging to the room being left, with a possible Denon persistent TCP exception. Confirm the exact policy before implementation.
- Revisit CONFIG JSON construction and remaining runtime serialization (including S5 clock serialization) without sacrificing configuration validation, revision protection or cache invalidation.
- Revisit deferred LGO7B–E WebSocket frame allocation, incoming buffer consumption, TLS buffer ownership and TCP proxy overhead only where justified.
- Investigate first-runtime-SSAP silent behavior separately from native send failures.
- Continue monitoring CircuitPython 11 maintenance releases and upstream Pico networking/CYW43 developments.
- Consider native allocator and lwIP instrumentation if further evidence warrants a custom diagnostic firmware build.
- Revisit deployment integrity reference hashes after the production baseline is settled; no hash refresh was performed in this chapter closeout.

Chapter 21 is closed with CircuitPython 11 accepted as the production baseline and the unresolved Gremlin explicitly carried forward.

**Preserve the Monster. Isolate the Gremlin.**

---

## Chapter 22 — The Monster Learns to Let Go...

**December 11, 2026**

### Objectives

Chapter 22 focused on reducing unnecessary runtime
resource retention, native networking activity and
adapter maintenance overhead.

The qualified CircuitPython 11.0.0 production baseline
from Chapter 21 remained in place.

The objective was not to introduce another Gremlin
recovery mechanism, but to improve the application
independently of the unresolved native networking defect.

### LGO9A — Demand-driven incoming JSON parsing

LG runtime receive processing was refined to avoid
parsing incoming control-channel JSON when no application
response is outstanding.

WebSocket protocol handling remains independent of
application JSON processing.

Pointer-channel text messages continue to be ignored.

Registration, discovery, pairing and outstanding SSAP
response processing retain their required JSON handling.

Flight Recorder counters distinguish parsed and skipped
runtime JSON messages.

The optimization was retained following functional
qualification. The observed tests did not establish a
measurable allocation or execution-time improvement
attributable specifically to LGO9A.

### Adapter-owned resource retirement

The LG adapter previously retained established WSS
connections across room changes and CONFIG activity.

Although this improved connection reuse, it also allowed
unnecessary WSS receive processing and PING/PONG traffic
when the associated room was no longer being controlled.

Chapter 22 introduced selective WSS retirement:

- Retire WSS resources when leaving their owning room
  during RUN mode.
- Retire WSS resources upon entering CONFIG mode.
- Preserve outstanding application work before retirement.
- Reestablish connections on subsequent application demand.
- Preserve diagnostic switches for both retirement policies.

CONFIG retirement is transition-driven rather than
continuously enforced throughout CONFIG mode.

This preserves the ability of Test Remote to establish
connections while operating in CONFIG mode.

The existing RUN-exit memory snapshot is captured before
adapter retirement.

The dispatcher communicates room selection, CONFIG
transition and outstanding-work information through the
existing adapter coordinator.

The LG adapter remains responsible for interpreting
that information and retiring its own resources.

No generic connection lease, additional dispatcher,
per-room connection collection or separate maintenance
state machine was introduced.

Denon persistent TCP, Roku persistent HTTP and ordinary
LG WS retention policies remain unchanged.

#### Qualification

FR132 demonstrated successful room-departure retirement:

- Control and pointer connections closed with reason
  `room_changed`.
- Shared SSL context released.
- 138 successful Roku requests.
- 14 successful Denon commands.
- No native failure fingerprints or connection close errors.

FR133 demonstrated successful CONFIG-entry retirement:

- Control and pointer connections closed with reason
  `config_entered`.
- Shared SSL context released.
- Subsequent CONFIG browser activity completed successfully.
- No native failure fingerprints or connection close errors.

FR134 demonstrated that clean retirement does not
eliminate the native WSS Gremlin.

Following successful room-departure retirement, two
subsequent WSS establishment attempts encountered the
existing native networking failure signature.

The original connections and SSL context had already
been retired.

The user confirmed that power-cycling the Clonker,
without power-cycling the LG television, restored
operation.

This strengthens the evidence for a persistent
Clonker-side networking condition but does not
conclusively identify the defective native component.

Selective WSS retirement was retained for its
independent resource-management benefits.

Repeated WSS reacquisition and retirement under
Gremlin-free conditions remain incompletely qualified.

### LGO10 — Demand-driven adapter maintenance

The next investigation examined whether established
transport resources were receiving unnecessary runtime
maintenance.

The guiding principle was:

An adapter should consume as few resources as possible
when it has no useful work to perform.

#### LGO10A — WSS receive pacing

The existing WSS receive pacing policy was revised:

| Receive service | Previous | Revised |
|---|---:|---:|
| Control, outstanding SSAP response | 20 ms | 20 ms |
| Control, idle | 100 ms | 500 ms |
| Pointer | 100 ms | 500 ms |

With both WSS connections established and idle, the
nominal scheduled receive-service frequency decreases
from approximately 20 to 4 services per second.

This represents an 80 percent reduction in scheduled
idle receive-service frequency, not necessarily an
identical reduction in native networking calls.

Application response processing retains its existing
active receive interval.

FR140 demonstrated successful cold and warm Picture
Cycles, correct PING/PONG handling and clean CONFIG-entry
retirement.

The user reported responsive Picture Cycle operation.

The revised receive intervals were retained.

#### LGO10B — Wi-Fi connectivity status investigation

The CircuitPython 11.0.0 Pico implementation of
`wifi.radio.connected` was examined.

The inspected CircuitPython implementation delegates
to CYW43 TCP/IP link-status reporting.

The inspected upstream CYW43 implementation derives
this status from existing network-interface and
Wi-Fi connection state.

No direct radio transaction or network packet
transmission was identified in the inspected path.

The exact CYW43 revision incorporated into the
production CircuitPython build was not independently
verified during this review.

Additional caching, timers and connectivity-state
duplication were therefore not justified.

Disposition: investigated; no production change.

#### LGO10C — Shared transport overhead investigation

The shared TCP, TLS and WebSocket implementations
were reviewed for unnecessary runtime activity.

The existing cooperative scheduling gates, TCP proxy,
send throttle and transport ownership boundaries
were retained.

The CircuitPython Pico socket timeout setter was
verified to update the socket timeout field without
directly initiating network activity.

The corresponding SSL timeout implementation was
not independently verified during this review.

Native readiness polling remains disabled for LG WSS
runtime receive processing.

No transport redesign or additional scheduling
mechanism was justified.

Disposition: investigated; no production change.

#### LGO10D — LG idle fast path

LG runtime polling previously continued through
maintenance checks even when no setup, transmission,
response processing or scheduled receive service
required attention.

A switchable WSS idle fast path was introduced.

The fast path applies only when:

- WSS receive pacing is enabled.
- WSS time-based idle retirement is disabled.
- No connection setup is outstanding.
- No application transmission is outstanding.
- No SSAP response is outstanding.
- Neither retained connection requires receive service.
- Neither retained connection has a buffered
  WebSocket header requiring inspection.

Existing receive deadlines are reused.

No additional timer or connection state was introduced.

Room-departure and CONFIG-entry retirement remain
independent of this runtime polling fast path.

FR141 recorded:

- 102,679 idle fast-path bypasses.
- 725 full runtime polls.
- Two successful Picture Cycles.
- Two acknowledged SSAP requests.
- Twelve pointer transmissions.
- Six received PINGs and six transmitted PONGs.
- No native failure fingerprints.
- No connection close errors.

Approximately 99.3 percent of the combined counted
full-poll and idle-bypass paths used the fast path.

Invocations returning earlier because no connection
exists are not included in that calculation.

The user confirmed responsive Picture Cycle operation.

Disposition: qualified and retained.

#### LGO10E — Roku idle fast path

The Roku and Denon adapters were reviewed against
the same demand-driven maintenance principle.

Denon already implements two efficient receive
maintenance gates:

- Return immediately when no socket exists.
- Return immediately when the next receive-service
  deadline has not arrived.

No Denon implementation change was justified.

Roku already maintained independent volume holds,
physical button holds and persistent HTTP resources.

However, its adapter poll function continued to
invoke subordinate maintenance functions when
none of those resources required attention.

The shared persistent HTTP transport gained:

`has_idle_socket()`

This exposes retained idle-socket availability
without exposing private socket ownership.

Roku gained a switchable top-level idle fast path
that returns immediately when:

- No volume hold is active.
- No physical button hold is active.
- No retained idle HTTP socket requires maintenance.

Active HTTP transactions remain owner-driven.

Existing hold deadlines, braking, release retries,
maximum-hold safeguards, HTTP reuse windows and
independent maintenance exception handling remain
unchanged.

No additional runtime state or idle counter was
introduced.

#### LGO10E qualification

FR142 recorded:

- 19 successful Roku HTTP requests.
- Zero Roku HTTP failures.
- 13 newly established HTTP connections.
- Six connection reuses.
- 13 idle connection retirements.
- Zero connection close errors.
- Successful navigation keydown and keyup.
- No outstanding held key or pending release.
- No outstanding HTTP transaction.

The user confirmed normal Roku navigation and
Denon volume responsiveness.

Denon volume qualification was based on the user's
functional observation; FR142 did not contain
Denon TCP command telemetry.

The Sunroom was unavailable during this test.
Roku volume holds and braking therefore remain
deferred for routine regression qualification.

An actual failed-keyup retry sequence was not
explicitly exercised.

The existing release-recovery implementation was
not modified.

Disposition: retained as the production baseline,
with deferred Sunroom volume qualification.

### Observed adapter processing efficiency

| Flight Recorder | Optimization baseline | Average adapter execution |
|---|---|---:|
| FR140 | Revised WSS receive pacing | 0.3008 ms |
| FR141 | LG idle fast path | 0.2743 ms |
| FR142 | LG and Roku idle fast paths | 0.2418 ms |

The observed average adapter coordinator execution
time decreased approximately 19.6 percent across
these measurements.

These were not controlled benchmarks.

The recordings contained different workloads,
different idle durations and, in FR142, a native
WSS failure.

The measurements are encouraging but do not
establish an isolated performance improvement
attributable to either fast path individually.

### Continuing native Gremlin investigation

FR142 reproduced the existing native WSS failure
during an SSAP launcher transmission.

The failure was an application transmission rather
than a WebSocket PONG transmission.

Recorded evidence included:

- Native TCP send duration: 9,997.804 ms.
- TLS write duration: 10,019.53 ms.
- Native TCP send requested and returned 156 bytes.
- ETIMEDOUT, errno 116.
- Wi-Fi connected.
- RSSI: -35 dBm.
- Free heap at failure: 112,912 bytes.
- Four received PINGs and four transmitted PONGs.

The native TCP send reported completion after
approximately ten seconds, exceeding the
application transmission deadline.

Both WSS connections were subsequently closed,
the SSL context was released and the Dumb Queue
was cleared.

No connection close errors were recorded.

Failure cleanup and garbage collection increased
free heap from 110,272 to 180,400 bytes.

The failure remains consistent with the previously
documented native networking Gremlin.

Neither selective resource retirement nor reduced
idle maintenance constitutes a demonstrated cure.

### Flight Recorder hardware interruption

Several successive Flight Recorder downloads
contained an unchanged earlier snapshot.

The user discovered a disconnected yellow wire
at the boot-mode switch.

After hardware correction, FR139 confirmed
successful capture of a fresh snapshot.

No Flight Recorder software change was required.

### Chapter 22 production checkpoint

The retained production configuration includes:

- Raspberry Pi Pico 2 W replacement hardware.
- CircuitPython 11.0.0.
- Clonker Config v5.
- Initial Python GC heap: 196608 bytes (192 KiB).
- Python execution stack: 8192 bytes (8 KiB).
- One dispatcher and one Dumb Queue.
- Existing cooperative shared transport mechanisms.
- Existing CONFIG server optimizations.
- Configuration-time LG payload preparation.
- Demand-driven LG runtime JSON parsing.
- Adapter-owned WSS retirement on room departure
  and CONFIG entry.
- Revised WSS idle receive pacing.
- LG and Roku idle fast paths.
- Existing Denon receive maintenance fast paths.
- Existing send throttling and bounded failure
  handling.
- Flight Recorder and Native Failure Fingerprinter.

No configuration schema change, additional
dispatcher, automatic recovery policy or
platform migration was introduced.

### Reference adapter engineering principle

Future adapters should explicitly distinguish:

- No resources requiring maintenance.
- Resources retained but no maintenance currently due.
- Outstanding application work.
- Scheduled transport maintenance.
- Required resource retirement.

Idle maintenance should be inexpensive and
demand-driven.

Shared transports own transport resources.

Device adapters own application-specific retention
and maintenance policies.

The dispatcher communicates application intent
without assuming ownership of adapter resources.

### Outstanding qualification and investigation

- Sunroom Roku volume hold and braking regression.
- Repeated WSS retirement and reacquisition.
- Outstanding-work retirement deferral qualification.
- Test Remote regression following CONFIG-entry
  retirement.
- Continued CircuitPython 11 and upstream networking
  maintenance monitoring.
- Independent reproduction and investigation of
  the native networking Gremlin.

### GH-22B and GH-22C execution-context investigation

Two integrated laboratory scripts were developed:

- test_lg_dispatcher_lifecycle.py
- test_lg_subsystem_isolation.py

These laboratories exercise the configured Den
LG WSS Picture Cycle using selected production
subsystems without running the complete application.

GH-22C reproduced a distinct native TLS EINVAL
failure during pointer discovery transmission.

The failure was sensitive to Python execution
context and could be reproduced using ordinary
nested functions.

Passing and failing executions were demonstrated
within the same interpreter session.

The investigation identified PYSTACK as a separate
interpreter memory resource, distinct from the
garbage-collected heap and native C stack.

Controlled PYSTACK capacity comparisons produced:

- 2048 bytes: FAIL.
- 4096 bytes: PASS.
- 2048 bytes: FAIL.

Production subsequently adopted an 8192-byte
PYSTACK allocation while retaining the 196608-byte
initial GC heap.

The exact native TLS error translation mechanism
remains unconfirmed.

The original production TCP Gremlin subsequently
recurred with the enlarged PYSTACK configuration.

The PYSTACK adjustment is retained for its
independently demonstrated benefit and is not
classified as a cure for the original Gremlin.

A dedicated development Pico 2 W, clonker-dev,
was established for disruptive laboratory work.

Detailed findings are maintained in:

- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- TCP_GREMLIN_INVESTIGATION.md
- TRANSPORT_FAILURE_LAB.md

Chapter 22 concludes with a leaner production
application and more explicit resource ownership.

The native networking Gremlin remains unresolved.

The production improvements are retained for their
independent engineering benefits.

**The Monster has learned that doing nothing
should cost almost nothing.**

**Minimum Viable Gremlin.**

**One Monster. One Dumb Queue.**

## Chapter 23 — The Monster Explores Its Inner Limits

December 13, 2026

### Chapter transition

Chapter 23 begins with completion of the outstanding
Chapter 22 documentation checkpoint.

The transition was prompted by limitations of the
previous development conversation, not by resolution
of the native networking investigation.

The production architecture and accepted configuration
remain intact.

### CircuitPython platform tuning reference

A dedicated reference document was introduced:

- CIRCUITPYTHON_PLATFORM_TUNING.md

The reference catalogs:

- Confirmed settings.toml configuration controls.
- Runtime configuration and diagnostic APIs.
- Python interpreter memory resources.
- Native stack and allocator resources.
- Board-specific and port-specific build parameters.
- CYW43, lwIP and mbedTLS configuration.
- Source verification and runtime verification status.

Confirmed settings.toml controls are prominently
identified separately from build-time parameters
and unverified candidates.

### Web Workflow configuration clarification

The CircuitPython 11.0.0 source audit identified
six CIRCUITPY_WEB_* configuration variables.

The existing WEB_API_PORT setting of 0 does not
have an explicit disable check in the audited
Web Workflow listener initialization code.

Omission of CIRCUITPY_WEB_API_PASSWORD explicitly
prevents HTTP Web Workflow startup.

The example settings.toml configuration was updated
to comment out the Web Workflow password and
document the enlarged PYSTACK configuration.

Actual production deployment of the Web Workflow
password change and its resource-consumption
effects remain to be verified.

### Chapter 23 investigation direction

Use the dedicated clonker-dev Pico 2 W to investigate
interpreter and native platform resource limits
without unnecessarily disrupting production.

Preserve the GH-22B and GH-22C laboratory baselines.

Distinguish confirmed platform behavior from
candidate failure mechanisms.

The original TCP Gremlin remains unresolved.

**Know the platform. Preserve the Monster.**

## Chapter 24 — The Monster Narrows the Suspects

December 14–15, 2026

### GH23A adapter isolation laboratory

Introduced and progressively refined:

- firmware/tests/test_adapter_isolation.py

The laboratory exercises production adapters,
transports, configuration and cooperative execution
without running the complete production application.

The cross-room workload alternates Den LG WSS
Picture Cycles with Sunroom Roku navigation.

The investigation reproduced a secondary failure
during LG pointer WSS TLS establishment.

The characteristic fingerprint was:

- Successful control SSAP communication.
- Pointer setup failure at tls_wrap.
- MemoryError after approximately 44–45 ms.
- Substantial reported free Python heap.
- Possible natural recovery without reboot.

This failure was designated GH23A and remains
distinct from GH22C and the original TCP Gremlin.

### Progressive restoration of production execution

The laboratory progressively isolated and restored:

- Adapter maintenance.
- LG resource retention.
- Cross-room command activity.
- Persistent HTTP transport execution.
- Roku adapter execution.
- Cached adapter routing.
- Complete production action dispatch.

Profiles F5, F6 and F7 each completed 180 Picture
Cycles and 120 Roku commands without failure.

Restoring complete production dispatch reproduced
the GH23A MemoryError.

Source analysis subsequently examined:

- Configuration access and copying.
- Prepared adapter lookup.
- Dispatcher and queue allocation behavior.
- Intermediate result dictionaries.
- Logger message construction.
- Flight Recorder message retention.

No production optimization was introduced during
this isolation investigation.

### Flight Recorder isolation breakthrough

GH23A v9 independently controlled Flight Recorder
capture and serial logging.

| Profile | FR capture | Serial | Result |
| --- | --- | --- | --- |
| F | ON | ON | FAIL |
| F8 | OFF | ON | PASS |
| F9 | ON | OFF | FAIL |
| F10 | OFF | OFF | PASS |
| F8 repeat | OFF | ON | PASS |

All profiles retained full production dispatch
and existing logger message formatting.

The three FR-disabled runs completed:

- 540 Den WSS Picture Cycles.
- 360 Sunroom Roku navigation commands.
- Zero GH23A failures.
- Zero recovery attempts.

Post-retirement free heap measurements were:

- F8: 229760 bytes.
- F10: 229744 bytes.
- F8 repeat: 229760 bytes.

F9 reproduced the pointer TLS MemoryError on
the first return to the Den.

The second follow-up attempt recovered naturally.

The results identified rolling Flight Recorder
capture as a leading candidate contributor.

### Diagnostic architecture assessment

The existing Flight Recorder uses a bounded
64-entry ring of Python object references.

Although the ring itself is preallocated,
individual formatted message strings are
dynamically allocated and retained.

The numerical diagnostic providers are separate
from the rolling message history.

Potential heap fragmentation and allocation
lifetime effects warrant further investigation.

The precise memory mechanism remains unproven.

### Chapter 24 conclusion

The investigation substantially narrowed the
candidate contributors to GH23A.

Serial output alone was not implicated by
the completed comparison runs.

Disabling Flight Recorder capture is not
adopted as a production solution.

The original approximately ten-second native
TCP Gremlin remains unresolved.

Detailed experimental results are preserved in:

- firmware/tests/test_adapter_isolation.py
- firmware/tests/TRANSPORT_FAILURE_LAB.md

**The Monster's observer has become a suspect.**

## Chapter 25 — Embedded Diagnostic Architecture

December 15, 2026

### Architectural charter

Chapter 25 begins an embedded-oriented redesign
of the Clonker diagnostic logging architecture.

The objective is to preserve diagnostic fidelity
while substantially reducing runtime allocations
and dynamic object retention.

Accepted design requirements:

- Stable numerical message identifiers.
- Human-readable symbolic message codes.
- MODULE_SEVERITY_DESCRIPTION naming.
- Module-owned message catalog sections.
- Separate WS and WSS diagnostic identifiers.
- Static descriptive message templates.
- Preallocated structured event storage.
- Deferred timestamp and message rendering.
- Shared rendering for serial and FR output.
- Permanent raw logging compatibility.
- Bounded storage for arbitrary message text.
- Preservation of numerical diagnostics.
- Preservation of native failure fingerprints.

Raw logging identifiers follow the same convention:

- LOG_DEBUG_RAW
- LOG_INFO_RAW
- LOG_WARN_RAW
- LOG_ERR_RAW

Existing laboratory logging interfaces remain
supported without mandatory script migration.

Production logging under firmware/clonker/
will migrate to the structured event interface.

### Implementation strategy

Begin with a comprehensive production logging
inventory and diagnostic architecture design.

Validate storage representations and runtime
allocation behavior in the laboratory before
production deployment.

Introduce backward-compatible infrastructure
before migrating individual production modules.

Provide complete file replacements for
substantial implementation changes.

Preserve existing transport behavior, command
responsiveness and diagnostic capabilities.

The new architecture is an independent
engineering improvement, not a presumed
cure for the original TCP Gremlin.

Design reference:

- DIAGNOSTIC_ARCHITECTURE.md

### Authoritative diagnostic message catalog

The final design maintains a single authoritative
message reference:

- firmware/clonker/system/diagnostic_catalog.py

The catalog presents permanent numerical IDs,
symbolic names, severity, descriptive templates
and parameter schemas together.

The proposed separate DIAGNOSTIC_MESSAGE_REFERENCE.md
and documentation generator were deliberately
eliminated to avoid maintaining duplicate references.

The finalized naming convention is:

    MODULE_[SUBSYSTEM_]SEVERITY_DESCRIPTION

### The Monster learns to record without remembering strings

Chapter 25 replaced the original Flight Recorder's
ring of dynamically allocated message strings with
an embedded-oriented structured event architecture.

The new central diagnostic infrastructure consists of:

- diagnostic_catalog.py
- diagnostic_renderer.py
- clock.py
- logger.py
- flight_recorder.py

Implementation characteristics:

- Permanent numeric message identifiers.
- Fixed positional event parameters.
- Indexed tuple catalog lookup.
- Preallocated typed numeric arrays.
- Bounded reusable UTF-8 parameter storage.
- 64 retained events.
- Up to eight parameters per event.
- 160 bytes of reusable text storage per event.
- Shared serial and Flight Recorder rendering.
- Explicit overwrite, dropped-event and truncation counters.
- Permanent backward-compatible raw logging APIs.

Routine diagnostic timestamps now use
supervisor.ticks_ms() with deferred human-readable
timestamp construction.

Existing high-precision operational timing remains
unchanged.

High-precision clocks for execution.
Lightweight clocks for observation.

### Production logging migration

The completed catalog contains 115 permanent
message identifiers:

- Four raw compatibility identifiers.
- 111 application-specific structured identifiers.
- 114 structured event call sites.

Eleven application modules were migrated:

| Module | Event sites |
| --- | ---: |
| main.py | 29 |
| actions.py | 19 |
| devices/device_adapters.py | 1 |
| net/failure_diagnostics.py | 1 |
| net/http_transport.py | 1 |
| net/web_diag.py | 3 |
| net/web.py | 18 |
| controls/physical.py | 24 |
| device_config.py | 2 |
| system/memory_monitor.py | 2 |
| system/sleep_manager.py | 14 |
| Total | 114 |

Including the five central diagnostic modules,
16 application files were changed.

The final source audit confirmed that migrated
modules no longer use legacy Logger calls,
direct console printing or direct legacy
Flight Recorder record() calls.

The inactive legacy configuration module
remains unchanged.

Existing laboratory scripts retain their
compatible raw logging interfaces.

No transport behavior, command scheduling,
volume pacing or recovery policy was deliberately
changed during this migration.

### Laboratory qualification

The diagnostic architecture was qualified on
clonker-dev, the dedicated Raspberry Pi Pico 2 W
running CircuitPython 11.0.0.

New diagnostic laboratories:

- test_diagnostic_storage.py
- test_diagnostics.py
- test_diagnostic_allocation.py

D1 established candidate storage and allocation
baselines.

D2 validated the central diagnostic infrastructure.

D2A demonstrated application startup, scheduler
operation, Roku command execution and structured
Flight Recorder reconstruction.

D2B completed the production logging migration.

D2B.1 repeated diagnostic regression testing
with the complete message catalog.

D3 measured structured capture allocation,
execution overhead, sustained recorder behavior
and catalog integrity.

All 115 catalog definitions passed integrity
and rendering assertions.

### Measured architectural improvements

Baseline-adjusted transient allocation per event:

| Profile | Structured | Equivalent raw |
| --- | ---: | ---: |
| Parameterless | 0 B | 16 B |
| Integer-only | 0 B | 192 B |
| Mixed integer/text | 16.375 B | 99.5 B |

Parameterless and integer-only capture exhibited
no additional detectable allocation above the
measurement baseline.

Mixed-parameter capture reduced measured transient
allocation by approximately 83.5 percent.

Integer-only capture reduced measured execution
time by approximately 61.2 percent.

Mixed-parameter capture reduced measured execution
time by approximately 30.9 percent.

Sustained capture of 1024 events demonstrated
stable post-GC free heap following an initial
64-byte reduction.

These measurements compare structured capture
with the current raw compatibility interface.

Actual heap fragmentation, total resident memory
savings and native TLS memory availability were
not independently measured.

### D4 — Comparative GH23A qualification

The existing GH23A v9 laboratory was retained
without executable changes.

Three complete cross-room workloads were executed
with the new diagnostic architecture:

| Run | FR | Serial | Pictures | Roku commands | Result |
| --- | --- | --- | ---: | ---: | --- |
| F9 #1 | ON | OFF | 180 | 120 | PASS |
| F9 #2 | ON | OFF | 180 | 120 | PASS |
| F #1 | ON | ON | 180 | 120 | PASS |

Combined results:

- 540 successful Den Picture Cycles.
- 360 successful Sunroom Roku commands.
- Zero failures.
- Zero recovery attempts.

The new architecture matched the cumulative
successful Chapter 24 FR-disabled workload
with recorder capture enabled throughout.

An additional F repeat was deferred in favor
of extended production testing.

### D5 — Production deployment

All 16 changed application files were deployed
to the production Clonker on December 15, 2026.

Production diagnostic defaults:

    FLIGHT_RECORDER_ENABLED = True
    SERIAL_LOGGING_ENABLED = False

The default severity remains INFO.

Immediate console rendering can be enabled
temporarily through the PuTTY REPL.

Automatic USB-mode serial activation was
deliberately not introduced.

The first production Flight Recorder snapshot
successfully demonstrated persistence,
retrieval and chronological reconstruction.

Recorder accounting:

- 213 total recorded events.
- 64 retained events.
- 149 overwritten events.
- Zero dropped events.
- Zero truncated parameters.

Numerical diagnostics and native failure
fingerprints were preserved.

### D6 — The Gremlin investigation continues

The improved diagnostic architecture did not
eliminate GH23A in production.

The first production acceptance session
recorded another Den Picture Cycle failure:

- WSS pointer establishment.
- tls_wrap MemoryError.
- Native elapsed time: 47 ms.
- Free Python heap: 108064 bytes.
- Wi-Fi connected.
- Raw socket writable.

The operator also reconfirmed the persistent
production failure state:

- Repeated Den Picture Cycles abandon at the
  top of Quick Settings.
- Supervisor reload does not recover the
  observed condition.
- Physical DFRobot power cycling usually
  restores successful operation.
- Sunroom WS Picture Cycle remains reliable.

Individual GH23A failures have been reproduced
in standalone testing.

The predictable persistent production failure
state has not been reproduced there.

Identical native fingerprints across every
successive post-reload attempt remain unconfirmed.

The production session included active Denon
TCP traffic not equivalently exercised in the
recent comparative laboratory workload.

Its significance remains unestablished.

Earlier CircuitPython 10.3.1 native reset-path
findings require requalification against CP 11.

The existing supervisor reload policy remains
unchanged.

### Chapter 25 conclusion

The embedded diagnostic architectural objectives
have been achieved.

The Monster now records compact structured
events instead of retaining dynamically
allocated descriptive message strings.

Diagnostic allocation churn has been substantially
reduced in the measured capture paths.

Production deployment and initial Flight Recorder
acceptance are complete.

Extended operational qualification continues.

GH22C remains mitigated through increased PYSTACK.

GH23A remains observable in production.

The original approximately ten-second native
TCP Gremlin remains unresolved.

No common root cause has been established.

The next investigation should distinguish
individual failure triggers, persistent failure
conditions, native resource ownership and
reset boundaries.

Preserve the independently demonstrated benefits
of the new diagnostic architecture.

Detailed architectural and experimental results
are maintained in:

- DIAGNOSTIC_ARCHITECTURE.md
- CURRENT_INVESTIGATION.md
- TCP_GREMLIN_INVESTIGATION.md
- PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md
- firmware/tests/TRANSPORT_FAILURE_LAB.md
- firmware/tests/test_adapter_isolation.py

**A lighter observer. A better witness. The same Monster.**

**Record now. Render later.**

**One Monster. One Dumb Queue.**

## Chapter 26 — The Monster Finally Catches the Gremlin

December 15, 2026.

### Denon isolation

The chapter began by extending the existing
GH23A adapter isolation laboratory.

F11 substituted persistent Denon TCP volume
traffic for Roku persistent HTTP traffic.

Three progressively larger tests completed
84 Picture Cycles and 56 Denon volume commands
without failure.

The characteristic production TCP Gremlin
remained elusive.

### The Dumb Queue becomes preallocated

Attention turned to the allocation behavior
of the production dispatcher.

The original dynamically allocated queue
was replaced with 16 permanent task slots.

The dispatcher interface and cooperative
execution semantics were retained.

A new system regression qualified both
the original and replacement queue.

All 16 replacement-queue tests passed.

The original typed-queue and typed-physical
tests were retired to the legacy directory.

F11.1 passed with the replacement queue.

The new queue was deployed to production.

GH23A subsequently recurred.

The experiment did not eliminate the failure,
but produced an independently useful
architectural improvement.

### The OLED receives some TLC

The production OLED renderer was examined
because Custom Action selection and display
activity were common to many production
failure sequences.

Permanent rendering workspaces and I2C
packet buffers replaced repeated allocations.

A new simulated-bus regression verified
identical display output and command sequences.

The optimized renderer reduced sampled heap
drawdown by approximately 66 percent and
benchmark elapsed time by approximately
27 percent.

The original and optimized renderers both
returned to their respective starting
free-heap measurements following collection.

Initial production display qualification
was satisfactory.

The classic native TCP Gremlin nevertheless
recurred.

### Changing the investigative approach

Repeatedly reconstructing portions of the
production application had not produced
a reliable classic Gremlin reproducer.

The investigation changed direction.

Instead of progressively adding production
components to a standalone transport test,
the new Full Application Driver executes
the actual production application scheduler.

Virtual GPIO and I2C interfaces permit
automated physical-control workloads.

Production physical-control interpretation,
OLED rendering, configuration, dispatch,
device adapters and networking remain active.

The laboratory can now exercise the Monster
without requiring the operator to manually
press its buttons or rotate its encoders.

### The G-series

The Full Application Driver was progressively
qualified through idle execution, Roku
navigation, Custom Action selection and
actual LG Picture Cycle execution.

G1C successfully advanced the physical Den
television's picture mode.

G1D then recreated a mixed production-derived
sequence of idle time, Roku navigation,
Custom Action selection, Roku HOME and
Picture Cycle invocation.

The first G1D run reproduced the classic
approximately ten-second native TCP stall.

The second run reproduced it again.

### Six runs. Six failures.

The initial G1D series produced four
classic TCP stalls and two GH23A failures.

All four REPL-reload runs reproduced
the classic TCP stall family.

Both physical power-cycle runs reproduced
the pointer TLS-wrap MemoryError.

Three TCP stalls occurred during an
established pointer session.

The fourth occurred during pointer
WebSocket upgrade.

The native send duration remained
approximately 9997.7 ms.

The Gremlin was no longer merely an
intermittent production observation.

It had become a repeatable automated
laboratory failure.

### The next investigative direction

G1D is preserved as the reference
reproduction workload.

Future G2-series experiments will
systematically subtract individual
components from the full-application
execution context.

The observed reset-condition correlation
is not yet a causal explanation.

GH23A and the classic TCP stall remain
distinct failure signatures.

No underlying native defect has yet
been conclusively identified.

The Monster has not defeated the Gremlin.

But it can finally summon it.

**Minimum Viable Gremlin — now within reach.**

Detailed evidence:

- CURRENT_INVESTIGATION.md
- TCP_GREMLIN_INVESTIGATION.md
- firmware/tests/TRANSPORT_FAILURE_LAB.md
- firmware/tests/system/test_app_driver.py

### December 16, 2026 — The Monster Discovers Timing

The investigation resumed with progressive
subtraction of the G1D reference workload.

The objective was no longer simply to reproduce
the Gremlin.

It was to discover what the Monster could stop
doing while still reproducing the failure.

Three additional G1D reference runs failed
with GH23A pointer TLS MemoryErrors.

The earlier association between REPL reload
and classic TCP stalls did not persist.

Cumulative G1D results:

- Nine runs.
- Four classic native TCP stalls.
- Five GH23A failures.
- Zero successful Picture Cycles.

The workload remained a reliable failure
reproducer, but the specific failure
signature was not invariant.

### Removing the suspects

The G2-series progressively removed activity
from the original G1D workload.

G2A removed ten exploratory Custom Action
encoder detents.

Both runs failed with GH23A.

G2B removed the eight Roku navigation taps.

The remaining Roku HOME command succeeded,
but the Picture Cycle failed with GH23A.

G2C removed the remaining Roku HOME command.

The Monster was now doing remarkably little:

- No Roku commands.
- No Denon commands.
- No room transitions.
- Four final Custom Action selection detents.
- One Picture Cycle.

The production scheduler, physical-control
processing, OLED rendering, dispatcher and
networking modules remained active.

The removed operations were replaced with
compensating delays to preserve approximate
Picture Cycle timing.

G2C still failed.

The SSAP connection established successfully
and Quick Settings appeared on the television.

The pointer TLS establishment then failed
with MemoryError.

The Monster had substantially reduced
the list of necessary suspects.

### The first successful full-application control

G2D retained the G2C operation sequence but
reduced the initial selection delay:

    G2C: 50010 ms
    G2D:  2000 ms

The 90-second observation window was retained.

G2D successfully completed the Picture Cycle.

Both encrypted connections remained active
during the remainder of the test.

WebSocket ping/pong activity succeeded.

The first successful control had emerged
from the same full-application environment
that reliably reproduced GH23A.

The experiment was repeated using the same
driver revision:

    G2D run 1: PASS
    G2C run 2: GH23A
    G2D run 2: PASS

The second G2C and G2D runs reported
identical initial heap measurements.

The outcomes were nevertheless opposite.

The G2C failures occurred within approximately
three milliseconds of one another in their
respective execution timelines.

The Monster had found a repeatable
timing-sensitive distinction.

### Experimental checkpoint

| Scenario | Runs | Classic stall | GH23A | PASS |
| --- | ---: | ---: | ---: | ---: |
| G1D | 9 | 4 | 5 | 0 |
| G2A | 2 | 0 | 2 | 0 |
| G2B | 1 | 0 | 1 | 0 |
| G2C | 2 | 0 | 2 | 0 |
| G2D | 2 | 0 | 0 | 2 |
| Total | 16 | 4 | 10 | 2 |

G1D remains the mixed-workload failure
reference.

G2C becomes the reduced GH23A reference.

G2D becomes the successful short-idle control.

The investigation now possesses both
reproducible failure and success conditions.

The significance of the initial idle
interval remains unresolved.

Elapsed time, accumulated application
execution, allocation history and native
resource state remain potential variables.

### Questioning the TLS lifecycle

The investigation turned toward the
distinction between persistent encrypted
connections, SSL context reuse and negotiated
TLS session resumption.

The native session-resumption behavior of
the current CircuitPython build remains
unverified.

Particular attention was directed toward
the second encrypted LG connection.

In G2C, SSAP establishment succeeds but
pointer TLS establishment fails.

In G2D, both connections succeed.

Potential contributing factors include
simultaneous TLS resource requirements,
context ownership, allocation behavior,
cleanup ordering and execution timing.

Prior reports concerning other TLS
implementations provide investigative
leads rather than proof of an equivalent
CircuitPython defect.

### The cooperative execution-boundary hypothesis

The Clonker had spent several development
chapters improving application responsiveness
through cooperative networking.

The investigation now considered whether
that architecture might inadvertently
expose a latent native networking defect.

The standalone F-series tests use production
networking and dispatcher modules.

However, they do not execute the complete
production application scheduler.

Returning to the scheduler between
networking stages may introduce different
allocation activity, garbage collection,
adapter maintenance and execution context.

The question became whether grouping
selected networking operations together
could avoid the failure.

Application-level blocking and native
socket blocking mode were explicitly
identified as separate experimental
variables.

The proposed BL-series will investigate
progressively grouped execution:

- BL1: TCP and TLS establishment.
- BL2: Include WebSocket upgrade.
- BL3: Include first transmission.
- BL4: Include the complete SSAP-to-pointer
  establishment sequence.

The precise experimental boundaries
require a source-level audit.

No BL experiment has yet been implemented
or executed.

### A possible hybrid architecture

If synchronous connection establishment
proves beneficial, the Monster may adopt
a hybrid networking architecture:

- Synchronous connection establishment.
- Cooperative runtime communication.
- Persistent connection retention.

The resulting responsiveness cost must
be measured rather than assumed.

Existing experimental blocking-send
settings, throttling, readiness checks
and other defensive mechanisms have not
eliminated the outstanding failure
signatures.

After root-cause isolation, these
mechanisms should be individually
requalified.

The objective is not merely stability.

It is stability with the simplest,
fastest and most responsive practical
networking architecture.

### Carry-forward

Preserve the independently qualified
structured diagnostics, preallocated
Dumb Queue and optimized OLED rendering.

Preserve G1D, G2C and G2D unchanged
as experimental controls.

Prioritize the TLS lifecycle and
execution-boundary source audit.

Retain G2E as a subsequent experiment
to distinguish early communication
from retained connection state.

No production transport changes were
introduced during this checkpoint.

GH23A and the classic TCP stall remain
distinct failure classifications.

No common root cause has been established.

Detailed evidence and experimental design:

- CURRENT_INVESTIGATION.md
- TCP_GREMLIN_INVESTIGATION.md, Section 49
- firmware/tests/TRANSPORT_FAILURE_LAB.md, Section 28
- firmware/tests/system/test_app_driver.py

The Monster can now summon the Gremlin.

More importantly, it has discovered
conditions under which the Gremlin
does not appear.

**Minimum Viable Gremlin — getting smaller.**

### December 16, 2026 — The Monster Discovers Import Order

The investigation began with a seemingly
reasonable networking hypothesis.

Perhaps the production application was
returning to its cooperative scheduler
at an unfortunate point during encrypted
connection establishment.

Perhaps intervening application activity
was disturbing an otherwise healthy
networking environment.

The Monster was about to discover something
considerably less obvious.

#### Auditing the execution boundaries

Source inspection established that successful
TCP connection completion and native TLS
wrapping already occurred within the same
WebSocket connector invocation.

There was no ordinary application scheduler
yield between those two operations.

However, TCP establishment itself remained
cooperatively polled.

An explicit yield also occurred immediately
after TLS wrapping and before the first
WebSocket upgrade poll.

The existing synchronous CONFIG connection
driver provided a useful architectural
precedent for the proposed blocking
experiments.

No replacement networking architecture
was necessary.

#### BL0 — Removing one yield

The first experiment removed the unconditional
post-TLS yield for encrypted WebSocket
connections.

Plain WebSocket behavior remained unchanged.

The extended-idle G2C workload was retained.

The result:

    GH23A.

The familiar pointer TLS MemoryError
returned with nearly identical timing
and free-heap measurements.

Removing that particular execution boundary
was insufficient to prevent the failure.

The original yield was restored.

#### BL1 — Synchronous TCP establishment

The next experiment introduced a diagnostic
BL1_SYNC_TCP toggle in websocket.py.

When enabled, WSS TCP establishment was
polled synchronously until completion,
without returning to unrelated application
services between polls.

Native socket modes remained unchanged.

The original post-TLS yield remained intact.

The first BL1 experiment passed.

For the first time, the extended-idle G2C
workload successfully completed its Picture
Cycle without shortening the idle interval.

This appeared to support the cooperative
execution-boundary hypothesis.

The next experiment was intended to confirm
that interpretation.

Instead, it exposed a new variable.

#### The accidental experimental intervention

To disable BL1 without modifying the source,
the laboratory explicitly imported websocket
from the REPL before invoking the Full
Application Driver.

The diagnostic toggle was disabled.

The Picture Cycle passed again.

A subsequent normal invocation with BL1
enabled reproduced GH23A.

The unexpected result revealed an important
experimental confound.

The explicit early import of websocket
had changed the module initialization
sequence.

The experiment was no longer comparing
only synchronous and cooperative TCP
establishment.

Additional early-websocket-import tests
passed with BL1 both enabled and disabled.

Synchronous TCP establishment could not
be credited independently for those
successful outcomes.

#### Cold starts and warm reloads

The investigation next examined whether
the successful connection lifecycle had
cleaned up a persistent native networking
resource condition.

A physical power cycle followed by early
websocket import reproduced GH23A.

An ordinary REPL reload followed by the
same invocation passed.

Another physical power cycle also passed.

The two physical power-cycle tests reported
identical initial, pre-main and application
baseline free-heap measurements.

Yet their outcomes differed.

Neither reset type nor early websocket
import was sufficient to guarantee
successful operation.

The evidence did not establish a persistent
native cleanup mechanism.

It did establish that total reported
free heap was an incomplete description
of the execution environment.

#### Revisiting an old observation

Much earlier in the project, the developer
had noticed that recopying tcp.py sometimes
appeared to restore normal operation.

At the time, the observation could not
be separated from automatic reload,
module initialization, allocation placement
or native resource cleanup.

The new import-order observations made
that historical experience particularly
interesting again.

Another important observation was also
reconsidered.

The original standalone transport and
adapter-isolation tests had generally
performed substantially better than the
full production application.

These were the pre-Full Application Driver
standalone tests, including the F-series.

They exercised production networking
modules without the complete production
application execution environment.

Perhaps the distinction was not simply
which networking operations were executed.

Perhaps it also involved the environment
in which those operations were executed.

#### MI1 — Early TCP import

The BL1 diagnostic toggle was returned
to its cooperative default.

The next experiment deliberately reduced
the early-import intervention to the
TCP module alone.

No early network connection was deliberately
established.

No additional network commands were added.

No initial idle time was removed.

No transport algorithm was intentionally
changed.

The laboratory invocation became:

    from clonker.net import tcp; from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

The normal control remained:

    from tests.system import test_app_driver as fad; fad.run("G2C", seconds=90)

The first MI1 run passed.

The second MI1 run passed.

The normal G2C control then failed.

The developer jokingly wondered whether
CircuitPython and the Pico were now
in a bad mood.

The next MI1 run passed.

Another normal G2C control failed.

#### Reproducible outcome reversal

| Experiment | Early TCP import | Result |
| --- | --- | --- |
| MI1 #1 | Yes | PASS |
| MI1 #2 | Yes | PASS |
| G2C control #1 | No | GH23A |
| MI1 #3 | Yes | PASS |
| G2C control #2 | No | GH23A |

Five predicted outcomes in five runs.

Three successful early-import experiments.

Two reproducible normal-import failures.

No intervening physical power cycles.

No intervening source modifications.

The Monster could now influence the
occurrence of GH23A through a remarkably
small initialization intervention.

The final failure was particularly welcome.

A successful experimental intervention
is much more informative when the
unchanged control continues to fail.

The laboratory had demonstrated repeated
outcome reversals rather than merely
another unexplained recovery.

#### The free-heap paradox

All three successful MI1 runs reported
137200 bytes of free Python heap at
the application baseline.

Both failing controls reported
137360 bytes.

The failing environment actually began
with 160 bytes more free Python heap
than the successful environment.

The two failure controls reproduced
pointer tls_wrap MemoryError after
48 and 49 milliseconds, respectively.

Free heap at failure:

    Control #1: 94704 bytes
    Control #2: 94672 bytes

Substantial reported free memory remained
available when the native TLS operation
failed.

The results weakened the simple
insufficient-total-memory hypothesis.

They did not eliminate contiguous
allocation failure, allocation topology,
garbage collection timing, native
allocator state or execution-stack
constraints.

The relevant allocation mechanism
remained unidentified.

#### A change in investigative direction

The blocking investigation was temporarily
suspended.

The new primary objective became the
identification of module initialization
and allocation differences between:

- Original standalone adapter-isolation tests.
- Normal Full Application Driver execution.
- MI1 Full Application Driver execution.
- Actual production startup.

The investigation would also return to
the CircuitPython source corresponding
to the installed firmware build.

Particular attention would be given to
module loading, dependency initialization,
Python allocation, garbage collection,
native TLS allocation and translation
of allocation failures into MemoryError.

The objective was not merely to discover
an import sequence that happened to work.

The objective was to understand why
that sequence changed the outcome.

#### Engineering disposition

The independently qualified structured
diagnostics, preallocated Dumb Queue
and optimized OLED implementation
remain deployed.

The BL1 diagnostic toggle remains
available for subsequent experiments,
with cooperative TCP establishment
as its default.

No production early-import workaround
has been authorized.

No production blocking-policy change
has been authorized.

No production recovery-policy change
has been authorized.

The classic ten-second TCP Gremlin
remains distinct from GH23A.

MI1 has not yet demonstrated prevention
of the classic Gremlin.

Future qualification must include
the frozen G1D mixed workload.

No common root cause has been established.

#### Carry-forward checkpoint

Detailed experimental evidence and
investigation priorities:

- CURRENT_INVESTIGATION.md
- TCP_GREMLIN_INVESTIGATION.md, Section 50
- firmware/tests/TRANSPORT_FAILURE_LAB.md, Section 29
- firmware/tests/system/test_app_driver.py

The Monster had progressed from
intermittently encountering the Gremlin,
to reliably reproducing its failures,
to experimentally influencing whether
one of those failures occurred.

A single early module import had become
one of the most interesting investigative
tools in the entire project.

The Gremlin had revealed another weakness.

**Minimum Viable Gremlin — initialization sensitive.**

**Find the mechanism, not merely the favorable arrangement.**

---

**THE CLONKER 10000**

*Less sleek. More CLONK.*

**CLONK! ⚡🔩**
