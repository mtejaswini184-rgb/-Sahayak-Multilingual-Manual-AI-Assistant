# SAHAYAK — 3-minute demo video script

**Keep the recording under 3:00.** Record the real application; do not stage or claim a feature that is not working in the recorded build.

## 0:00–0:20 | Problem

“Everyday instructions are often buried in long manuals. Older adults, people who prefer spoken interaction, and caregivers may find it difficult to locate and understand the right instruction. SAHAYAK makes document instructions easier to access through a simple interface, voice options and regional-language choices.”

## 0:20–0:40 | Open the product

Show `http://localhost:8000`. The application opens directly: no account or login is needed. Point out the large question area, manual selector and language selector.

## 0:40–1:15 | Ask a question

Select the included Home Appliance Quick Guide. Ask: “How do I pause the washing machine?” Use browser speech recognition only if it has been tested and works; otherwise type the question. Show the answer and its document context/source indication.

## 1:15–1:40 | Language and audio

Select one available regional-language option and demonstrate the real result. Use the Listen control to generate and play server-side speech in the selected language. Explain that spoken output does not depend on Windows-installed voices, but the backend needs an internet connection to reach the no-key speech service. Browser speech recognition may still vary by device and language.

## 1:40–2:10 | User document

Upload a small test PDF, DOCX or TXT manual. Ask a question whose answer is actually present in that document. Show the resulting answer. Do not claim legacy `.doc` support in the Docker image unless you have installed and tested a converter.

## 2:10–2:40 | How it works and fallback

“SAHAYAK extracts text from the selected guide and uses TF-IDF retrieval to find relevant passages. It builds a concise answer directly from those manual sentences, without a paid model or secret key. Regional-language translation uses a public no-key endpoint when internet is available.”

## 2:40–3:00 | Close

“SAHAYAK — Ask out loud. Understand in your language. Our next step is testing with older adults and caregivers to improve accessibility, language quality and task completion.”

## Recording checklist

- Test the exact Docker build before recording.
- Use Chrome or Edge and test microphone permission before recording.
- If speech recognition fails, use text input and describe voice as browser-dependent.
- Use a non-sensitive sample document.
- Keep the final video at or below 3 minutes.
- Upload to YouTube as Public or Unlisted and copy the share URL for the submission form.
