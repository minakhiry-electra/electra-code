# -*- coding: utf-8 -*-
"""Opening the app on the phone, over the same Wi-Fi, only while he asks.

Two rules shape this file.

* Nothing here is remembered. The listener starts when he turns it on and the
  program forgets it at once, so a restart is always closed.
* Nothing here reaches further than the addresses of this machine's own network
  cards. Each address that will be shown gets its own listener; an address that
  cannot be bound is not shown, so the panel never offers a dead one.
"""

import socket
import threading

from http.server import ThreadingHTTPServer

DEFAULT_PORT = 8766


def _usable(address):
    if not address or ':' in address:                 # IPv6 is not offered
        return False
    if address.startswith(('127.', '0.', '169.254.')):  # loopback, unset, auto
        return False
    return True


def local_addresses():
    """Every IPv4 address this machine answers on, the likeliest one first.

    The first entry is the address the default route would use, which on a
    laptop is almost always the Wi-Fi. ``likely`` marks it so the panel can say
    which one to try first.
    """
    found = []
    seen = set()

    def add(address, likely, source):
        if not _usable(address) or address in seen:
            return
        seen.add(address)
        found.append({'address': address, 'likely': likely, 'source': source})

    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(('8.8.8.8', 80))     # no packet leaves the machine
            add(probe.getsockname()[0], True, 'default route')
        finally:
            probe.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None,
                                       socket.AF_INET):
            add(info[4][0], False, 'host name')
    except Exception:
        pass
    return found


class Share(object):
    """The second listener: this machine's own network, nothing wider."""

    def __init__(self, handler, port=DEFAULT_PORT):
        self.handler = handler
        self.port = port
        self.listeners = []
        self.lock = threading.Lock()

    @property
    def enabled(self):
        return bool(self.listeners)

    def start(self, port=None, addresses=None):
        """Open one listener per address. Returns what is actually listening."""
        with self.lock:
            if self.listeners:
                return self.listeners
            wanted = port or self.port
            for item in (addresses if addresses is not None
                         else local_addresses()):
                address = item['address']
                for candidate in (wanted, 0):
                    try:
                        httpd = ThreadingHTTPServer((address, candidate),
                                                    self.handler)
                    except OSError:
                        continue
                    httpd.daemon_threads = True
                    thread = threading.Thread(target=httpd.serve_forever)
                    thread.daemon = True
                    thread.start()
                    self.listeners.append({'address': address,
                                           'port': httpd.server_address[1],
                                           'likely': item.get('likely', False),
                                           'httpd': httpd,
                                           'thread': thread})
                    if self.port == DEFAULT_PORT:
                        self.port = httpd.server_address[1]
                    break
            if not self.listeners:
                raise OSError('no network address could be opened')
            return self.listeners

    def stop(self):
        """Close every listener. After this the phone cannot reach the app."""
        with self.lock:
            listeners, self.listeners = self.listeners, []
        for item in listeners:
            try:
                item['httpd'].shutdown()
            except Exception:
                pass
            try:
                item['httpd'].server_close()
            except Exception:
                pass
            try:
                item['thread'].join(timeout=2)
            except Exception:
                pass
        return True

    def state(self):
        """What the panel shows: on or off, and the addresses that work."""
        items = []
        for item in self.listeners:
            address = item['address']
            items.append({'address': address,
                          'port': item['port'],
                          'likely': item['likely'],
                          'url': 'http://%s:%d/' % (address, item['port'])})
        items.sort(key=lambda entry: (not entry['likely'], entry['address']))
        return {'enabled': self.enabled,
                'addresses': items,
                'network': bool(items) or bool(local_addresses())}
