#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Walkstation: Standard MIDI Files out of the FM-1 and into it, as it plays.

    python3 tools/walkstation_midi.py song.mid                # out: waits for PLAY, records to STOP, writes song.mid
    python3 tools/walkstation_midi.py play part.mid           # in: plays a file's track into the FM-1 as it records
    python3 tools/walkstation_midi.py play part.mid --track 2 # ... its track 2 (default: the first with notes)
    python3 tools/walkstation_midi.py tracks part.mid         # a file's tracks: their names and notes
    python3 tools/walkstation_midi.py song.mid --port NAME    # another port (default: the one named Walkstation)
    python3 tools/walkstation_midi.py --list                  # the MIDI ports
    python3 tools/walkstation_midi.py --selftest              # the reader, writer and player checked, no FM-1

In (play): select the track to record into on the FM-1 (an instrument on SEQ, or a melody track), arm REC, start this,
then press PLAY. The file's notes are sent in step with the FM-1's own MIDI clock from its start, so they land on its
bars at any tempo, and the FM-1 records them as it records a controller: on the selected track, with their
velocities, through its recording grid. The file's bar 1 is the first bar recorded. STOP on the FM-1 ends it.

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
        self.cand = self.cand_n = self.tempo_bpm = 0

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
            self.cand = self.cand_n = self.tempo_bpm = 0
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
                us = (t - self.beat_t) * 1e6
                at = (self.clocks - CLOCKS) * TPC
                # the FM-1's tempos are whole BPM and USB brings each clock a millisecond or so early or late: a beat's
                # tempo to the nearest BPM, and a change only once two beats running agree (placed at the first of them)
                r = int(round(60e6 / us)) if us > 0 else 0
                self.cand_n = self.cand_n + 1 if r == self.cand else 1
                self.cand = r
                if r > 0 and self.cand_n >= 2 and (not self.tempo or r != self.tempo_bpm):
                    self.tempo.append((max(at - PPQ, 0) if self.tempo else 0, int(round(60e6 / r))))   # (from its first beat)
                    self.tempo_bpm = r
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


def read_smf(data):
    """A Standard MIDI File's tracks: (ticks a quarter note, [(name, [(tick, note, velocity, length)])])."""
    if data[:4] != b"MThd" or len(data) < 14:
        raise ValueError("not a MIDI file")
    fmt, ntr, div = struct.unpack(">HHH", data[8:14])
    if div & 0x8000:
        raise ValueError("a MIDI file in SMPTE time: not read")
    p, tracks = 8 + struct.unpack(">I", data[4:8])[0], []
    while p + 8 <= len(data) and len(tracks) < ntr:
        kind, n = data[p:p + 4], struct.unpack(">I", data[p + 4:p + 8])[0]
        d, p = data[p + 8:p + 8 + n], p + 8 + n
        if kind != b"MTrk":
            continue
        i, t, run, name, on, notes = 0, 0, 0, "", {}, []
        while i < len(d):
            v = 0
            while True:                             # the delta time
                b = d[i]
                i += 1
                v = v << 7 | (b & 0x7F)
                if not b & 0x80:
                    break
            t += v
            st = d[i]
            if st == 0xFF:                          # meta
                typ = d[i + 1]
                i += 2
                ln = 0
                while True:
                    b = d[i]
                    i += 1
                    ln = ln << 7 | (b & 0x7F)
                    if not b & 0x80:
                        break
                if typ == 3 and not name:
                    name = d[i:i + ln].decode("latin-1").strip()
                i += ln
                continue
            if st in (0xF0, 0xF7):                  # SysEx
                i += 1
                ln = 0
                while True:
                    b = d[i]
                    i += 1
                    ln = ln << 7 | (b & 0x7F)
                    if not b & 0x80:
                        break
                i += ln
                continue
            if st & 0x80:
                run = st
                i += 1
            st = run
            kind_, ch = st & 0xF0, st & 15
            n2 = 1 if kind_ in (0xC0, 0xD0) else 2
            a, b2 = d[i], d[i + 1] if n2 == 2 else 0
            i += n2
            if kind_ == 0x90 and b2:
                on.setdefault((ch, a), []).append((t, b2))
            elif kind_ == 0x80 or kind_ == 0x90:
                if on.get((ch, a)):
                    t0, vel = on[(ch, a)].pop(0)
                    notes.append((t0, a, vel, max(t - t0, 1)))
        tracks.append((name, sorted(notes)))
    return div, tracks


class Player:
    """A track's notes sent by the FM-1's clock: feed() takes what the FM-1 sends, and returns what to send it."""

    def __init__(self, div, notes, channel=0):
        ev = []
        for t, note, vel, ln in notes:              # in clocks from the start, a note off before a note on there
            a = t * CLOCKS // div
            b = max((t + ln) * CLOCKS // div, a + 1)
            ev.append((a, 1, bytes([0x90 | channel, note, vel])))
            ev.append((b, 0, bytes([0x80 | channel, note, 0])))
        self.ev = sorted(ev)
        self.channel = channel
        self.i = 0
        self.clock = -1
        self.on = False
        self.done = False
        self.held = set()

    def _due(self):
        out = []
        while self.i < len(self.ev) and self.ev[self.i][0] <= self.clock:
            m = self.ev[self.i][2]
            self.i += 1
            (self.held.add if m[0] & 0xF0 == 0x90 else self.held.discard)(m[1])
            out.append(m)
        return out

    def feed(self, data):
        st = data[0]
        if st == 0xFA:
            self.on, self.done, self.i, self.clock, self.held = True, False, 0, -1, set()
        elif st == 0xFC and self.on:                # stop: what is held ends
            out = [bytes([0x80 | self.channel, n, 0]) for n in sorted(self.held)]
            self.held = set()
            self.on, self.done = False, True
            return out
        elif st == 0xF8 and self.on:
            self.clock += 1
            return self._due()
        return []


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
    div, tr = read_smf(f)                           # the reader, on the writer's file
    assert div == PPQ and len(tr) == 3 and tr[0] == ("Walkstation", []), tr[0]
    assert tr[1][0] == "Channel 1" and tr[1][1] == [(0, 60, 100, 240), (730, 64, 90, 230)], tr[1]
    assert tr[2] == ("Drums", [(480, 36, 110, 480)]), tr[2]
    try:
        read_smf(b"RIFF" + bytes(20))
        assert False
    except ValueError:
        pass
    pl = Player(div, tr[1][1])                      # the player: nothing before the start, each note on its clock
    assert pl.feed([0xF8]) == [] and pl.feed([0x90, 1, 1]) == []
    assert pl.feed([0xFA]) == []
    sent = [(i, m) for i in range(40) for m in pl.feed([0xF8])]
    assert sent == [(0, bytes([0x90, 60, 100])), (12, bytes([0x80, 60, 0])), (36, bytes([0x90, 64, 90]))], sent
    assert pl.feed([0xFC]) == [bytes([0x80, 64, 0])] and pl.done    # the note held ends at the stop
    assert pl.feed([0xFA]) == [] and pl.feed([0xF8]) == [bytes([0x90, 60, 100])]   # a new start: from the top
    print("walkstation_midi: selftest ok")
    return 0


def play(a, port, track, mido, names):
    """play FILE: a track of it into the FM-1, by the FM-1's clock"""
    if len(a) != 1:
        print(__doc__)
        return 2
    try:
        with open(a[0], "rb") as f:
            div, tr = read_smf(f.read())
    except (OSError, ValueError, IndexError) as e:
        print("%s: %s" % (a[0], e if str(e) else "damaged"))
        return 2
    if track is None:
        track = next((i for i, (_, n) in enumerate(tr, 1) if n), 0)
    if not 1 <= track <= len(tr) or not tr[track - 1][1]:
        print("%s: no notes in track %d ('tracks' lists them)" % (a[0], track))
        return 2
    outs = list(dict.fromkeys(mido.get_output_names()))
    pick = lambda l: next((n for n in l if (port or "walkstation").lower() in n.lower()), None)
    pin, pout = pick(names), pick(outs)
    if pin is None or pout is None:
        print("no Walkstation MIDI port found; --list shows them, --port NAME picks one")
        return 1
    pl = Player(div, tr[track - 1][1])
    with mido.open_input(pin) as inp, mido.open_output(pout) as out:
        print("track %d, %d notes. On the FM-1: select the track, arm REC, press PLAY (Ctrl-C: give up)"
              % (track, len(tr[track - 1][1])))
        try:
            while not pl.done:
                for m in inp.iter_pending():
                    was = pl.on
                    for b in pl.feed(m.bytes()):
                        out.send(mido.Message.from_bytes(b))
                    if pl.on and not was:
                        print("playing ...")
                time.sleep(0.0005)
        except KeyboardInterrupt:
            for n in sorted(pl.held):
                out.send(mido.Message("note_off", note=n))
            print("given up")
            return 1
    print("done: %d of %d notes sent" % (sum(1 for e in pl.ev[:pl.i] if e[1]), len(tr[track - 1][1])))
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
    track = None
    if "--track" in a:
        i = a.index("--track")
        if i + 1 >= len(a) or not a[i + 1].isdigit():
            print(__doc__)
            return 2
        track = int(a[i + 1])
        del a[i:i + 2]
    if a and a[0] == "tracks":                      # a file's tracks: no FM-1
        if len(a) != 2:
            print(__doc__)
            return 2
        try:
            with open(a[1], "rb") as f:
                div, tr = read_smf(f.read())
        except (OSError, ValueError, IndexError) as e:
            print("%s: %s" % (a[1], e if str(e) else "damaged"))
            return 2
        for i, (name, notes) in enumerate(tr, 1):
            beats = (max(t + ln for t, _, _, ln in notes) / div) if notes else 0
            print("%2d  %-24s %4d notes, %.0f beats" % (i, name or "-", len(notes), beats))
        return 0
    try:
        import mido
    except ImportError:
        print("needs mido: python3 -m pip install mido python-rtmidi")
        return 1
    names = list(dict.fromkeys(mido.get_input_names()))
    if "--list" in a:
        outs = list(dict.fromkeys(mido.get_output_names()))
        print("in:  " + (", ".join(names) if names else "none"))
        print("out: " + (", ".join(outs) if outs else "none"))
        return 0
    if a and a[0] == "play":
        return play(a[1:], port, track, mido, names)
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
