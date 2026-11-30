"""Remove the loud click/burst Gemini TTS sometimes appends after the speech ends.

Works on 24 kHz mono s16le PCM. Looks at the last 1.5 s: if a clipped burst follows the
last stretch of silence, cut right after that silence and pad 0.3 s of silence.
"""
import array
import math

SR = 24000
WIN = SR // 100  # 10 ms


def strip_tail(pcm: bytes) -> bytes:
    a = array.array("h", pcm[: len(pcm) // 2 * 2])
    n = len(a)
    start = max(0, n - int(SR * 1.5))
    wins = []
    for s in range(start, n, WIN):
        seg = a[s:s + WIN]
        rms = math.sqrt(sum(x * x for x in seg) / len(seg))
        wins.append((s, rms, max(abs(x) for x in seg)))
    # last run of >= 3 quiet windows (30 ms)
    cut, run = None, 0
    for i, (s, rms, pk) in enumerate(wins):
        run = run + 1 if rms < 100 else 0
        if run >= 3:
            cut = i
    if cut is None or not any(pk >= 30000 for _, _, pk in wins[cut + 1:]):
        return bytes(a.tobytes())
    end = wins[cut][0] + WIN
    out = a[:end]
    fade = min(WIN, len(out))
    for k in range(fade):  # 10 ms fade-out
        out[len(out) - fade + k] = int(out[len(out) - fade + k] * (fade - k) / fade)
    out.extend([0] * int(SR * 0.3))
    return out.tobytes()
