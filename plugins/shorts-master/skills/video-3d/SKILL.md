---
name: video-3d
description: Make one 30-40 s vertical (9:16) animated explainer short on a topic in any niche (tech, finance, science, history…), in a dark 3D motion-graphics style with kinetic captions, a story hook, synthesized sound and an optional TTS narration (Sarvam, ElevenLabs or Kokoro). Use when asked for a short, reel or TikTok-style animated video explaining a topic, or when the daily skill calls for the video.
---

# Shorts Master: 3D

Produces one 1080×1920, 30 fps MP4 (30-40 s) with captions, music, sound effects and, when a voice provider is given, a narration track. The look is fixed. The story, objects, camera path and events change for each video.

Files in this skill (`<skill>` = this skill's folder):
- `assets/engine.html`: a deterministic Three.js + DOM engine with the look, helpers, camera system, caption system, title and end cards, and a small demo scene to replace.
- `scripts/render.py`: stills for QA, then parallel segment rendering and concatenation.
- `scripts/audio.py`: builds a music bed and sound effects from a cue JSON. It needs no samples and no network.
- `scripts/tts.py`: voices the whole script in one take with Sarvam, ElevenLabs or Kokoro, and writes when each line starts and ends.

Inputs (from the caller, or ask): **niche** (e.g. "System Design"), **topic**, **script language** (e.g. casual Hinglish; on-screen text stays English unless told otherwise), **voice** (`sarvam`, `elevenlabs`, `kokoro` or none) and, for the paid voices, a working voice connector or else the **path of the env file** holding the key.

## 1. Pick the concept and write the script first

Pick one topic in the niche with a visible mechanism or a story that can be shown with objects: a process, a cause and effect, a comparison, a number that grows. Avoid topics that are only definitions. For tech: Bloom filter, consistent hashing, token bucket, LRU cache, tries, Dijkstra. For finance: compound interest, an index fund, inflation. For history or science: a mechanism, a chain of events or a scale comparison.

Set the chrome to the niche: replace `NICHE LABEL` in the `#chip` pill with the niche in capitals (≤ 18 characters) and `Follow for more NICHE` on the end card with the niche in words.

Story arc. Every video follows these beats; adjust the timings to fit:

| Beat | Time | Content |
|---|---|---|
| Hook | 0-5 s | A person hits a concrete, everyday problem on a 3D object: a phone, a checkout or a feed. |
| Problem | 5-11 s | The camera pulls out to reveal the scale (a big counter like `1,000,000,000`), with a red "pain" signal: a scan ring, a latency or cost line. |
| Turn | 11-15 s | A "What if…?" question. Problem objects morph into the solution's structure. Title card with the concept name and a one-line definition. |
| Mechanism | 15-27 s | Two to three concrete steps on the 3D structure: beams, flips, hops. Use real example values (names, keys, numbers). |
| Edge case | 27-32 s | The honest catch or trade-off (false positives, rebalancing cost, eviction). |
| Payoff | 32-35 s | A real-scale number (memory, latency, throughput) as a wide crane shot over a giant field. Footnote any assumption. |
| End card | 35-37 s | Concept name, a two-part tagline ("A fast NO. An honest MAYBE."), and "Follow for more <niche>". |

Rules:
- Captions are the script. Keep each caption at 12 words or fewer. Use the top line (y≈230) for the beat and the bottom line (y≈1400-1600) for the punchline.
- Check every number with arithmetic before it goes on screen, and footnote the assumptions.
- Write the voiceover script as lines (`narration.json`, section 4a) in the requested script language, one line per caption, each a whole sentence. Budget about 2.3 words per second in English and 2.6 in Hinglish, so the script fits 30-40 s. With a voice, the narration is the clock: render it before any scene work (section 4a), then time the captions, beats and camera to its line timings. The beat times in the table above are a guide, not fixed.

## 2. Style bible (do not drift)

- **Background:** neutral dark grey `#101113`, a clearly visible neutral grey floor grid (`0x6a6e75`/`0x3c3f44`, opacity 0.85), light neutral fog (0.008), sparse grey dust, a vignette. **No glows or coloured light in the background:** the floor is unlit (`MeshBasicMaterial`), so rim lights only colour the objects. Colour lives only in the foreground objects, beams and captions.
- **Accent colors:**
  - amber `#ffb547`: on, positive, key value
  - cyan `#5ef0ff`: structure, a question, a "no"
  - red `#ff5a6e`: pain
  - green `#6dffa8`: success
  - magenta `#ff4fd8` and violet `#9b7bff`: secondary beams
- **Materials:** dark metallic rounded boxes (`RoundedBoxGeometry`) with thin cyan edge lines. A state change turns on an amber emissive glow. Data stores are striped cylinders with fake-lit canvas textures.
- **Type:** Inter Display 800/900 for captions, cards and counters. DejaVu Sans Mono for keys and values.
- **Caption markup:** `*amber*`, `_cyan_`, `~red~` and `+green+`. A marker can span several words.
- **Glow:** only on foreground accents, never on the background, floor, grid or dust. UnrealBloom at strength ≈0.55 and threshold ≈0.82. Only emissive accents should bloom. Flash the bloom on the title reveal only.
- **Chrome:** a niche pill at the top (`#chip`) and a cyan-to-amber progress bar.

## 3. Motion rules

**Pacing rule (never boring): every 2-3 s, at least one of camera, motion, graphics or colour must visibly change, from the first second to the last.** This matters most in the second half (mechanism, edge case, payoff), where scenes tend to hold one wide shot. Plan a beat list with something new at least every 2.5 s before writing code. Devices that work:
- **Camera:** orbit or swing around the structure instead of holding one overhead view; dive low and close on the active element (a key, a beam), then pull back wide; use a low angle for a dramatic arrival; crane high for the payoff. Change the camera keyframe every 1.5-2.5 s in the second half.
- **Ambient motion:** a few bright pulses travelling continuously along the main structure (a ring, a pipe, a queue), so no frame is fully still.
- **Graphics events:** a scan or radar sweep that flashes each element as it passes; several staggered beams for a step, not just one; objects dropping in from the sky with a shockwave ring; moved items hopping; 3D bars rising from the structure to show shares or load, then morphing to their new values; a big field of instanced objects popping in as a wave for the payoff.
- **Colour shifts:** a wave of recolouring by owner or state; tint the main structure by the beat (red for the catch, green for the fix); dim what didn't change and brighten what did; brief flashes on key events. These shifts are on foreground objects only; the background stays neutral.
Give each new event a matching sound cue (blip, whoosh, boom, ding, ticks).

- Everything is a pure function of `t`. Never accumulate state between frames: frames render out of order in parallel workers.
- **Camera:** use keyframes `[t, pos, target, fov]` with Catmull-Rom interpolation, so motion never stops at a key, plus a tiny handheld sine wobble. Plan one continuous path: dolly in on the hook, dive through a surface into the next scene, crane up and out for scale, settle on the mechanism, then a final high crane.
- **Transitions are shape transitions, not cuts.** Problem objects fly on arcs and shrink into solution slots with staggered start times (`h1(k)` jitter). The new structure pops in with `eob` overshoot.
- **Easing:** `eio` for camera and morphs, `eo` for text entry, `eob` for pop-ins.
- **Captions:** words enter one by one (60-70 ms apart) with rise, blur and fade, and leave as a group 0.35 s before the caption's end time.
- **Events:** keep them in one list (`{i, t0, ta}`), so visuals and `CUES` sound come from the same times.

## 4. Pipeline

0. With a voice: run section 4a now, before any scene work. Its `out/narration.timing.json` sets the times for steps 2-4.
1. Copy the engine into the project, install three, and serve it. Module imports need HTTP.
   ```
   mkdir proj && cp <skill>/assets/engine.html proj/index.html && cd proj && npm i three@0.170
   python3 -m http.server 8123 &      # keep running
   ```
2. Replace the DEMO SCENE section, `DUR`, `TITLE`/`END`, `K`, `CAPS`, the title and end card text, and `window.CUES`. Keep the helpers, the look and the UI system.
   With a voice, take the times from `out/narration.timing.json`: caption *i* shows from line *i*'s `start` to the next line's `start` (the last one to its `end`); put each beat's events and camera keys on the line that speaks it; set `DUR` = `duration` + about 2 s for the end card, within 30-40 s. Never move a line's audio to fit a scene: move the scene.
3. Render 6-10 stills at the busiest moments, then view them. Fix the framing before any full render:
   `python3 <skill>/scripts/render.py stills http://localhost:8123/index.html out 2 9 13 18 24 30 34 36`
   This also writes `out/cues.json`.
4. Build the audio: `python3 <skill>/scripts/audio.py out/cues.json out/audio.wav`.
   Cues: pad chords that are minor during the problem and brighter from the turn; a `pulse` heartbeat in the problem act; `whoosh` on camera dives; `boom` on the dive, the title and the end card; `riser` before the turn; `click` per typed character; `blip` per state flip (pitch by index); `ding` on the key reveal.
5. Render with resume support: `python3 <skill>/scripts/render.py all http://localhost:8123/index.html 37 out/v.mp4 <cpu_count>`. At about 0.8 s per frame per core in SwiftShader, 37 s on 2 cores takes about 13 minutes. Run it in the background and poll with `sleep`. Existing segments are skipped, so to redo a scene, delete only its segment and re-run.
6. Mux the audio.
   - With narration (section 4a): `ffmpeg -i out/v.mp4 -i out/audio.wav -i out/narration.wav -filter_complex "[1:a]volume=0.35[m];[m][2:a]amix=inputs=2:duration=first:normalize=0[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k Final.mp4`
   - Without: `ffmpeg -i out/v.mp4 -i out/audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest Final.mp4`
7. Pull 6 frames from the final file and view them, at line starts from the timing file: each frame's caption must be the line being spoken.

## 4a. Narration

Write `out/narration.json` once the script is final, before any scene work:
```json
{"lang": "hi-IN", "start": 0.4, "gap": 0.5, "lines": [{"text": "Mera phone hang ho gaya."}, {"text": "..."}]}
```
One line per caption, in order, each a whole sentence ending in `.`, `?` or `!`. `start` is the silence before the first word; `gap` is the pause asked for between lines (raise it to 0.7 if alignment fails). `lang` is a BCP-47 code (`hi-IN`, `en-IN`, `en-US`…). For Hinglish, write Hindi words in Latin script for Kokoro and ElevenLabs; for Sarvam, write them in Devanagari, which it pronounces better.

Render it: `python3 <skill>/scripts/tts.py out/narration.json out/narration.wav --provider sarvam|elevenlabs|kokoro [--env /path/to/.env] [--voice NAME] [--pace 1.05]`
- The whole script goes to the provider in **one request**, so tone and context carry across lines. Never voice lines one at a time.
- It writes `out/narration.wav` and `out/narration.timing.json` (`duration`, and each line's `start`/`end` in seconds). It finds the line breaks from the pauses in the take and checks each line's length against its text. Exit 3 means it couldn't match them: end every line with `.`, `?` or `!`, raise `gap`, and run again.
- If `duration` + 2 s is over 40 s, cut words or raise `--pace` (≤ 1.2) and render again; under 28 s, add a beat. Never cut a sentence in half.
- Sarvam: key `SARVAM_API_KEY` (extra keys `SARVAM_API_KEY_2`, `_3`… are tried in turn on 401/403/429); voice default `shubh`, model `bulbul:v3`.
- ElevenLabs: key `ELEVENLABS_API_KEY`; voice id from `--voice` or `ELEVENLABS_VOICE_ID`; model `eleven_multilingual_v2`. Pauses are sent as `<break>` tags.
- Kokoro: no key. The first run installs `kokoro-onnx` and downloads the model (~120 MB) from GitHub into `~/.cache/kokoro`. Voices: `hm_omega`/`hm_psi`/`hf_alpha`/`hf_beta` for Hindi, `am_michael`/`af_heart` for English.

The script never prints key values.

Voice connector (ElevenLabs MCP, sarvam-mcp) instead of a key: run with `--print-text` to get the one-take text (with the provider's pauses), voice it in ONE connector call, save the audio, then run again with `--take <audio file>` in place of `--env`. Alignment and timing work the same.

With an env file, the network allowlist must include the provider's hosts (ElevenLabs: `elevenlabs.io`, `api.elevenlabs.io`; Sarvam: `api.sarvam.ai`). If the host is still refused (a proxy 403), say which host to add and use Kokoro for this video rather than posting a silent one.

## 5. Pitfalls already hit (check these in the stills)

- **Static second half:** consecutive stills 2-3 s apart that look nearly the same (same camera, same colours, nothing new) mean the pacing rule is broken. Render stills every ~2 s across the second half and add a camera move, ambient motion, a graphics event or a colour shift wherever two in a row look alike.
- **Close camera moves:** low or close shots can put a foreground object huge in frame or push a falling object into the top caption. Check the stills at each close keyframe.
- **Coloured background haze:** a lit floor picks up the cyan and magenta rim lights as glowing pools. Keep the floor `MeshBasicMaterial` in the background colour.
- **Dust as big squares:** with size attenuation on, dust near the camera renders as large pale squares. Keep `sizeAttenuation:false` and size ≈2.5 px.
- **Portrait framing:** the horizontal field of view is only 0.56× the vertical one. A row of 6+ objects needs fov 55-60 and some distance, or the sides get cropped. Lay structures out as 2 rows × N rather than one long row. Separate the rows (gap ≥2.4) and raise the camera, or the back row's labels sit on the front row.
- **Floating labels and input tokens:** put them behind and above the structure, so they project above it on screen and below the top caption. Placed between the camera and the structure, they cover it; placed too high, they collide with the caption.
- **Bloom blowout:** basic-material colors above 1.0, emissive intensity above 1, and large bright instanced fields wash out the frame. Keep emissive ≤0.9, beam colors ×1.3, and field "on" colors around (1.0, 0.52, 0.14).
- **Busy backgrounds under text:** fade in the `#scrim` gradient during the payoff, and the `#endscrim` under the end card.
- **Two-line captions:** a long bottom caption wraps and overlaps the next one. Leave ≥190 px between stacked bottom captions, or shorten them.
- **Large title text** at 150 px plus a letter-spacing animation overflows 1080 px. Keep it ≤124 px with spacing from 0.25em down to 0.01em.
- **Beam labels:** place them near the end of the curve (u≈0.8). At the midpoint the beams cross them.
- **Shockwave rings:** grow them ≤3.2× with opacity ≤0.6, or they swallow the scene.
- **Instanced meshes:** use `frustumCulled=false`, and scale to `1e-3`, never 0.
- **Canvas textures:** wait on `document.fonts.load` for every font and weight before drawing them.

## 6. Delivering

Send the MP4. In the reply, give the voiceover script, list any assumption behind the on-screen numbers, and name the voice used (or say there is no narration).
