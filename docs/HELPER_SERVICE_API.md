# Local Helper Service – HTTP API Contract

Two workflows delegate heavy media processing (FFmpeg, audio DSP, ElevenLabs calls) to a small **local HTTP service** listening on port **5688**:

| Workflow | Endpoints used |
|---|---|
| [Instagram Awareness Studio](../workflows/instagram-awareness-studio/) | `POST /stitch-reel` |
| [Video Voice Fixer](../workflows/video-voice-fixer/) | `POST /voice-fixer/extract-audio`, `POST /voice-fixer/clone-voice`, `POST /voice-fixer/refine-corrections`, `POST /voice-fixer/synthesize-segment`, `POST /voice-fixer/apply-fixes-and-mux`, `GET /voice-fixer/download-video` |

> [!IMPORTANT]
> The helper's source code is **not part of this repository**. This document is the contract **inferred from the HTTP Request and Code nodes** of the exported workflows, so any implementation (Node.js/Express, Python/FastAPI, …) that honours it will work with the workflows unchanged. Field names are exact; behavioural notes marked *(recommended)* are suggestions, not observed behaviour.

## General

- Base URL in the workflows: `http://127.0.0.1:5688`. If n8n runs in Docker and the helper on the host, change it to `http://host.docker.internal:5688`.
- All `POST` bodies are JSON (`Content-Type: application/json`). Media travels as **base64 strings** or as URLs.
- Timeouts configured in n8n: 90 s (clone / synthesize), 180 s (extract / download), 240 s (stitch / mux). Long jobs must answer within these limits.
- Errors: return a non-2xx status with `{ "error": "message" }`. n8n retries extract/clone/synthesize/mux 2–3 times.
- Requirements for an implementation: FFmpeg (with `librubberband` for high-quality time-stretching), and an ElevenLabs account for Scribe, voice cloning, TTS and sound generation.
- *(recommended)* Read `ELEVENLABS_API_KEY` and `GEMINI_API_KEY` from environment variables and use them whenever the request carries an empty key or the literal placeholder `YOUR_ELEVENLABS_API_KEY`.

---

## 1. `POST /stitch-reel`

Concatenates the Veo 3.1 scenes into one vertical Reel and lays the voiceover on top.

**Request**

```json
{
  "scenes": [
    { "sceneNumber": 1, "url": "https://…/scene1.mp4" },
    { "sceneNumber": 2, "url": "https://…/scene2.mp4" }
  ],
  "voiceoverBase64": "<base64>"
}
```

| Field | Type | Notes |
|---|---|---|
| `scenes[]` | array | 4–5 items, 8 s each, 9:16. Only scenes with a URL are sent. Sort by `sceneNumber`. |
| `scenes[].url` | string | Video URL returned by the n8n Gemini node (`returnAs: url`). Gemini Files API URLs may require appending `key=<GEMINI_API_KEY>` to download. |
| `voiceoverBase64` | string | Output of Gemini 2.5 Flash TTS: **raw PCM, signed 16-bit little-endian, 24 kHz, mono** (no WAV header). Can be empty → output without voiceover. |

**Response:** `200` with the **binary MP4** body (`Content-Type: video/mp4`). n8n stores it as binary `data` and uploads/sends it as `Awareness_Reel_<seconds>s_9x16.mp4`.

*Suggested FFmpeg pipeline:* download scenes → normalise to 1080×1920 / 30 fps → `concat` → `-f s16le -ar 24000 -ac 1 -i voice.pcm` → mix over original scene audio (ducked) → trim to the longer of video/voice → H.264 + AAC.

---

## 2. Voice Fixer endpoints

The workflow creates a `jobId` (e.g. `vf_lq3k2z_a1b2c3`) in **Normalize Video & Extract Payload**; the helper should keep per-job working files keyed by this id.

### 2.1 `POST /voice-fixer/extract-audio`

**Request**

| Field | Type | Notes |
|---|---|---|
| `jobId` | string | Job identifier. |
| `n8nBinaryId` | string | Set when n8n stores binaries on disk (`filesystem-v2:<path>`). The helper reads the file directly from n8n's binary-data folder, so both must run on the same machine/volume. |
| `videoBase64` | string | Set instead of `n8nBinaryId` when binaries are kept in memory. |
| `videoUrl` | string | Used when the user supplied a URL instead of a file. |

Exactly one of the three media sources is non-empty.

**Response**

```json
{
  "jobId": "vf_…",
  "sttAudioBase64": "<base64 mp3>",
  "durationSec": 74.2,
  "sampleRate": 24000,
  "scribeWords": [ { "word": "…", "start": 0.42, "end": 0.81, "speaker_id": "speaker_0" } ]
}
```

| Field | Used by |
|---|---|
| `jobId` | echoed – the next node reads `$json.jobId`. |
| `sttAudioBase64` | sent to Gemini as `inlineData` with `mimeType: audio/mp3`. |
| `durationSec`, `sampleRate` | timing bounds and the correction report. |
| `scribeWords[]` | word-level timestamps (ElevenLabs Scribe); `start`/`end` in **seconds**. |

### 2.2 `POST /voice-fixer/clone-voice`

**Request:** `{ "jobId", "elevenLabsApiKey", "elevenLabsVoiceId", "voiceEngine" }`

- `elevenLabsVoiceId` – non-empty when the user picked a saved voice; otherwise clone from the extracted reference.
- `voiceEngine` – the raw text of the selected form option (auto-clone vs. saved voice).

**Response**

```json
{ "clonedVoiceId": "…", "isTemporaryClone": true, "voiceEngineUsed": "ElevenLabs IVC", "statusMessage": "…" }
```

`isTemporaryClone: true` signals that the voice should be deleted from the ElevenLabs account after muxing.

### 2.3 `POST /voice-fixer/refine-corrections` *(optional)*

Called from inside the **Parse Transcript & Prepare Surgical Segments** Code node; any failure is ignored and the unrefined list is used.

**Request:** `{ "initialCorrections": [Correction], "scribeWords": [...], "fullTranscriptCorrected": "…", "durationSec": 74.2 }`
**Response:** `{ "refinedCorrections": [Correction] }` – snaps windows to Scribe word boundaries, merges adjacent words, adds vocalised context.

**Correction object**

| Field | Type | Description |
|---|---|---|
| `id` | number | 1-based index. |
| `speaker_id` | string | e.g. `speaker_1`. |
| `original_text` | string | What was actually pronounced. |
| `corrected_text` / `corrected_with_tashkeel` | string | Correct form (with full diacritics). |
| `vocalized_prev_words` | string | Preceding words with diacritics (for connected speech). |
| `previous_context` / `next_context` | string | Surrounding text. |
| `start_time` / `end_time` / `duration_sec` | number | Seconds, 3-decimal precision. |
| `error_type` / `reason` | string | Classification and explanation. |

### 2.4 `POST /voice-fixer/synthesize-segment`

Called once per correction (sequential loop).

**Request:** `{ "jobId", "correction": Correction, "allCorrections": [Correction], "voiceProfile": {...}, "speakerProfiles": {...}, "elevenLabsApiKey", "clonedVoiceId" }`

`voiceProfile` example: `{ "gender": "male", "age_group": "adult", "recommended_gemini_voice": "Orus", "voice_style_prompt": "…" }`.

**Response:** any JSON object that contains **`replacementAudioBase64`** (the synthesized, trimmed segment) plus whatever timing metadata the mux step needs (e.g. `id`, `start_time`, `end_time`). Items without `replacementAudioBase64` are dropped before muxing.

### 2.5 `POST /voice-fixer/apply-fixes-and-mux`

**Request**

| Field | Type | Notes |
|---|---|---|
| `jobId` | string | |
| `originalFileName` | string | Used to pick the container/extension. |
| `returnAudioOnly` | boolean | `true` → render MP3, else MP4 with the original video stream. |
| `segments` | array | Responses of `synthesize-segment`. May be empty (music-only mode). |
| `musicConfig` | object | `{ enabled, musicMode, musicSource, musicVolume, musicCues: [{ start_time, end_time, mood_category, arabic_description, music_prompt_en }] }` |
| `elevenLabsApiKey`, `clonedVoiceId`, `isTemporaryClone` | | For music generation and clone clean-up. |
| `returnBinary` | boolean | Always `false` – the file is fetched later via `download-video`. |
| `omitBase64` | boolean | Always `true` – do not embed the file in the JSON response. |

**Response**

```json
{
  "outputFormat": "mp4",
  "fixesAppliedCount": 3,
  "musicApplied": true,
  "lipSyncDriftMs": 0,
  "timingReport": [],
  "savedLocalPath": "/path/to/output/Fixed_clip.mp4"
}
```

### 2.6 `GET /voice-fixer/download-video`

Query parameters: `jobId`, `format` (`mp3` | `mp4`), `filename` (suggested download name, e.g. `Fixed_clip.mp4`).

**Response:** `200` with the binary file. n8n uploads it to Google Drive and returns it to the user from the form's completion screen.
