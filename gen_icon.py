import struct, zlib

def create_png(width, height):
    """Create a minimal valid PNG with a simple gradient."""
    def chunk(typ, data):
        c = typ + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)

    w = 256
    h = 256
    
    raw = b''
    for y in range(h):
        raw += b'\x00'
        for x in range(w):
            r = int(50 + (x / w) * 40)
            g = int(40 + (y / h) * 60)
            b = int(100 + (x / w) * 100 + (y / h) * 55)
            raw += bytes([r, g, b, 255])

    compressed = zlib.compress(raw)
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
    idat = chunk(b'IDAT', compressed)
    iend = chunk(b'IEND', b'')

    with open(r'E:\office\yozo-ai-buddy\app-icon.png', 'wb') as f:
        f.write(sig + ihdr + idat + iend)
    print(f'Created {w}x{h} PNG: {len(sig+ihdr+idat+iend)} bytes')

create_png(1024, 1024)
