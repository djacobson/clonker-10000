"""Standalone LG webOS SSAP request laboratory.

CircuitPython 10.3.1 / Pico 2 W.

Reuses existing LG laboratory connection, registration,
certificate and WebSocket helpers.

Requires:
    /tests/test_lg_webos_lab.py
    /tests/test_lg_webos_home.py

WSS additionally requires:
    /tests/test_lg_webos_pairing.py
    /tests/lg_webos_ca.pem

Run:
    exec(open('/tests/test_lg_webos_ssap.py').read())

No production Clonker changes.
Never prints registration payloads or client keys.
"""

import gc
import json
import time
import socketpool
import wifi

# Load existing laboratory without executing its run().
with open('/tests/test_lg_webos_lab.py') as f:
    source = f.read().rsplit('\nrun()', 1)[0]

exec(source)
del source
gc.collect()


def probe(pool, uri, payload=None):
    """Connect, register, transmit and inspect response."""

    control = None
    started = time.monotonic()

    try:
        gc.collect()
        print()
        print('Free heap:', gc.mem_free())

        control, pending = registered_socket(pool)

        message = {
            'id': 'ssap-probe-1',
            'type': 'request',
            'uri': uri,
        }

        if payload is not None:
            message['payload'] = payload

        print('TX:', json.dumps(message))

        sent_at = time.monotonic()

        send_frame(
            control, 1,
            json.dumps(message).encode('utf-8')
        )

        for _ in range(8):
            response = next_json(control, pending)

            if response.get('id') != message['id']:
                print('Unrelated message:',
                      response.get('type'))
                continue

            elapsed = (
                time.monotonic() - sent_at
            ) * 1000

            print('RX:', json.dumps(response))
            print('Response time: {:.1f} ms'.format(
                elapsed
            ))

            result = response.get('payload') or {}

            if response.get('type') == 'error':
                print('RESULT: TV returned an error')
            elif result.get('returnValue') is False:
                print('RESULT: TV rejected request')
            elif response.get('type') == 'response':
                print('RESULT: Response received')
            else:
                print('RESULT: Unexpected response type')

            return

        print('RESULT: No matching response')

    except Exception as exc:
        print('EXCEPTION:', type(exc).__name__)
        print('DETAIL:', repr(exc))

    finally:
        if control is not None:
            try:
                control.close()
            except Exception as exc:
                print('Close error:', repr(exc))

        control = None
        gc.collect()

        print('Total elapsed: {:.1f} ms'.format(
            (time.monotonic() - started) * 1000
        ))
        print('Free heap after cleanup:', gc.mem_free())
        print('---')


def ssap_lab():
    print('=== LG webOS SSAP Laboratory ===')
    print('TV:', TV_IP, 'port', TV_PORT)

    if not wifi.radio.connected:
        print('STOP: Pico Wi-Fi disconnected')
        return

    if not CLIENT_KEY or CLIENT_KEY == \
            'PASTE_YOUR_CLIENT_KEY_HERE':
        print('STOP: Configure existing test client key')
        return

    pool = socketpool.SocketPool(wifi.radio)

    while True:
        print()
        print('1 = Read volume (known-good baseline)')
        print('2 = Read picture mode')
        print('3 = Set picture mode to Cinema (SDR)')
        print('4 = Launch Picture settings')
        print('5 = Enter arbitrary SSAP request')
        print('Q = Quit')

        choice = input('SSAP test: ').strip().upper()

        if choice == 'Q':
            break

        elif choice == '1':
            probe(
                pool,
                'ssap://audio/getVolume'
            )

        elif choice == '2':
            probe(
                pool,
                'ssap://settings/getSystemSettings',
                {
                    'category': 'picture',
                    'keys': ['pictureMode']
                }
            )

        elif choice == '3':
            probe(
                pool,
                'ssap://settings/setSystemSettings',
                {
                    'category': 'picture',
                    'settings': {
                        'pictureMode': 'cinema'
                    }
                }
            )

        elif choice == '4':
            probe(
                pool,
                'ssap://system.launcher/launch',
                {
                    'id': 'com.palm.app.settings',
                    'params': {
                        'target': 'PictureMode'
                    }
                }
            )

        elif choice == '5':
            uri = input('SSAP URI: ').strip()

            if not uri.startswith('ssap://'):
                print('Invalid SSAP URI')
                continue

            raw = input(
                'JSON payload (blank for none): '
            ).strip()

            try:
                payload = json.loads(raw) if raw else None
            except ValueError as exc:
                print('Invalid JSON:', str(exc))
                continue

            probe(pool, uri, payload)

        else:
            print('Unknown option')

    print('SSAP laboratory finished.')


ssap_lab()
