# AI Video Voice Fixer (Voice Clone + Lip-Sync)

Fix mispronounced or grammatically wrong words in a recorded video or audio file **without re-shooting**. The workflow clones the speaker's voice, finds every error with timestamps, re-synthesises only the corrected words in the cloned voice, time-stretches them to keep lip-sync, optionally adds an auto-ducked soundtrack, and returns the fixed file straight from the form.

**Trigger:** n8n Form · **Nodes:** 22 (incl. 2 sticky notes) · **AI:** Gemini 3.8 Flash (audio analysis), ElevenLabs (Scribe timestamps, instant voice cloning, TTS, optional music) · **Helper:** FFmpeg voice-fixer service on port 5688

## How it works

1. **Upload** – audio (`mp3/wav/m4a/…`) or video (`mp4/mov/mkv/webm`) file or URL, output type, correction mode (automatic / manual list / music only), soundtrack options, dialect and voice selection.
2. **Extract & clone** – the helper extracts the master audio, a clean voice reference and word-level timestamps, then clones the speaker (ElevenLabs Instant Voice Cloning, a saved voice, or an acoustic-matching fallback).
3. **Detect** – Gemini listens to the real audio (not just the transcript), returns the original and corrected transcript with full diacritics, per-error start/end times, speaker profiles and context-aware music cues. A correction report is saved to Drive.
4. **Synthesise** – each correction is generated in the cloned voice inside its natural connected-speech context, one at a time.
5. **Mux** – the helper time-stretches each segment to the original duration (lip-sync), splices it in at zero crossings, mixes optional background music with auto-ducking, renders the final MP3/MP4, which is uploaded to Drive and returned to the user.

## Flow

<!-- MERMAID:START -->
```mermaid
flowchart LR
    n0(["Video Voice Fixer Form"])
    n1["Normalize Video & Extract Payload"]
    n2["Create Voice Fixer Folder in Drive"]
    n3["FFmpeg - Extract Master Audio & Voice Reference"]
    n4["Clone Speaker Voice (ElevenLabs / Acoustic DSP)"]
    n5["Gemini Audio - Transcribe & Fix Pronunciation"]
    n6["Parse Transcript & Prepare Surgical Segments"]
    n7["Save Correction Report to Drive"]
    n8{"Has Corrections to Apply?"}
    n9["Split Corrections for Synthesis"]
    n10[["Loop Corrections"]]
    n11["Synthesize Corrected Word with Cloned Voice"]
    n12["Record Synthesized Segment"]
    n13["Wait Between TTS Calls"]
    n14["Prepare Surgical Lip-Sync Mux Payload"]
    n15["FFmpeg - Time-Stretch Lip-Sync & Surgical Video Mux"]
    n16["Prepare Final Fixed Video Binary & Summary"]
    n17["Download Final Fixed Video Binary"]
    n18["Upload Fixed Video to Google Drive"]
    n19["Complete Form & Return Fixed File"]
    n0 --> n1
    n1 --> n2
    n2 --> n3
    n3 --> n4
    n4 --> n5
    n5 --> n6
    n6 --> n7
    n6 --> n8
    n8 -->|true| n9
    n8 -->|false| n14
    n9 --> n10
    n10 -->|done| n14
    n10 -->|loop| n11
    n11 --> n12
    n12 --> n13
    n13 --> n10
    n14 --> n15
    n15 --> n16
    n16 --> n17
    n17 --> n18
    n17 --> n19
```
<!-- MERMAID:END -->

## Nodes

| # | Stage | Node | Type | What it does | Service |
|---|---|---|---|---|---|
| 1 | Canvas Notes | **Sticky Note - Guide** | Sticky Note | Canvas documentation note explaining the Zero-Distortion Voice Clone & Lip-Sync v3 architecture. | Visual Note (No Execution) |
| 2 | Canvas Notes | **Sticky Note - Tips** | Sticky Note | Quick-tips note explaining automatic AI error detection versus manual word-by-word replacements. | Visual Note (No Execution) |
| 3 | Intake & Folder Setup | **Video Voice Fixer Form** | Form Trigger | Web Form accepting audio/video uploads or URLs, correction mode (auto/manual), diacritic edits, dialect, voice selection, and background soundtrack/auto-ducking settings. | n8n Form Trigger |
| 4 | Intake & Folder Setup | **Normalize Video & Extract Payload** | Code (JavaScript) | Normalizes all form options, generates a unique jobId, and prepares audio, soundtrack, and voice-cloning configuration parameters. | JavaScript Code Node |
| 5 | Intake & Folder Setup | **Create Voice Fixer Folder in Drive** | Google Drive | Creates a dedicated job folder in Google Drive to archive both the correction report and the final fixed media file. | Google Drive OAuth2 |
| 6 | Audio Extraction & Cloning | **FFmpeg - Extract Master Audio & Voice Reference** | HTTP Request | Extracts the master audio track and a clean speaker voice reference sample via the local FFmpeg service (Port 5688). | Local Helper -> /voice-fixer/extract-audio |
| 7 | Audio Extraction & Cloning | **Clone Speaker Voice (ElevenLabs / Acoustic DSP)** | HTTP Request | Clones the speaker's voice profile via ElevenLabs (or Acoustic DSP / saved voice) so replacement words blend seamlessly. | Local Helper -> /voice-fixer/clone-voice |
| 8 | AI Transcription & Detection | **Gemini Audio - Transcribe & Fix Pronunciation** | HTTP Request (Gemini Audio) | Sends master audio to Gemini Audio API to transcribe speech, detect pronunciation/linguistic errors, and return exact millisecond timestamps. | Gemini Audio API (Google PaLM) |
| 9 | AI Transcription & Detection | **Parse Transcript & Prepare Surgical Segments** | Code (JavaScript) | Parses Gemini's output, merges optional manual corrections, calculates exact surgical start/end windows, and generates the audit report text. | JavaScript Code Node |
| 10 | AI Transcription & Detection | **Save Correction Report to Drive** | Google Drive | Uploads the detailed correction report (original vs. corrected words with timestamps) to Google Drive. | Google Drive OAuth2 |
| 11 | Cloned Word Synthesis | **Has Corrections to Apply?** | IF Condition | Checks if any pronunciation fixes are needed: enters the TTS synthesis loop (Branch 1) or jumps directly to final muxing/soundtrack (Branch 2). | Conditional Branch (IF) |
| 12 | Cloned Word Synthesis | **Split Corrections for Synthesis** | Code (JavaScript) | Splits the list of surgical word corrections into individual synthesis jobs. | JavaScript Code Node |
| 13 | Cloned Word Synthesis | **Loop Corrections** | Split In Batches | Processes each corrected word sequentially, then routes all synthesized segments to Prepare Surgical Lip-Sync Mux Payload. | n8n Loop Controller |
| 14 | Cloned Word Synthesis | **Synthesize Corrected Word with Cloned Voice** | HTTP Request | Synthesizes only the corrected word in the cloned speaker voice matched to surrounding acoustic characteristics. | Local Helper -> /voice-fixer/synthesize-segment |
| 15 | Cloned Word Synthesis | **Record Synthesized Segment** | Code (JavaScript) | Records the generated audio segment path and timing metadata for each synthesized replacement. | JavaScript Code Node |
| 16 | Cloned Word Synthesis | **Wait Between TTS Calls** | Wait | Pauses briefly between TTS synthesis calls to prevent API throttling. | Rate-Limit Delay |
| 17 | Lip-Sync Mux & Delivery | **Prepare Surgical Lip-Sync Mux Payload** | Code (JavaScript) | Assembles all synthesized segments, lip-sync timing windows, background soundtrack/auto-ducking settings, and output format into one mux payload. | JavaScript Code Node |
| 18 | Lip-Sync Mux & Delivery | **FFmpeg - Time-Stretch Lip-Sync & Surgical Video Mux** | HTTP Request | Time-stretches every replacement word to preserve lip-sync, crossfades seamlessly into the master audio, layers optional auto-ducking music, and muxes the final file. | Local Helper -> /voice-fixer/apply-fixes-and-mux |
| 19 | Lip-Sync Mux & Delivery | **Prepare Final Fixed Video Binary & Summary** | Code (JavaScript) | Prepares the local download URL for the rendered output file and crafts the completion summary message. | JavaScript Code Node |
| 20 | Lip-Sync Mux & Delivery | **Download Final Fixed Video Binary** | HTTP Request | Downloads the finished fixed video/audio binary into n8n for Google Drive upload and direct user return. | HTTP GET -> Local Output File |
| 21 | Lip-Sync Mux & Delivery | **Upload Fixed Video to Google Drive** | Google Drive | Uploads the final fixed video/audio file to the job's Google Drive folder. | Google Drive OAuth2 |
| 22 | Lip-Sync Mux & Delivery | **Complete Form & Return Fixed File** | Form Completion | Final step: displays the completion summary screen and returns the fixed binary file directly to the user for immediate download. | n8n Form Completion (Return Binary) |

## Required credentials

| Credential / key | Used by |
|---|---|
| Google Drive OAuth2 (`googleDriveOAuth2Api`) | job folder, report and final file uploads |
| Google Gemini (PaLM) API (`googlePalmApi`) | Gemini Audio - Transcribe & Fix Pronunciation |
| ElevenLabs API key | passed to the helper service (see below) |

## Placeholders & configuration

| Placeholder | Where | Description |
|---|---|---|
| `YOUR_CREDENTIAL_ID` | every credentialed node | Re-select your own credentials after import. |
| `YOUR_ELEVENLABS_API_KEY` | Normalize Video & Extract Payload (code) | Leave as-is and configure the key in the helper service (recommended), or replace it here. |
| `YOUR_ELEVENLABS_VOICE_ID` | Video Voice Fixer Form → *voice_selection* option | Replace with the 20-character ID of a saved voice in your ElevenLabs account, or delete the option to always auto-clone. |
| `http://127.0.0.1:5688/voice-fixer/*` | 4 HTTP nodes + 2 code nodes | Helper service base URL. Contract in [docs/HELPER_SERVICE_API.md](../../docs/HELPER_SERVICE_API.md). |
| Form URL | Video Voice Fixer Form → path `video-voice-fixer-form` | `https://<your-n8n>/form/video-voice-fixer-form` |

## Import & setup

1. In n8n open **Workflows → Import from File** and select `workflow.json` from this folder.
2. Open every node that shows a credential warning and select (or create) the matching credential listed above.
3. Search the workflow for the placeholders listed above (`Ctrl+F` in the editor or in the JSON) and replace them.
4. Save, run once with **Test workflow**, then toggle **Active**.

The form uses **Respond: when last node finishes**, so keep the browser tab open – processing a few minutes of video typically takes 1–3 minutes.

## Usage

Leave *manual corrections* empty for fully automatic detection, or list fixes one per line as `wrong word -> corrected word` (diacritics supported). Choose *music only* to keep the voice untouched and just add a context-aware soundtrack.
