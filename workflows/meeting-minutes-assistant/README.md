# AI Meeting Minutes Assistant (Drive + Telegram)

Drop a meeting recording into a Google Drive folder or send it to a Telegram bot – Gemini listens to the audio natively and you get back an executive summary message plus a formatted minutes document (Word-compatible) in Telegram.

**Triggers:** Google Drive (new file) + Telegram bot · **Nodes:** 15 · **AI:** Gemini 3.8 Flash (native audio understanding)

## How it works

- **Drive channel** – polls a folder every minute; audio files (`mp3, m4a, wav, ogg, aac, opus, flac, webm, m4b`) are downloaded and a "processing" notice is sent to Telegram.
- **Telegram channel** – voice notes, audio messages and audio documents are accepted. A switch routes each message to *acknowledge & download*, *file too large* (Telegram bots can only download ≤ 20 MB – the user is told to use Drive instead) or a *help guide*.
- **Gemini** returns structured JSON: title, date, duration, attendees, executive summary, discussion topics, decisions made, pending decisions, action items (assignee + deadline) and next steps. Arabic (MSA and dialects) and mixed-language meetings are supported.
- **Build Summary & Document** renders a compact HTML Telegram message and an HTML-based `.doc` minutes file, both sent back to the user.

## Flow

<!-- MERMAID:START -->
```mermaid
flowchart LR
    n0(["Google Drive Trigger"])
    n1{"Is Drive File Audio?"}
    n2["Download from Google Drive"]
    n3["Notice: Processing Drive File"]
    n4(["Telegram Trigger"])
    n5["Filter & Extract Audio"]
    n6{"Check Audio & Size"}
    n7["Send Acknowledgment"]
    n8["Send Too Big Warning"]
    n9["Send Help Guide"]
    n10["Download Audio File"]
    n11["Gemini - Analyze Audio"]
    n12["Build Summary & Document"]
    n13["Send Telegram Summary"]
    n14["Send Meeting Document"]
    n0 --> n1
    n1 -->|true| n2
    n1 -->|true| n3
    n2 --> n11
    n4 --> n5
    n5 --> n6
    n6 -->|out 1| n7
    n6 -->|out 2| n8
    n6 -->|out 3| n9
    n7 --> n10
    n10 --> n11
    n11 --> n12
    n12 --> n13
    n12 --> n14
```
<!-- MERMAID:END -->

## Nodes

| # | Stage | Node | Type | What it does | Service |
|---|---|---|---|---|---|
| 1 | Google Drive Channel | **Google Drive Trigger** | Google Drive Trigger | Polls the configured Google Drive folder every minute and triggers the workflow automatically whenever a new file is uploaded. | Google Drive OAuth2 |
| 2 | Google Drive Channel | **Is Drive File Audio?** | IF Condition | Verifies that the newly uploaded Drive file is an audio recording (ignoring non-audio documents/images). | Conditional Filter (IF) |
| 3 | Google Drive Channel | **Notice: Processing Drive File** | Telegram | Sends an instant Telegram notification informing the team that a new meeting recording from Google Drive is being processed. | Telegram Bot API |
| 4 | Google Drive Channel | **Download from Google Drive** | Google Drive | Downloads the binary audio file from Google Drive so it can be passed directly into Gemini Audio analysis. | Google Drive OAuth2 |
| 5 | Telegram Bot Channel | **Telegram Trigger** | Telegram Trigger | Listens in real time for incoming Telegram bot messages (voice notes, audio attachments, or text commands). | Telegram Bot API |
| 6 | Telegram Bot Channel | **Filter & Extract Audio** | Code (JavaScript) | Inspects the Telegram payload to extract chatId, audio file_id, file size, and classifies the message (valid audio / oversized / help request). | JavaScript Code Node |
| 7 | Telegram Bot Channel | **Check Audio & Size** | Switch | Routes messages into 3 paths: (1) valid audio -> acknowledge & download, (2) file too large -> size warning, (3) non-audio/command -> help guide. | Multi-Branch Switch |
| 8 | Telegram Bot Channel | **Send Help Guide** | Telegram | Replies with a clear usage guide explaining how to send meeting recordings or upload large files via Google Drive. | Telegram Bot API |
| 9 | Telegram Bot Channel | **Send Too Big Warning** | Telegram | Alerts the sender when an audio attachment exceeds Telegram's Bot API download size limit and directs them to Google Drive. | Telegram Bot API |
| 10 | Telegram Bot Channel | **Send Acknowledgment** | Telegram | Sends an immediate confirmation reply letting the user know their audio was received and AI analysis has started. | Telegram Bot API |
| 11 | Telegram Bot Channel | **Download Audio File** | Telegram | Downloads the voice note or audio file from Telegram servers as binary data for Gemini processing. | Telegram Bot API |
| 12 | AI Audio Analysis | **Gemini - Analyze Audio** | Google Gemini Audio (3.8 Flash) | Analyzes the raw meeting audio natively with Gemini 3.8 Flash to extract topics, executive summary, decisions, action items, and takeaways. | Gemini 3.8 Flash Audio (PaLM API) |
| 13 | Formatting & Delivery | **Build Summary & Document** | Code (JavaScript) | Formats the AI analysis into two deliverables: a concise Telegram summary message and a complete downloadable meeting minutes file. | JavaScript Code Node |
| 14 | Formatting & Delivery | **Send Telegram Summary** | Telegram | Delivers the concise executive meeting summary as a formatted Telegram text message. | Telegram Bot API |
| 15 | Formatting & Delivery | **Send Meeting Document** | Telegram | Sends the full formatted meeting minutes document as a downloadable Telegram file attachment. | Telegram Bot API |

## Required credentials

| Credential (n8n type) | Used by |
|---|---|
| Google Drive OAuth2 (`googleDriveOAuth2Api`) | Google Drive Trigger, Download from Google Drive |
| Telegram API (`telegramApi`) | Telegram Trigger and all `Send …` / `Download Audio File` nodes |
| Google Gemini (PaLM) API (`googlePalmApi`) | Gemini - Analyze Audio |

## Placeholders & configuration

| Placeholder | Where | Description |
|---|---|---|
| `YOUR_CREDENTIAL_ID` | every credentialed node | Re-select your own credentials after import. |
| `YOUR_DRIVE_FOLDER_ID` | Google Drive Trigger → *Folder to watch* | ID of the folder that receives recordings (from the folder URL). |
| `YOUR_TELEGRAM_CHAT_ID` | Notice: Processing Drive File, Send Telegram Summary, Send Meeting Document, Filter & Extract Audio | Chat that receives results for **Drive** uploads. Telegram-originated requests are always answered in the sender's chat. Get your ID from a bot such as `@userinfobot`. |

## Import & setup

1. In n8n open **Workflows → Import from File** and select `workflow.json` from this folder.
2. Open every node that shows a credential warning and select (or create) the matching credential listed above.
3. Search the workflow for the placeholders listed above (`Ctrl+F` in the editor or in the JSON) and replace them.
4. Save, run once with **Test workflow**, then toggle **Active**.

> [!NOTE]
> The Telegram Trigger needs a public HTTPS URL. When n8n runs locally, expose it with a tunnel (e.g. Cloudflare Tunnel or ngrok) and set `WEBHOOK_URL` accordingly – see [docs/SETUP.md](../../docs/SETUP.md).

## Usage

Send `/start` (or any text) to the bot to see the help guide, then send a voice note or audio file. For long recordings, upload the file to the watched Drive folder instead.
