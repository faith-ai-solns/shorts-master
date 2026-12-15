# Shorts Master

A Claude Code plugin that runs an animated-shorts channel for you. Each day it picks a new topic in your niche, makes a 30-40 s vertical (9:16) explainer video with captions, music and narration, posts it to Instagram, YouTube and X, and logs it in a tracker Sheet. Later it reports how the posts are doing.

![Shorts Master launch](assets/shorts-master-launch.gif)

## Demo

Both videos below were made by the plugin on the same topic: *Venus: a day longer than its year*.

| 2D (`video-2d`) | 3D (`video-3d`) |
|---|---|
| Flat motion graphics. No install step; renders in minutes. | Three.js motion graphics with depth, lighting and bloom. |

<table><tr>
<td><video src="https://github.com/user-attachments/assets/466e7a8e-13af-412e-8896-55107a134e2d" controls muted width="300"></video></td>
<td><video src="https://github.com/user-attachments/assets/5c1dd133-db0e-4d3d-b071-9016d67fdbde" controls muted width="300"></video></td>
</tr></table>

## Install

In Claude Code:

```
/plugin marketplace add faith-ai-solns/shorts-master
/plugin install shorts-master@shorts-master
```

Then run `/shorts-master:setup`.

## Commands

| Command | What it does |
|---|---|
| `/shorts-master:setup` | Sets up a new pipeline. Asks for the niche, voice, languages, tone, animation style, platforms and schedule. Creates the tracker Sheet, connects your social accounts through Composio and creates the daily scheduled task. |
| `/shorts-master:edit` | Finds the pipeline's scheduled tasks and changes any setting: schedule, voice, language, platforms, niche, animation or tracker. Also pauses, resumes or deletes a pipeline. |
| `/shorts-master:review` | Pulls views, engagement and retention for every tracked post from Instagram, YouTube and X, and reports trends, the top and bottom videos, what works, and what to change. Read-only on your accounts. |
| `/shorts-master:daily` | One run of the pipeline: new topic, video, narration, post, tracker row. The scheduled task runs it; you can run it by hand too. |
| `/shorts-master:video-2d` | Makes one 2D video on any topic, without posting it. |
| `/shorts-master:video-3d` | Makes one 3D video on any topic, without posting it. |

## How a video is made

1. **Topic**: a new topic in your niche with a visible mechanism or story, checked against the tracker so it is never repeated.
2. **Script**: a fixed story arc: hook, problem, turn, mechanism, edge case, payoff, end card. Captions are the script, 12 words or fewer each, and every number is checked.
3. **Animation**: a deterministic HTML engine (2D Canvas or 3D Three.js), where each frame is a pure function of time. It is rendered in parallel with headless Chromium and `ffmpeg`.
4. **Sound**: a music bed and sound effects synthesized from the video's own event times. No samples, no network.
5. **Narration**: timed lines voiced by Sarvam, ElevenLabs or Kokoro. A line that runs past its slot is caught before muxing.
6. **Post and log**: posted through Composio to the platforms you chose. The post IDs go into the tracker Sheet.

## Requirements

- Claude Code with the **Composio** connector, with Instagram (Business or Creator account), YouTube and/or X connected.
- For rendering: Python 3 with `playwright` (and its Chromium) and `numpy`, plus `ffmpeg`. The 3D engine also needs Node (`npm i three`).
- A voice:
  - **Kokoro**: free; no key. It installs from pip and downloads its model (~120 MB) on first use.
  - **Sarvam** (Indian languages) or **ElevenLabs**: a working connector (ElevenLabs MCP, sarvam-mcp) added in Claude, checked first; otherwise an API key in an env file on your computer, as `SARVAM_API_KEY` or `ELEVENLABS_API_KEY` (plus `ELEVENLABS_VOICE_ID`). Setup never asks you to paste a key into the chat.

## Repository layout

```
.claude-plugin/marketplace.json      marketplace manifest
plugins/shorts-master/
  .claude-plugin/plugin.json         plugin manifest
  skills/
    setup/   edit/   review/         the commands you run
    daily/                           one scheduled run
    video-2d/  video-3d/             the video engines and scripts
```
