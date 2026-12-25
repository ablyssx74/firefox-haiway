#!/usr/bin/env python3
# Makes firefox.hvif from Mozilla's Firefox logo, keeping its curves and gradients:
#   python3 firefoxicon.py about-logo.svg firefox.hvif
# about-logo.svg is browser/branding/official/content/about-logo.svg of github.com/mozilla-firefox/firefox.
# The Firefox logo is a trademark of the Mozilla Foundation; it is used here only to label the program that runs Firefox.
import math, re, struct, sys
import xml.etree.ElementTree as ET

# affine matrices as (a, b, c, d, e, f): x' = a*x + c*y + e, y' = b*x + d*y + f
def mul(m, n):
    return (m[0]*n[0] + m[2]*n[1], m[1]*n[0] + m[3]*n[1], m[0]*n[2] + m[2]*n[3], m[1]*n[2] + m[3]*n[3],
        m[0]*n[4] + m[2]*n[5] + m[4], m[1]*n[4] + m[3]*n[5] + m[5])
def translate(x, y): return (1, 0, 0, 1, x, y)
def scale(x, y): return (x, 0, 0, y, 0, 0)

def transform(text):
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r'(\w+)\(([^)]*)\)', text or ''):
        v = [float(x) for x in re.findall(r'-?(?:\d*\.\d+|\d+)', args)]
        if name == 'matrix': n = tuple(v)
        elif name == 'scale': n = scale(v[0], v[-1])
        elif name == 'translate': n = translate(v[0], v[1] if len(v) > 1 else 0)
        elif name == 'rotate':
            r = math.radians(v[0]); c, s = math.cos(r), math.sin(r)
            n = (c, s, -s, c, 0, 0)
            if len(v) == 3: n = mul(mul(translate(v[1], v[2]), n), translate(-v[1], -v[2]))
        else: raise SystemExit('transform ' + name)
        m = mul(m, n)
    return m

def number(text, default):
    if text is None: text = default
    return float(text[:-1]) / 100 if text.endswith('%') else float(text)

def parse_path(d):
    """[subpath], a subpath being [[point, control in, control out]]."""
    tokens = re.findall(r'[A-Za-z]|-?(?:\d*\.\d+|\d+\.?)(?:e-?\d+)?', d)
    i, command, subpaths, points = 0, None, [], []
    x = y = 0.0
    last_control = None
    def take():
        nonlocal i
        i += 1
        return float(tokens[i - 1])
    def flag():
        # an arc's flags may be written together with what follows them
        nonlocal i
        first, rest = tokens[i][0], tokens[i][1:]
        if rest:
            tokens[i] = rest
        else:
            i += 1
        return first == '1'
    def arc(rx, ry, angle, large, sweep, end):
        """An elliptical arc as cubic curves (SVG 1.1, F.6)."""
        if end == (x, y): return
        if not rx or not ry:
            line(*end)
            return
        rx, ry = abs(rx), abs(ry)
        co, si = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        hx, hy = (x - end[0]) / 2, (y - end[1]) / 2
        px, py = co*hx + si*hy, -si*hx + co*hy
        grow = px*px / (rx*rx) + py*py / (ry*ry)
        if grow > 1:
            rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
        under = rx*rx*py*py + ry*ry*px*px
        k = math.sqrt(max(0.0, rx*rx*ry*ry - under) / under)
        if large == sweep: k = -k
        qx, qy = k * rx * py / ry, -k * ry * px / rx
        cx, cy = co*qx - si*qy + (x + end[0]) / 2, si*qx + co*qy + (y + end[1]) / 2
        start = math.atan2((py - qy) / ry, (px - qx) / rx)
        turn = math.atan2((-py - qy) / ry, (-px - qx) / rx) - start
        if sweep and turn < 0: turn += 2 * math.pi
        if not sweep and turn > 0: turn -= 2 * math.pi
        parts = max(1, math.ceil(abs(turn) / (math.pi / 2) - 1e-6))
        step = turn / parts
        h = 4 / 3 * math.tan(step / 4)
        def at(t, along):
            ex, ey = rx * (math.cos(t) - along * math.sin(t)), ry * (math.sin(t) + along * math.cos(t))
            return (cx + co*ex - si*ey, cy + si*ex + co*ey)
        for n in range(parts):
            a, b = start + n * step, start + (n + 1) * step
            curve(at(a, h), at(b, -h), end if n == parts - 1 else at(b, 0))
    def finish():
        nonlocal points
        if points:
            # the closing point is the first one again
            if len(points) > 1 and math.dist(points[0][0], points[-1][0]) < 0.05:
                points[0][1] = points[-1][1]
                points.pop()
            subpaths.append(points)
        points = []
    def line(nx, ny):
        points.append([(nx, ny), (nx, ny), (nx, ny)])
    def curve(c1, c2, end):
        points[-1][2] = c1
        points.append([end, c2, end])
    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i]
            i += 1
        low = command.lower()
        ox, oy = (x, y) if command.islower() else (0, 0)
        if low == 'z':
            if points: x, y = points[0][0]
            finish()
            last_control = None
            continue
        if low != 'm' and not points:
            line(x, y)
        control = None
        if low == 'm':
            finish()
            x, y = ox + take(), oy + take()
            line(x, y)
            command = 'l' if command == 'm' else 'L'
        elif low == 'l':
            x, y = ox + take(), oy + take()
            line(x, y)
        elif low == 'h':
            x = ox + take()
            line(x, y)
        elif low == 'v':
            y = oy + take()
            line(x, y)
        elif low in 'cs':
            if low == 'c':
                c1 = (ox + take(), oy + take())
            else:
                c1 = (2*x - last_control[0], 2*y - last_control[1]) if last_control else (x, y)
            control = (ox + take(), oy + take())
            x, y = ox + take(), oy + take()
            curve(c1, control, (x, y))
        elif low == 'a':
            rx, ry, angle = take(), take(), take()
            large, sweep = flag(), flag()
            end = (ox + take(), oy + take())
            arc(rx, ry, angle, large, sweep, end)
            x, y = end
        else:
            raise SystemExit('path command ' + command)
        last_control = control
    finish()
    return subpaths

def coord(buf, v):
    if v == int(v) and -32 <= v <= 95:
        buf.append(int(v) + 32)
    else:
        value = int((max(-128.0, min(192.0, v)) + 128.0) * 102.0) | 32768
        buf.extend([value >> 8, value & 255])

def float24(buf, v):
    i = struct.unpack('<I', struct.pack('<f', v))[0]
    exponent = ((i >> 23) & 255) - 127
    if v == 0 or not -32 <= exponent < 32:
        buf.extend([0, 0, 0])
        return
    short = ((i >> 31) << 23) | ((exponent + 32) << 17) | ((i & 0x7fffff) >> 6)
    buf.extend([short >> 16, (short >> 8) & 255, short & 255])

svg = ET.parse(sys.argv[1]).getroot()
ns = '{http://www.w3.org/2000/svg}'
to_icon = scale(64 / float(svg.get('width')), 64 / float(svg.get('height')))
gradients = {g.get('id'): g for g in svg.iter() if g.tag in (ns + 'linearGradient', ns + 'radialGradient')}

paths, styles, shapes = [], [], []
for element in svg.iter(ns + 'path'):
    subpaths = parse_path(element.get('d'))
    g = gradients[re.match(r'url\(#(\w+)\)', element.get('fill')).group(1)]
    # the gradient's units are fractions of the box around the path
    xs, ys = [], []
    for points in subpaths:
        for n, p in enumerate(points):
            q = points[(n + 1) % len(points)]
            for k in range(33):
                t = k / 32
                u = 1 - t
                for axis, out in ((0, xs), (1, ys)):
                    out.append(u**3*p[0][axis] + 3*u*u*t*p[2][axis] + 3*u*t*t*q[1][axis] + t**3*q[0][axis])
    box = mul(translate(min(xs), min(ys)), scale(max(xs) - min(xs), max(ys) - min(ys)))
    m = mul(mul(to_icon, box), transform(g.get('gradientTransform')))
    if g.tag == ns + 'radialGradient':
        # HVIF's circular gradient: centre at the origin, radius 64
        kind = 1
        r = number(g.get('r'), '50%')
        m = mul(m, mul(translate(number(g.get('cx'), '50%'), number(g.get('cy'), '50%')), scale(r / 64, r / 64)))
    else:
        # HVIF's linear gradient runs along x from -64 to 64
        kind = 0
        x1, y1 = number(g.get('x1'), '0%'), number(g.get('y1'), '0%')
        x2, y2 = number(g.get('x2'), '100%'), number(g.get('y2'), '0%')
        dx, dy = (x2 - x1) / 128, (y2 - y1) / 128
        m = mul(m, (dx, dy, -dy, dx, (x1 + x2) / 2, (y1 + y2) / 2))
    stops = []
    for stop in g.findall(ns + 'stop'):
        c = stop.get('stop-color').lstrip('#')
        stops.append((round(number(stop.get('offset'), '0') * 255), int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16),
            round(number(stop.get('stop-opacity'), '1') * 255)))
    used = []
    for points in subpaths:
        used.append(len(paths))
        paths.append([[(to_icon[0]*p[0], to_icon[3]*p[1]) for p in point] for point in points])
    shapes.append((len(styles), used))
    styles.append((kind, m, stops))

buf = bytearray(b'ncif')
buf.append(len(styles))
for kind, m, stops in styles:
    opaque = all(s[4] == 255 for s in stops)
    buf.extend([2, kind, 2 | (4 if opaque else 0), len(stops)])     # a gradient with a transformation
    for v in m:
        float24(buf, v)
    for s in stops:
        buf.extend(s[:4] if opaque else s)
buf.append(len(paths))
for points in paths:
    if len(points) > 255: raise SystemExit('too many points')
    buf.extend([2, len(points)])                                    # closed, with curves
    for point, control_in, control_out in points:
        for p in (point, control_in, control_out):
            coord(buf, p[0])
            coord(buf, p[1])
buf.append(len(shapes))
for style, used in shapes:
    buf.extend([10, style, len(used)] + used + [0])
open(sys.argv[2], 'wb').write(buf)
print(len(shapes), 'shapes,', len(paths), 'paths,', len(buf), 'bytes')
