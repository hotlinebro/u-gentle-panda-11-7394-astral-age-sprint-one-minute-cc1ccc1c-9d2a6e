#!/usr/bin/env python3
"""Build video.mp4 for "Astral Age Sprint: One Minute of Star Magic".

Pipeline (all original, nothing borrowed):
  1. Eight scene stills (assets/scene-1.webp .. scene-8.webp, 1152x2048) were
     generated for this entry with an image-generation model from the prompts
     recorded in SCENES.md. One character throughout: the hooded traveller
     in a deep violet cloak with gold trim, face hidden in shadow, holding a
     glowing crystal orb. Palette: 80s New Age airbrush - purple, magenta,
     teal, gold. No text, no watermark, no real people, no borrowed art.
  2. Each still becomes an 8-second shot with a slow zoompan push-in
     (1.00 -> 1.12), joined by 1-second crossfades, so every sampled still
     is a frame of a shot that is actually playing.
  3. The soundtrack is a synth pad synthesised here in pure stdlib Python
     (wavetable oscillators, chord progression Am - F - C - G over the
     runtime) - no samples, no borrowed music.
  4. Output: video.mp4, 1080x1920, H.264 + AAC, 57 seconds, <= 100 MiB.

Run:  python3 build_video.py
"""
import math
import os
import struct
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
SCENE_SECONDS = 8
SCENE_FRAMES = FPS * SCENE_SECONDS          # 240
FADE_SECONDS = 1.0
N_SCENES = 8
TOTAL_SECONDS = N_SCENES * SCENE_SECONDS - (N_SCENES - 1) * FADE_SECONDS  # 57.0
WIDTH, HEIGHT = 1080, 1920

SCENES = [
    ("scene-1.webp", "Opening hook: traveller on the chrome cliff, golden sigil ring in the nebula sky."),
    ("scene-2.webp", "Crystal forest: traveller walks a glowing path between teal, magenta and gold crystals."),
    ("scene-3.webp", "Chrome bridge: traveller crosses a floating chrome bridge over a nebula sea."),
    ("scene-4.webp", "Chrome monoliths: giant chrome slabs mirror the nebula; traveller small for scale."),
    ("scene-5.webp", "Sigil awakening: the great golden sigil ignites; traveller raises the orb to it."),
    ("scene-6.webp", "Spell burst: the orb erupts in golden starlight; runes swirl around the traveller."),
    ("scene-7.webp", "Starlight ride: traveller rides a comet trail of golden light through the starfield."),
    ("scene-8.webp", "Return at dawn: traveller back on the chrome cliff, orb blazing with sigil light."),
]

# Chord progression for the synth pad (frequencies in Hz).
# Am - F - C - G, one chord per quarter of the runtime.
CHORDS = [
    [110.00, 130.81, 164.81, 220.00],   # Am: A2 C3 E3 A3
    [87.31, 110.00, 130.81, 174.61],    # F:  F2 A2 C3 F3
    [130.81, 164.81, 196.00, 261.63],   # C:  C3 E3 G3 C4
    [98.00, 123.47, 146.83, 196.00],    # G:  G2 B2 D3 G3
]
TABLE_SIZE = 4096
HARMONICS = [(1, 1.0), (2, 0.35), (3, 0.12)]


def _wavetable():
    """One period of a warm pad tone: fundamental + soft harmonics."""
    table = []
    for i in range(TABLE_SIZE):
        x = i / TABLE_SIZE
        v = sum(amp * math.sin(2.0 * math.pi * k * x) for k, amp in HARMONICS)
        table.append(v)
    return table


def _lookup(table, phase):
    """Linear-interpolated wavetable lookup; phase in [0, 1)."""
    pos = phase * TABLE_SIZE
    i0 = int(pos) % TABLE_SIZE
    i1 = (i0 + 1) % TABLE_SIZE
    frac = pos - int(pos)
    return table[i0] * (1.0 - frac) + table[i1] * frac


def make_pad_wav(path, duration=TOTAL_SECONDS, sr=44100):
    """Synthesise the dreamy synth-pad soundtrack (stdlib only)."""
    table = _wavetable()
    n_samples = int(duration * sr)
    chord_len = duration / len(CHORDS)
    crossfade = 2.0  # seconds of blend between chords
    # One voice per chord note, plus a slightly detuned twin for warmth.
    voices = []
    for chord in CHORDS:
        vs = []
        for freq in chord:
            vs.append((freq, 0.0))
            vs.append((freq * 1.002, 0.0))  # detuned twin, quieter
        voices.append(vs)
    frames = bytearray()
    for n in range(n_samples):
        t = n / sr
        # Chord index with a smooth crossfade at each boundary.
        pos = t / chord_len
        idx = min(int(pos), len(CHORDS) - 1)
        frac = pos - int(pos)
        w_next = 0.0
        if idx < len(CHORDS) - 1 and frac > 1.0 - crossfade / chord_len:
            w_next = (frac - (1.0 - crossfade / chord_len)) / (crossfade / chord_len)
            w_next = w_next * w_next * (3.0 - 2.0 * w_next)  # smoothstep
        sample = 0.0
        for ci, w in ((idx, 1.0 - w_next), (idx + 1, w_next)):
            if w <= 0.0 or ci >= len(CHORDS):
                continue
            for vi, (freq, _phase) in enumerate(voices[ci]):
                phase = (t * freq) % 1.0
                amp = 0.16 if vi % 2 == 0 else 0.07
                sample += w * amp * _lookup(table, phase)
        # Slow shimmer: a soft high partial breathing with the pad.
        sample += 0.03 * math.sin(2.0 * math.pi * 660.0 * t) * (0.5 + 0.5 * math.sin(2.0 * math.pi * 0.05 * t))
        # Slow tremolo + master fade in/out.
        sample *= 0.85 + 0.15 * math.sin(2.0 * math.pi * 0.07 * t)
        fade = min(1.0, t / 2.0, (duration - t) / 2.0)
        sample *= max(0.0, fade)
        v = max(-1.0, min(1.0, sample * 0.9))
        q = int(v * 32767)
        frames += struct.pack("<hh", q, q)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))
    print("wrote", path, "%.1f s" % duration)


def build_video():
    pad_path = os.path.join(HERE, "pad.wav")
    out_path = os.path.join(HERE, "video.mp4")
    if not os.path.exists(pad_path):
        make_pad_wav(pad_path)
    for name, _desc in SCENES:
        p = os.path.join(HERE, "assets", name)
        if not os.path.exists(p):
            sys.exit("missing scene still: %s" % p)

    cmd = ["ffmpeg", "-v", "error", "-y"]
    for name, _desc in SCENES:
        cmd += ["-i", os.path.join(HERE, "assets", name)]
    cmd += ["-i", pad_path]

    filters = []
    for i in range(N_SCENES):
        filters.append(
            "[%d:v]scale=1296:2304,"
            "zoompan=z='1+0.12*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            ":d=%d:s=%dx%d:fps=%d,format=yuv420p[v%d]"
            % (i, SCENE_FRAMES - 1, SCENE_FRAMES, WIDTH, HEIGHT, FPS, i)
        )
    prev = "v0"
    for i in range(1, N_SCENES):
        offset = i * (SCENE_SECONDS - FADE_SECONDS)
        out = "x%d" % i
        filters.append(
            "[%s][v%d]xfade=transition=fade:duration=%.1f:offset=%d[%s]"
            % (prev, i, FADE_SECONDS, offset, out)
        )
        prev = out
    cmd += ["-filter_complex", ";".join(filters)]
    cmd += [
        "-map", "[%s]" % prev,
        "-map", "%d:a" % N_SCENES,
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k",
        "-t", "%.1f" % TOTAL_SECONDS,
        "-movflags", "+faststart",
        out_path,
    ]
    print("running:", " ".join(cmd[:6]), "... (ffmpeg assembly)")
    subprocess.run(cmd, check=True)
    print("wrote", out_path)
    verify_video(out_path)


def verify_video(path):
    """Self-check the finished file against the competition's hard rules.

    Raises SystemExit with a clear message when any check fails, so a bad
    render can never be mistaken for a finished entry.
    """
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height",
         "-show_entries", "format=duration,size",
         "-of", "json", path],
        capture_output=True, text=True, check=True,
    )
    import json
    info = json.loads(probe.stdout)
    streams = {s["codec_type"]: s for s in info["streams"]}
    video = streams.get("video", {})
    audio = streams.get("audio", {})
    duration = float(info["format"]["duration"])
    size = int(info["format"]["size"])
    problems = []
    if video.get("codec_name") != "h264":
        problems.append("video codec is %s, not h264" % video.get("codec_name"))
    if (video.get("width"), video.get("height")) != (WIDTH, HEIGHT):
        problems.append("size is %sx%s, not %dx%d"
                        % (video.get("width"), video.get("height"), WIDTH, HEIGHT))
    if "audio" not in streams:
        problems.append("no audio stream")
    elif audio.get("codec_name") != "aac":
        problems.append("audio codec is %s, not aac" % audio.get("codec_name"))
    if not 30.0 <= duration <= 90.0:
        problems.append("duration %.1f s outside 30-90 s" % duration)
    if size > 100 * 1024 * 1024:
        problems.append("file %d bytes over 100 MiB" % size)
    print("verify: h264 %dx%d, audio %s, %.1f s, %d bytes"
          % (video.get("width"), video.get("height"),
             audio.get("codec_name"), duration, size))
    if problems:
        sys.exit("VERIFY FAILED: " + "; ".join(problems))
    print("verify: OK")


if __name__ == "__main__":
    build_video()
    print(os.path.join(HERE, "video.mp4"))
