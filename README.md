# SAHAYAK — Voice-first Everyday Guide

**Hackathon Round 2 | Track: Everyday Access**  
**Tagline:** Ask out loud. Understand in your language.

SAHAYAK is a working prototype that helps older adults, people who prefer spoken interaction, and caregivers find practical instructions inside appliance manuals and everyday guides. Users can select or upload a document, ask a question by voice or text, and read or hear an answer based on relevant passages from that document.

## What the prototype does

- Opens directly to the application. **No login, registration, account or password is required.**
- Includes a sample Home Appliance Quick Guide so the first run is usable immediately.
- Accepts PDF, DOCX and TXT files. Legacy `.doc` files need LibreOffice or antiword installed; the lightweight Docker image does not bundle those converters.
- Extracts document text and retrieves relevant passages using scikit-learn TF-IDF word and character features.
- Offers answer-language choices: English, Hindi, Telugu, Tamil, Kannada and Malayalam.
- Uses server-side multilingual text-to-speech for spoken answers, so Telugu and other supported output voices do not depend on Windows-installed voices. Voice generation requires internet access from the Docker container; no API key is required. Voice input remains browser-based or can use the local transcription fallback where configured.
- Uses fast, local TF-IDF retrieval and extractive answer formatting; it does not call Ollama or a paid LLM.
- For non-English answers, it can use a public no-key translation endpoint. Internet access is needed for translation; if unavailable, SAHAYAK clearly reports the limitation and preserves the English source instruction.
- Stores the shared guest workspace, manuals and conversation history locally.

## Run with Docker (recommended)

**Prerequisite:** Docker Desktop or Docker Engine with Docker Compose. The supplied Compose configuration uses a Python container and SQLite; no separate SQL Server, PostgreSQL or SQLite installation is required.

From the project root, run: 

```bash
docker compose up --build
```

Open **http://localhost:8000**. The root URL serves the SAHAYAK application itself.

For later launches, use:

```bash
docker compose up
```

Stop the running application with `Ctrl+C`, then optionally run `docker compose down`. Named Docker volumes preserve the SQLite database, uploaded files and voice recordings. To erase all stored app data and start fresh, run `docker compose down -v` (this permanently deletes those volumes).

The application is configured to listen on `0.0.0.0:8000` inside the container and Compose publishes port `8000` on the host. In your browser use `localhost:8000`, not `0.0.0.0:8000`.

## Answer generation and language support

The prototype does not use Ollama, an LLM API, or any secret key. It retrieves relevant passages with TF-IDF word/character similarity and builds a short extractive answer from sentences in the selected manual. This is intentionally grounded and fast, but it is not free-form generative AI.

For Hindi, Telugu, Tamil, Kannada and Malayalam, the short retrieved answer is translated through a public no-key web translation endpoint. Internet access is required for this step; if translation is unavailable, the app displays a clear notice and the English source passage rather than pretending it translated the answer. Review technical and safety instructions against the original manual.

## Run locally on Windows (without Docker)

Install Python 3.11 or newer. Open **Command Prompt** in the extracted project folder and run:

```cmd
SETUP_SAHAYAK.bat
RUN_SAHAYAK.bat
```

The launcher opens `http://127.0.0.1:8000`. The local SQLite file is created under `data\sahayak.db`.

## Voice support: honest limitations

Voice input uses the browser Web Speech API when supported. Browser, operating-system, microphone permission and regional-language availability vary. Voice output is generated on the backend with the `edge-tts` package using regional voices for English, Hindi, Telugu, Tamil, Kannada and Malayalam. It does not use Windows-installed voices or the browser speechSynthesis API. This free, no-key service needs an internet connection from the backend container and may be unavailable if the upstream service is blocked. The Docker image intentionally keeps the optional Faster-Whisper speech-recognition package out to avoid heavy and inconsistent cross-architecture builds. Microphone access is normally permitted on `localhost` or HTTPS.

Wispr Flow may be used as desktop dictation into the question field during a demo. This repository does **not** claim a direct Wispr Flow API integration.

## Three-minute demo outline

1. Open `http://localhost:8000`; show that the app opens directly without an account.
2. Select the included Home Appliance Quick Guide.
3. Ask a question such as “How do I pause the washing machine?” by typing or supported browser speech.
4. Show the retrieved answer/source context and read-aloud control.
5. Switch the answer language and explain that speech-language availability depends on the browser/OS.
6. Upload a PDF, DOCX or TXT guide and ask a question grounded in it.
7. Explain that answers are produced through manual-grounded TF-IDF retrieval and extractive formatting, with optional no-key online translation for regional languages.

See [`docs/DEMO_VIDEO_SCRIPT.md`](docs/DEMO_VIDEO_SCRIPT.md) for a timed script.

## Architecture

- **Frontend:** HTML, CSS and vanilla JavaScript.
- **API:** FastAPI + Uvicorn.
- **Storage:** SQLite through SQLAlchemy; initialized automatically at startup.
- **Document extraction:** PyMuPDF for PDF, python-docx for DOCX, standard text decoding for TXT. Legacy DOC conversion requires an external converter.
- **Retrieval:** TF-IDF word/character vectors and cosine similarity.
- **Answer generation:** local extractive sentence selection from retrieved manual passages; no LLM.
- **Translation:** public no-key translation endpoint for regional languages; internet-dependent.
- **Text-to-speech:** server-side `edge-tts` with regional neural voices; no Windows voice installation or API key required, but internet access is required.
- **Packaging:** Dockerfile + Docker Compose; persistent named volumes.

## Environment configuration

The app starts without a `.env` file. `.env.example` documents optional settings. Copy it to `.env` only if you want to override defaults. Never commit real credentials or API keys.

## Project structure

```text
backend/app/main.py
backend/app/services/       # RAG, document extraction, translation, optional STT
frontend/                   # index.html, app.js, style.css
data/manuals/               # included demonstration manual
docs/                      # pitch deck and demo video script
scripts/smoke_test.py       # post-start HTTP checks
Dockerfile
docker-compose.yml
.env.example
README.md
```

## Verify the running app

After starting the application, open a second terminal in the project folder and run:

```bash
python scripts/smoke_test.py
```

This checks the main UI, frontend assets, health endpoint and manuals API. It does not replace manual testing of microphone permissions, server-generated audio playback, document uploads or language translation.

## Privacy, safety and prototype scope

This prototype uses a shared local guest workspace: anyone with access to the running instance can see its manuals and conversation history. Do not upload sensitive or private documents, and do not expose the app publicly without adding appropriate access controls. SAHAYAK is not an emergency, medical, legal or professional advice service. Users should follow the original manufacturer instructions and seek qualified help for hazardous tasks.

## Hackathon submission checklist

- [ ] Push this project to a **public** GitHub repository.
- [ ] Test `docker compose up --build` from a clean clone on another computer.
- [ ] Confirm the exposed port opens the SAHAYAK UI at `http://localhost:8000`.
- [ ] Record a public or unlisted YouTube demo of 3 minutes or less.
- [ ] Submit the PDF pitch deck.
- [ ] Confirm the final GitHub repository contains the exact code shown in the demo.

A local Docker build and a clean-clone test should be completed by the project owner before submission; the repository's smoke test is not proof of a successful Docker build on every machine.
