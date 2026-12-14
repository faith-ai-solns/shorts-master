# Scheduled task prompt template

Fill every `{{…}}` and send the text below the line as the task's prompt. Drop the "Voice key" line for Kokoro. If setup found a working voice connector, write the "Voice key" line as: `- Voice key: connector {{connector_name}}. Get the one-take text with tts.py --print-text, voice it in one call through the connector, save the audio, and pass it to tts.py with --take. If the connector fails, {{fallback}}.` where `{{fallback}}` is the env file sentence below (if setup also recorded one) or "use Kokoro and say so in the report". `{{voice_hosts}}`: ElevenLabs = `elevenlabs.io, api.elevenlabs.io`; Sarvam = `api.sarvam.ai`. Keep the first line exactly: `edit` finds pipeline tasks by it, and reads the settings back from the `Settings:` list, so keep each setting on its own `- Name: value` line.

---

[shortspilot pipeline v1]
Run the daily skill of the shorts-master plugin (/shorts-master:daily) unattended. Do not ask questions; if a step cannot be done, stop before posting anything and report why.

Settings:
- Niche: {{niche}}
- Script language and tone: {{language_and_tone}}. On-screen text in {{on_screen_language}}.
- Narration language code: {{bcp47}} (e.g. hi-IN)
- Animation: {{animation_style}}, made with the {{animation_skill}} skill
- Voice: {{provider}} ({{voice_name_or_default}})
- Voice key: env file at {{env_file_absolute_path}} on the connected computer (trusted folder). Stage it with device_stage_files and pass the staged copy to tts.py with --env. Never print key values. Network allowlist needs {{voice_hosts}}.
- Platforms: {{platforms}}
- Extra instructions: {{extra_instructions}} (write "None" if the user gave none). Follow them for every video unless they conflict with the steps below.
- Schedule: {{schedule_in_words}} ({{time_zone}})
- Tracker Sheet: {{tracker_url}} (sheet "Tracker"; columns: {{headers}}). Read and update it with the Claude Docs connector.

If the daily skill is not available in this session, follow these steps yourself:
1. Read the tracker. Pick a new {{niche}} topic with a visible mechanism that is not already in the Title column (compare meaning, not just wording).
2. Write the script (script in {{language_and_tone}}, captions in {{on_screen_language}}) and check it. Voice the whole script in ONE {{provider}} take with pauses between lines (video-3d's tts.py), which also gives each line's start and end time.
3. Make the 30-40 s vertical animated short with the {{animation_skill}} skill (or video-3d if it is not available), timing every caption, scene and camera move to those line times. Never voice lines one by one.
4. With Composio, confirm every connection for {{platforms}} is active. If any is not, stop and report; never post partially.
5. Upload the MP4 to Composio's storage through the Composio MCP: get a presigned upload URL and key in `COMPOSIO_REMOTE_WORKBENCH` (POST `/api/v3/tool_router/internal/presigned_url` with `{"operation":"upload"}`), PUT the file there with curl, and pass `{name, mimetype: "video/mp4", s3key: key}` as the tool's file field (`video_file` for Instagram), then post it to {{platforms}} with a title and a caption with 5-8 relevant hashtags.
6. Add one row to the tracker: next Sr. No., title, today's date, and each platform's post ID.
