"""Render the narration as ONE continuous take (Sarvam, ElevenLabs or Kokoro), then find where each line starts.
Usage: python3 tts.py narration.json out.wav --provider sarvam|elevenlabs|kokoro [--env FILE] [--voice NAME] [--pace 1.0]
narration.json = {"lang": "hi-IN", "start": 0.4, "gap": 0.5, "lines": [{"text": "..."}, ...]}
  start = silence before the first word (s); gap = pause asked for between lines (s).
One request voices the whole script, so tone and context carry across lines. Line boundaries come from the
pauses in that take. Writes out.wav and <out>.timing.json: {"duration", "lines": [{"i", "text", "start", "end"}]}.
The video's captions, scenes and cues are timed from that file. Exits 3 if the pauses can't be matched to lines.
Never prints key values.
"""
import argparse, base64, json, os, subprocess, sys, tempfile, urllib.error, urllib.request, wave
import numpy as np

SR = 44100
FRAME = 0.01  # 10 ms analysis frames


def load_env(path):
    env = {}
    if path:
        for raw in open(os.path.expanduser(path), encoding="utf-8"):
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip().removeprefix("export ").strip()] = v.strip().strip('"').strip("'")
    return {**env, **{k: v for k, v in os.environ.items() if k not in env}}


def keys(env, base):
    found = [env[k] for k in sorted(env) if (k == base or k.startswith(base + "_")) and env[k]]
    if not found:
        sys.exit(f"No {base} found in the env file or environment.")
    return found


def post(url, headers, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {**headers, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def with_keys(ks, call):
    # Try each key in turn; only auth/quota errors move to the next key.
    for i, k in enumerate(ks):
        try:
            return call(k)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429) and i < len(ks) - 1:
                continue
            sys.exit(f"TTS request failed: HTTP {e.code} {e.read()[:300]!r}")


def sarvam(text, a, env):
    body = {"text": text, "language_code": a.lang, "model": "bulbul:v3", "speaker": a.voice or "shubh",
            "pace": a.pace, "speech_sample_rate": SR}
    out = with_keys(keys(env, "SARVAM_API_KEY"),
                    lambda k: post("https://api.sarvam.ai/text-to-speech", {"api-subscription-key": k}, body))
    return b"".join(base64.b64decode(x) for x in json.loads(out)["audios"])


def elevenlabs(text, a, env):
    voice = a.voice or env.get("ELEVENLABS_VOICE_ID")
    if not voice:
        sys.exit("ElevenLabs needs --voice or ELEVENLABS_VOICE_ID.")
    body = {"text": text, "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "speed": max(0.7, min(1.2, a.pace))}}
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128"
    return with_keys(keys(env, "ELEVENLABS_API_KEY"), lambda k: post(url, {"xi-api-key": k}, body))


_kokoro = None


def kokoro(text, a, env):
    global _kokoro
    if _kokoro is None:
        try:
            from kokoro_onnx import Kokoro
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "kokoro-onnx"], check=True)
            from kokoro_onnx import Kokoro
        d = os.path.expanduser("~/.cache/kokoro"); os.makedirs(d, exist_ok=True)
        base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
        for f in ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin"):
            if not os.path.exists(os.path.join(d, f)):
                urllib.request.urlretrieve(base + f, os.path.join(d, f))
        _kokoro = Kokoro(os.path.join(d, "kokoro-v1.0.int8.onnx"), os.path.join(d, "voices-v1.0.bin"))
    # Kokoro's espeak codes and a default voice per language it supports.
    langs = {"hi": ("hi", "hm_omega"), "es": ("es", "em_alex"), "fr": ("fr-fr", "ff_siwis"), "it": ("it", "im_nicola"),
             "ja": ("ja", "jm_kumo"), "pt": ("pt-br", "pm_alex"), "zh": ("cmn", "zm_yunxi"), "en": ("en-us", "am_michael")}
    prefix = a.lang.split("-")[0].lower()
    if prefix not in langs:
        sys.exit(f"Kokoro has no voice for {a.lang}; use Sarvam or ElevenLabs.")
    lang, default_voice = langs[prefix]
    if a.lang == "en-GB":
        lang, default_voice = "en-gb", "bm_george"
    voice = a.voice or default_voice
    samples, sr = _kokoro.create(text, voice=voice, speed=a.pace, lang=lang)
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return open(tmp, "rb").read()


def decode(audio_bytes):
    # Any provider format -> mono float32 at SR, leading/trailing silence trimmed.
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                        "-ac", "1", "-ar", str(SR), "-f", "s16le", "pipe:1"], input=audio_bytes, capture_output=True, check=True)
    return np.frombuffer(p.stdout, "<i2").astype(np.float32) / 32768


def join(lines, provider, gap):
    # One script, a clear pause between lines. ElevenLabs takes break tags; the others pause on sentence ends.
    texts = [l["text"].strip() for l in lines]
    texts = [t if t[-1:] in ".?!।…" else t + "." for t in texts]
    if provider == "elevenlabs":
        return f' <break time="{gap:.1f}s" /> '.join(texts)
    return "\n\n".join(texts)


def silences(x, min_len):
    # Runs of quiet 10 ms frames (below -40 dB of the take's loud level), as (start, end) seconds.
    n = int(SR * FRAME); k = len(x) // n
    rms = np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1) + 1e-12)
    quiet = rms < np.percentile(rms, 95) * 0.01
    runs, i = [], 0
    while i < k:
        if quiet[i]:
            j = i
            while j < k and quiet[j]:
                j += 1
            if (j - i) * FRAME >= min_len:
                runs.append((i * FRAME, j * FRAME))
            i = j
        else:
            i += 1
    return runs


def align(take, lines):
    # Pick the N-1 pauses that split the take closest to each line's share of the text (DP over the pauses in order).
    # Pause length alone isn't enough: some voices pause as long at a comma or sentence end as between lines.
    dur, n = len(take) / SR, len(lines)
    pauses = silences(take, 0.12)
    if len(pauses) < n - 1:
        return None, f"found {len(pauses)} pauses for {n - 1} line breaks"
    chars = [max(len(l["text"]), 1) for l in lines]
    talk = dur - sum(e - s for s, e in pauses)
    want = [c / sum(chars) * talk for c in chars]          # expected speaking time per line
    cuts = [(0.0, 0.0)] + pauses + [(dur, dur)]           # line i runs from cuts[j][1] to cuts[k][0]
    best = {(0, 0): (0.0, [])}
    for i in range(n):
        nxt = {}
        for (_, j), (cost, path) in best.items():
            for k in range(j + 1, len(cuts)):
                if (i < n - 1) == (k == len(cuts) - 1):
                    continue                              # only the last line may end at the end of the take
                spoken = cuts[k][0] - cuts[j][1] - sum(e - s for s, e in pauses if s >= cuts[j][1] and e <= cuts[k][0])
                c = cost + ((spoken - want[i]) / want[i]) ** 2 - 0.3 * (cuts[k][1] - cuts[k][0])
                if (i + 1, k) not in nxt or c < nxt[(i + 1, k)][0]:
                    nxt[(i + 1, k)] = (c, path + [(cuts[j][1], cuts[k][0])])
        best = nxt
    spans = min(best.values())[1]
    rates = [len(l["text"]) / max(e - s, 0.05) for l, (s, e) in zip(lines, spans)]
    mid = sorted(rates)[len(rates) // 2]
    bad = [i for i, r in enumerate(rates) if not 0.5 < r / mid < 2]
    if bad:
        return None, f"lines {bad} don't match their audio length"
    return spans, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("narration"); ap.add_argument("out")
    ap.add_argument("--provider", required=True, choices=["sarvam", "elevenlabs", "kokoro"])
    ap.add_argument("--env"); ap.add_argument("--voice"); ap.add_argument("--pace", type=float, default=1.0)
    ap.add_argument("--print-text", action="store_true", help="print the one-take script text for a voice connector, then exit")
    ap.add_argument("--take", help="audio file a voice connector made from --print-text; aligned instead of calling the API")
    a = ap.parse_args()
    n = json.load(open(a.narration, encoding="utf-8"))
    a.lang = n.get("lang", "en-US")
    lead, gap = float(n.get("start", 0.4)), float(n.get("gap", 0.5))
    lines = n["lines"]
    synth = {"sarvam": sarvam, "elevenlabs": elevenlabs, "kokoro": kokoro}[a.provider]
    text = join(lines, a.provider, gap)
    if a.print_text:
        print(text); return
    take = decode(open(a.take, "rb").read() if a.take else synth(text, a, load_env(a.env)))
    spans, why = align(take, lines) if len(lines) > 1 else ([(0.0, len(take) / SR)], "")
    track = np.concatenate([np.zeros(int(SR * lead), np.float32), take])
    track *= min(1.0, 0.89 / (float(np.abs(track).max()) or 1.0))  # about -1 dBFS ceiling
    pcm = (np.repeat(track[:, None], 2, 1) * 32767).astype("<i2")
    with wave.open(a.out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    dur = round(len(track) / SR, 2)
    print(f"wrote {a.out}: {dur}s, {len(lines)} lines, one take, provider {a.provider}")
    if not spans:
        print(f"ALIGN FAILED: {why}. End every line with . ? or !, keep commas out of long pauses, raise \"gap\", and run again.")
        sys.exit(3)
    timing = {"duration": dur, "lines": [{"i": i, "text": l["text"], "start": round(lead + s, 2), "end": round(lead + e, 2)}
                                         for i, (l, (s, e)) in enumerate(zip(lines, spans))]}
    path = os.path.splitext(a.out)[0] + ".timing.json"
    json.dump(timing, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for t in timing["lines"]:
        print(f"  {t['start']:6.2f}-{t['end']:6.2f}  {t['text'][:60]}")
    print(f"timings: {path}")


if __name__ == "__main__":
    main()
