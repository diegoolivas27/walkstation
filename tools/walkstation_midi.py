#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Walkstation: a song as a Standard MIDI File, recorded from the FM-1's MIDI out as it plays.

    python3 tools/walkstation_midi.py song.mid                # waits for PLAY, records to STOP, writes song.mid
    python3 tools/walkstation_midi.py song.mid --port NAME    # another port (default: the one named Walkstation)
    python3 tools/walkstation_midi.py --list                  # the MIDI inputs
    python3 tools/walkstation_midi.py --selftest              # the writer checked, no FM-1

The FM-1 sends each instrument on its own channel and the MIDI clock (Setup: MIDI OUT on, the default). The notes are
placed by that clock (24 a quarter note), so the file follows the song's bars whatever the tempo does: a tempo change
or a ramp is in the file as a tempo change, a beat at a time. The file: format 1, 480 ticks a quarter note, a tempo
track and one track for each channel that played (channel 10: the drums).

Needs mido with python-rtmidi to record (as tools/fm1_install.py); --selftest needs nothing. Exit codes: 0 done,
1 nothing recorded or failed, 2 bad arguments."""
import struct
import sys
import time

PPQ = 480
CLOCKS = 24                       # MIDI clocks a quarter note
TPC = PPQ // CLOCKS               # file ticks a clock


def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append(0x80 | (n & 0x7F))
        n >>= 7
    return bytes(reversed(out))


class Recorder:
    """Fed the bytes of each MIDI message with the time it came (seconds); smf() is the file."""

    def __init__(self, bpm=120.0):
        self.bpm = bpm            # until the clock says (and for a FM-1 that sends none)
        self.on = False
        self.done = False
        self.t0 = self.t_clock = 0.0
        self.clocks = 0
        self.gap = 60.0 / bpm / CLOCKS
        self.beat_t = 0.0
        self.ev = {}              # channel: [(tick, bytes)]
        self.tempo = []           # (tick, microseconds a quarter note)
        self.held = {}            # (channel, note): held
        self.clocked = False

    def tick(self, t):
        if not self.clocked:      # no clock yet (or none sent): by the time, at bpm
            return int(round((t - self.t0) * self.bpm / 60.0 * PPQ))
        frac = (t - self.t_clock) / self.gap if self.gap > 0 else 0.0
        return self.clocks * TPC + int(min(max(frac, 0.0), 0.999) * TPC + 1e-6)

    def feed(self, data, t):
        st = data[0]
        if st == 0xFA:                              # start
            self.on, self.done = True, False
            self.t0 = self.t_clock = self.beat_t = t
            self.clocks = 0
            self.ev, self.tempo, self.held = {}, [], {}
            self.clocked = False
        elif st == 0xFC and self.on:                # stop: the notes still held end here
            end = self.tick(t)
            for (ch, note) in sorted(self.held):
                self.ev.setdefault(ch, []).append((end, bytes([0x80 | ch, note, 0])))
            self.held = {}
            self.end = end
            self.on, self.done = False, True
        elif not self.on:
            return
        elif st == 0xF8:                            # clock (the first after the start: tick 0)
            if self.clocked:
                self.gap = 0.75 * self.gap + 0.25 * (t - self.t_clock) if self.clocks else (t - self.t_clock)
                self.clocks += 1
            else:
                self.beat_t = t
            self.clocked = True
            self.t_clock = t
            if self.clocks and self.clocks % CLOCKS == 0:   # a beat done: its tempo
                us = int(round((t - self.beat_t) * 1e6))
                at = (self.clocks - CLOCKS) * TPC
                if us > 0 and (not self.tempo or abs(60e6 / us - 60e6 / self.tempo[-1][1]) >= 0.5):
                    self.tempo.append((at, us))
                self.beat_t = t
        elif 0x80 <= st < 0xF0:
            ch, kind = st & 15, st & 0xF0
            at = self.tick(t)
            if kind == 0x90 and len(data) > 2 and data[2]:
                self.held[(ch, data[1])] = True
            elif kind == 0x80 or (kind == 0x90 and len(data) > 2):
                self.held.pop((ch, data[1]), None)
            self.ev.setdefault(ch, []).append((at, bytes(data)))

    def notes(self):
        return sum(1 for l in self.ev.values() for (_, d) in l if d[0] & 0xF0 == 0x90 and d[2])

    def smf(self):
        def track(events, name):
            out = bytearray(vlq(0) + b"\xFF\x03" + vlq(len(name)) + name.encode("ascii"))
            last = 0
            for at, d in sorted(events, key=lambda e: e[0]):
                out += vlq(max(at - last, 0)) + d
                last = max(at, last)
            out += vlq(max(getattr(self, "end", last) - last, 0)) + b"\xFF\x2F\x00"
            return b"MTrk" + struct.pack(">I", len(out)) + bytes(out)

        tempo = self.tempo or [(0, int(round(60e6 / self.bpm)))]
        if tempo[0][0] != 0:
            tempo = [(0, tempo[0][1])] + tempo
        tr = [track([(at, b"\xFF\x51\x03" + struct.pack(">I", us)[1:]) for at, us in tempo], "Walkstation")]
        for ch in sorted(self.ev):
            tr.append(track(self.ev[ch], "Drums" if ch == 9 else "Channel %d" % (ch + 1)))
        return b"MThd" + struct.pack(">IHHH", 6, 1, len(tr), PPQ) + b"".join(tr)


def selftest():
    r = Recorder()
    t, gap = 10.0, 60.0 / 100 / CLOCKS              # 100 BPM
    r.feed([0x90, 60, 100], t - 1)                  # before the start: not in the file
    r.feed([0xFA], t - 0.002)                       # (the start a little before its first clock)
    r.feed([0xF8], t)
    r.feed([0x90, 60, 100], t)                      # beat 1
    for i in range(1, 49):                          # two beats of clock
        r.feed([0xF8], t + i * gap)
        if i == 12:
            r.feed([0x80, 60, 0], t + i * gap)      # an eighth long
        if i == 24:
            r.feed([0x99, 36, 110], t + i * gap)    # beat 2: a drum, held to the stop
        if i == 36:
            r.feed([0x90, 64, 90], t + i * gap + gap / 2)   # half a clock late
    r.feed([0xFC], t + 48 * gap)
    assert r.done and r.notes() == 3, r.notes()
    assert r.ev[0][0] == (0, bytes([0x90, 60, 100])) and r.ev[0][1][0] == 240, r.ev[0]
    assert r.ev[0][2][0] == 36 * TPC + TPC // 2, r.ev[0][2]
    assert r.ev[9] == [(480, bytes([0x99, 36, 110])), (960, bytes([0x89, 36, 0]))], r.ev[9]
    assert r.ev[0][-1] == (960, bytes([0x80, 64, 0])), r.ev[0][-1]
    assert len(r.tempo) == 1 and abs(60e6 / r.tempo[0][1] - 100) < 0.01, r.tempo
    f = r.smf()
    assert f[:4] == b"MThd" and struct.unpack(">HHH", f[8:14]) == (1, 3, PPQ), f[:14]
    assert f.count(b"MTrk") == 3 and f.endswith(b"\xFF\x2F\x00")
    p, n = 14, 0
    while p < len(f):                               # every track's length is right
        assert f[p:p + 4] == b"MTrk"
        p += 8 + struct.unpack(">I", f[p + 4:p + 8])[0]
        n += 1
    assert p == len(f) and n == 3
    assert vlq(0) == b"\x00" and vlq(128) == b"\x81\x00" and vlq(0x3FFF) == b"\xFF\x7F"
    r2 = Recorder(bpm=120)                          # no clock: by the time
    r2.feed([0xFA], 0.0)
    r2.feed([0x90, 62, 80], 0.5)
    r2.feed([0xFC], 1.0)
    assert r2.ev[0] == [(480, bytes([0x90, 62, 80])), (960, bytes([0x80, 62, 0]))], r2.ev[0]
    print("walkstation_midi: selftest ok")
    return 0


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if "--selftest" in a:
        return selftest()
    port = None
    if "--port" in a:
        i = a.index("--port")
        if i + 1 >= len(a):
            print(__doc__)
            return 2
        port = a[i + 1]
        del a[i:i + 2]
    try:
        import mido
    except ImportError:
        print("needs mido: python3 -m pip install mido python-rtmidi")
        return 1
    names = list(dict.fromkeys(mido.get_input_names()))
    if "--list" in a:
        print("\n".join(names) if names else "no MIDI inputs")
        return 0
    if len(a) != 1 or a[0].startswith("-"):
        print(__doc__)
        return 2
    if port is None:
        port = next((n for n in names if "walkstation" in n.lower()), None)
    elif port not in names:
        port = next((n for n in names if port.lower() in n.lower()), None)
    if port is None:
        print("no Walkstation MIDI input found; --list shows them, --port NAME picks one")
        return 1
    rec = Recorder()
    with mido.open_input(port) as inp:
        print("%s: press PLAY on the FM-1; STOP ends the recording (Ctrl-C: give up)" % port)
        try:
            while not rec.done:
                for m in inp.iter_pending():
                    was = rec.on
                    rec.feed(m.bytes(), time.monotonic())
                    if rec.on and not was:
                        print("recording ...")
                time.sleep(0.001)
        except KeyboardInterrupt:
            print("given up")
            return 1
    if not rec.notes():
        print("nothing recorded (Setup: MIDI OUT on?)")
        return 1
    with open(a[0], "wb") as f:
        f.write(rec.smf())
    print("%s: %d notes, %d channels, %.1f beats" % (a[0], rec.notes(), len(rec.ev), rec.end / PPQ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
