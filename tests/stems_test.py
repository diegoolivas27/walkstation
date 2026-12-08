#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Walkstation: the USB stems' recording (tests/scenarios/stems.polly, run before this): ten channels, the stems the
band's tracks and the key landed on, each stem no louder than it should be, and the stems together the master (dry)."""
import struct
import sys
import wave


def main(path):
    w = wave.open(path)
    n, frames = w.getnchannels(), w.getnframes()
    assert (n, w.getframerate(), w.getsampwidth()) == (10, 44100, 2), "ten channels of 16 bits at 44.1 kHz"
    d = struct.unpack("<%dh" % (n * frames), w.readframes(frames))
    ch = [d[c::n] for c in range(n)]
    peak = [max(abs(v) for v in c) for c in ch]
    band = 5 * 44100                               # the band alone
    assert peak[0] > 2000 and peak[1] > 2000, "the master plays"
    assert peak[2] > 1000, "the drums' stem"
    assert peak[4] > 1000, "the bass's stem"
    assert max(peak[5:9]) > 500, "a chord track's stem"
    assert max(abs(v) for v in ch[9][:band]) == 0, "no melody before the key"
    assert peak[9] > 500, "the key in the melody's stem"
    assert all(p < 32767 for p in peak[2:]), "no stem clipped"
    # the stems together against the master (mono): the same music (the master has the reverb and chorus besides)
    m = [(a + b) / 2 for a, b in zip(ch[0], ch[1])]
    s = [sum(v) for v in zip(*ch[2:])]
    mm, ss, ms = sum(a * a for a in m), sum(b * b for b in s), sum(a * b for a, b in zip(m, s))
    corr = ms / (mm * ss) ** 0.5
    assert corr > 0.95, "the stems add up to the master (%.3f)" % corr
    assert 0.5 < (ss / mm) ** 0.5 < 1.2, "at the master's level (%.2f)" % (ss / mm) ** 0.5
    tail = frames - 22050                          # stopped: silence everywhere
    assert all(max(abs(v) for v in c[tail:]) < 200 for c in ch[2:]), "the stems end with the music"
    print("stems: ok (%d frames, peaks %s, stems / master %.2f, correlation %.3f)" % (frames, peak, (ss / mm) ** 0.5, corr))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
