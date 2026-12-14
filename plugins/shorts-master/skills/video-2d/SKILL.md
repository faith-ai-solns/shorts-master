---
name: video-2d
description: Make one 30-40 s vertical (9:16) animated explainer short on a topic in any niche, in a flat 2D motion-graphics style (Canvas 2D panels, arrows, dots, counters, a moving camera) with kinetic captions, synthesized sound and an optional TTS narration (Sarvam, ElevenLabs or Kokoro). Lighter and faster to render than video-3d, with no install step. Use for a 2D or flat animated short, reel or explainer, or when daily's settings name the 2D style.
---

# Shorts Master: 2D

Produces one 1080×1920, 30 fps MP4 (30-40 s) with captions, music, sound effects and, when a voice provider is given, a narration track. Same story rules, captions, palette, audio and narration as `video-3d`; only the drawing layer is 2D.

Files (`<skill>` = this skill's folder, `<s3d>` = `<skill>/../video-3d`):
- `assets/engine2d.html`: a deterministic Canvas 2D + DOM engine with the look, drawing helpers (`box`, `dot`, `text`, `arrow`, `ring`, `fmt`), a 2D camera, the caption system, title and end cards, and a small demo scene to replace. No dependencies.
- From `<s3d>/scripts/`: `render.py` (stills and parallel render), `audio.py` (music and sound effects from cues) and `tts.py` (narration). The 2D engine keeps the same `renderAt(t)`, `READY` and `CUES` contract, so they work unchanged.

Inputs: as `video-3d` (niche, topic, script language, voice, env file path for paid voices).

## 1. Script, story and captions

Follow `<s3d>/SKILL.md` section 1 exactly: the concept choice, the niche chip and end card, the story arc table, caption rules and `narration.json`. With a voice, render the narration first (`video-3d` section 4a) and time captions, camera and events from `out/narration.timing.json`. Replace "3D object" with a flat shape: a phone is a rounded panel, a user is a dot with a name label, data is a row of boxes.

## 2. 2D style bible (do not drift)

- **Background:** flat `#101113` with the world-space dot grid (`#3c3f44`). Nothing else behind the objects: no gradients, no coloured haze.
- **Colours, type and caption markup:** as `video-3d` section 2. Colour lives only in foreground shapes, arrows and captions.
- **Shapes:** rounded panels (`box`, radius 22, fill `#1b2436`, thin cyan edge) for things and states; dots for people, requests and items; curved arrows for flow; big tabular numbers (`text` at 100-130 px, weight 900) for scale.
- **State change:** an x-squash flip (`sx` through 0) that comes back amber with `glow`. Keep `glow` to accents that just changed; never on more than 3 shapes at once.
- **Mono** (`mono:true`) for keys, values and code; Inter Display for everything else.

## 3. Motion rules

The pacing rule, easing, caption timing and single event list are those of `video-3d` section 3: something visibly changes every 2-3 s. In 2D the devices are:
- **Camera** `K = [t, cx, cy, zoom, rotation°]`, Catmull-Rom between keys. Zoom 1.2-1.4 on the active element, 0.8-0.9 to reveal scale, a 1-3° roll on dramatic beats. Pan across the world instead of cutting: lay later scenes out below or beside earlier ones and move the camera there. The dot grid makes every move readable.
- **Shape transitions, not cuts:** problem dots fly on arcs (`- sin(p·π)·h`) into solution slots with staggered starts (`h1(k)`); new shapes pop with `eob`.
- **Graphics events:** arrows drawing in, staggered; an impact `ring`; a counter ticking; bars growing (`box` with an animated height); a recolour wave across a row.
- Everything is a pure function of `t`. Never keep state between frames.

## 4. Pipeline

0. With a voice: run `video-3d` section 4a first; its timing file sets the times for step 2.
1. Copy and serve (no install needed):
   ```
   mkdir proj && cp <skill>/assets/engine2d.html proj/index.html && cd proj
   python3 -m http.server 8123 &      # keep running
   ```
2. Replace the DEMO SCENE section, `DUR`, `TITLE`/`END`, `K`, `CAPS`, the card text and `window.CUES`. Keep the helpers, the look and the UI system.
3. Stills, audio, render, mux and final check: `video-3d` section 4 steps 3-7, with the step 2 timing rule, with `<s3d>/scripts/` for the scripts. Canvas 2D renders several times faster than the 3D engine, so use `<cpu_count>` workers and expect a few minutes.

## 5. Pitfalls (check these in the stills)

- **Portrait width:** at zoom 1 only 1080 px across. Lay rows out as 2-3 wide and stack them; at zoom > 1.2 check the sides aren't cropped.
- **Caption bands:** keep key shapes out of y≈180-330 and y≈1400-1650 in screen space (allow for zoom), or move the caption.
- **Arrow labels:** place them at u≈0.8 of the curve and offset sideways, or the arrows cross them.
- **Rings:** growth ≤ 3.2× and alpha ≤ 0.6, as the helper does.
- **Static second half:** consecutive stills 2 s apart that look the same break the pacing rule; add a camera move or event.
- **Fonts:** wait on `document.fonts.load` for every font and weight before the first `renderAt`, as the engine does.

## 6. Delivering

As `video-3d` section 6.
