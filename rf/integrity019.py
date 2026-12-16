"""Read-only verifier for the exact build019 elf2bin + ELRS fixture.

The application checksum covers the original zero-filled CRC slots. ELRS appends
its separately verified metadata after the eboot length. No hardware access.
"""
import struct


def crc32_mpeg2(data):
    value = 0xffffffff
    for octet in data:
        value ^= octet << 24
        for _ in range(8):
            value = ((value << 1) ^ (0x04c11db7 if value & 0x80000000 else 0)) & 0xffffffff
    return value


def verify_image(image, end):
    if end < 0x1020 or end > min(len(image), 0xf3000) or end % 16:
        raise ValueError('RX application size')
    data = bytearray(image[:end])
    size, stored = struct.unpack_from('<II', data, 0x1010)
    if size != end:
        raise ValueError('RX eboot size')
    data[0x1010:0x1018] = bytes(8)
    counts = []
    for base, limit in ((0, 4096), (4096, end)):
        count = data[base + 1]
        if data[base] != 0xe9 or not 0 < count <= 16 or (base == 0 and count != 2):
            raise ValueError('RX image header')
        counts.append(count)
        pos = base + 8
        checksum = 0xef
        for idx in range(count):
            if pos + 8 > limit:
                raise ValueError('RX section header')
            length = struct.unpack_from('<I', data, pos + 4)[0]
            pos += 8
            if pos + length >= limit or (base and idx == 0 and length < 8):
                raise ValueError('RX section size')
            for val in data[pos:pos+length]:
                checksum ^= val
            pos += length
        last = pos | 15
        if last >= limit or any(data[pos:last]) or data[last] != checksum:
            raise ValueError('RX segment checksum or padding')
        if (base and last+1 != end) or (not base and any(b != 0xaa for b in data[last+1:limit])):
            raise ValueError('RX extent or boot padding')
    if crc32_mpeg2(data) != stored:
        raise ValueError('RX application CRC')
    return {'segments': counts, 'crc32_mpeg2': f'{stored:08x}', 'application_extent': size}
