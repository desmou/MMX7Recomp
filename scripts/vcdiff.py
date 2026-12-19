#!/usr/bin/env python3
"""Applies an xdelta3 patch (VCDIFF, RFC 3284, with xdelta3's extensions) to a file.

    vcdiff.py <source> <patch> <target>

Setup uses it for mods distributed as patches of the player's own disc image: no other tool is needed. It reads what
xdelta3 3.x writes: the default code table, the address cache, source and target windows, the Adler-32 of each window
(checked) and the LZMA secondary compression of its sections. Exit code 0: the target was written; 3: the patch does not
fit this source or is damaged (the reason is on stderr); 1: a file could not be read or written.
"""
import lzma
import mmap
import os
import sys
import zlib

VCD_DECOMPRESS, VCD_CODETABLE, VCD_APPHEADER = 1, 2, 4
VCD_SOURCE, VCD_TARGET, VCD_ADLER32 = 1, 2, 4
LZMA = 2
NOOP, ADD, RUN, COPY = 0, 1, 2, 3
NEAR, SAME = 4, 3


class BadPatch(Exception):
    pass


def code_table():
    """RFC 3284's default instruction code table: 256 entries of (type1, size1, mode1, type2, size2, mode2)."""
    table = [(RUN, 0, 0, NOOP, 0, 0)]
    table += [(ADD, s, 0, NOOP, 0, 0) for s in [0] + list(range(1, 18))]
    for mode in range(9):
        table += [(COPY, s, mode, NOOP, 0, 0) for s in [0] + list(range(4, 19))]
    for mode in range(6):
        table += [(ADD, a, 0, COPY, c, mode) for a in range(1, 5) for c in range(4, 7)]
    for mode in range(6, 9):
        table += [(ADD, a, 0, COPY, 4, mode) for a in range(1, 5)]
    table += [(COPY, 4, mode, ADD, 1, 0) for mode in range(9)]
    assert len(table) == 256
    return table


TABLE = code_table()


class Reader:
    def __init__(self, data, at=0):
        self.data, self.at = data, at

    def byte(self):
        if self.at >= len(self.data):
            raise BadPatch("the patch ends early")
        value = self.data[self.at]
        self.at += 1
        return value

    def number(self):
        value = 0
        for _ in range(10):
            b = self.byte()
            value = (value << 7) | (b & 0x7F)
            if not b & 0x80:
                return value
        raise BadPatch("a number in the patch is too long")

    def take(self, count):
        if self.at + count > len(self.data):
            raise BadPatch("the patch ends early")
        part = self.data[self.at:self.at + count]
        self.at += count
        return part


def section(reader, size, compressed, secondary, streams, kind):
    raw = reader.take(size)
    if not compressed:
        return bytes(raw)
    if secondary != LZMA:
        raise BadPatch("the patch uses a secondary compression other than LZMA")
    inner = Reader(raw)
    length = inner.number()
    # xdelta3 keeps one xz stream for each kind of section across the whole patch and flushes it at the end of every
    # window, so each window's part continues the one before and the stream is never finished.
    stream = streams.setdefault(kind, lzma.LZMADecompressor(lzma.FORMAT_XZ))
    try:
        data = stream.decompress(bytes(raw[inner.at:]), length)
    except (lzma.LZMAError, EOFError) as error:
        raise BadPatch(f"a compressed part of the patch is damaged ({error})") from None
    if len(data) != length:
        raise BadPatch("a compressed part of the patch has the wrong size")
    return data


def apply(source, patch, out):
    """Writes the target to the binary stream `out`; returns its size. `source` and `patch` are bytes-like."""
    r = Reader(patch)
    if bytes(r.take(3)) != b"\xd6\xc3\xc4" or r.byte() != 0:
        raise BadPatch("this file is not an xdelta3 (VCDIFF) patch")
    header = r.byte()
    secondary = r.byte() if header & VCD_DECOMPRESS else 0
    if header & VCD_CODETABLE:
        raise BadPatch("the patch uses its own code table, which this reader does not support")
    if header & VCD_APPHEADER:
        r.take(r.number())
    written = 0
    target = bytearray()  # everything written so far, for windows that copy from the target (VCD_TARGET)
    keep_target = False
    streams = {}
    while r.at < len(patch):
        indicator = r.byte()
        segment = b""
        if indicator & (VCD_SOURCE | VCD_TARGET):
            length, position = r.number(), r.number()
            if indicator & VCD_SOURCE:
                if position + length > len(source):
                    raise BadPatch("the patch was made for another file (it reads past the end of this one)")
                segment = memoryview(source)[position:position + length]
            else:
                keep_target = True
                if position + length > len(target):
                    raise BadPatch("the patch is damaged (it copies from a part not yet written)")
                segment = bytes(target[position:position + length])
        r.number()  # length of the delta encoding
        size = r.number()
        delta = r.byte()
        data_size, inst_size, addr_size = r.number(), r.number(), r.number()
        checksum = int.from_bytes(r.take(4), "big") if indicator & VCD_ADLER32 else None
        data = section(r, data_size, delta & 1, secondary, streams, 1)
        inst = section(r, inst_size, delta & 2, secondary, streams, 2)
        addr = section(r, addr_size, delta & 4, secondary, streams, 4)
        window = decode(segment, size, data, inst, addr)
        if checksum is not None and zlib.adler32(window) != checksum:
            raise BadPatch("the patch was made for another file: a part of the result has the wrong checksum")
        out.write(window)
        if keep_target:
            target += window
        written += len(window)
    return written


def decode(segment, size, data, inst, addr):
    window = bytearray(size)
    seg_len = len(segment)
    near = [0] * NEAR
    same = [0] * (SAME * 256)
    next_near = 0
    d = i = a = 0
    here = 0
    n_inst = len(inst)

    def number(buf, at):
        value = 0
        while True:
            b = buf[at]
            at += 1
            value = (value << 7) | (b & 0x7F)
            if not b & 0x80:
                return value, at

    try:
        while i < n_inst:
            code = TABLE[inst[i]]
            i += 1
            for kind, size1, mode in ((code[0], code[1], code[2]), (code[3], code[4], code[5])):
                if kind == NOOP:
                    continue
                if size1 == 0:
                    size1, i = number(inst, i)
                if kind == ADD:
                    window[here:here + size1] = data[d:d + size1]
                    d += size1
                elif kind == RUN:
                    window[here:here + size1] = data[d:d + 1] * size1
                    d += 1
                else:
                    position = seg_len + here
                    if mode == 0:
                        address, a = number(addr, a)
                    elif mode == 1:
                        value, a = number(addr, a)
                        address = position - value
                    elif mode < 2 + NEAR:
                        value, a = number(addr, a)
                        address = near[mode - 2] + value
                    else:
                        address = same[(mode - 2 - NEAR) * 256 + addr[a]]
                        a += 1
                    near[next_near] = address
                    next_near = (next_near + 1) % NEAR
                    same[address % (SAME * 256)] = address
                    if address + size1 <= seg_len:
                        window[here:here + size1] = segment[address:address + size1]
                    elif address >= seg_len and address - seg_len + size1 <= here:
                        start = address - seg_len
                        window[here:here + size1] = window[start:start + size1]
                    else:  # overlapping: byte by byte, as the copy may read what it writes
                        for k in range(size1):
                            at = address + k
                            window[here + k] = segment[at] if at < seg_len else window[at - seg_len]
                here += size1
    except IndexError:
        raise BadPatch("the patch is damaged (an instruction reads past its data)") from None
    if here != size:
        raise BadPatch("the patch is damaged (a part of the result has the wrong size)")
    return window


def main(argv):
    if len(argv) != 4:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    part = argv[3] + ".part"
    try:
        with open(argv[1], "rb") as s, open(argv[2], "rb") as p:
            source = mmap.mmap(s.fileno(), 0, access=mmap.ACCESS_READ) if os.fstat(s.fileno()).st_size else b""
            patch = mmap.mmap(p.fileno(), 0, access=mmap.ACCESS_READ) if os.fstat(p.fileno()).st_size else b""
            with open(part, "wb") as out:
                apply(source, patch, out)
        os.replace(part, argv[3])
    except BadPatch as error:
        print(f"The patch cannot be applied to this disc image: {error}.", file=sys.stderr)
        _remove(part)
        return 3
    except OSError as error:
        print(f"The patch could not be applied: {error.strerror or error}", file=sys.stderr)
        _remove(part)
        return 1
    return 0


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


if __name__ == "__main__":
    sys.exit(main(sys.argv))
