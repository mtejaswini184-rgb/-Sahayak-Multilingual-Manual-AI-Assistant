"""Rebuild the SAHAYAK Round 2 pitch deck PDF. Requires reportlab."""
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from pathlib import Path

OUT = Path(__file__).with_name("SAHAYAK_Pitch_Deck.pdf")
PAGE_W, PAGE_H = A4
NAVY = colors.HexColor("#123B3A")
TEAL = colors.HexColor("#168477")
MINT = colors.HexColor("#EAF5F1")
INK = colors.HexColor("#263534")
MUTED = colors.HexColor("#60716E")
GOLD = colors.HexColor("#E7B85C")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=34, leading=38, textColor=NAVY, alignment=TA_LEFT, spaceAfter=8))
styles.add(ParagraphStyle(name="Tagline", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=16, leading=21, textColor=TEAL, spaceAfter=14))
styles.add(ParagraphStyle(name="DeckH1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=22, leading=27, textColor=NAVY, spaceAfter=10))
styles.add(ParagraphStyle(name="DeckH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=TEAL, spaceBefore=8, spaceAfter=5))
styles.add(ParagraphStyle(name="DeckBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=10, leading=15, textColor=INK, spaceAfter=7))
styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=MUTED, spaceAfter=5))
styles.add(ParagraphStyle(name="Card", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2, leading=13, textColor=INK))
styles.add(ParagraphStyle(name="BigNumber", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=18, leading=21, textColor=TEAL, alignment=TA_CENTER))

P=lambda t, s="DeckBody": Paragraph(t, styles[s])
def bullet(t): return Paragraph("• &nbsp;"+t, styles["DeckBody"])
def card(title, body, width=82*mm):
    data=[[P(title,"DeckH2")],[P(body,"Card")]]
    tb=Table(data, colWidths=[width])
    tb.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),MINT),("BOX",(0,0),(-1,-1),0.6,colors.HexColor('#CDE4DD')),("LEFTPADDING",(0,0),(-1,-1),10),("RIGHTPADDING",(0,0),(-1,-1),10),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8)]))
    return tb

def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D9E6E2")); canvas.line(18*mm, 15*mm, PAGE_W-18*mm, 15*mm)
    canvas.setFont("Helvetica",8); canvas.setFillColor(MUTED)
    canvas.drawString(18*mm, 9*mm, "SAHAYAK • Hackathon Round 2 • Everyday Access")
    canvas.drawRightString(PAGE_W-18*mm, 9*mm, f"{doc.page}")
    canvas.restoreState()

story=[]
# Cover
story += [Spacer(1,22*mm), P("SAHAYAK","CoverTitle"), P("Ask out loud. Understand in your language.","Tagline"), Spacer(1,5*mm)]
story += [P("VOICE-FIRST EVERYDAY GUIDE", "DeckH2"), P("Hackathon Round 2  |  Track: Everyday Access", "DeckBody"), Spacer(1,9*mm)]
hero=Table([[P("A simpler way to reach the instructions already inside your manuals.","DeckH1")],[P("SAHAYAK helps older adults, people who prefer spoken interaction, and caregivers find practical instructions in appliance manuals and everyday guides using a clear interface, document search, language choices and optional voice features.","DeckBody")]], colWidths=[165*mm])
hero.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),MINT),("BOX",(0,0),(-1,-1),0.8,colors.HexColor('#CDE4DD')),("LEFTPADDING",(0,0),(-1,-1),16),("RIGHTPADDING",(0,0),(-1,-1),16),("TOPPADDING",(0,0),(-1,-1),15),("BOTTOMPADDING",(0,0),(-1,-1),15)]))
story += [hero, Spacer(1,12*mm)]
story += [P("THE PROTOTYPE IN ONE LINE","DeckH2"), P("Choose a guide → ask a question → find relevant document passages → read or hear the response.","DeckBody"), Spacer(1,18*mm), P("A working software prototype • No account required • No paid API key required to start", "Small"), PageBreak()]
# problem and solution
story += [P("01  |  Problem and solution","DeckH1"), P("The problem","DeckH2"), P("Everyday instructions are often distributed as long PDF files, printed booklets or dense documents. Finding one specific step can be difficult for older adults, people who find typing or reading lengthy text difficult, and caregivers assisting them. Small controls, unfamiliar terms and document length can add friction.","DeckBody"), P("The solution","DeckH2"), P("SAHAYAK gives users a single place to select or upload a guide, ask a question in plain language, and see an answer grounded in the selected document. Where browser speech input is supported, users can speak a question. Answers can be played through server-side regional-language text-to-speech, independent of Windows-installed voices. Text input and visible answers remain available as fallbacks.","DeckBody"), Spacer(1,4*mm)]
row=[[card("1 · Choose a guide","Select the included appliance guide or upload a PDF, DOCX or TXT document."),card("2 · Ask naturally","Type a question or use browser speech recognition where supported.")],[card("3 · Find the source","TF-IDF retrieval ranks relevant passages from the selected document."),card("4 · Read or listen","View the result and play server-generated regional-language speech.")]]
t=Table(row,colWidths=[84*mm,84*mm],rowHeights=[45*mm,45*mm],hAlign='LEFT'); t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)])); story += [t, PageBreak()]
# audience
story += [P("02  |  Who it is for","DeckH1"), P("Initial users","DeckH2"), bullet("Older adults who want a simpler way to find instructions."), bullet("People who prefer spoken interaction or find typing difficult."), bullet("People with visual or motor access needs, subject to the limits of browser and device accessibility support."), bullet("Family members and caregivers helping someone use an appliance or understand a guide."), P("Initial use case","DeckH2"), P("Start narrowly with home-appliance manuals and short everyday guides. This keeps the content domain understandable and makes it possible to test whether users can locate a correct instruction and act on it safely.","DeckBody"), P("Potential scale — population context, not a sales forecast","DeckH2"), P("India’s official population projections estimate about 16.3 crore people aged 60+ in 2026 (11.4% of the population), rising to about 19.3 crore by 2031. This is a demographic context for one important user group, not a claim that every older adult is a potential customer or that SAHAYAK has reached them. Caregivers and people with access needs may overlap with this group. The product could later support more product manuals, public-service instructions and community information after validation. Source: Ministry of Health and Family Welfare, Population Projections 2011–2036, Table 17 (2020 Technical Group projections), published on the MoHFW website: https://www.mohfw-dohfw.gov.in/static/uploads/2025/10/1c3c2048814bd3747f44e661f8547055.pdf","DeckBody"), P("Validation plan","DeckH2"), P("Run moderated sessions with older adults and caregivers. Measure task completion, time to locate an instruction, language success, whether users can identify the source passage, and confidence in understanding the answer. Record accessibility barriers and revise before expanding to more document categories.","DeckBody"), PageBreak()]
# dependencies
story += [P("03  |  Technology, dependencies and fallback","DeckH1"), P("What the prototype uses","DeckH2")]
rows=[ [P("Layer","DeckH2"),P("Current implementation","DeckH2")], [P("Interface","Card"),P("HTML, CSS and vanilla JavaScript; responsive layout and larger controls.","Card")], [P("API","Card"),P("FastAPI and Uvicorn.","Card")], [P("Document search","Card"),P("Text extraction plus scikit-learn TF-IDF word/character retrieval.","Card")], [P("Storage","Card"),P("SQLite via SQLAlchemy; database initialized automatically and persisted in a Docker volume.","Card")], [P("Answer generation","Card"),P("Local TF-IDF retrieval and extractive sentence selection from the selected manual; no LLM or API key.","Card")], [P("Voice","Card"),P("Browser SpeechRecognition and browser speech synthesis where supported. No guaranteed offline STT in the lightweight container.","Card")], [P("Languages","Card"),P("Language choices: English, Hindi, Telugu, Tamil, Kannada and Malayalam. Recognition and voice availability vary by browser/OS.","Card")]]
t=Table(rows,colWidths=[37*mm,131*mm],repeatRows=1); t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),MINT),("GRID",(0,0),(-1,-1),0.4,colors.HexColor('#D6E3DF')),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)])); story += [t, Spacer(1,5*mm), P("Cost and fallback","DeckH2"), bullet("Core application: open-source Python packages and SQLite; no paid API key is needed for startup."), bullet("Answer generation: local extractive processing; no Ollama, hosted LLM or secret key is used."), bullet("Speech: if browser speech recognition or a regional voice is unavailable, users can type and read the visible answer."), bullet("Translation: non-English answer translation may use public internet translation endpoints; if those services fail, the app reports a translation error rather than pretending English is translated."), bullet("Docker: build and runtime require local compute, disk space and network access to download dependencies; no hosted service is included."), P("Important limitations","DeckH2"), P("Voice and translation quality are not guaranteed across devices. The prototype is not production-grade, has a shared guest workspace, and should not be exposed publicly with private documents. It is not an emergency, medical, legal or professional advice service. Direct Wispr Flow API integration is not implemented; Wispr Flow can be used as desktop dictation if available.","DeckBody"), PageBreak()]
# launch
story += [P("04  |  Launch plan","DeckH1"), P("Start with a small, measurable pilot","DeckH2"), bullet("Recruit a small group of older adults, family caregivers and community volunteers through local community groups, senior clubs and accessibility networks."), bullet("Begin with a limited set of common appliance guides and demonstrate one task at a time."), bullet("Observe users completing a real question-answer task; note where they struggle with upload, language selection, speech, source checking and read-aloud."), bullet("Improve the interface and document coverage based on observed failures, not assumptions."), bullet("After successful testing, partner with community organisations, appliance service centres or digital-literacy programmes to reach more users."), P("How success will be measured","DeckH2"), P("Primary measures: task completion rate, time to find a correct instruction, answer/source relevance, language comprehension, successful use of voice controls, and user confidence. Track errors and cases where the source manual does not contain the requested answer.","DeckBody"), P("Round 2 prototype status","DeckH2"), P("The repository includes a FastAPI application, browser frontend, SQLite storage, document extraction and TF-IDF retrieval, local TF-IDF/extractive answer processing, no-key translation and server-side no-key text-to-speech services, Dockerfile and Docker Compose setup. The app is designed to open directly on port 8000 without login or secret keys. A clean-clone Docker test and manual browser/voice checks must be completed on the submitting team's machine before submission.","DeckBody"), Spacer(1,7*mm)]
closing=Table([[P("SAHAYAK","CoverTitle")],[P("Ask out loud. Understand in your language.","Tagline")]],colWidths=[165*mm]); closing.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),MINT),("LEFTPADDING",(0,0),(-1,-1),14),("RIGHTPADDING",(0,0),(-1,-1),14),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8)])); story += [closing]

doc=SimpleDocTemplate(str(OUT),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=18*mm,bottomMargin=22*mm,title="SAHAYAK — Hackathon Round 2 Pitch Deck",author="SAHAYAK Project Team")
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
