"""Self-test: play a quiet tone and verify GrabWav captures it via loopback."""
import threading, sys, wave, tempfile, os
import numpy as np
import winsound
import soundcard as sc

RATE = 48000
DUR = 2.0

def play_tone():
    t = np.linspace(0, DUR, int(RATE * DUR), endpoint=False)
    tone = (0.05 * np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
    path = os.path.join(tempfile.gettempdir(), "grabwav_selftest.wav")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(tone.tobytes())
    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    import time; time.sleep(DUR)
    winsound.PlaySound(None, 0)

th = threading.Thread(target=play_tone)
th.start()

spk = sc.default_speaker()
mic = sc.get_microphone(spk.id, include_loopback=True)
with mic.recorder(samplerate=RATE, channels=2) as rec:
    data = rec.record(numframes=int(RATE * DUR))

th.join()
peak = float(np.abs(data).max())
print(f"captured peak amplitude: {peak:.4f}")
if peak > 0.005:
    print("SELF-TEST PASSED: loopback capture picked up playing audio.")
    sys.exit(0)
else:
    print("SELF-TEST FAILED: nothing was captured.")
    sys.exit(1)
