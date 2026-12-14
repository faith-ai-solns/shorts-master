---
name: setup
description: Set up an automated animated-shorts channel: asks for the niche, voice (Sarvam, ElevenLabs or Kokoro), script language, platforms and posting time, creates a video tracker Sheet, connects Instagram, YouTube and X through Composio, and creates the daily scheduled task that makes and posts one short. Use for "set up shorts master", "automate my reels", "daily video posting for my channel", or /shorts-master:setup.
---

# Set up Shorts Master

Builds one pipeline: a tracker Sheet, social logins in Composio, and a scheduled task that runs the `daily` skill of this plugin. Run the steps in order. Ask only what the user has not already said. Never print, echo or store an API key value anywhere: not in chat, the Sheet, the task prompt or a file you write.

## 1. Ask the choices

Use AskUserQuestion (one call, up to 4 questions; a second call for the rest):

1. **Niche**: the channel's subject, e.g. DSA / System Design, personal finance, space facts. Free text.
2. **Voice**: Sarvam (Indian voices, needs a key), ElevenLabs (needs a key), or Kokoro (free, runs inside the scheduled task, no key). Offer Kokoro as the no-setup option.
3. **Narration language**: options Hinglish (Hindi + English mix), Hindi, English; any other language as free text. Record its BCP-47 code (Hinglish and Hindi = `hi-IN`, English = `en-IN` or `en-US`, Tamil = `ta-IN`…).
4. **On-screen text language**: English (default) or the same as the narration.
5. **Tone**: casual, energetic, calm or formal.
6. **Platforms** (multi-select): Instagram, YouTube, X.
7. **Schedule**: days and local time (default daily). Get the user's time zone from the conversation; ask if unknown.
8. **Animation style**: before asking, scan this session's skill list for skills that make videos or animations (descriptions mentioning video, animation, motion, Remotion, Manim, Three.js, GSAP, Lottie…). Offer:
   - **3D motion graphics**: this plugin's `shorts-master:video-3d` (default).
   - **2D flat animation**: this plugin's `shorts-master:video-2d`. Lighter: no Three.js, faster renders.
   - **A specific installed skill**: list the other video skills found by name (e.g. `remotion:remotion-create`, `manim-skill:manim-skill`), up to the option limit; the user can type any other skill name.
   Record the exact skill name, as listed in the session (with its plugin prefix). If the user names a skill that isn't listed, say so and ask again.
9. **Extra instructions**: anything specific every video should follow, e.g. a brand color, a sign-off line, topics to avoid, a call to action, a caption style. Options: "None" and free text. Record the text as given; it goes into the task prompt.

Ask in three AskUserQuestion calls of up to 4 questions each (1-4, 5-8, 9).

Check the language against the voice before going on, and ask again if they don't fit:
- Sarvam: Indian languages and Indian English only (`hi-IN`, `bn-IN`, `ta-IN`, `te-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `gu-IN`, `pa-IN`, `od-IN`, `en-IN`).
- Kokoro: English, Hindi, Spanish, French, Italian, Japanese, Portuguese and Mandarin only. No other Indian language.
- ElevenLabs: most major languages.

## 2. Voice key (Sarvam and ElevenLabs only)

Check for a voice connector first. Only ask for an env file if no connector works.

1. Look for the provider's connector: ToolSearch `elevenlabs` (ElevenLabs MCP) or `sarvam` (sarvam-mcp, Sarvam MCP). If tools load, test them with one cheap call: list voices or account info if offered, else a text-to-speech of one short word. It works if the call returns without an auth, quota or connection error and, for text-to-speech, audio you can save in the sandbox (a file, URL or base64). Report the result in one line, never the key.
2. If it works, record `connector:<server name>` as the voice key source and skip the env file steps below. Runs use it with `tts.py --print-text` and `--take` (video-3d section 4a). Say in one line that scheduled runs only see connectors added in Claude (claude.ai or the desktop app's connectors), not local-only MCP config: if this one is local-only, also do the env file steps as a fallback.
3. If no connector loads or the test fails, say which in one line, then use an env file.

Env file: scheduled runs happen in the cloud, so the key lives in an env file in a folder on the user's computer, and each run needs that computer on with the Claude desktop app open. Say this in one line.

1. Ask which folder holds (or should hold) the env file. Call `get_device_info`, then `device_request_folder_access` for that folder if it is not connected.
2. Look for a `.env` (or the file the user names) with `device_list_dir`. The folder the user connects is trusted: stage the whole file with `device_stage_files` and use it as is (no copying lines out, no deleting it mid-run). Check, without printing values, that it has `SARVAM_API_KEY` (extra keys may be `SARVAM_API_KEY_2`, `_3`…) or `ELEVENLABS_API_KEY` (plus `ELEVENLABS_VOICE_ID`, or ask for a voice id).
3. If the key is missing, tell the user the exact line to add themselves (`SARVAM_API_KEY=your-key`) and wait. Never ask them to paste a key into the chat.
4. Record the file's absolute path on their computer and the folder path for step 6.

For Kokoro, skip this step: no key and no computer needed.

## 3. Tracker Sheet

1. Have Artifact list the types and create from the Sheets type, titled `<Niche> video tracker`. Keep the result's `workbook_node_id`.
2. Load the Claude Docs connector's `guide` with `topic.sheets` and `topic.sheets-building`, then write, in one update:
   - Rename `Sheet1` to `Tracker`.
   - A1: `<Niche> video tracker`.
   - Row 2 headers: `Sr. No.`, `Title`, `Date`, then one `<Platform> Vid ID` column per chosen platform (`Instagram Vid ID`, `Youtube Vid ID`, `X Post ID`).
   - Freeze through row 2, and declare the table (columns A to the last header, header row 2).
3. If the user already has a tracker (a Sheet link), use it instead after reading its headers, and add any missing platform column only with their yes.

## 4. Social logins through Composio

1. Load the Composio tools with ToolSearch. If there are none, the Composio MCP connector is missing: ask the user to add it as a custom connector with the URL `https://connect.composio.dev/mcp`, and wait until its tools load.
2. Call `COMPOSIO_MANAGE_CONNECTIONS` for the toolkits of the chosen platforms: `instagram`, `youtube`, `twitter`. For each one not yet active, give the user its authorization link and ask them to sign in there. Never type their social passwords.
3. Call `COMPOSIO_WAIT_FOR_CONNECTIONS` (or re-check) until each is active. Instagram posting needs a Business or Creator account linked to a Facebook Page: if the Instagram connection fails for that reason, say so.

## 5. Network allowlist (setup pauses here)

Scheduled runs use Claude's code sandbox, which only reaches domains on its allowlist. A missing domain makes the voice or the upload fail with a 403 before it connects. Do not create the scheduled task until every domain checks as allowed or the user confirms this step is done.

1. Build the domain list for this pipeline:
   - Always (video upload to Composio storage): `*.r2.cloudflarestorage.com`
   - ElevenLabs: `elevenlabs.io`, `api.elevenlabs.io` (not needed when the voice runs through a working connector, step 2)
   - Sarvam: `api.sarvam.ai` (same)
   - Kokoro (model download on first run): `github.com`, `objects.githubusercontent.com`, `release-assets.githubusercontent.com`
2. Check first which are already allowed: from the sandbox, `curl -sS -o /dev/null -w "%{http_code}" https://<host>` for each host. For `*.r2.cloudflarestorage.com`, test `https://<any-name>.r2.cloudflarestorage.com` (e.g. a presigned upload host if you have one). A proxy `403` with an allowlist message, or a connection refused by the proxy, means not allowed. Any other code (200, 401, 404) means allowed. If every host is allowed, say so in one line and go to step 6 without asking. Otherwise ask only for the missing ones.
3. Show the user these steps, with only the missing domains in one code block they can copy:
   1. Open Claude (claude.ai or the desktop app) and click your name or initials at the bottom left, then **Settings**.
   2. Open **Capabilities**.
   3. Under **Code execution and file creation**, find **Allow network egress** and make sure it is on.
   4. Set **Domain allowlist** to **Package managers + specific domains** (or **All domains**, which needs no list).
   5. In **Additional allowed domains**, add each domain from the list, one at a time, and save.
   6. On a Team or Enterprise plan, if these settings are greyed out, an owner must add the domains in **Admin settings → Capabilities**. Send them the list.
   7. Reply "done" here.
4. Stop and wait for the user's reply. Do not go on to step 6 on silence or on any answer other than a clear "done". If they can't do it now, end setup here and give the tracker link and say to run `/shorts-master:setup` again later with that link: the tracker and Composio connections are reused, and setup continues to this step.
5. After "done", re-run the check from item 2 on the domains you asked for. If one is still blocked, show only that domain and ask again.

## 6. Scheduled task

Only after step 5 is done (all domains allowed).

1. Check `list_triggers` for an existing task with the same niche, so as not to duplicate it. If one exists, ask whether to replace it or add a second channel.
2. Fill `references/task-prompt.md` with the choices. Leave no `{{…}}` unfilled.
3. Call `create_trigger`:
   - `name`: `<Niche> Shorts Daily Poster`
   - `cron_expression`: the schedule in the user's zone with `CRON_TZ=<zone>`, nudged off :00/:30 as the tool describes.
   - `prompt`: the filled template.
   - `requires_local_device`: true, with `folders` = the env file's folder, only for Sarvam or ElevenLabs. Omit both for Kokoro.
   - `initiation`: `human_request`.
4. If `create_trigger` is not available, say that scheduling isn't available here and give the filled prompt to paste into a new scheduled task.

## 7. Finish

Reply with: the tracker link, which platforms are connected, the voice, the schedule and its approval setting (from the result's `derived_state.permission_mode`; if runs will ask, say the user can turn on "Automatically approve" in the task's settings). Offer one test run now with `fire_trigger`. Mention that `/shorts-master:edit` changes any setting later and `/shorts-master:review` reports how the posts perform.
