# What Walkstation adds

Walkstation is a fork of [Polly](https://github.com/charlesvestal/fm1-polly). Everything in [MANUAL.md](MANUAL.md)
still applies; this page covers what is different. Button names are the FM-1's: SEL opens a page's list, SELECT moves
in it, ALGORITHM sets the value on a row, HOME goes back.

## The look

Off-white paper, ink, and one brick red for what is sounding now. Everyday pages carry no printed hints; the list and
the questions still show which button does what.

## Eight melody tracks

Polly has two melody tracks; Walkstation has eight, M1 to M8, beside the band's eight instruments. Songs saved by
Polly are converted when they load.

- The mixer shows the band or the melodies, eight strips at a time, following the track selected.
- On the mixer and the Song pages the keys pick things and play nothing. Black keys 1 to 8 are the band's instruments
  and 9 to 11 are M1 to M3. **OCT+** makes black keys 1 to 8 M1 to M8; **OCT-** makes them the band again. On the mixer
  that selects a track; on the Song pages it mutes it in the section under the cursor.

## The Song lanes page

The third Song page draws the song as lanes: the progression and chords on top, then the band's instruments, a bar a
cell, with a strip of the whole song at the bottom. Its KNOB 4 is the section's tempo ramp (below).

## Step recording

On the Notes page, with the cursor on an empty place, the knobs are **Step**, **Gate** and **Velocity**. A key enters
a note of that step and moves the cursor on. Step values include triplets; a delete at an empty place enters a rest.

## Play effects

Play effects change how notes are played, not the notes.

| Effect | Where | What |
|---|---|---|
| Swing | Mixer, tone page, KNOB 3 and 4 | Sixteenths or eighths, 54 to 78 %. The song's own. |
| Humanize | Song page list, HUMANIZE | Off or 1 to 7: every note a little late and a little louder or softer, by chance. The song's own. |
| Tempo ramp | Song lanes page, KNOB 4 | The tempo moved by -30 to +30 BPM across the section; the sections after it play at the tempo reached. A stop brings the song's tempo back. |
| Play transpose | A melody track's list, PLAY TRANSPOSE | That track played -12 to +12 semitones higher, its improvising too. |

## Jobs

On a melody track, SEL's list has **JOBS M1**. SEL opens them; each works on that track's notes in the section playing
(or under the Song page's cursor). ALGORITHM sets the amount, SEL does it, and each is one undo step.

| Job | What |
|---|---|
| Velocity | Every velocity moved by -60 to +60. |
| Gate | Every length 10 to 200 % of what it was. |
| Transpose | Every note -24 to +24 semitones. |
| Shift | Every note earlier or later, up to 960 ticks (480 is a quarter note). |
| Crescendo | Velocity ramped across the section, to -60 .. +60 at its end. |
| Copy | The notes into another melody track, replacing its notes there (asked first). |
| Mix | The notes added to another melody track's. |
| Stretch | Every place and length 25 to 400 % of what it was; a note pushed past the section's end goes. |
| Strum | Notes that start together spread 5 to 60 ticks apart, lowest first (a minus amount: highest first). |

Undo keeps 64 steps (HOME + REC).

## The phrase library

On one of the band's instruments, SEL's list has **PHRASE STYLE** and **PHRASE TO C1**. Pick a style, then turn
ALGORITHM on PHRASE TO: each of that style's lines that fits the instrument is put in at once, so it is heard in place
with the band. SEL keeps it; another row, HOME or closing the list takes it out again. A drum line goes to a drum
instrument only, the others to the others, and the bar's beats must match.

## Improvising melody tracks

A melody track's list has **IMPROVISE M1**: off, Chord, Arpeggio, Line or Improv. With one on, the track plays notes
made from the chord sounding while the song's sections play, beside anything written on it. Nothing is recorded. The
track's Velocity is theirs.

## Key velocity

Setup's list has **KEY VELOCITY**: off or on. On, a key plays (and records) as hard as it is struck; off, at its
track's velocity as before. Turned on or off once no key is held. It uses fm1-base's key sensing, which reads the keys
with no change to the hardware; the seven keys of the top row (C#5 to G5) are read a simpler way.

## Scale lock

The Song page's list has **KEYS SCALE**: off, Major, Minor, Maj pent, Min pent, Dorian, Mixolyd, In, Ryukyu, Hirajoshi,
Yo, Iwato. The keys playing a pitched instrument or a melody then give the scale's notes only; a key off the scale
gives the scale's note below it, or above. The root is the song's Transpose.

## Styles

Three styles of Walkstation's own follow Polly's sixteen: **Kankyo** (80, a marimba ostinato, electric piano, kalimba),
**Mizu** (62, a koto over a new-age pad, a shakuhachi) and **Hikari** (96, vibraphone and glockenspiel over an
electric piano).

The QY70's XG variation voices: 116 of them play a nearer General MIDI program than their own, or with more
reverb or chorus (`tools/qy70_import.py`, `XG_VARIATION`), after the voice map of the
[QYΩ Emulator](https://github.com/doffu0000/qyomega-emulator) by Doffu (GPL-3.0-only). 52 of the QY70's styles
sound different for it. Install the bank again to hear it.

## MIDI files, from a computer

`tools/walkstation_midi.py` needs Python with mido and python-rtmidi, and the FM-1 on USB with MIDI OUT on.

```sh
python3 tools/walkstation_midi.py song.mid                  # out: press PLAY on the FM-1, STOP ends it
python3 tools/walkstation_midi.py tracks part.mid           # a file's tracks
python3 tools/walkstation_midi.py play part.mid --track 2   # in: select a track, arm REC, press PLAY
```

Out writes a track for each channel, with tempo changes and ramps. In sends a file's track in step with the FM-1's
clock while it records, as a controller's notes are recorded.

## USB stems

Over USB a computer sees the FM-1 as an audio input of ten channels, and a DAW can record each on its own track:

| Channel | What |
|---|---|
| 1, 2 | the whole mix, in stereo, with the reverb and chorus |
| 3 | drums (D1, D2) |
| 4 | percussion (PC) |
| 5 | bass (BA) |
| 6, 7, 8, 9 | the chord tracks C1, C2, C3, C4 |
| 10 | the melody tracks M1 to M8, and the keys |

The stems are mono and dry: the reverb and chorus are in the mix on 1 and 2 only. They are always at full level,
whatever the MASTER knob and Setup's USB AUDIO say (those are for channels 1 and 2). A track follows its MIDI channel:
two tracks a style puts on one channel share the earlier track's stem. The FM-1 makes the stems only while a computer
records, so they cost nothing otherwise.

## What differs from Polly underneath

- The app area is 16 KB bigger. The room came from the optional QY70 style bank, which now holds 59 sectors, not 63:
  `tools/qy70_install.py` keeps each style in turn that still fits (117 of the 128: 1 to 116 and SlowWalz) and names the
  ones it left out. `--list` shows every style with its size and whether it goes in; `--skip "Polka,March"` (names or
  numbers) leaves styles out first, so that later ones fit.
- The package identity is FM-1_67: FM-1_6700 for a development build, FM-1_67XXYYZZ for a release (free on The Firmware Hub when chosen).

## Not built

A velocity offset as a play effect, Ableton Link, and the keys' pressure (aftertouch).
