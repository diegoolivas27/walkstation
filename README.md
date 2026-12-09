# Walkstation for the M-VAVE FM-1

![Walkstation's start-up screen](docs/card.png)

Walkstation is a QY100-style pocket sequencer for the M-VAVE FM-1. A style plays a band of eight instruments, and the
chords you play steer it. Songs are made of sections, each playing a chord progression, with eight melody tracks
running along them.

It is a fork of [Polly](https://github.com/charlesvestal/fm1-polly) by Charles Vestal (GPL-3.0-only), and keeps
Polly's arranger, chord engine and General MIDI sound set ([Sonivox EAS](https://github.com/EmbeddedSynth/sonivox)).
Like Polly it is built on [fm1-base](https://github.com/charlesvestal/fm1-base) and
[felucca-bsp](https://github.com/hugelton/felucca-bsp), from [Felucca](https://github.com/hugelton/Felucca) by Leo
Kuroshita (Hügelton Instruments). Walkstation is not affiliated with M-VAVE, Yamaha, Hügelton Instruments or Polly.

## What it adds to Polly

- Eight melody tracks (M1 to M8) and a lanes view of the song
- Step recording, and jobs on a track's notes: velocity, gate, transpose, shift, crescendo, copy, mix, stretch, strum
- Play effects: swing, humanize, tempo ramps and playback transpose
- A phrase library, improvising melody tracks, scale lock (with Hirajoshi, Yo and Iwato) and key velocity
- Three styles of its own (Kankyo, Mizu, Hikari) after Polly's sixteen
- USB stems: ten channels of audio to a computer, the mix and eight separate tracks
- MIDI files in and out from a computer
- Its own look: warm cream, ink and brick red, with no printed hints on the panels

**[WALKSTATION.md](WALKSTATION.md) covers all of it.** [MANUAL.md](MANUAL.md) is Polly's manual and still describes
how everything else works, as do Polly's lessons in [School](docs/course/README.md).

## Installing

Download `walkstation-X.Y.fwsc` from [Releases](https://github.com/diegoolivas27/walkstation/releases). Back up your
FM-1 first. Then, from a checkout of this repository with the FM-1 connected over USB:

```sh
git submodule update --init --recursive
pip3 install mido python-rtmidi
python3 base/tools/fm1_install.py walkstation-X.Y.fwsc
```

Installing firmware is at your own risk. To go back, install another firmware the same way, or use M-VAVE's own
updater for the stock firmware.

## The words

A **song** is a list of **sections**. Each section plays a chord **progression** a set number of times. There
are 16 progressions, P1 to P16. Each **style** has two **grooves**, Groove A and Groove B, and each section plays
one of them in the song's style. The style's eight **instruments** are D1, D2, PC, BA and C1–C4. Eight **melodies**,
M1 to M8, run along the sections.

## Your QY70 styles

If you own a QY70, Walkstation can play its preset styles, built from your QY70's main ROM (which MAME calls
`qy70main.bin`). Nothing of Yamaha's comes with Walkstation, and a ROM is never part of this repository. Connect the
FM-1 and run `python3 tools/qy70_install.py qy70main.bin`. Walkstation's style bank is a little smaller than
Polly's, so about 117 of the 128 styles fit: `--list` shows which, and `--skip "Polka,March"` leaves styles out so
that others fit. The QY70 styles follow the built-in ones on the Style knob.

## The controls

| Control | What it does |
|---|---|
| **PLAY** / **REC** | **PLAY** starts and stops. On the Song page, it plays the song from section 1. **REC** records what the keys play on this page. On Home it records a new progression. On Band and Sound it records the selected instrument or melody, and on Song the sections. |
| **SEL** | Shows the page as a list over the knobs. The list has the page's values and its actions, such as CLEAR PROGRESSION or BACK TO STYLE. |
| **HOME**, held | While you hold it, the screen shows the shortcuts. Press a white key 1–16 for a progression, or black key 1–5 for the Intro, Groove A, Groove B, a Fill or the Ending, from the next bar. Turn **SELECT** for the tempo, or **PRESETS** for the song. Press **REC** to undo and **PLAY** to redo. |
| **HOME** | Opens Home. **KNOB 1** is the style, **KNOB 2** the tempo, **KNOB 3** the transpose and **KNOB 4** the progression. With the progression on "follow", the band follows the chords you play. Press **HOME** again for the Song page, which lists the sections. Turn **SELECT** there for page 2, with each section's transpose and the song's Intro, Ending and At end. |
| **ARP** | Opens the Progression page, where you write chords by bar, beat, root and type. Page 2 has the length, beats, bass and name. |
| **SEQ** | Opens the Band page, which shows the groove's eight instruments. **KNOB 1** is the grid, **KNOB 2** and **KNOB 3** move the cursor by bar and beat, and **KNOB 4** mutes. Page 2 sets the groove's length, beats and name. Press **SEQ** again to edit notes. |
| **EDIT** | Opens the Sound page, with the sound, type and range. Page 2 has the high key and channel. A melody has one page with its sound, channel and velocity. |
| **LFO** | Opens the Mixer, with volume, pan and sends. Page 2 sets the tone with Bright and Reso. |
| **FX** | Opens Effects, with reverb and chorus. The page shows each instrument's sends. |
| **ENV** | Opens the Style page. It sets which style each groove plays, on two pages. **KNOB 4** is the song's style. |
| **GLO** | Opens Setup, with the clock, MIDI out, lights, click and QY70 styles. Page 2 shows the CPU load, voices and version. |
| **SAVE** | Saves. It's lit when something isn't saved, and Walkstation also saves by itself when it's stopped. On Home or the Progression page, hold it and press a white key to copy the progression there. On the Band page, it copies the groove. |
| **SELECT** / **ALGORITHM** | **SELECT** turns the page, or moves up and down in a list. **ALGORITHM** picks the instrument, from D1 to C4 and then the melodies M1 to M8. |
| **OCT−** / **OCT+** | Move the keys an octave. On Progression, they move the cursor. |

The dots over the knobs show which page of a button you're on. The line over the knobs shows where you are,
such as "S1 › Pop › Groove A › C1 Piano". Hold any button for a second to see what it does there. MIDI in, over USB or TRS, plays all 16
channels. On the Setup page, you can let its clock drive the arranger.

Like Polly, it works with the [FM-1 Screen Reader](https://charlesvestal.github.io/fm1-reader/). Over USB, it says
the page and its knobs, a knob's value as it turns, the chords you play, list rows, help cards, questions,
play and stop, and every message, with chord and note names in full ("B flat major seventh"). See
[Screen reader](MANUAL.md#screen-reader) in the manual.

## Building

```sh
git submodule update --init --recursive     # fm1-base in base/, felucca-bsp in base/bsp/
./build.sh --host                           # the simulator: app/build/host/walkstation_host
sh tests/run_tests.sh                       # host tests, the app in the simulator
./build.sh                                  # app/build/walkstation.fwsc (needs JieLi's toolchain: BUILDING.md)
```

Releases are built from their tag on GitHub by the shared FM-1 builder and signed with build provenance
([BUILDING.md](BUILDING.md), "Publishing a release").

The factory styles are text files in `styles/`, and `tools/make_styles.py` compiles them. `styles/README.md`
describes the format. The drums of Polly's styles are performances from Google Magenta's
[Groove MIDI Dataset](https://magenta.tensorflow.org/datasets/groove) (Gillick, Roberts, Engel, Eck,
Bamman; © Google LLC, CC BY 4.0), excerpted and quantised.

GPL-3.0-only. See [LICENSING.md](LICENSING.md).
