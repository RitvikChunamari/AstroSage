import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def build_swiss_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Authentic Swiss Monochromatic Palette
    BG_BLACK = RGBColor(0, 0, 0)           # Pure Black
    TEXT_WHITE = RGBColor(255, 255, 255)   # Pure White (All text is white)
    TEXT_SILVER = RGBColor(170, 170, 175)  # Clean silver for subtle secondary lines
    LINE_BORDER = RGBColor(45, 45, 50)     # Hair-thin architectural grid line
    PANEL_BG = RGBColor(8, 8, 10)          # Deep subtle card backing

    FONT_SANS = "Helvetica Neue"
    FONT_MONO = "SF Mono"

    def set_black_bg(slide):
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = BG_BLACK

    def add_line(slide, left, top, width):
        # 1px hair-thin divider
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.015))
        line.fill.solid()
        line.fill.fore_color.rgb = LINE_BORDER
        line.line.fill.background()
        return line

    def add_swiss_header(slide, index_text, title_text, subtitle_text):
        # Top index
        tb_idx = slide.shapes.add_textbox(Inches(1.0), Inches(0.65), Inches(11.333), Inches(0.3))
        tf_idx = tb_idx.text_frame
        tf_idx.word_wrap = True
        tf_idx.margin_left = tf_idx.margin_top = tf_idx.margin_right = tf_idx.margin_bottom = 0
        p_idx = tf_idx.paragraphs[0]
        p_idx.text = index_text.upper()
        p_idx.font.name = FONT_MONO
        p_idx.font.size = Pt(10)
        p_idx.font.bold = True
        p_idx.font.color.rgb = TEXT_SILVER

        # Bold Swiss Headline
        tb_title = slide.shapes.add_textbox(Inches(1.0), Inches(0.95), Inches(11.333), Inches(0.75))
        tf_t = tb_title.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_top = tf_t.margin_right = tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = title_text
        p_t.font.name = FONT_SANS
        p_t.font.size = Pt(36)
        p_t.font.bold = True
        p_t.font.color.rgb = TEXT_WHITE

        # Subtitle
        if subtitle_text:
            tb_sub = slide.shapes.add_textbox(Inches(1.0), Inches(1.72), Inches(11.333), Inches(0.4))
            tf_s = tb_sub.text_frame
            tf_s.word_wrap = True
            tf_s.margin_left = tf_s.margin_top = tf_s.margin_right = tf_s.margin_bottom = 0
            p_s = tf_s.paragraphs[0]
            p_s.text = subtitle_text
            p_s.font.name = FONT_SANS
            p_s.font.size = Pt(15)
            p_s.font.color.rgb = TEXT_WHITE

        # Horizontal Hairline Rule
        add_line(slide, Inches(1.0), Inches(2.25), Inches(11.333))

    def add_swiss_panel(slide, left, top, width, height):
        panel = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
        panel.fill.solid()
        panel.fill.fore_color.rgb = PANEL_BG
        panel.line.color.rgb = LINE_BORDER
        panel.line.width = Pt(1.0)
        return panel

    # =========================================================================
    # SLIDE 1: Title Slide
    # =========================================================================
    slide1 = prs.slides.add_slide(blank_layout)
    set_black_bg(slide1)

    # Clean Top Bar
    tb_top = slide1.shapes.add_textbox(Inches(1.0), Inches(1.0), Inches(11.333), Inches(0.35))
    tf1 = tb_top.text_frame
    p1 = tf1.paragraphs[0]
    p1.text = "01 / 07  ·  ON-DEVICE OBSERVATORY"
    p1.font.name = FONT_MONO
    p1.font.size = Pt(10)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_SILVER

    add_line(slide1, Inches(1.0), Inches(1.35), Inches(11.333))

    # Giant Swiss Headline
    tb_main = slide1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.333), Inches(1.5))
    tf_main = tb_main.text_frame
    p_main = tf_main.paragraphs[0]
    p_main.text = "ASTROSAGE"
    p_main.font.name = FONT_SANS
    p_main.font.size = Pt(72)
    p_main.font.bold = True
    p_main.font.color.rgb = TEXT_WHITE

    # Statement Subhead
    tb_desc = slide1.shapes.add_textbox(Inches(1.0), Inches(3.45), Inches(9.5), Inches(1.1))
    tf_desc = tb_desc.text_frame
    tf_desc.word_wrap = True
    p_desc = tf_desc.paragraphs[0]
    p_desc.text = "Autonomous Voice-Driven Astronomical Intelligence."
    p_desc.font.name = FONT_SANS
    p_desc.font.size = Pt(26)
    p_desc.font.bold = True
    p_desc.font.color.rgb = TEXT_WHITE

    p_desc2 = tf_desc.add_paragraph()
    p_desc2.text = "Zero cloud latency. Running completely on Apple Silicon Metal with real-time NASA visual telemetry."
    p_desc2.font.name = FONT_SANS
    p_desc2.font.size = Pt(16)
    p_desc2.font.color.rgb = TEXT_WHITE
    p_desc2.space_before = Pt(8)

    add_line(slide1, Inches(1.0), Inches(5.1), Inches(11.333))

    # Meta Grid at bottom
    meta_cols = [
        ("RUNTIME", "Apple Silicon Metal", "Accelerated on-device M-series unified memory"),
        ("S2S PIPELINE", "Whisper + 8B + Kokoro", "Local STT, LLM reasoning, and neural voice"),
        ("TELEMETRY", "NASA Optical CDN", "Instant celestial resolution with relevance filter"),
        ("DELIVERY", "AstroSage.app", "Native macOS bundle with background daemon")
    ]
    col_w = Inches(2.65)
    for i, (tag, val, desc) in enumerate(meta_cols):
        cx = Inches(1.0) + i * (col_w + Inches(0.24))
        tb_m = slide1.shapes.add_textbox(cx, Inches(5.35), col_w, Inches(1.5))
        tf_m = tb_m.text_frame
        tf_m.word_wrap = True
        
        pm1 = tf_m.paragraphs[0]
        pm1.text = tag
        pm1.font.name = FONT_MONO
        pm1.font.size = Pt(10)
        pm1.font.bold = True
        pm1.font.color.rgb = TEXT_SILVER

        pm2 = tf_m.add_paragraph()
        pm2.text = val
        pm2.font.name = FONT_SANS
        pm2.font.size = Pt(14)
        pm2.font.bold = True
        pm2.font.color.rgb = TEXT_WHITE
        pm2.space_before = Pt(4)

        pm3 = tf_m.add_paragraph()
        pm3.text = desc
        pm3.font.name = FONT_SANS
        pm3.font.size = Pt(11)
        pm3.font.color.rgb = TEXT_WHITE
        pm3.space_before = Pt(4)

    # =========================================================================
    # SLIDE 2: Beyond Cloud AI Slop (The Challenge)
    # =========================================================================
    slide2 = prs.slides.add_slide(blank_layout)
    set_black_bg(slide2)
    add_swiss_header(slide2, "02 / 07  ·  THE PROBLEM", "Beyond Cloud AI Slop", "Why commercial voice assistants fail at cosmic observation.")

    cols2 = [
        (
            "01",
            "Cloud Latency",
            "2,000ms+ delay destroys conversational flow. Every interaction streams microphone audio to third-party servers with costly token metering."
        ),
        (
            "02",
            "Robotic Speech",
            "Generic chatbots speak with unnatural cadence, annoying filler words ('Ah', 'Um'), and alternating inconsistent voices."
        ),
        (
            "03",
            "Zero Visuals",
            "When a user asks to observe Saturn, voice assistants recite disconnected walls of text with zero optical photography."
        )
    ]

    card_w2 = Inches(3.55)
    card_h2 = Inches(4.5)
    for i, (num, h_title, body) in enumerate(cols2):
        cx = Inches(1.0) + i * (card_w2 + Inches(0.34))
        cy = Inches(2.55)
        add_swiss_panel(slide2, cx, cy, card_w2, card_h2)

        tb = slide2.shapes.add_textbox(cx + Inches(0.3), cy + Inches(0.3), card_w2 - Inches(0.6), card_h2 - Inches(0.6))
        tf = tb.text_frame
        tf.word_wrap = True

        p_num = tf.paragraphs[0]
        p_num.text = f"// {num}"
        p_num.font.name = FONT_MONO
        p_num.font.size = Pt(12)
        p_num.font.bold = True
        p_num.font.color.rgb = TEXT_SILVER

        p_h = tf.add_paragraph()
        p_h.text = h_title
        p_h.font.name = FONT_SANS
        p_h.font.size = Pt(22)
        p_h.font.bold = True
        p_h.font.color.rgb = TEXT_WHITE
        p_h.space_before = Pt(14)

        p_b = tf.add_paragraph()
        p_b.text = body
        p_b.font.name = FONT_SANS
        p_b.font.size = Pt(14)
        p_b.font.color.rgb = TEXT_WHITE
        p_b.space_before = Pt(14)

    # =========================================================================
    # SLIDE 3: The Local Pipeline
    # =========================================================================
    slide3 = prs.slides.add_slide(blank_layout)
    set_black_bg(slide3)
    add_swiss_header(slide3, "03 / 07  ·  ARCHITECTURE", "The Local Pipeline", "High-performance pipeline running entirely on Apple Silicon Metal.")

    pipe_steps = [
        ("01", "INPUT", "Faster-Whisper", "Local 16kHz PCM transcription with dysarthric alignment and target extraction."),
        ("02", "REASONING", "AstroSage 8B", "Local astrophysical knowledge model running via Ollama with zero cloud API keys."),
        ("03", "SYNTHESIS", "Kokoro TTS", "High-fidelity single natural voice with real-time sentence-chunked streaming."),
        ("04", "CONTROL", "RMS Barge-In", "Live audio energy monitoring. Speak anytime to immediately silence assistant speech.")
    ]

    pipe_w = Inches(2.68)
    pipe_h = Inches(4.5)
    for i, (num, tag, engine, detail) in enumerate(pipe_steps):
        px = Inches(1.0) + i * (pipe_w + Inches(0.20))
        py = Inches(2.55)
        add_swiss_panel(slide3, px, py, pipe_w, pipe_h)

        tb = slide3.shapes.add_textbox(px + Inches(0.25), py + Inches(0.25), pipe_w - Inches(0.5), pipe_h - Inches(0.5))
        tf = tb.text_frame
        tf.word_wrap = True

        p_n = tf.paragraphs[0]
        p_n.text = f"{num}  ·  {tag}"
        p_n.font.name = FONT_MONO
        p_n.font.size = Pt(10)
        p_n.font.bold = True
        p_n.font.color.rgb = TEXT_SILVER

        p_eng = tf.add_paragraph()
        p_eng.text = engine
        p_eng.font.name = FONT_SANS
        p_eng.font.size = Pt(20)
        p_eng.font.bold = True
        p_eng.font.color.rgb = TEXT_WHITE
        p_eng.space_before = Pt(12)

        p_det = tf.add_paragraph()
        p_det.text = detail
        p_det.font.name = FONT_SANS
        p_det.font.size = Pt(13)
        p_det.font.color.rgb = TEXT_WHITE
        p_det.space_before = Pt(14)

    # =========================================================================
    # SLIDE 4: Celestial Telemetry & Visual Verification
    # =========================================================================
    slide4 = prs.slides.add_slide(blank_layout)
    set_black_bg(slide4)
    add_swiss_header(slide4, "04 / 07  ·  VISUAL TELEMETRY", "Authentic Celestial Imagery", "Multi-stage verification guarantees only genuine astronomical data enters the observatory.")

    # Left: High-Res Saturn Photo Frame
    img_w = Inches(5.4)
    img_h = Inches(4.5)
    add_swiss_panel(slide4, Inches(1.0), Inches(2.55), img_w, img_h)

    saturn_path = "presentation_assets/saturn.jpg"
    if os.path.exists(saturn_path):
        slide4.shapes.add_picture(saturn_path, Inches(1.2), Inches(2.75), width=Inches(5.0))

    tb_cap = slide4.shapes.add_textbox(Inches(1.2), Inches(5.9), Inches(5.0), Inches(0.9))
    tf_cap = tb_cap.text_frame
    tf_cap.word_wrap = True
    pc1 = tf_cap.paragraphs[0]
    pc1.text = "SATURN // CASSINI ORBITER"
    pc1.font.name = FONT_MONO
    pc1.font.size = Pt(11)
    pc1.font.bold = True
    pc1.font.color.rgb = TEXT_WHITE

    pc2 = tf_cap.add_paragraph()
    pc2.text = "Target: Saturn System  ·  Coordinates: RA 22h 30m  ·  Distance: 9.5 AU"
    pc2.font.name = FONT_SANS
    pc2.font.size = Pt(11)
    pc2.font.color.rgb = TEXT_WHITE

    # Right: 2 Structured Swiss Grid Cards
    rw = Inches(5.6)
    rh = Inches(2.15)
    rx = Inches(6.73)

    # Card 1: Verified S3 Catalog
    add_swiss_panel(slide4, rx, Inches(2.55), rw, rh)
    tb_r1 = slide4.shapes.add_textbox(rx + Inches(0.3), Inches(2.75), rw - Inches(0.6), rh - Inches(0.4))
    tf_r1 = tb_r1.text_frame
    tf_r1.word_wrap = True

    pr1_1 = tf_r1.paragraphs[0]
    pr1_1.text = "01  ·  VERIFIED S3 CATALOG"
    pr1_1.font.name = FONT_MONO
    pr1_1.font.size = Pt(10)
    pr1_1.font.bold = True
    pr1_1.font.color.rgb = TEXT_SILVER

    pr1_2 = tf_r1.add_paragraph()
    pr1_2.text = "Instant 0ms CDN Resolution"
    pr1_2.font.name = FONT_SANS
    pr1_2.font.size = Pt(18)
    pr1_2.font.bold = True
    pr1_2.font.color.rgb = TEXT_WHITE
    pr1_2.space_before = Pt(4)

    pr1_3 = tf_r1.add_paragraph()
    pr1_3.text = "Verified Amazon S3 CDN assets for planets, nebulae, and deep fields (Jupiter, Milky Way, Saturn, Pillars of Creation, Webb Deep Field)."
    pr1_3.font.name = FONT_SANS
    pr1_3.font.size = Pt(12)
    pr1_3.font.color.rgb = TEXT_WHITE
    pr1_3.space_before = Pt(8)

    # Card 2: Relevance Filter
    add_swiss_panel(slide4, rx, Inches(4.9), rw, rh)
    tb_r2 = slide4.shapes.add_textbox(rx + Inches(0.3), Inches(5.1), rw - Inches(0.6), rh - Inches(0.4))
    tf_r2 = tb_r2.text_frame
    tf_r2.word_wrap = True

    pr2_1 = tf_r2.paragraphs[0]
    pr2_1.text = "02  ·  CELESTIAL RELEVANCE FILTER"
    pr2_1.font.name = FONT_MONO
    pr2_1.font.size = Pt(10)
    pr2_1.font.bold = True
    pr2_1.font.color.rgb = TEXT_SILVER

    pr2_2 = tf_r2.add_paragraph()
    pr2_2.text = "Anti-PR Rejection Engine"
    pr2_2.font.name = FONT_SANS
    pr2_2.font.size = Pt(18)
    pr2_2.font.bold = True
    pr2_2.font.color.rgb = TEXT_WHITE
    pr2_2.space_before = Pt(4)

    pr2_3 = tf_r2.add_paragraph()
    pr2_3.text = "Rejects staff portraits, press conferences, and office photos. Fixed the Derek Wang portrait bug by enforcing astronomical keyword scoring."
    pr2_3.font.name = FONT_SANS
    pr2_3.font.size = Pt(12)
    pr2_3.font.color.rgb = TEXT_WHITE
    pr2_3.space_before = Pt(8)

    # =========================================================================
    # SLIDE 5: Swiss UI Architecture (Two-Box Split Screen)
    # =========================================================================
    slide5 = prs.slides.add_slide(blank_layout)
    set_black_bg(slide5)
    add_swiss_header(slide5, "05 / 07  ·  INTERFACE DESIGN", "Two-Box Split Screen", "Strict Swiss grid layout balancing optical telemetry with live dialogue.")

    box_w5 = Inches(5.5)
    box_h5 = Inches(3.4)

    # Box 1 Frame
    add_swiss_panel(slide5, Inches(1.0), Inches(2.55), box_w5, box_h5)
    tb_b1 = slide5.shapes.add_textbox(Inches(1.3), Inches(2.8), box_w5 - Inches(0.6), box_h5 - Inches(0.5))
    tf_b1 = tb_b1.text_frame
    tf_b1.word_wrap = True

    p_b1_tag = tf_b1.paragraphs[0]
    p_b1_tag.text = "BOX 01  ·  CELESTIAL VIEWPORT"
    p_b1_tag.font.name = FONT_MONO
    p_b1_tag.font.size = Pt(10)
    p_b1_tag.font.bold = True
    p_b1_tag.font.color.rgb = TEXT_SILVER

    p_b1_h = tf_b1.add_paragraph()
    p_b1_h.text = "Unobstructed Optical Telemetry"
    p_b1_h.font.name = FONT_SANS
    p_b1_h.font.size = Pt(20)
    p_b1_h.font.bold = True
    p_b1_h.font.color.rgb = TEXT_WHITE
    p_b1_h.space_before = Pt(6)

    b1_pts = [
        "Cinema-grade frame dedicated to celestial photography",
        "Minimalist Swiss caption: Target, Distance, Mission Summary",
        "Fullscreen expansion with floating speech-caption protection",
        "Eliminated all developer tags, badges, and bracket status labels"
    ]
    for pt in b1_pts:
        p = tf_b1.add_paragraph()
        p.text = f"•  {pt}"
        p.font.name = FONT_SANS
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_WHITE
        p.space_before = Pt(6)

    # Box 2 Frame
    add_swiss_panel(slide5, Inches(6.83), Inches(2.55), box_w5, box_h5)
    tb_b2 = slide5.shapes.add_textbox(Inches(7.13), Inches(2.8), box_w5 - Inches(0.6), box_h5 - Inches(0.5))
    tf_b2 = tb_b2.text_frame
    tf_b2.word_wrap = True

    p_b2_tag = tf_b2.paragraphs[0]
    p_b2_tag.text = "BOX 02  ·  LIVE DIALOGUE"
    p_b2_tag.font.name = FONT_MONO
    p_b2_tag.font.size = Pt(10)
    p_b2_tag.font.bold = True
    p_b2_tag.font.color.rgb = TEXT_SILVER

    p_b2_h = tf_b2.add_paragraph()
    p_b2_h.text = "Persistent Conversation Stream"
    p_b2_h.font.name = FONT_SANS
    p_b2_h.font.size = Pt(20)
    p_b2_h.font.bold = True
    p_b2_h.font.color.rgb = TEXT_WHITE
    p_b2_h.space_before = Pt(6)

    b2_pts = [
        "Permanent side-by-side chat stream never hidden behind modals",
        "Real-time typewriter streaming synchronized with voice audio",
        "Distinct alignment: User speech on right, AstroSage on left",
        "Dynamic status cues for Listening, Exploring, and Speaking"
    ]
    for pt in b2_pts:
        p = tf_b2.add_paragraph()
        p.text = f"•  {pt}"
        p.font.name = FONT_SANS
        p.font.size = Pt(12)
        p.font.color.rgb = TEXT_WHITE
        p.space_before = Pt(6)

    # Command Capsule Frame at Bottom
    add_swiss_panel(slide5, Inches(1.0), Inches(6.15), Inches(11.333), Inches(0.85))
    tb_dock = slide5.shapes.add_textbox(Inches(1.3), Inches(6.25), Inches(10.7), Inches(0.65))
    tf_dock = tb_dock.text_frame
    tf_dock.word_wrap = True

    p_d1 = tf_dock.paragraphs[0]
    p_d1.text = "COMMAND CAPSULE"
    p_d1.font.name = FONT_MONO
    p_d1.font.size = Pt(10)
    p_d1.font.bold = True
    p_d1.font.color.rgb = TEXT_SILVER

    p_d2 = tf_dock.add_paragraph()
    p_d2.text = "Unified floating dock: Voice Toggle (VOICE / MUTE)  ·  Live Audio Waveform  ·  Text Query Bar  ·  Instant STOP Button"
    p_d2.font.name = FONT_SANS
    p_d2.font.size = Pt(12)
    p_d2.font.color.rgb = TEXT_WHITE
    p_d2.space_before = Pt(2)

    # =========================================================================
    # SLIDE 6: Native Desktop Packaging
    # =========================================================================
    slide6 = prs.slides.add_slide(blank_layout)
    set_black_bg(slide6)
    add_swiss_header(slide6, "06 / 07  ·  PACKAGING", "Zero-Friction Desktop Delivery", "Unified architecture packaged into a single Mac application.")

    deploy_cols = [
        (
            "01",
            "UNIFIED SERVER",
            "Single Process",
            "Eliminated the split Vite dev server. FastAPI serves both the WebSocket audio pipeline and the static React SPA directly on port 8000."
        ),
        (
            "02",
            "NATIVE APP",
            "AstroSage.app",
            "Packaged into a single native macOS application bundle in /Applications. Launches in dedicated standalone window mode without browser tabs or URL bars."
        ),
        (
            "03",
            "AUTO DAEMON",
            "macOS Launchd",
            "Background service boots automatically with macOS. Users simply click the AstroSage app icon—zero terminal commands required."
        )
    ]

    for i, (num, tag, h_title, body) in enumerate(deploy_cols):
        cx = Inches(1.0) + i * (card_w2 + Inches(0.34))
        cy = Inches(2.55)
        add_swiss_panel(slide6, cx, cy, card_w2, card_h2)

        tb = slide6.shapes.add_textbox(cx + Inches(0.3), cy + Inches(0.3), card_w2 - Inches(0.6), card_h2 - Inches(0.6))
        tf = tb.text_frame
        tf.word_wrap = True

        pt = tf.paragraphs[0]
        pt.text = f"{num}  ·  {tag}"
        pt.font.name = FONT_MONO
        pt.font.size = Pt(10)
        pt.font.bold = True
        pt.font.color.rgb = TEXT_SILVER

        ph = tf.add_paragraph()
        ph.text = h_title
        ph.font.name = FONT_SANS
        ph.font.size = Pt(22)
        ph.font.bold = True
        ph.font.color.rgb = TEXT_WHITE
        ph.space_before = Pt(12)

        pb = tf.add_paragraph()
        pb.text = body
        pb.font.name = FONT_SANS
        pb.font.size = Pt(13)
        pb.font.color.rgb = TEXT_WHITE
        pb.space_before = Pt(14)

    # =========================================================================
    # SLIDE 7: Live Demonstration
    # =========================================================================
    slide7 = prs.slides.add_slide(blank_layout)
    set_black_bg(slide7)
    add_swiss_header(slide7, "07 / 07  ·  LIVE DEMO", "Ready for Exploration", "Three spoken interactions to showcase in the live demo.")

    demos = [
        (
            "01",
            "'Show me Saturn'",
            "Loads Cassini's high-resolution portrait in the Viewport while AstroSage explains its ring dynamics and storm systems in natural speech."
        ),
        (
            "02",
            "'Let us talk about space'",
            "Directly resolves to the James Webb Deep Field survey without pulling administrative PR photos. Explains cosmic dawn galaxy formation."
        ),
        (
            "03",
            "Voice Barge-In",
            "Interrupt mid-sentence by speaking or clicking STOP. AstroSage instantly silences speech playback with zero latency and listens for your new query."
        )
    ]

    for i, (num, cmd, explanation) in enumerate(demos):
        cx = Inches(1.0) + i * (card_w2 + Inches(0.34))
        cy = Inches(2.55)
        add_swiss_panel(slide7, cx, cy, card_w2, Inches(3.4))

        tb = slide7.shapes.add_textbox(cx + Inches(0.3), cy + Inches(0.3), card_w2 - Inches(0.6), Inches(2.8))
        tf = tb.text_frame
        tf.word_wrap = True

        pt = tf.paragraphs[0]
        pt.text = f"PROMPT {num}"
        pt.font.name = FONT_MONO
        pt.font.size = Pt(10)
        pt.font.bold = True
        pt.font.color.rgb = TEXT_SILVER

        ph = tf.add_paragraph()
        ph.text = cmd
        ph.font.name = FONT_SANS
        ph.font.size = Pt(19)
        ph.font.bold = True
        ph.font.color.rgb = TEXT_WHITE
        ph.space_before = Pt(8)

        pe = tf.add_paragraph()
        pe.text = explanation
        pe.font.name = FONT_SANS
        pe.font.size = Pt(12.5)
        pe.font.color.rgb = TEXT_WHITE
        pe.space_before = Pt(12)

    # Status Footer Box
    add_swiss_panel(slide7, Inches(1.0), Inches(6.15), Inches(11.333), Inches(0.85))
    tb_foot = slide7.shapes.add_textbox(Inches(1.3), Inches(6.3), Inches(10.7), Inches(0.55))
    tf_f = tb_foot.text_frame
    tf_f.word_wrap = True
    pf = tf_f.paragraphs[0]
    pf.text = "ASTROSAGE  ·  100% LOCAL S2S  ·  APPLE SILICON METAL  ·  HTTP://LOCALHOST:8000"
    pf.font.name = FONT_MONO
    pf.font.size = Pt(11)
    pf.font.bold = True
    pf.font.color.rgb = TEXT_WHITE

    # Save PPTX
    prs.save("AstroSage_Presentation.pptx")
    print("Generated AstroSage_Presentation.pptx successfully with pure Swiss white typography.")

if __name__ == "__main__":
    build_swiss_deck()
