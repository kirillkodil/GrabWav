#!/usr/bin/env python3
"""
GrabWav — records everything that is playing on your PC right now
(browser videos, music players, games, ...) via WASAPI loopback and
saves it to a WAV file.

It captures the SYSTEM audio (what you hear through the speakers),
not the microphone.

Usage examples:
  python GrabWav.py 30                  -> record 30 s  -> grab_20261207_205100.wav
  python GrabWav.py 1:30 -o song.wav    -> record 1 min 30 s -> song.wav
  python GrabWav.py 10 -d "Realtek"     -> pick output device by name (partial match)
  python GrabWav.py --list              -> list output devices

Press Ctrl+C to stop early — what has been recorded is still saved.
"""

import argparse
import datetime
import sys
import wave
from pathlib import Path

import numpy as np
import soundcard as sc


def parse_duration(text: str) -> float:
    """Accept '30', '0.5', '1:30', '1:02:03' and return seconds."""
    text = text.strip()
    if ":" in text:
        parts = [float(p) for p in text.split(":")]
        if not all(p >= 0 for p in parts) or len(parts) > 3:
            raise ValueError(text)
        seconds = 0.0
        for p in parts:
            seconds = seconds * 60 + p
        return seconds
    value = float(text)
    if value <= 0:
        raise ValueError(text)
    return value


def list_devices() -> int:
    default = sc.default_speaker()
    print("Audio output devices (loopback / system audio sources):\n")
    for spk in sc.all_speakers():
        mark = "*" if spk.id == default.id else " "
        print(f" {mark} {spk.name}")
    print(f"\n * = default device ({default.name})")
    print("\nUse  -d <name or part of name>  to choose a device.\n")
    return 0


def resolve_speaker(name):
    if not name:
        return sc.default_speaker()
    # exact match first
    try:
        return sc.speaker(name)
    except (ValueError, RuntimeError, KeyError):
        pass
    # then case-insensitive substring match
    matches = [s for s in sc.all_speakers() if name.lower() in s.name.lower()]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        print(f"Error: device name '{name}' is ambiguous, matches:")
        for m in matches:
            print(f"  - {m.name}")
        sys.exit(1)
    print(f"Error: no output device matching '{name}'. Available devices:\n")
    for s in sc.all_speakers():
        print(f"  - {s.name}")
    sys.exit(1)


def format_duration(seconds: float) -> str:
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def record(duration: float, outpath: Path, device_name, samplerate: int) -> int:
    speaker = resolve_speaker(device_name)
    channels = getattr(speaker, "channels", 2)
    if not isinstance(channels, int) or channels < 1:
        channels = 2

    print(f"Device : {speaker.name}")
    print(f"Format : {samplerate} Hz, {channels} ch, 16-bit PCM")
    print(f"Output : {outpath}")
    print(f"Recording for {format_duration(duration)} ... (Ctrl+C to stop early)")

    mic = sc.get_microphone(id=speaker.id, include_loopback=True)

    total_frames = int(round(duration * samplerate))
    chunk_frames = int(samplerate * 0.5)          # 0.5 s chunks -> smooth progress
    bar_width = 30

    written = 0
    stopped_early = False
    heard_audio = False

    with wave.open(str(outpath), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(samplerate)
        try:
            with mic.recorder(samplerate=samplerate, channels=channels) as rec:
                while written < total_frames:
                    n = min(chunk_frames, total_frames - written)
                    data = rec.record(numframes=n)
                    if np.abs(data).max() > 1e-6:
                        heard_audio = True
                    pcm = (np.clip(data, -1.0, 1.0) * 32767).astype(np.int16)
                    wf.writeframes(pcm.tobytes())
                    written += n
                    frac = written / total_frames
                    filled = int(frac * bar_width)
                    bar = "#" * filled + "-" * (bar_width - filled)
                    sys.stdout.write(
                        f"\r[{bar}] {format_duration(written / samplerate)}"
                        f" / {format_duration(duration)}"
                    )
                    sys.stdout.flush()
        except KeyboardInterrupt:
            stopped_early = True

    sys.stdout.write("\r" + " " * 70 + "\r")
    recorded_s = written / samplerate
    size_mb = outpath.stat().st_size / 1_048_576

    if stopped_early:
        print(f"Stopped early. Saved {format_duration(recorded_s)} -> {outpath}")
    else:
        print(f"Done. Recorded {format_duration(recorded_s)} ({size_mb:.1f} MB) -> {outpath}")

    if not heard_audio:
        print("\nNote: no audio signal was detected — the file may be silent.")
        print("      Make sure something is playing and the volume is not muted.")

    return 0 if not stopped_early else 130


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="GrabWav",
        description="Record all system audio (what you hear right now) to a WAV file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
               "  GrabWav.py 30                 record 30 seconds\n"
               "  GrabWav.py 1:30 -o song.wav   record 90 seconds to song.wav\n"
               "  GrabWav.py 10 -d Realtek      record from device matching 'Realtek'\n"
               "  GrabWav.py --list             show output devices\n",
    )
    parser.add_argument("time", nargs="?",
                        help="recording duration in seconds or mm:ss / hh:mm:ss")
    parser.add_argument("-o", "--output",
                        help="output WAV file (default: grab_<timestamp>.wav)")
    parser.add_argument("-d", "--device",
                        help="output device name or part of it (default: default device)")
    parser.add_argument("-r", "--rate", type=int, default=48000,
                        help="sample rate in Hz (default: 48000)")
    parser.add_argument("-l", "--list", action="store_true",
                        help="list audio output devices and exit")
    args = parser.parse_args()

    if args.list:
        return list_devices()

    if not args.time:
        parser.print_help()
        print("\nError: recording time is required, e.g.  GrabWav.py 30")
        return 2

    try:
        duration = parse_duration(args.time)
    except ValueError:
        print(f"Error: invalid time '{args.time}'. Use seconds (30) or mm:ss (1:30).")
        return 2

    if args.output:
        outpath = Path(args.output)
        if outpath.suffix.lower() != ".wav":
            outpath = outpath.with_suffix(".wav")
    else:
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        outpath = Path.cwd() / f"grab_{stamp}.wav"

    try:
        return record(duration, outpath, args.device, args.rate)
    except RuntimeError as e:
        print(f"\nAudio error: {e}")
        print("Try 'GrabWav.py --list' and pick a device with -d, "
              "then run again.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
