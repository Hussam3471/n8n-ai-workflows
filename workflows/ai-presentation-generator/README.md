# AI Presentation Generator (PDF → Google Slides)

Turn any PDF into a complete, media-rich Google Slides deck: Gemini writes the slide copy, the workflow finds matching YouTube / Pinterest videos, Nano Banana generates an image for every image slot, and everything is injected into a fresh copy of your branded template.

**Trigger:** n8n Form · **Nodes:** 26 · **AI:** Gemini 3.6 Flash (text), Gemini 3.1 Flash Image "Nano Banana" (images)

## How it works

1. A web form collects the Google Slides **template ID**, audience, subject, title, objectives, notes and a **source PDF**.
2. The PDF text is extracted and the template is **copied** in Google Drive (the original is never modified).
3. **Gemini** writes structured JSON content for every `{{placeholder}}` tag in the template.
4. Two pipelines run in parallel:
   - **Video discovery** – Gemini proposes primary + fallback search queries; the workflow searches YouTube / Pinterest, validates results (real videos, duration limits) and keeps the best link per slot.
   - **Image generation** – Gemini writes photorealistic prompts; Nano Banana renders each image, which is uploaded to a temporary public host to obtain a direct URL (required by the Slides API).
5. Both pipelines are merged, text and video placeholders are replaced with `replaceAllText`, and images are inserted with `replaceAllShapesWithImage` via the Slides `batchUpdate` API.

## Flow

<!-- MERMAID:START -->
```mermaid
flowchart LR
    n0(["Presentation Request Form"])
    n1["Extract From File"]
    n2["Copy Template"]
    n3["Gemini - Generate Content"]
    n4["Gemini - Video Links"]
    n5["Split Video Queries"]
    n6["YouTube Search"]
    n7["Collect Video Links"]
    n8["Build Replacements"]
    n9["Fill Presentation"]
    n10["Wait"]
    n11[["Loop Video Queries"]]
    n12["Gemini - Image Prompts"]
    n13["Split Image Prompts"]
    n14[["Loop Image Generation"]]
    n15["Gemini - Generate Realistic Image"]
    n16["Store Image URL"]
    n17["Wait 5s"]
    n18["Collect Image URLs"]
    n19["Merge Pipelines"]
    n20["Build Image Requests"]
    n21["Insert Images"]
    n22{"Skip If No Images"}
    n23{"Video Platform?"}
    n24["Pinterest Video Search"]
    n25["Get Direct Image Link"]
    n0 --> n1
    n1 --> n2
    n2 --> n3
    n3 --> n4
    n3 --> n12
    n4 --> n5
    n7 --> n19
    n8 --> n9
    n5 --> n11
    n11 -->|done| n7
    n11 -->|loop| n23
    n6 --> n10
    n10 --> n11
    n12 --> n13
    n13 --> n14
    n14 -->|done| n18
    n14 -->|loop| n15
    n16 --> n17
    n17 --> n14
    n18 --> n19
    n19 --> n8
    n9 --> n20
    n20 --> n22
    n22 -->|true| n21
    n23 -->|true| n24
    n23 -->|false| n6
    n24 --> n10
    n15 --> n25
    n25 --> n16
```
<!-- MERMAID:END -->

## Nodes

| # | Stage | Node | Type | What it does | Service |
|---|---|---|---|---|---|
| 1 | Trigger & Input | **Presentation Request Form** | Form Trigger | Workflow entry point: serves a web form collecting the Google Slides Template ID, Audience, Subject, Title, Objectives, Notes, and Source PDF. | n8n Form Trigger (No Auth) |
| 2 | Trigger & Input | **Extract From File** | Extract PDF | Extracts full plain text from the uploaded reference PDF so Gemini can ground the presentation in the exact source material. | n8n Built-in PDF Extractor |
| 3 | Trigger & Input | **Copy Template** | Google Drive | Creates a fresh copy of the master Google Slides template in Google Drive so the original template stays untouched. | Google Drive OAuth2 |
| 4 | AI Content Authoring | **Gemini - Generate Content** | Google Gemini (3.6 Flash) | Core content author: analyzes the extracted PDF and form metadata to write all structured slide texts, headings, activities, and questions. | Gemini 3.6 Flash (Google PaLM API) |
| 5 | Video Discovery Pipeline | **Gemini - Video Links** | Google Gemini (3.6 Flash) | Generates primary and fallback search queries tailored to find relevant relevant videos on YouTube and Pinterest for each section. | Gemini 3.6 Flash (Google PaLM API) |
| 6 | Video Discovery Pipeline | **Split Video Queries** | Code (JavaScript) | Splits the two-tier video search queries (Tier 1 primary + Tier 2 fallback) into individual items for sequential search processing. | JavaScript Code Node |
| 7 | Video Discovery Pipeline | **Loop Video Queries** | Split In Batches | Iterates through each video query one by one; sends active items to platform routing (Branch 2) and outputs all results when finished (Branch 1). | n8n Loop Controller |
| 8 | Video Discovery Pipeline | **Video Platform?** | IF Condition | Routes each query based on its target platform: sends Pinterest queries to Pinterest Video Search and all others to YouTube Search. | Conditional Router (IF) |
| 9 | Video Discovery Pipeline | **YouTube Search** | HTTP Request | Queries YouTube search results with the encoded search query to retrieve candidate video URLs. | HTTP GET -> youtube.com/results |
| 10 | Video Discovery Pipeline | **Pinterest Video Search** | HTTP Request | Queries Pinterest's video search endpoint to discover short clips matching the topic. | HTTP GET -> pinterest.com |
| 11 | Video Discovery Pipeline | **Wait** | Wait | Adds a brief delay between video search requests to prevent rate limiting before looping to the next query. | Rate-Limit Delay |
| 12 | Video Discovery Pipeline | **Collect Video Links** | Code (JavaScript) | Validates returned search results, selects the best verified YouTube/Pinterest video URL per placeholder key (Tier 1 or fallback Tier 2), and aggregates them. | JavaScript Code Node |
| 13 | AI Image Pipeline | **Gemini - Image Prompts** | Google Gemini (3.6 Flash) | Translates the generated presentation content into detailed visual prompts optimized for realistic illustrations per slide. | Gemini 3.6 Flash (Google PaLM API) |
| 14 | AI Image Pipeline | **Split Image Prompts** | Code (JavaScript) | Splits the list of image prompts into individual items (placeholder key + prompt) to feed into the image generation loop. | JavaScript Code Node |
| 15 | AI Image Pipeline | **Loop Image Generation** | Split In Batches | Processes one image prompt per iteration to stay within API limits, then hands all results to Collect Image URLs once done. | n8n Loop Controller |
| 16 | AI Image Pipeline | **Gemini - Generate Realistic Image** | Gemini Image (Nano Banana) | Generates a high-resolution realistic illustration using Gemini 3.1 Flash Image Preview (Nano Banana). | Gemini 3.1 Flash Image (PaLM API) |
| 17 | AI Image Pipeline | **Get Direct Image Link** | HTTP Request | Uploads the generated image binary to uguu.se to obtain a temporary direct HTTPS image URL required by Google Slides API. | HTTP POST -> uguu.se/upload |
| 18 | AI Image Pipeline | **Store Image URL** | Code (JavaScript) | Extracts the clean direct image URL, pairs it with its slide placeholder code, and strips heavy binary buffers from memory. | JavaScript Code Node |
| 19 | AI Image Pipeline | **Wait 5s** | Wait | Pauses 5 seconds between image generations to respect Gemini Image API rate limits. | 5-Second Rate-Limit Delay |
| 20 | AI Image Pipeline | **Collect Image URLs** | Code (JavaScript) | Aggregates all generated image URLs and their placeholder keys from the completed loop into a single payload. | JavaScript Code Node |
| 21 | Merge & Slide Assembly | **Merge Pipelines** | Merge | Synchronizes and merges the outputs of both the Video Discovery pipeline and the AI Image pipeline into one combined stream. | n8n Merge Node |
| 22 | Merge & Slide Assembly | **Build Replacements** | Code (JavaScript) | Builds the complete key-value replacement map matching every {{placeholder}} tag in the template to its generated text or video link. | JavaScript Code Node |
| 23 | Merge & Slide Assembly | **Fill Presentation** | Google Slides | Replaces all text and video link placeholders inside the cloned Google Slides presentation automatically. | Google Slides OAuth2 |
| 24 | Merge & Slide Assembly | **Build Image Requests** | Code (JavaScript) | Constructs Google Slides batchUpdate requests (replaceAllShapesWithImage) to swap every image placeholder shape with its generated visual. | JavaScript Code Node |
| 25 | Merge & Slide Assembly | **Skip If No Images** | IF Condition | Checks whether any image replacement requests exist; proceeds to Insert Images if present, or exits cleanly if none. | Conditional Guard (IF) |
| 26 | Merge & Slide Assembly | **Insert Images** | HTTP Request (Slides batchUpdate) | Final step: calls Google Slides API batchUpdate to embed every generated image into its designated shape across the presentation. | Google Slides API (OAuth2) |

## Required credentials

| Credential (n8n type) | Used by |
|---|---|
| Google Drive OAuth2 (`googleDriveOAuth2Api`) | Copy Template |
| Google Slides OAuth2 (`googleSlidesOAuth2Api`) | Fill Presentation, Insert Images |
| Google Gemini (PaLM) API (`googlePalmApi`) | all `Gemini - …` nodes |

All credential references in the export use the placeholder id `YOUR_CREDENTIAL_ID`; n8n asks you to pick a real credential on import.

## Placeholders & configuration

| Item | Where | Notes |
|---|---|---|
| `YOUR_CREDENTIAL_ID` | every credentialed node | Re-select your own credentials after import. |
| Template ID | entered in the form at runtime | Any Slides deck whose text boxes contain the placeholder tags used by **Build Replacements** / **Split Image Prompts** (e.g. `Main-Title`, `Image-Mind-map`). |
| Form URL | `Presentation Request Form` → webhook path `ai-presentation-form` | Production URL: `https://<your-n8n>/form/ai-presentation-form`. |
| Image host | `Get Direct Image Link` → `https://uguu.se/upload` | Public, temporary file host. Swap for your own bucket/CDN if images must stay private. |

## Import & setup

1. In n8n open **Workflows → Import from File** and select `workflow.json` from this folder.
2. Open every node that shows a credential warning and select (or create) the matching credential listed above.
3. Search the workflow for the placeholders listed above (`Ctrl+F` in the editor or in the JSON) and replace them.
4. Save, run once with **Test workflow**, then toggle **Active**.

## Usage

Open the form URL, paste the template's presentation ID (from `docs.google.com/presentation/d/<ID>/edit`), fill in the fields, attach the PDF and submit. The finished deck appears in your Google Drive named `<title> - <timestamp>`.

## Notes

- The bundled prompts produce **Arabic** slide content and map to a specific placeholder schema (`CODE_MAP` / `VIDEO_MAP` in **Build Replacements**). To reuse the workflow with another template, edit those maps and the prompts – the rest of the pipeline is template-agnostic.
- YouTube / Pinterest are queried through their public web endpoints (no API key). These endpoints can change; the search nodes are set to *continue on error* so a failed search only leaves a slot empty.
- Loops include short waits to respect Gemini image-generation rate limits.
