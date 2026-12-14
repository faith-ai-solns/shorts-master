"""Render a timed narration track with Sarvam, ElevenLabs or Kokoro.
Usage: python3 tts.py narration.json out.wav --provider sarvam|elevenlabs|kokoro [--env FILE] [--voice NAME] [--pace 1.0]
narration.json = {"duration": 37, "lang": "hi-IN", "lines": [{"t": 0.4, "text": "..."}, ...]}
Each line is placed at its start time. Exits 2 if a line overruns the next line's start (or the end) by > 0.15 s.
Never prints key values.
"""
import argparse, base64, json, os, subprocess, sys, tempfile, urllib.error, urllib.request, wave
import numpy as np

SR = 44100
SLACK = 0.15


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("narration"); ap.add_argument("out")
    ap.add_argument("--provider", required=True, choices=["sarvam", "elevenlabs", "kokoro"])
    ap.add_argument("--env"); ap.add_argument("--voice"); ap.add_argument("--pace", type=float, default=1.0)
    a = ap.parse_args()
    n = json.load(open(a.narration, encoding="utf-8"))
    a.lang = n.get("lang", "en-US")
    env = load_env(a.env)
    synth = {"sarvam": sarvam, "elevenlabs": elevenlabs, "kokoro": kokoro}[a.provider]
    lines = sorted(n["lines"], key=lambda l: l["t"])
    dur = float(n["duration"])
    track = np.zeros(int(SR * dur), np.float32)
    over = []
    for i, line in enumerate(lines):
        clip = decode(synth(line["text"], a, env))
        end_slot = lines[i + 1]["t"] if i + 1 < len(lines) else dur
        length = len(clip) / SR
        if line["t"] + length > end_slot + SLACK:
            over.append(f"line {i} at {line['t']}s: {length:.2f}s spoken, {end_slot - line['t']:.2f}s slot")
        s = int(line["t"] * SR); e = min(len(track), s + len(clip))
        track[s:e] += clip[:e - s]
    peak = float(np.abs(track).max()) or 1.0
    track *= min(1.0, 0.89 / peak)  # about -1 dBFS ceiling
    pcm = (np.repeat(track[:, None], 2, 1) * 32767).astype("<i2")
    with wave.open(a.out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print(f"wrote {a.out}: {len(lines)} lines, provider {a.provider}")
    if over:
        print("OVERRUN (shorten these lines or raise --pace):\n  " + "\n  ".join(over))
        sys.exit(2)


if __name__ == "__main__":
    main()
