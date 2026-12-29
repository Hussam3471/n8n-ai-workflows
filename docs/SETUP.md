# Setup Guide

This guide takes you from zero to running all four workflows on your own n8n instance.

## 1. Prerequisites

| Requirement | Needed for | Notes |
|---|---|---|
| **n8n** (recent 1.x release) | all | Must include the *Google Gemini* node (`@n8n/n8n-nodes-langchain.googleGemini`) with image, video and audio resources. Self-hosted or n8n Cloud. |
| **Google Cloud project** | all | Enable the **Google Drive API** and **Google Slides API**, create an OAuth client (Web application). |
| **Gemini API key** | all | From [Google AI Studio](https://aistudio.google.com/). Veo 3.1 and TTS preview models need a paid-tier key. |
| **Telegram bot** | Meetings, Awareness Studio | Create with [@BotFather](https://t.me/BotFather). |
| **Public HTTPS URL** | Telegram triggers, sharing forms | Use a reverse proxy, Cloudflare Tunnel or ngrok when n8n runs locally. |
| **Helper service on :5688** | Awareness Reels, Voice Fixer | Not included – see [HELPER_SERVICE_API.md](HELPER_SERVICE_API.md). |
| **ElevenLabs account** | Voice Fixer | Voice cloning, TTS, Scribe timestamps, optional music. |

## 2. Run n8n

**npx (quick start)**

```bash
npx n8n
```

**Docker**

```bash
docker volume create n8n_data
docker run -it --rm --name n8n -p 5678:5678 \
  -e GENERIC_TIMEZONE="UTC" \
  -e WEBHOOK_URL="https://your-public-url.example.com/" \
  -e N8N_DEFAULT_BINARY_DATA_MODE=filesystem \
  -v n8n_data:/home/node/.n8n \
  docker.n8n.io/n8nio/n8n
```

Recommended environment variables:

| Variable | Why |
|---|---|
| `WEBHOOK_URL` | Public base URL – required for Telegram webhooks and shareable form links. |
| `N8N_DEFAULT_BINARY_DATA_MODE=filesystem` | Keeps large uploads out of memory; the Voice Fixer then passes a file reference (`n8nBinaryId`) to the helper instead of base64. |
| `N8N_PAYLOAD_SIZE_MAX` | Raise (MB) if users upload long videos through the form. |
| `GENERIC_TIMEZONE` | Correct timestamps in folder and file names. |

> [!TIP]
> Local tunnel for testing Telegram: `cloudflared tunnel --url http://localhost:5678`, then restart n8n with `WEBHOOK_URL` set to the printed `https://…trycloudflare.com/` address.

## 3. Create credentials in n8n

Open **Credentials → Add credential**:

1. **Google Drive OAuth2 API** and **Google Slides OAuth2 API** – paste the OAuth client ID/secret; add the redirect URL shown by n8n to the OAuth client in Google Cloud; click *Sign in with Google*.
2. **Google Gemini (PaLM) API** – paste the Gemini API key (host `https://generativelanguage.googleapis.com`).
3. **Telegram API** – paste the bot token from BotFather.

## 4. Import the workflows

For each folder in [`workflows/`](../workflows):

1. **Workflows → Import from File** → choose `workflow.json`.
2. Open nodes flagged with a credential warning and select your credentials (all exported credential ids are `YOUR_CREDENTIAL_ID`).
3. Replace the placeholders listed in that workflow's README (`YOUR_TELEGRAM_CHAT_ID`, `YOUR_DRIVE_FOLDER_ID`, `YOUR_ELEVENLABS_API_KEY`, `YOUR_ELEVENLABS_VOICE_ID`).
4. Save and click **Active**.

| Workflow | How to start it |
|---|---|
| AI Presentation Generator | `https://<n8n>/form/ai-presentation-form` |
| AI Meeting Minutes Assistant | Upload audio to the watched Drive folder or message the bot |
| AI Instagram Awareness Studio | `https://<n8n>/form/awareness-posts-form` or message the bot |
| AI Video Voice Fixer | `https://<n8n>/form/video-voice-fixer-form` |

> [!NOTE]
> A Telegram bot can only have **one** webhook. If you activate both Telegram-based workflows, give each its own bot (and credential).

## 5. Health checks

```bash
# n8n is up
curl -I http://localhost:5678/healthz
# helper service answers (any HTTP status means it is listening)
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:5688/
```

## 6. Validate changes

If you edit a workflow and re-export it, run the repository checks before committing:

```bash
python tools/validate_workflows.py   # structure, node references, leftover secrets
node tools/check_code_nodes.js       # JavaScript syntax of Code nodes
python tools/gen_mermaid.py --update # refresh the diagrams in the READMEs
```

When exporting from n8n, remove `pinData`, instance ids and real credential ids – the validator fails if they are present.
