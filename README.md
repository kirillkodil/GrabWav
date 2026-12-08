# GrabWav

A small Windows tool that **records all sounds playing on your PC right now**
(browser videos, music, games, any app) and saves them to a **WAV file**.
It uses WASAPI **loopback** capture, so it records the *system audio* —
what you hear through your speakers/headphones — not the microphone.

## Requirements

- Windows 10/11
- Python 3 (the `soundcard` + `numpy` packages; installed automatically
  into `.venv` on first run of `GrabWav.bat`)

## Quick start

```
GrabWav.bat 30
```

Records 30 seconds of everything playing and saves `grab_<timestamp>.wav`
in the current folder. That's it.

## Usage

```
GrabWav.py TIME [-o OUTPUT] [-d DEVICE] [-r RATE]
GrabWav.bat  TIME [-o OUTPUT] [-d DEVICE] [-r RATE]
```

| Argument | Description |
|---|---|
| `TIME` | **Recording time** (required). Seconds (`30`, `0.5`) or clock format (`1:30` = 90 s, `0:02:30` = 2.5 min) |
| `-o FILE` | Output WAV file. Default: `grab_YYYYMMDD_HHMMSS.wav` |
| `-d NAME` | Output device name or a part of it (default device is used if omitted) |
| `-r HZ` | Sample rate, default `48000` |
| `--list` | List available output devices and exit |

### Examples

```bat
GrabWav.bat 15                      :: record 15 seconds
GrabWav.bat 1:30 -o song.wav        :: record 90 seconds to song.wav
GrabWav.bat 600 -d "Realtek"        :: record 10 minutes from a specific device
GrabWav.bat --list                  :: show devices
```

Running the raw script works too (with the venv activated or via its python):

```bat
.venv\Scripts\python GrabWav.py 30
```

## Notes

- **Ctrl+C stops the recording early** — everything captured so far is still saved.
- Progress is shown live: `[########------------] 0:07.0 / 0:30.0`.
- If the tool detects that nothing was playing, it warns you that the file may be silent.
- Output format: 16-bit PCM WAV, device channel count (usually stereo), 48 kHz by default.
- To record audio coming out of a *different* device (e.g. a monitor via HDMI),
  find its name with `--list` and pass it with `-d`.
- DRM-protected streams (some web players with hardware DRM) may record as silence —
  this is a Windows protection, not a tool limitation.

## Manual setup (without the .bat)

```bat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python GrabWav.py 30
```
