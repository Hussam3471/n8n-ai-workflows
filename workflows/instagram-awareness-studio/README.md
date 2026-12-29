# AI Instagram Awareness Studio (Posts + Reels)

A one-person content studio: give it a topic and it produces a full Instagram awareness campaign – marketing strategy, caption and hashtags, photorealistic carousel slides, and a 32–40 s vertical Reel with an AI voiceover – archived in Google Drive and delivered to Telegram.

**Triggers:** n8n Form + Telegram bot · **Nodes:** 30 · **AI:** Gemini 3.8 Flash (strategy), Gemini 3.1 Flash Image "Nano Banana" (slides), Gemini 2.5 Flash TTS (voiceover), Veo 3.1 Fast (video scenes) · **Helper:** FFmpeg stitcher on port 5688

## How it works

1. **Input** – the form (topic, niche/audience, content type, slide count, Reel length, marketing style) or a Telegram message (`topic | niche | all/images/reels | 32/40`) is normalised into one campaign object.
2. **Strategy** – a dated campaign folder is created in Drive; Gemini acts as creative director and returns hooks, caption, hashtags, slide prompts, the voiceover script and 8-second scene prompts. The strategy document is saved to Drive and sent to Telegram.
3. **Carousel** (optional) – each slide prompt is rendered with Nano Banana, uploaded to Drive and previewed in Telegram.
4. **Reel** (optional) – Gemini TTS synthesises the voiceover, Veo 3.1 renders 4–5 vertical 8 s scenes (prompts are sanitised to avoid safety-filter rejections), and the local **FFmpeg stitcher** concatenates the scenes and lays the voiceover on top. The final MP4 is uploaded to Drive and sent to Telegram.

## Flow

<!-- MERMAID:START -->
```mermaid
flowchart LR
    n0(["Awareness Campaign Form"])
    n1(["Telegram Trigger"])
    n2["Parse Telegram Message"]
    n3{"Is Help Command?"}
    n4["Send Telegram Help Guide"]
    n5["Send Telegram Ack"]
    n6["Normalize Campaign Input"]
    n7["Create Campaign Folder in Drive"]
    n8["Gemini - Marketing & Creative Strategy"]
    n9["Parse Strategy & Prepare Plan"]
    n10["Save Strategy & Caption to Drive"]
    n11["Send Strategy & Caption to Telegram"]
    n12{"Should Generate Images?"}
    n13["Split Image Prompts"]
    n14[["Loop Image Generation"]]
    n15["Gemini - Generate Realistic Image"]
    n16["Upload Image to Google Drive"]
    n17["Send Image to Telegram"]
    n18["Wait Between Images"]
    n19{"Should Generate Reels?"}
    n20["Generate Arabic Voiceover (Gemini TTS)"]
    n21["Split Reel Scenes (32-40s)"]
    n22[["Loop Video Scenes"]]
    n23["Veo 3.1 - Generate 8s Realistic Scene"]
    n24["Record Scene URL"]
    n25["Wait Between Scenes"]
    n26["Prepare Reel Stitch Payload"]
    n27["FFmpeg - Stitch 32-40s Reel + Voiceover"]
    n28["Upload Final Reel to Google Drive"]
    n29["Send Final Reel to Telegram"]
    n0 --> n6
    n1 --> n2
    n2 --> n3
    n3 -->|true| n4
    n3 -->|false| n5
    n5 --> n6
    n6 --> n7
    n7 --> n8
    n8 --> n9
    n9 --> n10
    n9 --> n11
    n9 --> n12
    n9 --> n19
    n12 -->|true| n13
    n13 --> n14
    n14 -->|loop| n15
    n15 --> n16
    n15 --> n17
    n17 --> n18
    n18 --> n14
    n19 -->|true| n20
    n20 --> n21
    n21 --> n22
    n22 -->|done| n26
    n22 -->|loop| n23
    n23 --> n24
    n24 --> n25
    n25 --> n22
    n26 --> n27
    n27 --> n28
    n27 --> n29
```
<!-- MERMAID:END -->

## Nodes

| # | Stage | Node | Type | What it does | Service |
|---|---|---|---|---|---|
| 1 | Triggers & Normalization | **Awareness Campaign Form** | Form Trigger | Web Form entry point collecting awareness topic, target niche, content type (Images/Reels/Both), slide count, Reel duration, and marketing style. | n8n Form Trigger |
| 2 | Triggers & Normalization | **Telegram Trigger** | Telegram Trigger | Second entry point allowing users to trigger a full awareness campaign directly by messaging the Telegram bot. | Telegram Bot API |
| 3 | Triggers & Normalization | **Parse Telegram Message** | Code (JavaScript) | Parses incoming Telegram text into campaign parameters and detects whether the user sent a help/start command. | JavaScript Code Node |
| 4 | Triggers & Normalization | **Is Help Command?** | IF Condition | Routes help commands to Send Telegram Help Guide and real campaign requests to Send Telegram Ack. | Conditional Router (IF) |
| 5 | Triggers & Normalization | **Send Telegram Help Guide** | Telegram | Replies with usage examples showing how to request awareness posts and Reels via Telegram. | Telegram Bot API |
| 6 | Triggers & Normalization | **Send Telegram Ack** | Telegram | Sends an instant acknowledgment confirming campaign generation has started. | Telegram Bot API |
| 7 | Triggers & Normalization | **Normalize Campaign Input** | Code (JavaScript) | Standardizes inputs from either Web Form or Telegram into one unified campaign object with a clean folder name. | JavaScript Code Node |
| 8 | Strategy & Folder Setup | **Create Campaign Folder in Drive** | Google Drive | Creates a dedicated dated folder in Google Drive to store the campaign's strategy document, images, and final Reel. | Google Drive OAuth2 |
| 9 | Strategy & Folder Setup | **Gemini - Marketing & Creative Strategy** | Google Gemini (3.8 Flash) | Acts as Creative Director: authors hooks, Instagram caption, hashtags, visual slide prompts, voiceover script, and 8s Reel scene prompts. | Gemini 3.8 Flash (Google PaLM API) |
| 10 | Strategy & Folder Setup | **Parse Strategy & Prepare Plan** | Code (JavaScript) | Parses Gemini's structured strategy output and fans it out to Drive archiving, Telegram preview, Image generation, and Reels production. | JavaScript Code Node |
| 11 | Strategy & Folder Setup | **Save Strategy & Caption to Drive** | Google Drive | Saves the formatted strategy, Instagram caption, hashtags, and script file inside the Google Drive campaign folder. | Google Drive OAuth2 |
| 12 | Strategy & Folder Setup | **Send Strategy & Caption to Telegram** | Telegram | Sends the ready-to-publish Instagram caption, hashtags, and strategy summary directly to Telegram. | Telegram Bot API |
| 13 | Carousel Image Pipeline | **Should Generate Images?** | IF Condition | Checks whether the campaign request includes carousel slide images. | Conditional Gate (IF) |
| 14 | Carousel Image Pipeline | **Split Image Prompts** | Code (JavaScript) | Splits the slide visual prompts into individual items for sequential image generation. | JavaScript Code Node |
| 15 | Carousel Image Pipeline | **Loop Image Generation** | Split In Batches | Iterates one slide prompt at a time through image generation and delivery. | n8n Loop Controller |
| 16 | Carousel Image Pipeline | **Gemini - Generate Realistic Image** | Gemini Image (Nano Banana) | Generates each high-resolution awareness slide visual using Gemini 3.1 Flash Image Preview (Nano Banana). | Gemini 3.1 Flash Image (PaLM API) |
| 17 | Carousel Image Pipeline | **Upload Image to Google Drive** | Google Drive | Uploads each generated carousel slide image directly into the Google Drive campaign folder. | Google Drive OAuth2 |
| 18 | Carousel Image Pipeline | **Send Image to Telegram** | Telegram | Sends each generated slide image directly to Telegram for instant review. | Telegram Bot API |
| 19 | Carousel Image Pipeline | **Wait Between Images** | Wait | Adds a brief rate-limit pause between slide generations before looping to the next image. | Rate-Limit Delay |
| 20 | Reels Video Pipeline | **Should Generate Reels?** | IF Condition | Checks whether the campaign request includes a 32-40s Instagram Reel video. | Conditional Gate (IF) |
| 21 | Reels Video Pipeline | **Generate Arabic Voiceover (Gemini TTS)** | HTTP Request (Gemini TTS) | Calls Gemini 2.5 Flash Preview TTS to synthesize a natural Arabic voiceover narration for the Reel. | Gemini TTS API (Google PaLM) |
| 22 | Reels Video Pipeline | **Split Reel Scenes (32-40s)** | Code (JavaScript) | Splits the Reel storyboard into sequential 8-second scene prompts (totalling 32-40s) for Veo 3.1 generation. | JavaScript Code Node |
| 23 | Reels Video Pipeline | **Loop Video Scenes** | Split In Batches | Iterates through each 8-second scene sequentially, then passes all completed clips to Prepare Reel Stitch Payload. | n8n Loop Controller |
| 24 | Reels Video Pipeline | **Veo 3.1 - Generate 8s Realistic Scene** | Google Veo 3.1 | Generates a realistic 8-second video clip for each storyboard scene using Google Veo 3.1 Fast. | Veo 3.1 Fast (Google PaLM API) |
| 25 | Reels Video Pipeline | **Record Scene URL** | Code (JavaScript) | Records each generated scene clip reference with its sequence index for final video assembly. | JavaScript Code Node |
| 26 | Reels Video Pipeline | **Wait Between Scenes** | Wait | Pauses briefly between Veo 3.1 generation calls to respect API quotas. | Rate-Limit Delay |
| 27 | FFmpeg Assembly & Delivery | **Prepare Reel Stitch Payload** | Code (JavaScript) | Combines all generated video clips and the Arabic TTS voiceover into a single stitch payload for the local FFmpeg server. | JavaScript Code Node |
| 28 | FFmpeg Assembly & Delivery | **FFmpeg - Stitch 32-40s Reel + Voiceover** | HTTP Request | Calls the local FFmpeg reel-stitcher helper (http://127.0.0.1:5688/stitch-reel) to concatenate scenes and mix the Arabic voiceover into the final MP4. | Local FFmpeg Helper (Port 5688) |
| 29 | FFmpeg Assembly & Delivery | **Upload Final Reel to Google Drive** | Google Drive | Uploads the finished 32-40s MP4 Reel directly into the Google Drive campaign folder. | Google Drive OAuth2 |
| 30 | FFmpeg Assembly & Delivery | **Send Final Reel to Telegram** | Telegram | Delivers the finished MP4 Reel directly to Telegram for immediate preview and publishing. | Telegram Bot API |

## Required credentials

| Credential (n8n type) | Used by |
|---|---|
| Google Drive OAuth2 (`googleDriveOAuth2Api`) | folder creation and all uploads |
| Telegram API (`telegramApi`) | Telegram Trigger and all `Send …` nodes |
| Google Gemini (PaLM) API (`googlePalmApi`) | Gemini strategy, Nano Banana, Veo 3.1 and the TTS HTTP request |

## Placeholders & configuration

| Placeholder | Where | Description |
|---|---|---|
| `YOUR_CREDENTIAL_ID` | every credentialed node | Re-select your own credentials after import. |
| `YOUR_TELEGRAM_CHAT_ID` | Normalize Campaign Input, Parse Telegram Message (code) | Chat that receives campaigns submitted through the **web form**. Telegram requests reply to the sender automatically. |
| `http://127.0.0.1:5688/stitch-reel` | FFmpeg - Stitch 32-40s Reel + Voiceover | URL of the helper service. See [docs/HELPER_SERVICE_API.md](../../docs/HELPER_SERVICE_API.md). |
| Form URL | Awareness Campaign Form → path `awareness-posts-form` | `https://<your-n8n>/form/awareness-posts-form` |
| Drive parent folder | Create Campaign Folder in Drive | Defaults to *My Drive* root; change it to keep campaigns in a dedicated folder. |

## Import & setup

1. In n8n open **Workflows → Import from File** and select `workflow.json` from this folder.
2. Open every node that shows a credential warning and select (or create) the matching credential listed above.
3. Search the workflow for the placeholders listed above (`Ctrl+F` in the editor or in the JSON) and replace them.
4. Save, run once with **Test workflow**, then toggle **Active**.

Veo 3.1 and Gemini TTS are preview models that require a Gemini API key with access to them (paid tier). Without the helper service the images/caption part still works; only the Reel step fails.

## Usage

Open the form URL or message the bot, e.g. `The impact of screen time before bed | Health awareness - parents | all | 40`.
