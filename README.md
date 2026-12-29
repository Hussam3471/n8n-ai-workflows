# n8n AI Workflows

Production-style **n8n** automations that chain Google Gemini, Nano Banana, Veo 3.1, ElevenLabs, Google Workspace and Telegram into end-to-end AI pipelines.

![n8n](https://img.shields.io/badge/n8n-workflows-EA4B71?logo=n8n&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-AI-8E75B2?logo=googlegemini&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot-26A5E4?logo=telegram&logoColor=white)
![Google Workspace](https://img.shields.io/badge/Google-Drive%20%7C%20Slides-4285F4?logo=google&logoColor=white)
![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

```mermaid
flowchart LR
    U(["Form / Telegram / Drive"]) --> N["n8n"]
    N --> G["Gemini: text, audio, image, TTS, Veo"]
    N --> E["ElevenLabs: clone and TTS"]
    N --> H["Local FFmpeg helper :5688"]
    G --> N
    E --> H
    H --> N
    N --> O(["Google Slides / Drive / Telegram / Form download"])
```

## Workflows

| Workflow | What it produces | Trigger | AI services | Nodes |
|---|---|---|---|---|
| [AI Presentation Generator](workflows/ai-presentation-generator/) | A complete Google Slides deck from a PDF: AI copy, video links, generated images | n8n Form | Gemini 3.6 Flash, Nano Banana (Gemini 3.1 Flash Image) | 26 |
| [AI Meeting Minutes Assistant](workflows/meeting-minutes-assistant/) | Executive summary + formatted minutes document from a meeting recording | Google Drive (new file) + Telegram bot | Gemini 3.8 Flash (native audio) | 15 |
| [AI Instagram Awareness Studio](workflows/instagram-awareness-studio/) | Strategy, caption, carousel images and a 32–40 s Reel with voiceover | n8n Form + Telegram bot | Gemini 3.8 Flash, Nano Banana, Gemini TTS, Veo 3.1 + FFmpeg helper | 30 |
| [AI Video Voice Fixer](workflows/video-voice-fixer/) | The same video/audio with mispronounced words re-voiced in the speaker's cloned voice, lip-sync preserved | n8n Form | Gemini 3.8 Flash (audio), ElevenLabs (Scribe, IVC, TTS) + FFmpeg helper | 22 |

Each workflow folder contains the importable `workflow.json` and a README with an auto-generated flow diagram, a node-by-node table, required credentials and the placeholders to fill in.

## Features

- **Multimodal AI end to end** – text, document, audio, image, speech and video generation in single pipelines.
- **Two-channel intake** – web forms for rich inputs, Telegram bots for on-the-go requests, Google Drive watchers for large files.
- **Robust orchestration** – sequential loops with rate-limit waits, retries with back-off, continue-on-error for best-effort steps, size guards and helpful bot replies.
- **Template-driven output** – branded Google Slides templates are cloned and filled via the Slides API (`replaceAllText`, `replaceAllShapesWithImage`).
- **Surgical media editing** – timestamped error detection, voice cloning, time-stretched lip-sync and auto-ducked soundtracks.
- **Organized archiving** – every run gets its own Google Drive folder with reports and generated assets.
- **Clean, shareable exports** – no credentials, chat IDs or instance data; CI validates structure, node references and scans for secrets.

## Tech Stack

- **Automation:** n8n (Form Trigger, Code/JavaScript, HTTP Request, Split in Batches, IF/Switch, Merge, Wait)
- **AI:** Google Gemini 3.6 / 3.8 Flash, Gemini 3.1 Flash Image (Nano Banana), Gemini 2.5 Flash TTS, Veo 3.1 Fast, ElevenLabs (Scribe, Instant Voice Cloning, TTS, Sound Generation)
- **Integrations:** Google Drive, Google Slides API, Telegram Bot API, YouTube / Pinterest search
- **Media:** FFmpeg-based local helper service (contract documented)
- **Tooling:** Python (validation & Mermaid generation), Node.js (Code-node syntax check), GitHub Actions

## Getting Started

### Prerequisites

- A running n8n instance (self-hosted via `npx n8n` / Docker, or n8n Cloud)
- Google Cloud OAuth client with Drive + Slides APIs enabled, and a Gemini API key
- A Telegram bot token (Meetings and Awareness Studio)
- ElevenLabs API key and the port-5688 helper service (Voice Fixer, Reels)

### Install & run

```bash
git clone https://github.com/Hussam3471/n8n-ai-workflows.git
cd n8n-ai-workflows
npx n8n            # or use Docker – see docs/SETUP.md
```

Then in the n8n editor: **Workflows → Import from File** → pick `workflows/<name>/workflow.json`, attach your credentials, replace the placeholders and activate. The full walkthrough is in **[docs/SETUP.md](docs/SETUP.md)**.

## Configuration

All environment-specific values were replaced with explicit placeholders:

| Placeholder | Meaning | Workflows |
|---|---|---|
| `YOUR_CREDENTIAL_ID` | Credential reference – re-select your own credential after import | all |
| `YOUR_TELEGRAM_CHAT_ID` | Default chat for results of Drive uploads / form submissions | Meetings, Awareness Studio |
| `YOUR_DRIVE_FOLDER_ID` | Google Drive folder watched for new recordings | Meetings |
| `YOUR_ELEVENLABS_API_KEY` | ElevenLabs key passed to the helper (or configure it in the helper) | Voice Fixer |
| `YOUR_ELEVENLABS_VOICE_ID` | Optional saved voice offered in the form | Voice Fixer |
| `http://127.0.0.1:5688` | Local helper service base URL (`host.docker.internal` when n8n runs in Docker) | Awareness Studio, Voice Fixer |

Recommended n8n environment variables (`WEBHOOK_URL`, `N8N_DEFAULT_BINARY_DATA_MODE`, `N8N_PAYLOAD_SIZE_MAX`) are explained in [docs/SETUP.md](docs/SETUP.md). The helper service API is specified in [docs/HELPER_SERVICE_API.md](docs/HELPER_SERVICE_API.md).

## Project Structure

```text
n8n-ai-workflows/
├── workflows/
│   ├── ai-presentation-generator/    # workflow.json + README.md
│   ├── meeting-minutes-assistant/
│   ├── instagram-awareness-studio/
│   └── video-voice-fixer/
├── docs/
│   ├── SETUP.md                      # install, credentials, import, health checks
│   └── HELPER_SERVICE_API.md         # contract for the FFmpeg/voice helper on :5688
├── tools/
│   ├── gen_mermaid.py                # builds README diagrams from workflow connections
│   ├── validate_workflows.py         # structure, references, placeholder & secret checks
│   └── check_code_nodes.js           # syntax check for n8n Code nodes
└── .github/workflows/ci.yml
```

## Roadmap

- Open-source reference implementation of the port-5688 FFmpeg / voice helper (Docker image)
- English prompt variants alongside the current Arabic-first prompts
- Configurable placeholder schema for the presentation generator (template mapping as JSON)
- Optional publishing step to the Instagram Graph API

## License

Released under the [MIT License](LICENSE).

## Author

Hussam Orabi — [GitHub](https://github.com/Hussam3471) · [LinkedIn](https://www.linkedin.com/in/hussam-orabi-947a31197/)
