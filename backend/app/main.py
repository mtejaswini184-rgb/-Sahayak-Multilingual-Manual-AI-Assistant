from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import uuid
import shutil
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from .services.documents import extract_document, SUPPORTED_EXTENSIONS
from .services.rag import answer_question, index_manual
from .services.translation import TranslationError
from .services.stt import transcribe_audio
from .services.tts import synthesize_speech, TTS_LANGUAGES
from sqlalchemy import create_engine, text as sql_text


# ============================================================
# PATHS
# ============================================================

BASE = Path(__file__).resolve().parents[2]

DATA = BASE / "data"
UPLOADS = DATA / "uploads"
VOICE_UPLOADS = DATA / "voice"
FRONTEND = BASE / "frontend"

UPLOADS.mkdir(parents=True, exist_ok=True)
VOICE_UPLOADS.mkdir(parents=True, exist_ok=True)
DATA.mkdir(exist_ok=True)


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="SAHAYAK — Voice-first Everyday Guide",
    version="3.0-hackathon-prototype",
)


# ============================================================
# CORS
# ============================================================
# Frontend runs on port 3000.
# Backend runs on port 8000.
# Browser requests between them require CORS permission.

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Backend can also serve the frontend when accessed directly.
app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND)),
    name="static",
)


# ============================================================
# DATABASE
# ============================================================

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(DATA / 'sahayak.db').as_posix()}")
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    pool_pre_ping=True,
)
if DATABASE_URL.startswith("sqlite"):
    from sqlalchemy import event
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()



# ============================================================
# SHARED GUEST WORKSPACE
# ============================================================

def get_current_user_id(authorization: Optional[str] = None) -> int:
    """Return the internal workspace owner; the UI requires no account."""
    with engine.connect() as connection:
        row = connection.execute(
            sql_text("SELECT id FROM Users WHERE email=:email"),
            {"email": "guest@sahayak.local"},
        ).first()
    if not row:
        raise HTTPException(status_code=500, detail="SAHAYAK guest workspace is not initialized.")
    return int(row[0])


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def init_db():
    """Create the portable SQLite schema and seed the shared guest workspace."""
    with engine.begin() as c:
        c.execute(sql_text("""CREATE TABLE IF NOT EXISTS Users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            display_name TEXT,
            role TEXT NOT NULL DEFAULT 'Operator',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )"""))
        c.execute(sql_text("""CREATE TABLE IF NOT EXISTS Manuals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            filename TEXT NOT NULL,
            path TEXT NOT NULL,
            user_id INTEGER NULL,
            uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES Users(id)
        )"""))
        c.execute(sql_text("""CREATE TABLE IF NOT EXISTS Conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            manual_id INTEGER NOT NULL,
            user_id INTEGER NULL,
            language TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            source_page INTEGER NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(manual_id) REFERENCES Manuals(id),
            FOREIGN KEY(user_id) REFERENCES Users(id)
        )"""))

        guest_email = "guest@sahayak.local"
        existing_user = c.execute(sql_text("SELECT id FROM Users WHERE email=:email"), {"email": guest_email}).first()
        if not existing_user:
            c.execute(sql_text("""INSERT INTO Users(email,password_hash,display_name,role)
                VALUES(:email,'disabled','Guest','Everyday Access User')"""), {
                "email": guest_email
            })
        sample_manual = DATA / "manuals" / "DEMO_MACHINE_MANUAL.txt"
        if sample_manual.exists():
            exists = c.execute(sql_text("SELECT id FROM Manuals WHERE filename=:filename"), {"filename": sample_manual.name}).first()
            if not exists:
                c.execute(sql_text("""INSERT INTO Manuals(title,filename,path,user_id)
                    VALUES(:title,:filename,:path,NULL)"""), {
                    "title": "Home Appliance Quick Guide", "filename": sample_manual.name,
                    "path": str(sample_manual.resolve())
                })


init_db()


# ============================================================
# BASIC PAGES
# ============================================================

@app.get("/")
def home():

    return FileResponse(
        FRONTEND / "index.html"
    )


# Frontend assets are served directly by FastAPI so the demo can run
# with a single command on another Windows computer.
@app.get("/index.html")
def index_page():
    return FileResponse(FRONTEND / "index.html")


@app.get("/app.js")
def app_js():
    return FileResponse(FRONTEND / "app.js", media_type="application/javascript")


@app.get("/style.css")
def style_css():
    return FileResponse(FRONTEND / "style.css", media_type="text/css")


# ============================================================
# HEALTH
# ============================================================

@app.get("/api/health")
def health():

    return {
        "status": "online",
        "mode": "software",
        "hardware": False,
        "answer_mode": "manual_retrieval",
        "api_key_required": False,
    }


# ============================================================
# SYSTEM STATUS
# ============================================================

@app.get("/api/system/status")
def system_status():

    return {
        "status": "online",
        "mode": "software",
        "message": "SAHAYAK is running as a software-only application.",
    }


# ============================================================
# LIST MANUALS
# ============================================================

@app.get("/api/manuals")
def manuals(
    user_id: int = None,
    authorization: Optional[str] = Header(
        default=None
    ),
):

    current_user = get_current_user_id(
        authorization
    )

    with engine.connect() as c:

        rows = c.execute(
            sql_text(
                """
                SELECT
                    id,
                    title,
                    filename,
                    path,
                    uploaded_at
                FROM Manuals
                WHERE
                    user_id IS NULL
                    OR user_id=:user_id
                ORDER BY id DESC
                """
            ),
            {
                "user_id": current_user
            },
        ).mappings().all()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# UPLOAD MANUAL
# ============================================================

@app.post("/api/manuals/upload")
async def upload_manual(
    file: UploadFile = File(...),
    authorization: Optional[str] = Header(
        default=None
    ),
):

    current_user = get_current_user_id(
        authorization
    )

    original_name = Path(
        file.filename or "manual"
    ).name

    extension = Path(
        original_name
    ).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:

        return {
            "ok": False,
            "error": (
                "Unsupported file type. "
                "SAHAYAK accepts PDF, DOC, DOCX, and TXT files."
            ),
        }

    manual_uuid = str(
        uuid.uuid4()
    )

    path = (
        UPLOADS
        / f"{manual_uuid}{extension}"
    )

    with path.open("wb") as f:

        shutil.copyfileobj(
            file.file,
            f,
        )

    try:

        pages = extract_document(
            path
        )

    except Exception as exc:

        path.unlink(
            missing_ok=True
        )

        return {
            "ok": False,
            "error": (
                f"Could not read the "
                f"{extension[1:].upper()} file: {exc}"
            ),
        }

    if not pages:

        path.unlink(
            missing_ok=True
        )

        return {
            "ok": False,
            "error": (
                "No readable text was found "
                "in the uploaded file."
            ),
        }

    try:

        with engine.begin() as c:

            result = c.execute(
                sql_text(
                    """
                    INSERT INTO Manuals(
                        title,
                        filename,
                        path,
                        user_id
                    )
                    VALUES(
                        :title,
                        :filename,
                        :path,
                        :user_id
                    ) RETURNING id
                    """
                ),
                {
                    "title": Path(
                        original_name
                    ).stem,
                    "filename": original_name,
                    "path": str(path),
                    "user_id": current_user,
                },
            )

            sql_id = int(
                result.scalar_one()
            )

        index_manual(
            sql_id,
            pages,
        )

    except Exception as exc:

        path.unlink(
            missing_ok=True
        )

        return {
            "ok": False,
            "error": (
                f"Manual indexing failed: {exc}"
            ),
        }

    return {
        "ok": True,
        "id": sql_id,
        "filename": original_name,
        "pages": len(pages),
    }


# ============================================================
# CHAT / RAG
# ============================================================

@app.post("/api/chat")
def chat(
    manual_id: int = Form(...),
    question: str = Form(...),
    language: str = Form("English"),
    authorization: Optional[str] = Header(
        default=None
    ),
):

    current_user = get_current_user_id(
        authorization
    )

    question = question.strip()

    if not question:

        return {
            "ok": False,
            "error": "Please enter a question.",
        }

    with engine.connect() as c:

        row = c.execute(
            sql_text(
                """
                SELECT
                    id,
                    filename,
                    path
                FROM Manuals
                WHERE
                    id=:id
                    AND (
                        user_id IS NULL
                        OR user_id=:user_id
                    )
                """
            ),
            {
                "id": manual_id,
                "user_id": current_user,
            },
        ).mappings().first()

    if not row:

        return {
            "ok": False,
            "error": (
                "Manual not found or not available "
                "to this account."
            ),
        }

    try:

        result = answer_question(
            manual_id,
            question,
            language,
        )

    except (
        TranslationError,
        RuntimeError,
    ) as exc:

        return {
            "ok": False,
            "error": str(exc),
        }

    except Exception as exc:

        return {
            "ok": False,
            "error": (
                f"Could not generate answer: {exc}"
            ),
        }

    try:

        with engine.begin() as c:

            c.execute(
                sql_text(
                    """
                    INSERT INTO Conversations(
                        manual_id,
                        user_id,
                        language,
                        question,
                        answer,
                        source_page
                    )
                    VALUES(
                        :manual_id,
                        :user_id,
                        :language,
                        :question,
                        :answer,
                        :source_page
                    )
                    """
                ),
                {
                    "manual_id": manual_id,
                    "user_id": current_user,
                    "language": language,
                    "question": question,
                    "answer": result["answer"],
                    "source_page": result.get(
                        "source_page"
                    ),
                },
            )

    except Exception as exc:

        return {
            "ok": False,
            "error": (
                f"Could not save conversation: {exc}"
            ),
        }

    return {
        "ok": True,
        **result,
    }


# ============================================================
# VOICE TRANSCRIPTION
# ============================================================

@app.post("/api/transcribe")
async def transcribe_voice(
    audio: UploadFile = File(...),
    language: str = Form("English"),
    authorization: Optional[str] = Header(
        default=None
    ),
):

    get_current_user_id(
        authorization
    )

    suffix = (
        Path(
            audio.filename or "voice.webm"
        ).suffix
        or ".webm"
    )

    path = (
        VOICE_UPLOADS
        / f"{uuid.uuid4()}{suffix}"
    )

    try:

        with path.open("wb") as f:

            shutil.copyfileobj(
                audio.file,
                f,
            )

        result = transcribe_audio(
            path,
            language,
        )

        return {
            "ok": True,
            **result,
        }

    except Exception as exc:

        return {
            "ok": False,
            "error": (
                f"Voice transcription failed: {exc}"
            ),
        }

    finally:

        path.unlink(
            missing_ok=True
        )


# ============================================================
# SERVER-SIDE TEXT TO SPEECH
# ============================================================

@app.post("/api/speak")
async def speak_answer(
    text: str = Form(...),
    language: str = Form("English"),
):
    """Create an MP3 using a server-side regional voice, not OS voices."""
    spoken_text = text.strip()
    if not spoken_text:
        raise HTTPException(status_code=400, detail="There is no answer to read aloud.")
    if len(spoken_text) > 5000:
        raise HTTPException(status_code=413, detail="Please shorten the answer before playing it.")
    if language not in TTS_LANGUAGES:
        raise HTTPException(status_code=400, detail="This spoken language is not supported.")
    try:
        audio_bytes = await synthesize_speech(spoken_text, language)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Online speech generation is temporarily unavailable. Check the container's internet connection and try again.",
        ) from exc
    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-store", "Content-Disposition": 'inline; filename="sahayak-answer.mp3"'},
    )


# ============================================================
# CONVERSATION HISTORY
# ============================================================

@app.get("/api/history")
def history(
    authorization: Optional[str] = Header(
        default=None
    ),
):

    current_user = get_current_user_id(
        authorization
    )

    with engine.connect() as c:

        rows = c.execute(
            sql_text(
                """
                SELECT
                    cv.*,
                    m.filename
                FROM Conversations cv
                JOIN Manuals m
                    ON m.id = cv.manual_id
                WHERE cv.user_id=:user_id
                ORDER BY cv.id DESC
                LIMIT 50
                """
            ),
            {
                "user_id": current_user
            },
        ).mappings().all()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# CLEAR HISTORY
# ============================================================

@app.delete("/api/history")
def clear_history(
    authorization: Optional[str] = Header(
        default=None
    ),
):

    current_user = get_current_user_id(
        authorization
    )

    with engine.begin() as c:

        result = c.execute(
            sql_text(
                """
                DELETE FROM Conversations
                WHERE user_id=:user_id
                """
            ),
            {
                "user_id": current_user
            },
        )

    return {
        "ok": True,
        "deleted": result.rowcount,
    }


# ============================================================
# SHUTDOWN
# ============================================================

@app.on_event("shutdown")
def shutdown_application():
    pass
# Serve CSS and JavaScript referenced by the HTML pages at the site root.
app.mount("/", StaticFiles(directory=str(FRONTEND)), name="frontend_files")
