# -*- coding: utf-8 -*-
"""The phone door: the QR, the addresses, and closing it again.

The QR is checked the only way that means anything: the picture the app serves
is decoded back to the address it stands for. That needs a decoder, so when
none is installed the check says so out loud instead of pretending.
"""

import json
import os
import shutil
import tempfile
import threading
import urllib.parse
import urllib.request

import harness
from harness import check, equal, finish, section

from electra import lan, qr, server

URL = 'http://192.168.1.5:8766/'
FOLDER = []
HTTPD = []
PORT = [8851]


def decoder():
    try:
        import zxingcpp
        return 'zxingcpp', zxingcpp
    except Exception:
        pass
    try:
        import cv2
        return 'cv2', cv2
    except Exception:
        pass
    try:
        import pyzbar.pyzbar as pyzbar
        return 'pyzbar', pyzbar
    except Exception:
        pass
    return None, None


def read_png(data, path):
    """Write the bytes and hand back the pixels as a list of rows."""
    with open(path, 'wb') as handle:
        handle.write(data)
    try:
        from PIL import Image
    except Exception:
        return None
    return Image.open(path).convert('L')


section('the code itself')
grid = qr.matrix(URL)
check('the matrix is square', all(len(row) == len(grid) for row in grid))
check('a version 2 symbol for a short address', len(grid) == 25)
equal('the three finder corners are filled', grid[0][0] and grid[0][-1] and
      grid[-1][0], True)
equal('the top left corner carries a finder pattern', grid[0][:7],
      [True] * 7)
equal('with its light ring inside', [grid[1][0], grid[1][1], grid[1][6]],
      [True, False, True])
big = qr.matrix('x' * 120)
check('a longer address needs a bigger symbol', len(big) > len(grid))

png = qr.png_bytes(grid)
equal('the picture is a PNG', png[:8], b'\x89PNG\r\n\x1a\n')
import struct
equal('and its size follows the quiet zone',
      struct.unpack('>II', png[16:24]), ((25 + 8) * 8, (25 + 8) * 8))
check('the svg is the same code as shapes', qr.svg_text(grid).startswith('<svg'))

section('decoding the picture back')
name, module = decoder()
folder = tempfile.mkdtemp()
shot = os.path.join(folder, 'code.png')
image = read_png(png, shot)
if name is None or image is None:
    print('  note: no QR decoder installed here, so the round trip was not run')
else:
    text = None
    if name == 'zxingcpp':
        import numpy
        codes = module.read_barcodes(numpy.array(image))
        text = codes[0].text if codes else None
    elif name == 'cv2':
        import numpy
        found, _, _ = module.QRCodeDetector().detectAndDecode(
            numpy.array(image))
        text = found or None
    else:
        found = module.decode(image)
        text = found[0].data.decode('utf-8') if found else None
    equal('the picture decodes to the address', text, URL)
    other = qr.png_bytes(qr.matrix('http://10.0.0.7:8766/'))
    image2 = read_png(other, shot)
    text2 = None
    if name == 'zxingcpp':
        import numpy
        codes = module.read_barcodes(numpy.array(image2))
        text2 = codes[0].text if codes else None
    elif name == 'cv2':
        import numpy
        found, _, _ = module.QRCodeDetector().detectAndDecode(
            numpy.array(image2))
        text2 = found or None
    else:
        found = module.decode(image2)
        text2 = found[0].data.decode('utf-8') if found else None
    equal('and a different address gives a different readable code', text2,
          'http://10.0.0.7:8766/')

section('which addresses are offered')
equal('loopback is not offered', lan._usable('127.0.0.1'), False)
equal('a link-local address is not offered', lan._usable('169.254.3.4'), False)
equal('an empty address is not offered', lan._usable(''), False)
equal('IPv6 is not offered', lan._usable('fe80::1'), False)
equal('a real one is offered', lan._usable('192.168.1.5'), True)

section('the door itself')
share = lan.Share(server.Handler, port=0)
opened = share.start(addresses=[{'address': '127.0.0.1', 'likely': True}])
check('it listens', share.enabled)
equal('on one address', len(opened), 1)
port = opened[0]['port']
check('and the address it reports is the one it bound',
      share.state()['addresses'][0]['url'] == 'http://127.0.0.1:%d/' % port)
share.stop()
equal('after closing it is off', share.enabled, False)
try:
    urllib.request.urlopen('http://127.0.0.1:%d/' % port, timeout=2)
    check('and the port refuses connections', False)
except Exception:
    check('and the port refuses connections', True)


def start():
    folder = tempfile.mkdtemp(prefix='electra-lan-')
    FOLDER.append(folder)
    httpd = server.serve(os.path.join(folder, 'app.db'),
                         os.path.join(folder, 'files'), '127.0.0.1', PORT[0])
    thread = threading.Thread(target=httpd.serve_forever)
    thread.daemon = True
    thread.start()
    HTTPD.append(httpd)
    return 'http://127.0.0.1:%d' % PORT[0]


def stop():
    share = getattr(server.Handler, 'share', None)
    if share is not None and share.enabled:
        share.stop()
    for httpd in HTTPD:
        httpd.shutdown()
        httpd.server_close()
    for folder in FOLDER:
        shutil.rmtree(folder, ignore_errors=True)


def get(path, raw=False):
    with urllib.request.urlopen(path, timeout=10) as response:
        body = response.read()
        return body if raw else json.loads(body.decode('utf-8'))


def post(path, payload):
    request = urllib.request.Request(
        path, data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode('utf-8'))


section('the endpoints the panel calls')
base = start()
server.Handler.share = lan.Share(server.Handler, port=0)
original = lan.local_addresses
lan.local_addresses = lambda: [{'address': '127.0.0.1', 'likely': True,
                                'source': 'test'}]
try:
    first = get(base + '/api/lan')
    equal('it starts closed', first['enabled'], False)
    equal('with no address to show', first['addresses'], [])
    opened = post(base + '/api/lan/toggle', {'enabled': True})
    equal('turning it on opens it', opened['enabled'], True)
    check('and gives an address', bool(opened['addresses']))
    url = opened['addresses'][0]['url']
    check('the address is a url', url.startswith('http://'))
    picture = get(base + '/api/lan/qr.png?u=' + urllib.parse.quote(url, safe=''),
                  raw=True)
    equal('the code endpoint answers with a picture', picture[:8],
          b'\x89PNG\r\n\x1a\n')
    closed = post(base + '/api/lan/toggle', {'enabled': False})
    equal('turning it off closes it', closed['enabled'], False)
    equal('and forgets the address', closed['addresses'], [])
    try:
        get(base + '/api/lan/qr.png?u=javascript:alert(1)', raw=True)
        check('a non-address is refused', False)
    except Exception:
        check('a non-address is refused', True)
finally:
    lan.local_addresses = original
    stop()
    shutil.rmtree(folder, ignore_errors=True)

raise SystemExit(finish('test_lan.py'))
