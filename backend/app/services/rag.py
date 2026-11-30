from __future__ import annotations

from pathlib import Path
import os
import re
import time

import requests
from sqlalchemy import create_engine, text
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .documents import extract_document


# ============================================================
# SAHAYAK RAG ENGINE
# ============================================================

BASE = Path(__file__).resolve().parents[3]

# {
#     manual_id: {
#         "word_vectorizer": ...,
#         "word_matrix": ...,
#         "char_vectorizer": ...,
#         "char_matrix": ...,
#         "chunks": [...]
#     }
# }
indexes = {}


# ============================================================
# SUPPORTED LANGUAGES
# ============================================================

LANGUAGES = {
    "English": "English",
    "Hindi": "Hindi",
    "Telugu": "Telugu",
    "Tamil": "Tamil",
    "Kannada": "Kannada",
    "Malayalam": "Malayalam",
}


# ============================================================
# DATABASE
# ============================================================

def db_engine():
    """Use the same persistent database file as the FastAPI application."""
    url = os.getenv("DATABASE_URL", f"sqlite:///{(BASE / 'data' / 'sahayak.db').as_posix()}")
    return create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {}, pool_pre_ping=True)


# ============================================================
# LOAD MANUAL
# ============================================================

def get_pages(manual_id: int):

    start = time.perf_counter()

    engine = db_engine()

    with engine.connect() as connection:

        row = connection.execute(
            text(
                """
                SELECT path
                FROM Manuals
                WHERE id = :id
                """
            ),
            {"id": manual_id},
        ).mappings().first()

    print(
        f"[TIMING] Manual SQL lookup: "
        f"{time.perf_counter() - start:.3f}s"
    )

    if not row:
        print(
            f"[RAG] Manual ID {manual_id} was not found."
        )
        return []

    document_path = Path(row["path"])

    print(
        f"[RAG] Loading manual: {document_path}"
    )

    if not document_path.exists():

        print(
            f"[RAG] ERROR: Manual file does not exist: "
            f"{document_path}"
        )

        return []

    start = time.perf_counter()

    pages = extract_document(
        document_path
    )

    print(
        f"[TIMING] Document extraction: "
        f"{time.perf_counter() - start:.3f}s"
    )

    print(
        f"[RAG] Extracted "
        f"{len(pages)} sections."
    )

    return pages


# ============================================================
# NORMALIZE TEXT
# ============================================================

def normalize_text(value: str) -> str:

    value = str(value or "")

    value = value.replace(
        "\x00",
        " "
    )

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value.strip()


# ============================================================
# CHUNKING
# ============================================================

def chunks(
    pages,
    size: int = 800,
    overlap: int = 120,
):

    result = []

    for page in pages:

        raw_text = normalize_text(
            page.get("text", "")
        )

        if not raw_text:
            continue

        page_number = page.get(
            "page",
            1
        )

        start = 0

        while start < len(raw_text):

            end = min(
                start + size,
                len(raw_text)
            )

            chunk_text = raw_text[
                start:end
            ].strip()

            if chunk_text:

                result.append(
                    {
                        "page": page_number,
                        "text": chunk_text,
                    }
                )

            if end >= len(raw_text):
                break

            start = max(
                0,
                end - overlap
            )

    return result


# ============================================================
# CREATE INDEX
# ============================================================

def index_manual(
    manual_id: int,
    pages,
):

    total_start = time.perf_counter()

    print(
        f"[RAG] Indexing manual ID: {manual_id}"
    )

    manual_chunks = chunks(
        pages,
        size=800,
        overlap=120,
    )

    if not manual_chunks:

        print(
            "[RAG] ERROR: No readable text was found."
        )

        return

    print(
        f"[RAG] Created "
        f"{len(manual_chunks)} chunks."
    )

    texts = [
        item["text"]
        for item in manual_chunks
    ]

    # --------------------------------------------------------
    # WORD TF-IDF
    # --------------------------------------------------------

    word_vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=10000,
        sublinear_tf=True,
    )

    word_matrix = word_vectorizer.fit_transform(
        texts
    )

    # --------------------------------------------------------
    # CHARACTER TF-IDF
    #
    # Helps when wording differs slightly, OCR is imperfect,
    # or the question uses variations of terms.
    # --------------------------------------------------------

    char_vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        max_features=15000,
        sublinear_tf=True,
    )

    char_matrix = char_vectorizer.fit_transform(
        texts
    )

    indexes[manual_id] = {
        "word_vectorizer": word_vectorizer,
        "word_matrix": word_matrix,
        "char_vectorizer": char_vectorizer,
        "char_matrix": char_matrix,
        "chunks": manual_chunks,
    }

    print(
        f"[RAG] Manual {manual_id} indexed successfully."
    )

    print(
        f"[TIMING] TOTAL indexing: "
        f"{time.perf_counter() - total_start:.3f}s"
    )


# ============================================================
# ENSURE INDEX
# ============================================================

def ensure(manual_id: int):

    if manual_id in indexes:

        print(
            f"[RAG] Using cached index "
            f"for manual {manual_id}"
        )

        return indexes[manual_id]

    print(
        f"[RAG] No cached index for "
        f"manual {manual_id}. Building..."
    )

    pages = get_pages(
        manual_id
    )

    if not pages:
        return None

    index_manual(
        manual_id,
        pages
    )

    return indexes.get(
        manual_id
    )


# ============================================================
# TRANSLATE QUESTION FOR RETRIEVAL
# ============================================================

def _translate_question_for_retrieval(question: str, language: str):
    """Translate short voice queries for English manuals without another LLM call."""
    if language == "English":
        return question
    ascii_chars = sum(1 for char in question if ord(char) < 128)
    if question and ascii_chars / len(question) > 0.85:
        return question
    try:
        response = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": {"Hindi":"hi", "Telugu":"te", "Tamil":"ta", "Kannada":"kn", "Malayalam":"ml"}.get(language, "auto"), "tl": "en", "dt": "t", "q": question},
            headers={"User-Agent": "Mozilla/5.0"}, timeout=(2, 5),
        )
        response.raise_for_status()
        data = response.json()
        translated = "".join(part[0] for part in data[0] if part and part[0]).strip()
        if translated:
            print(f"[RAG] Fast retrieval translation ({language}->English): {translated}")
            return translated
    except Exception as error:
        print(f"[RAG] Fast retrieval translation unavailable: {error}")
    return question


# ============================================================
# RETRIEVAL
# ============================================================

def retrieve(
    item,
    question: str,
    language: str,
    top_k: int = 4,
):

    word_vectorizer = item[
        "word_vectorizer"
    ]

    word_matrix = item[
        "word_matrix"
    ]

    char_vectorizer = item[
        "char_vectorizer"
    ]

    char_matrix = item[
        "char_matrix"
    ]

    manual_chunks = item[
        "chunks"
    ]

    retrieval_question = (
        _translate_question_for_retrieval(
            question,
            language
        )
    )

    # --------------------------------------------------------
    # WORD SIMILARITY
    # --------------------------------------------------------

    word_query = word_vectorizer.transform(
        [retrieval_question]
    )

    word_scores = cosine_similarity(
        word_query,
        word_matrix,
    )[0]

    # --------------------------------------------------------
    # CHARACTER SIMILARITY
    # --------------------------------------------------------

    char_query = char_vectorizer.transform(
        [retrieval_question]
    )

    char_scores = cosine_similarity(
        char_query,
        char_matrix,
    )[0]

    # --------------------------------------------------------
    # COMBINED SCORE
    #
    # Word matching is more meaningful.
    # Character matching helps with wording variations.
    # --------------------------------------------------------

    combined_scores = (
        0.70 * word_scores
        +
        0.30 * char_scores
    )

    order = combined_scores.argsort()[::-1]

    results = []

    for index in order[:top_k]:

        score = float(
            combined_scores[index]
        )

        results.append(
            {
                "page": manual_chunks[index]["page"],
                "text": manual_chunks[index]["text"],
                "score": score,
            }
        )

    best_score = (
        float(combined_scores[order[0]])
        if len(order)
        else 0.0
    )

    return (
        results,
        best_score,
        retrieval_question,
    )


# ============================================================
# ANSWER QUESTION
# ============================================================

def _extractive_answer(chunks_found, question: str, max_sentences: int = 4) -> str:
    """Build a concise answer only from retrieved manual sentences (no LLM)."""
    import re
    stop = {"what", "when", "where", "which", "does", "do", "the", "and", "for", "from", "with", "that", "this", "how", "can", "are", "is", "to", "of", "in", "on", "a", "an", "i", "my", "me", "please"}
    terms = {w.lower() for w in re.findall(r"[A-Za-z0-9_/-]{2,}", question) if w.lower() not in stop}
    candidates = []
    seen = set()
    for chunk in chunks_found:
        raw = chunk.get("text", "")
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", raw):
            sentence = re.sub(r"\s+", " ", sentence).strip(" •-\t")
            if len(sentence) < 24:
                continue
            # Skip short section headings; they add noise to spoken answers.
            if len(sentence.split()) < 4 and not re.search(r"\b(warning|caution|danger|do not|never|safety)\b", sentence, re.I):
                continue
            key = sentence.casefold()
            if key in seen:
                continue
            seen.add(key)
            words = {w.lower() for w in re.findall(r"[A-Za-z0-9_/-]{2,}", sentence)}
            score = len(terms & words) / max(1, len(terms))
            safety = bool(re.search(r"\b(warning|caution|danger|do not|never|disconnect|turn off|safety|must)\b", sentence, re.I))
            if safety:
                score += 0.25
            if score > 0 or safety:
                candidates.append((score, len(candidates), sentence))
    if not candidates:
        return "I found a relevant section, but it does not contain a complete readable instruction. Please check the cited page in the manual."
    # Select relevant sentences, then restore their original manual order.
    candidates.sort(key=lambda x: x[0], reverse=True)
    chosen_rows = sorted(candidates[:max_sentences], key=lambda x: x[1])
    chosen = [s for _, _, s in chosen_rows]
    # Keep output compact for fast translation and speech.
    answer = " ".join(chosen)
    return answer[:1100].strip()


def answer_question(manual_id: int, question: str, language: str):
    """Fast manual-grounded answer: TF-IDF retrieval + extractive summary + no-key translation."""
    total_start = time.perf_counter()
    print(f"[RAG] question manual={manual_id}, language={language}")

    item = ensure(manual_id)
    if not item:
        return {"answer": "The selected manual could not be loaded or contains no readable text.", "source_page": None, "confidence": 0.0, "output_language": language, "answer_mode": "manual_retrieval"}

    selected, best_score, retrieval_question = retrieve(item, question, language, top_k=3)
    print(f"[RAG] best similarity={best_score:.4f}; retrieved={len(selected)}")
    if not selected or best_score < 0.012:
        return {"answer": "I could not find a reliable matching instruction in the selected manual. Try different words or check that the correct manual is selected.", "source_page": None, "confidence": best_score, "output_language": language, "answer_mode": "manual_retrieval"}

    # Extract a short answer from the best matching passages; do not invent steps.
    english_answer = _extractive_answer(selected[:2], retrieval_question)
    final_answer = english_answer
    translation_status = "not_needed"
    if language != "English":
        try:
            from .translation import translate_text
            final_answer = translate_text(english_answer, language, source_language="English")
            translation_status = "translated_no_key"
        except Exception as exc:
            print(f"[RAG] translation unavailable: {exc}")
            final_answer = (
                f"Translation into {language} is temporarily unavailable. "
                f"The relevant manual instruction is on page {selected[0]['page']}. "
                f"English source: {english_answer}"
            )
            translation_status = "translation_unavailable"

    # Deduplicate exact repeated sentences while preserving source order.
    parts = re.split(r"(?<=[.!?।])\s+|\n+", final_answer)
    unique, seen = [], set()
    for part in parts:
        clean = part.strip()
        key = re.sub(r"\s+", " ", clean).casefold()
        if clean and key not in seen:
            seen.add(key)
            unique.append(clean)
    final_answer = "\n".join(unique)

    print(f"[TIMING] TOTAL answer_question: {time.perf_counter() - total_start:.3f}s")
    return {
        "answer": final_answer,
        "source_page": selected[0]["page"],
        "confidence": best_score,
        "output_language": language if translation_status != "translation_unavailable" else "English + translation notice",
        "answer_mode": "manual_retrieval",
        "translation_status": translation_status,
    }


# ============================================================
# CLEAR INDEX
# ============================================================

def clear_index(
    manual_id: int,
):

    if manual_id in indexes:

        del indexes[
            manual_id
        ]

        print(
            f"[RAG] Cleared index "
            f"for manual {manual_id}"
        )