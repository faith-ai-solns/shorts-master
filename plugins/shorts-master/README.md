# Shorts Master

Makes one 30-40 s vertical animated explainer a day in your niche, narrates it, posts it, and logs it.

## Skills
Run these yourself:
- **/shorts-master:setup**: asks niche, voice, language, animation style, platforms and schedule; creates the tracker Sheet; connects Instagram / YouTube / X through Composio; creates the scheduled task.
- **/shorts-master:edit**: finds the pipeline's scheduled tasks and changes any setting (schedule, voice, language, platforms, niche, animation, tracker), or pauses, resumes or deletes one. Also upgrades tasks made by older versions.
- **/shorts-master:review**: pulls views, engagement and retention for every tracked post from the connected social accounts, and reports trends, top and bottom videos, what works, and what to change.

Used by the pipeline, or on their own for a one-off video:
- **daily**: what each scheduled run does: new topic, video, narration, post, tracker row.
- **video-3d**: 3D motion-graphics video engine (Three.js, captions, music and sound effects) plus `tts.py` for narration.
- **video-2d**: flat 2D motion-graphics video engine (Canvas 2D, no install); reuses the 3D skill's render, audio and narration scripts.

## Needs
- Rendering: Python 3 with `playwright` (and its Chromium) and `numpy`, plus `ffmpeg`. The 3D engine also needs Node (`npm i three`).
- The Composio connector, with Instagram (Business/Creator account), YouTube and/or X connected.
- Voice:
  - Kokoro: nothing. It installs from pip and downloads its model from GitHub on first use.
  - Sarvam or ElevenLabs: a working connector (ElevenLabs MCP, sarvam-mcp) added in Claude, or else an env file in a folder on your computer with `SARVAM_API_KEY` (optionally `SARVAM_API_KEY_2`, `_3`) or `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID`. Runs then need that computer on with the Claude desktop app open.
