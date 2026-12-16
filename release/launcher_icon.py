"""Rasterize the launcher's original cut-corner tile and its isometric cube from source (placeholder artwork)."""
import math
import struct


# Coordinates on a 64-unit square. Each facet uses a flat, fully opaque color; later facets cover earlier ones.
FACETS = [
    ((10, 20, 32), [(3, 0), (63, 0), (63, 53), (53, 63), (0, 63), (0, 4)]),
    ((22, 39, 55), [(3, 0), (51, 0), (0, 52), (0, 4)]),
    ((245, 96, 100), [(47, 4), (59, 4), (56, 7), (44, 7)]),
    ((214, 238, 246), [(32, 10), (51, 21), (32, 32), (13, 21)]),
    ((70, 196, 220), [(51, 21), (51, 43), (32, 54), (32, 32)]),
    ((24, 74, 120), [(32, 32), (32, 54), (13, 43), (13, 21)]),
    ((255, 178, 74), [(32, 17), (39, 21), (32, 25), (25, 21)]),
]


def rgba(size):
    """Sample each pixel on a 4×4 grid and retain transparency at the tile edges."""
    side = size * 4
    canvas = bytearray(side * side * 4)
    for color, points in FACETS:
        scaled = [(x * side / 64, y * side / 64) for x, y in points]
        edges = list(zip(scaled, scaled[1:] + scaled[:1]))
        pixel = bytes((*color, 255))
        for row in range(side):
            y = row + 0.5
            xs = sorted(x1 + (y-y1) * (x2-x1) / (y2-y1)
                        for (x1, y1), (x2, y2) in edges if min(y1,y2) <= y < max(y1,y2))
            for first, last in zip(xs[::2], xs[1::2]):
                start, end = math.ceil(first - 0.5), math.ceil(last - 0.5)
                offset = 4 * (row * side + start)
                canvas[offset:offset + (end-start)*4] = pixel * (end-start)
    result = bytearray(size * size * 4)
    for y in range(size):
        for x in range(size):
            offset = (4*y*side + 4*x) * 4
            samples = b''.join(canvas[i:i+16] for i in range(offset, offset+4*side*4, side*4))
            count = sum(samples[3::4]) // 255
            if count:
                color = [sum(samples[channel::4]) // count for channel in range(3)]
                i = 4 * (y * size + x)
                result[i:i+4] = bytes((*color, (255 * count + 8) // 16))
    return bytes(result)


def icon_image(size, pixels):
    row_size = size * 4
    xor = bytearray()
    mask = bytearray()
    for y in reversed(range(size)):
        row = pixels[y*row_size:(y+1)*row_size]
        bgra = bytearray(row)
        bgra[0::4], bgra[2::4] = row[2::4], row[0::4]
        xor.extend(bgra)
        bits = bytearray(4 * ((size + 31) // 32))
        for x, alpha in enumerate(row[3::4]):
            if alpha == 0:
                bits[x // 8] |= 128 >> (x % 8)
        mask.extend(bits)
    return struct.pack('<IiiHHIIiiII', 40, size, 2*size, 1, 32, 0, len(xor), 0, 0, 0, 0) + xor + mask


def windows_icon(render=rgba):
    """Return the .ico file and the expected PE resources in directory order."""
    images = {size: icon_image(size, render(size)) for size in (16, 24, 32, 48, 64, 128, 256)}
    header = bytearray(struct.pack('<HHH', 0, 1, len(images)))
    position = len(header) + 16 * len(images)
    for size, image in images.items():
        dim = size % 256
        header.extend(struct.pack('<BBBBHHII', dim, dim, 0, 0, 1, 32, len(image), position))
        position += len(image)
    return bytes(header) + b''.join(images.values()), images


def png(size):
    """The icon as a PNG file, for a store listing (python release/launcher_icon.py 1024 icon.png)."""
    import zlib
    pixels = rgba(size)
    rows = b''.join(b'\0' + pixels[y*4*size:(y+1)*4*size] for y in range(size))
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


if __name__ == '__main__':
    import sys
    if len(sys.argv) != 3 or not sys.argv[1].isdigit() or not 16 <= int(sys.argv[1]) <= 2048:
        sys.exit('usage: launcher_icon.py SIZE OUTPUT.png   (SIZE from 16 to 2048)')
    with open(sys.argv[2], 'xb') as out:
        out.write(png(int(sys.argv[1])))
