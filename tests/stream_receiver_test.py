#!/usr/bin/env python3
"""Unit test: the fbstream protocol as DeviceHub reads it from the streamer's SSH command.

Writes a config packet and chunked, zlib-compressed frames (each with its u16 length in front, as dhcap and dhstream
write them to stdout) into a pipe a StreamReceiver reads (the same class the UI's live view serves from) and checks
reassembly, lagged-frame discard, undo-pan rotation (portrait panel on a landscape screen), the BGR pixel order of
the PNG it produces, and that the end of the stream is noticed.
Import works at all thanks to the fb_receiver protocol details documented in devhubd.py.
"""
import os, socket, struct, sys, time, zlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import devhubd as dh


def fail(msg):
    print("FAIL: %s" % msg)
    sys.exit(1)


def pack_cfg(w, h, bpp):
    return struct.pack("!BIIH", 1, w, h, bpp)


def frame_packets(fid, raw, chunk=900):
    comp = zlib.compress(raw, 1)
    tot = max(1, (len(comp) + chunk - 1) // chunk)
    out = []
    for i in range(tot):
        part = comp[i * chunk:(i + 1) * chunk]
        out.append(struct.pack("!BIHHII", 2, fid, i, tot, len(part), len(raw)) + part)
    return out


def png_dims(png):
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", png[16:24])


def png_rows(png):
    """The unfiltered rows: IHDR, then every IDAT, zlib-decoded. fb_to_png writes filter byte 0 rows."""
    i, dat = 8, b""
    while i < len(png):
        ln = struct.unpack(">I", png[i:i + 4])[0]
        tag, data = png[i + 4:i + 8], png[i + 8:i + 8 + ln]
        if tag == b"IDAT":
            dat += data
        i += 8 + ln + 4
    raw = zlib.decompress(dat)
    stride = 1 + png_dims(png)[0] * 3
    return [raw[y * stride:(y + 1) * stride] for y in range(png_dims(png)[1])]


def pixel(row, x):
    return tuple(row[1 + x * 3:1 + x * 3 + 3])


class FakeProc:
    """Stands in for the ssh process: its stdout is a pipe this test writes to."""
    def __init__(self):
        r, self.w = os.pipe()
        self.stdout = os.fdopen(r, "rb", buffering=0)
        self.stderr = open(os.devnull, "rb")
        self.returncode = None

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        self.returncode = 0 if self.returncode is None else self.returncode
        return self.returncode

    def kill(self):
        self.end()

    def end(self):
        if self.w is not None:
            os.close(self.w)
            self.w = None


def send(pkt):
    """in small pieces with pauses, as a pipe from ssh delivers a big packet: the reader must wait for the rest"""
    data = struct.pack("!H", len(pkt)) + pkt
    for i in range(0, len(data), 7):
        os.write(proc.w, data[i:i + 7])
        if i % 70 == 0:
            time.sleep(0.001)


proc = FakeProc()
s = dh.StreamReceiver("t", 4, "drm")
s.proc = proc
dh.fb_to_jpeg = lambda *a, **k: None   # these assertions are about the PNG fallback bytes
s.start()

# a portrait frame (4x8, bpp 32) that the desk shows on a landscape screen ("8x4"): rotation expected.
# fb order BGR(X): red pixel = 0,0,255,255 in the device's bytes, blue = 255,0,0,255, rest a quiet grey.
W, H, bpp = 4, 8, 32
raw = bytearray(W * H * 4)          # a portrait frame (4x8) shown on a landscape screen ("8x4")


def put(x, y, px):
    raw[(y * W + x) * 4:(y * W + x) * 4 + 4] = bytes(px)


put(0, 0, (40, 40, 40, 255))
put(2, 5, (0, 0, 255, 255))         # rgb red, in the device's BGR bytes
put(2, 6, (255, 0, 0, 255))         # rgb blue
send(pack_cfg(W, H, bpp))
time.sleep(0.1)
for p in frame_packets(7, bytes(raw)):
    send(p)

end = time.time() + 2
while time.time() < end and s.frame is None:
    time.sleep(0.05)
if not s.frame:
    fail("no frame reassembled from the packets")
if s.frame[0] != 7:
    fail("wrong frame id: %d" % s.frame[0])
if s.cfg != (4, 8, 32):
    fail("config lost or wrong: %r" % (s.cfg,))
st = s.status()
if st["w"] != 4 or st["h"] != 8 or st["frames"] != 1:
    fail("status wrong: %r" % st)

mime, png = s.image({"screen": "8x4"})
if mime != "image/png":
    fail("expected the PNG fallback, got %s" % mime)
if not png:
    fail("png did not come out")
if png_dims(png) != (8, 4):
    fail("portrait frame not rotated to the landscape screen: %r" % (png_dims(png),))
rows = png_rows(png)
# rotate_cw maps the old column x to new row y=x and old y to x=old_h-1-y (same call the screenshot
# routes use, so the live view matches saved screenshots):
# grey (0,0) -> (0,7), red (2,5) -> (2,2), blue (2,6) -> (2,1)
if pixel(rows[2], 2) != (255, 0, 0):
    fail("red pixel not red at (2,2): %r" % (pixel(rows[2], 2),))
if pixel(rows[2], 1) != (0, 0, 255):
    fail("blue pixel not blue at (2,1): %r" % (pixel(rows[2], 1),))
if pixel(rows[0], 7) != (40, 40, 40):
    fail("background not grey at (0,7): %r" % (pixel(rows[0], 7),))

# fb_receiver's discard rules: a fully-old frame (done_fid - 10) and a late-completed stale frame do nothing
for p in frame_packets(20, bytes(raw)):
    send(p)
time.sleep(0.2)
if s.frame[0] != 20:
    fail("frame 20 did not complete")
for p in frame_packets(9, bytes(raw)):          # 9 <= 20 - 10: straight to the bin
    send(p)
time.sleep(0.2)
if s.frame[0] != 20:
    fail("a lagged frame (fid 9 after 20) was not discarded")

# a newer frame with a partial chunk count is cached, then a stale whole frame in between changes nothing
for p in frame_packets(103, bytes(raw)):
    send(p)
time.sleep(0.2)
saved_fid, saved_raw = s.frame
for p in frame_packets(97, bytes(raw)):
    send(p)
time.sleep(0.2)
if s.frame != (saved_fid, saved_raw):
    fail("a stale frame reassembled late overwrote a newer one")

# the png cache holds per fid: two polls of the same frame reuse the encoding, the next frame re-encodes
p1 = s.image({"screen": "8x4"})
p2 = s.image({"screen": "8x4"})
if p2 is not p1:
    fail("two polls of the same frame were not served from the cache")
next_frame = b"\x11\x22\x33\x44" * (W * H)
for p in frame_packets(104, next_frame):
    send(p)
time.sleep(0.2)
if s.frame[0] != 104:
    fail("frame 104 did not complete")
second = s.image({"screen": "8x4"})
if second is p1:
    fail("a new frame was not re-encoded (needed for real image changes)")

# the streamer quitting (or the connection dropping) ends the stream, and says so
proc.end()
end = time.time() + 2
while time.time() < end and not s.ended:
    time.sleep(0.05)
if not s.ended or not s.status()["ended"]:
    fail("the end of the streamer's output went unnoticed")
if "stopped" not in s.err:
    fail("no error for a stream that ended by itself: %r" % s.err)

# closing the view ends the ssh process, and that is no error
proc2 = FakeProc()
s2 = dh.StreamReceiver("t2", 4, "drm")
s2.proc = proc2
s2.start()
s2.close()
s2.join(2)
if s2.is_alive() or s2.err:
    fail("closing the view left the reader running or gave an error: %r" % s2.err)

# UDP (the default): a receiver on its own port takes the device's packets
W2, H2 = 4, 4
u = dh.StreamReceiver("t3", 4, "drm", port=19871, src="127.0.0.1")
u.start()
for _ in range(50):
    if u.bound or u.err:
        break
    time.sleep(0.02)
if not u.bound:
    fail("the UDP receiver did not bind: %s" % u.err)
sb = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sb.sendto(pack_cfg(W2, H2, 32), ("127.0.0.1", 19871))
time.sleep(0.1)
for p in frame_packets(5, b"\x01\x02\x03\xff" * (W2 * H2)):
    sb.sendto(p, ("127.0.0.1", 19871))
end = time.time() + 2
while time.time() < end and u.frame is None:
    time.sleep(0.05)
if not u.frame or u.frame[0] != 5 or u.status()["port"] != 19871:
    fail("no frame over UDP: %r" % (u.status(),))
u.close()
u.join(2)

# another device's streamer sending to the same port: dropped (only the device's own address is taken)...
other = dh.StreamReceiver("t4", 4, "drm", port=19872, src="10.255.255.1")
other.start()
for _ in range(50):
    if other.bound:
        break
    time.sleep(0.02)
sb.sendto(pack_cfg(W2, H2, 32), ("127.0.0.1", 19872))
time.sleep(0.3)
if other.cfg is not None:
    fail("a packet from another address was taken at once")
# ...but when it's the only sender (NAT, adb forwarding), it is taken after a short wait, and then only it
time.sleep(dh.StreamReceiver.LATCH_WAIT)
sb.sendto(pack_cfg(W2, H2, 32), ("127.0.0.1", 19872))
time.sleep(0.3)
if other.cfg is None or other.latched != "127.0.0.1":
    fail("the only sender was never taken")
if other.accept("10.255.255.9"):
    fail("a second sender was taken after latching")
other.close()
sb.close()
print("stream-receiver test OK")
