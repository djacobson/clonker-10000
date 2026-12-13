# CircuitPython Platform Tuning

**Project:** Clonker 10000  
**Introduced:** Chapter 23, December 13, 2026  
**Target:** Raspberry Pi Pico 2 W (RP2350), CircuitPython 11.0.0  
**Status:** Living reference; confirmed settings.toml controls
are highlighted in bold. Native build configuration and
unverified candidates are catalogued separately.

## 1. Purpose and verification conventions

Inventory platform controls independently of application transport tuning. Preserve the production baseline; perform disruptive experiments on `clonker-dev`. GH-22C and the original TCP Gremlin are distinct investigations.

| Mark | Meaning |
| --- | --- |
| R | Runtime observation reported by Clonker testing |
| S | Verified in the tagged CP 11.0.0 source during this audit; conditional build applicability may still require checking |
| C | Candidate from the platform/API family; exact build support or default not yet verified |
| U | Reported unavailable in stock Clonker firmware |

A source default is not necessarily an effective binary default. A setting being accepted by TOML does not prove firmware consumes it. Unknown values are intentionally left unknown. Unless explicitly stated, Clonker has no known override for the listed native build parameters.

## 2. Production baseline

| Resource | Current Clonker value | Status |
| --- | --- | --- |
| Firmware | CP 11.0.0 | R |
| Board | Pico 2 W | R |
| Config schema | v5 | R |
| Initial Python heap | 196608 bytes (192 KiB) | R |
| Python execution stack | 8192 bytes (8 KiB) | R |
| Native stack | Stock firmware; no known override | S |
| Development board | clonker-dev, same firmware version | R |

```toml
CIRCUITPY_HEAP_START_SIZE = 196608
CIRCUITPY_PYSTACK_SIZE = 8192
```

GH-22C reversal: 2048 bytes FAIL, 4096 PASS, 2048 FAIL. The production TCP Gremlin recurred with enlarged PYSTACK. Do not interpret the PYSTACK adjustment as a TCP Gremlin fix.

## 3. settings.toml inventory

### 3.1 Confirmed stock-firmware configuration controls

**Bold variable names identify confirmed settings.toml controls
that do not require rebuilding CircuitPython.**

| Variable | Purpose | CP 11.0.0 default | Current Clonker | Status / relevance |
| --- | --- | --- | --- | --- |
| **CIRCUITPY_HEAP_START_SIZE** | Initial GC heap allocation, bytes | 8192 | 196608 | S/R; high |
| **CIRCUITPY_PYSTACK_SIZE** | Python execution stack allocation, bytes | 2048 | 8192 | S/R; high |
| **CIRCUITPY_WEB_API_PORT** | Built-in Web Workflow HTTP port | 80 | 0 | S; high; see qualification below |
| **CIRCUITPY_WEB_API_PASSWORD** | Web Workflow HTTP authentication | Unset | Private | S; omission prevents HTTP workflow startup |
| **CIRCUITPY_WEB_INSTANCE_NAME** | Web Workflow mDNS instance name | Board name | clonker | S; low |
| **CIRCUITPY_WEB_VNC_PORT** | Display streaming VNC listener port | 0 (disabled) | Unset | S; DISPLAYIO dependent |
| **CIRCUITPY_WEB_VNC_KEYS** | Accept keyboard input over VNC | false | Unset | S; DISPLAYIO dependent |
| **CIRCUITPY_WEB_DISPLAY_RATE_LIMIT** | Display streaming rate limit, bytes/sec | 0 | Unset | S; DISPLAYIO dependent |
| **CIRCUITPY_WIFI_HOSTNAME** | Wi-Fi station hostname | Driver default | clonker / clonker-dev | S; RP port confirmed |
| **CIRCUITPY_WIFI_SSID** | Automatic Wi-Fi association network | Unset | Configured | S |
| **CIRCUITPY_WIFI_PASSWORD** | Automatic Wi-Fi association password | Unset; open network assumed | Private | S |

### 3.2 Configuration methods

| Variable group | Value type | Application point |
| --- | --- | --- |
| HEAP_START_SIZE, PYSTACK_SIZE | Positive integer | Interpreter initialization |
| WEB_API_PORT, WEB_VNC_PORT | Integer | Web Workflow initialization |
| WEB_API_PASSWORD, WEB_INSTANCE_NAME | String | Web Workflow initialization |
| WEB_VNC_KEYS | Boolean | Display streaming initialization |
| WEB_DISPLAY_RATE_LIMIT | Integer | Display streaming initialization |
| WIFI_HOSTNAME | String | RP Wi-Fi initialization |
| WIFI_SSID, WIFI_PASSWORD | String | Automatic Wi-Fi association |

Use a full restart when validating configuration changes.
Never commit actual network or Web Workflow credentials.

### 3.3 CircuitPython Web Workflow and Clonker HTTP

CircuitPython's built-in Web Workflow is independent of the
Clonker CONFIG HTTP server.

Clonker currently specifies:

    CIRCUITPY_WEB_API_PORT = 0

This setting was adopted to disable normal access to the
CircuitPython Web Workflow and avoid suspected interference
with Clonker HTTP operations.

The CP 11.0.0 source confirms that WEB_API_PORT defaults to 80
and that settings.toml can override it. However, the workflow
passes the configured port directly to the native socket bind
operation without an explicit port-zero disable check in the
audited workflow code.

Complete suppression of the native listener and its resource
consumption with port 0 therefore remains to be verified.
Port 0 must not yet be treated as proof that no native workflow
socket exists.

Omitting CIRCUITPY_WEB_API_PASSWORD is an explicitly supported
way to prevent HTTP Web Workflow startup. Native Wi-Fi
association can still occur using the configured Wi-Fi
credentials.

CIRCUITPY_WEB_VNC_PORT defaults to 0. Unlike WEB_API_PORT,
the display streaming implementation explicitly suppresses
VNC listener creation when its port is less than or equal to 0.

No production settings changes are proposed by this audit.

### 3.4 Unverified settings.toml candidates

The following are not confirmed controls for the stock
CP 11.0.0 Pico 2 W firmware.

| Variable | Potential purpose | Status |
| --- | --- | --- |
| CIRCUITPY_BLE_NAME | BLE Workflow naming | C; board/module dependent |
| CIRCUITPY_DISPLAY_WIDTH | Display geometry | C; board dependent |
| CIRCUITPY_DISPLAY_HEIGHT | Display geometry | C; board dependent |
| Application-specific variables | Clonker configuration | Audit application consumers separately |

### 3.5 Source references

All references below use the CircuitPython 11.0.0 tag.

- [main.c](https://github.com/adafruit/circuitpython/blob/11.0.0/main.c)
- [Web Workflow implementation](https://github.com/adafruit/circuitpython/blob/11.0.0/supervisor/shared/web_workflow/web_workflow.c#L359-L605)
- [Display streaming implementation](https://github.com/adafruit/circuitpython/blob/11.0.0/supervisor/shared/web_workflow/display_stream.c)
- [RP Wi-Fi initialization](https://github.com/adafruit/circuitpython/blob/11.0.0/ports/raspberrypi/common-hal/wifi/__init__.c)

Source `main.c` reads positive integer overrides in normal (non-safe-mode) startup, allocates PYSTACK before the GC heap, and attempts the build default if allocation fails. The fallback path in the audited source does not visibly reset `final_size` before returning the fallback pointer; this is a source-review observation, not a demonstrated runtime defect. Avoid intentionally oversized allocations on production. Use a full restart for controlled comparisons. Do not infer a native-stack TOML override from the existence of a similarly named C macro.

## 4. Runtime Python controls and observations

| API or property | Purpose | Default / Clonker | Applicability / status |
| --- | --- | --- | --- |
| gc.mem_free(), gc.mem_alloc() | GC heap observations | Dynamic | mem_free used in labs (R); mem_alloc candidate |
| gc.collect() | Explicit GC | Used by labs | R; can perturb timing |
| gc.enable(), gc.disable(), gc.threshold() | GC policy | Not audited | C; verify each API before use |
| micropython.pystack_use() | PYSTACK measurement | Unavailable | U |
| micropython.stack_use() | Native stack measurement | Unavailable | U |
| micropython.mem_info() | Interpreter memory diagnostics | Unavailable | U |
| micropython.alloc_emergency_exception_buf() | Emergency exception storage | Unknown | C; not a general stack enlargement |
| microcontroller.cpu.frequency | CPU clock | Effective value not measured here | Port enables settable frequency (S); actual API/range C |
| microcontroller.cpu.temperature / voltage | Hardware observations | Dynamic | C; verify board support and accuracy |
| supervisor.runtime.autoreload | Reload policy | Not audited | C; distinguish soft reload from power cycle |
| supervisor.reload() | Interpreter restart | On demand | C; not equivalent to power cycling radio |
| microcontroller.reset() | Reset | On demand | C; verify reset scope |
| microcontroller.watchdog | Watchdog policy | Not audited | Port enables watchdog (S); runtime policy C |
| wifi.radio.enabled | Radio lifecycle | Connected in tests | C; verify disable/enable recovery independently |
| wifi.radio.hostname | Network identity | clonker-dev on lab board | C for API verification |
| wifi.radio.tx_power | Transmit power | Unknown | C; range and support require verification |
| wifi.radio.ap_info | Associated AP information | Dynamic | C; RSSI useful but not proof of network health |
| wifi.radio.connect() | Association parameters | Application configured | C; audit channel, timeout and retry behavior |
| wifi.radio.start_scanning_networks() | RF survey | On demand | C; can perturb active networking |
| wifi.radio.set_ipv4_address() | Static addressing | Not audited | C; verify support |
| socketpool.Socket.settimeout(), setblocking() | Socket I/O behavior | Transport-specific | C for exact API semantics; cooperative transports already deployed |
| socketpool.Socket.setsockopt() | Socket options | Not audited | C; verify each supported option, not just method presence |
| select.poll() | Readiness observation | Used by transports | R; writable does not guarantee TLS success |
| ssl.SSLContext | TLS context and trust policy | Adapter-specific | C for exact exposed options; not a native buffer-size control |
| time.monotonic_ns() | Timing | Used by labs | R; diagnostics only |
| os.getenv() | Read settings | Application dependent | C; reading a value does not prove native consumption |

## 5. Interpreter and native memory resources

| Resource / build parameter | Source default or capacity | Configuration | Relevance / status |
| --- | --- | --- | --- |
| RP2350 SRAM | 520 KiB physical (hardware specification; not all available to Python) | Hardware | C for exact usable memory map |
| MICROPY_ENABLE_PYSTACK | 1 | Build | S; separate execution-frame arena |
| CIRCUITPY_PYSTACK_SIZE | 2048 bytes | Build or TOML | S/R; GH-22C |
| CIRCUITPY_HEAP_START_SIZE | 8192 bytes | Build or TOML | S/R; initial, not total GC capacity |
| CIRCUITPY_DEFAULT_STACK_SIZE | 24 KiB | RP port build | S; native C stack budget |
| CIRCUITPY_EXCEPTION_STACK_SIZE | 1024 bytes | Build | S; reserve beyond normal stack limit |
| MICROPY_ALLOC_GC_STACK_SIZE | 128 | RP port build | S; GC traversal resource, not PYSTACK bytes |
| MICROPY_MAX_STACK_USAGE | Effective setting unknown | Build instrumentation | S for conditional use in main.c; C for stock enablement |
| CIRCUITPY_MICROPYTHON_ADVANCED | Header fallback 0 | Build | S; exact instrumentation exposure requires module audit |
| Native allocator | Capacity and fragmentation unknown | Port allocator/build | C; Python free heap is not its free-space measurement |
| GC heap growth / split heaps | Effective policy unknown | Interpreter/port build | C; audit allocation and growth paths |
| Interned strings / qstr storage | Dynamic | Interpreter/build | C; potential memory overhead |
| Frozen modules / native code | Build dependent | Firmware build | C; possible footprint tradeoffs |
| DMA-capable memory | RP2350 port does not assume all memory DMA-capable | Port build | S; no assumption of PSRAM on Pico 2 W |

The RP port computes the stack bottom from the top minus the default stack plus exception reserve. `main.c` subtracts the reserve when establishing the interpreter's stack limit. PYSTACK is independently allocated. Neither a large GC free count nor a successful socket readiness poll establishes that PYSTACK, native stack or native allocation resources are healthy.

## 6. Board and port build controls

| Parameter | Tagged source value | Method | Relevance |
| --- | --- | --- | --- |
| CHIP_VARIANT / CHIP_PACKAGE | RP2350 / A | Board makefile | S |
| CIRCUITPY_CYW43 / WIFI / SOCKETPOOL / SSL | All 1 | Board makefile | S; essential |
| CIRCUITPY_WEB_WORKFLOW / MDNS / HASHLIB | All 1 | Board makefile | S; possible footprint audit |
| CIRCUITPY_SSL_MBEDTLS | 1 | RP port makefile | S |
| CIRCUITPY_CYW43_INIT_DELAY | RP2350 default 0 ms | Port makefile | S; initialization only |
| CIRCUITPY_RP2_SHA256_HW | Enabled conditionally for SSL or applicable hashlib build | Port makefile | S; effective binary check pending |
| CIRCUITPY_SETTABLE_PROCESSOR_FREQUENCY | 1 | Port makefile | S |
| CIRCUITPY_FULL_BUILD | Port default 1 | Build | S; module reduction candidate |
| CIRCUITPY_DISPLAY_AREA_BUFFER_SIZE | Port default 2048 | Build | S; not necessarily relevant to external OLED |
| CIRCUITPY_AUTORELOAD_DELAY_MS | Header fallback 750 | Build | S; effective override check pending |
| CIRCUITPY_FILESYSTEM_FLUSH_INTERVAL_MS | Header fallback 1000 | Build | S; possible scheduling relevance |
| CIRCUITPY_WORKFLOW_CONNECTION_SLEEP_DELAY | Header fallback 5 | Build | S; units/consumer audit pending |
| CIRCUITPY_FIRMWARE_SIZE | Board override 1536 KiB | Build plus linker script | S; flash partition, not RAM |
| CIRCUITPY_PROCESSOR_COUNT | RP port 2 | Build | S; does not imply parallel Python execution |

## 7. Wi-Fi and CYW43

| Control | Tagged value / current state | Method | Status / relevance |
| --- | --- | --- | --- |
| CYW43_PIN_WL_DYNAMIC | 0 | Board build | S; hardware mapping |
| CYW43_PIO_CLOCK_DIV_INT | 3 | Board build | S; radio bus timing, not RF bitrate |
| CYW43_WL_GPIO_COUNT | 3 | Board build | S; hardware mapping |
| CIRCUITPY_WIFI_RADIO_SETTABLE_MAC_ADDRESS | 0 | Port build | S; MAC override not supported by this port |
| CYW43 power management mode | Unknown | Driver configuration; Python exposure unverified | C; idle behavior candidate |
| Country/regulatory configuration | Unknown | Driver initialization / API candidate | C; comply with local regulatory limits |
| CYW43 driver and radio firmware revision | Not pinned in this inventory | Inspect exact submodule revisions and firmware blob | C; high |
| Pico SDK async context and driver polling mode | Effective selection unknown | Build | C; high |
| Driver queue/buffer sizes and bus retry policy | Unknown | Driver build | C; high |

## 8. lwIP configuration

Values below are verified declarations in the RP port `lwip_inc/lwipopts.h` at tag 11.0.0. All are build-time controls; no stock TOML or Python setter has been established. Clonker uses stock values, with no known custom build. Conditional allocator paths and actual binary options still require verification.

| Parameter | Source value | Relevance |
| --- | --- | --- |
| NO_SYS / LWIP_SOCKET / LWIP_NETCONN | 1 / 0 / 0 (first two overridable) | Raw API architecture |
| MEM_ALIGNMENT | 4 | Allocation alignment |
| MEM_LIBC_MALLOC | 1 for PICO_CYW43_ARCH_POLL, otherwise 0 | Conditional allocator |
| MEM_CUSTOM_ALLOCATOR | 1 | Custom allocator enabled |
| MEM_CUSTOM_MALLOC / FREE / CALLOC | lwip_heap_malloc / free / calloc | Audit actual allocation backing |
| MEMP_MEM_MALLOC | 1 | Dynamic pool allocations |
| MEM_USE_POOLS / MEM_USE_POOLS_TRY_BIGGER_POOL / MEMP_USE_CUSTOM_POOLS | 0 / 0 / 0 | Pool strategy |
| MEM_SIZE | 1600 | Do not equate with total lwIP memory under custom allocator |
| MEMP_NUM_PBUF | 16 | Buffer allocation candidate |
| PBUF_POOL_SIZE | 16 | Packet buffers |
| MEMP_NUM_RAW_PCB / UDP_PCB | 4 / 4 | Protocol control blocks |
| MEMP_NUM_TCP_PCB / TCP_PCB_LISTEN | 5 / 8 | Connection resources |
| MEMP_NUM_TCP_SEG / ALTCP_PCB | 16 / 5 | Queued segment / alternative TCP resources |
| MEMP_NUM_REASSDATA / FRAG_PBUF | 5 / 15 | IP reassembly and fragmentation |
| MEMP_NUM_ARP_QUEUE / IGMP_GROUP | 30 / 8 | ARP and multicast |
| TCP_MSS | 1460 | Segment size |
| TCP_WND | 8 * TCP_MSS = 11680 | Receive window |
| TCP_SND_BUF | 8 * TCP_MSS = 11680 | Send buffer |
| TCP_SND_QUEUELEN | 32 | Send queue |
| TCP_TMR_INTERVAL | 25 ms | Fast timer; source notes slow timer 50 ms |
| LWIP_TCP_KEEPALIVE / SO_REUSE | 1 / 1 | Compiled capability, not per-socket enablement |
| LWIP_NETIF_TX_SINGLE_PBUF | 1 | Transmit buffering |
| LWIP_DHCP / IPV4 / TCP / UDP / DNS | 1 each | Network features |
| LWIP_ARP / ETHERNET / ICMP / RAW | 1 each | Network features |
| LWIP_DNS_SUPPORT_MDNS_QUERIES | 1 | Name resolution |
| DHCP_DOES_ARP_CHECK / LWIP_DHCP_DOES_ACD_CHECK | 0 / 0 | Address checks |
| LWIP_CHKSUM_ALGORITHM | 3 | Checksum implementation |
| LWIP_MDNS_RESPONDER / IGMP | 1 / 1 when CIRCUITPY_MDNS | Board enables mDNS |
| MDNS_MAX_SERVICES / MDNS_MAX_SECONDARY_HOSTNAMES | 25 / 1 when mDNS enabled | Service capacity |
| MEMP_NUM_SYS_TIMEOUT | 8 + 3 * (LWIP_IPV4 + LWIP_IPV6), with mDNS | Effective IPv6 value pending |
| MEM_STATS / MEMP_STATS / SYS_STATS / LINK_STATS | 0 each | Instrumentation disabled in header |
| LWIP_DEBUG / LWIP_STATS / LWIP_STATS_DISPLAY | 1 when NDEBUG absent | Debug build candidate |
| TCP_DEBUG / TCP_OUTPUT_DEBUG / TCP_RTO_DEBUG / PBUF_DEBUG / MEM_DEBUG | LWIP_DBG_OFF | Debug categories |
| TCP retransmission limits, RTO policy, window scaling, out-of-order queue, pbuf size | Unknown | Audit inherited lwIP defaults at pinned revision |

**Important:** with dynamic pool allocation, `MEMP_NUM_*` declarations must not automatically be treated as hard simultaneous-resource limits. Audit the effective allocator and pool implementation before drawing capacity conclusions.

## 9. mbedTLS configuration

| Control | Current knowledge | Method / relevance | Status |
| --- | --- | --- | --- |
| CIRCUITPY_SSL_MBEDTLS | 1 | RP port build | S |
| MBEDTLS_CONFIG_FILE | Selected by build | Resolve actual configuration header | S for mechanism; C for effective header |
| MBEDTLS_SSL_IN_CONTENT_LEN / OUT_CONTENT_LEN / MAX_CONTENT_LEN | Unknown | Build; record buffer footprint | C |
| MBEDTLS_SSL_VARIABLE_BUFFER_LENGTH | Unknown | Build; buffer lifetime | C |
| MBEDTLS_SSL_MAX_FRAGMENT_LENGTH | Unknown | Build / protocol negotiation | C |
| MBEDTLS_SSL_PROTO_TLS1_2 / TLS1_3 | Effective selection unknown | Build; interoperability | C |
| MBEDTLS_SSL_SESSION_TICKETS / SESSION_CACHE | Unknown | Build; reconnect behavior | C |
| MBEDTLS_PLATFORM_MEMORY / allocator hooks | Unknown | Build; native allocation tracing | C |
| MBEDTLS_DEBUG_C / ERROR_C | Conditional paths present in SSLSocket.c | Build; diagnostics | S for source paths; C for enablement |
| MBEDTLS_X509_REMOVE_INFO | Conditional source path | Build; certificate footprint | S for source path; C for enablement |
| PSA hardware SHA-256 | RP2350 conditional support | Port build | S |
| TLS callback exception translation | call_method_errno in SSLSocket.c | Native source investigation | S; GH-22C candidate mechanism |

Do not change TLS trust or protocol security merely to reduce memory use. Determine actual enabled features and allocation ownership before tuning. The exact mbedTLS version and configuration header remain open audit items.

## 10. Investigation procedure

1. Record firmware version, board identity, settings and test-script revision; retain credentials privately.
2. Establish baseline on clonker-dev with GH-22B and GH-22C. Keep TV state, idle interval, workload and reset conditions comparable.
3. Change one parameter at a time. Record requested and, where observable, effective value. Repeat baseline after the changed case.
4. Preserve separate failure classifications: immediate TLS EINVAL versus persistent TCP send timeout. Record counters, timing, raw readiness and heap observations.
5. For custom builds, retain the exact source tag, submodule SHAs, compiler flags, generated configuration, linker map and firmware hash. Compare stock and instrumented builds; instrumentation itself can change timing and memory layout.
6. Promote changes to production only after repeatable benefit and regression testing across Roku, Denon, LG and CONFIG workflows.

## 11. Source index and outstanding audit

All links refer to the exact CP tag unless otherwise stated.

- [main.c](https://github.com/adafruit/circuitpython/blob/11.0.0/main.c#L143-L210): startup allocation and stack limit.
- [py/circuitpy_mpconfig.h](https://github.com/adafruit/circuitpython/blob/11.0.0/py/circuitpy_mpconfig.h#L540-L565): default resource macros.
- [RP port header](https://github.com/adafruit/circuitpython/blob/11.0.0/ports/raspberrypi/mpconfigport.h): native stack and GC parameters.
- [RP port memory layout](https://github.com/adafruit/circuitpython/blob/11.0.0/ports/raspberrypi/supervisor/port.c#L553): stack boundary.
- [Pico 2 W board makefile](https://github.com/adafruit/circuitpython/blob/11.0.0/ports/raspberrypi/boards/raspberry_pi_pico2_w/mpconfigboard.mk): board features and radio bus configuration.
- [RP port makefile](https://github.com/adafruit/circuitpython/blob/11.0.0/ports/raspberrypi/mpconfigport.mk): port features and RP2350 conditionals.
- [lwIP options](https://github.com/adafruit/circuitpython/blob/11.0.0/ports/raspberrypi/lwip_inc/lwipopts.h): network build parameters.
- [SSLSocket.c](https://github.com/adafruit/circuitpython/blob/11.0.0/shared-module/ssl/SSLSocket.c): native TLS callback translation.
- [Python function implementation](https://github.com/adafruit/circuitpython/blob/11.0.0/py/objfun.c) and [PYSTACK implementation](https://github.com/adafruit/circuitpython/blob/11.0.0/py/pystack.c): prior Chapter 22 investigation; detailed re-audit pending.

Outstanding: enumerate all settings.toml consumers across applicable modules; verify runtime API availability and effective defaults on clonker-dev; resolve native allocator implementation, exact linker memory layout, submodule revisions, effective lwIP and mbedTLS configuration; reconcile Clonker-specific settings with the current settings.example.toml. This initial inventory is deliberately not a claim of exhaustive verification.

Related project documents: `PYTHON_EXECUTION_CONTEXT_INVESTIGATION.md`, `TCP_GREMLIN_INVESTIGATION.md`, `FIRMWARE_NETWORK.md`, `DEVELOPMENT.md`.
