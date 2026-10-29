import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Color Palette: Swiss Deep Space Minimalism
    BG_COLOR = RGBColor(5, 6, 10)         # Deep Obsidian Void
    CARD_BG = RGBColor(12, 14, 22)        # Frosted Charcoal Card
    CARD_BORDER = RGBColor(30, 36, 52)    # Subtle Starlight Border
    TEXT_WHITE = RGBColor(248, 250, 252)  # Pure Starlight White
    TEXT_MUTED = RGBColor(148, 163, 184)  # Cool Slate Grey
    TEXT_FAINT = RGBColor(100, 116, 139)  # Subtle Grid Grey
    CYAN_ACCENT = RGBColor(0, 240, 255)   # Optical Cyan
    CYAN_MUTED = RGBColor(56, 189, 248)   # Light Cyan
    EMERALD = RGBColor(52, 211, 153)      # Ready / Success
    ROSE_ACCENT = RGBColor(244, 63, 94)   # Active Mic / Alert

    def set_slide_bg(slide):
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = BG_COLOR

    def add_header(slide, tag_text, title_text, subtitle_text):
        # Monospace Tag / Category
        tag_box = slide.shapes.add_textbox(Inches(0.9), Inches(0.6), Inches(11.5), Inches(0.35))
        tf = tag_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = f"●  {tag_text}"
        p.font.name = "SF Mono"
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = CYAN_ACCENT

        # Headline
        title_box = slide.shapes.add_textbox(Inches(0.9), Inches(0.95), Inches(11.5), Inches(0.75))
        tf2 = title_box.text_frame
        tf2.word_wrap = True
        tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
        p2 = tf2.paragraphs[0]
        p2.text = title_text
        p2.font.name = "Helvetica Neue"
        p2.font.size = Pt(32)
        p2.font.bold = True
        p2.font.color.rgb = TEXT_WHITE

        # Subtitle
        if subtitle_text:
            sub_box = slide.shapes.add_textbox(Inches(0.9), Inches(1.68), Inches(11.5), Inches(0.45))
            tf3 = sub_box.text_frame
            tf3.word_wrap = True
            tf3.margin_left = tf3.margin_top = tf3.margin_right = tf3.margin_bottom = 0
            p3 = tf3.paragraphs[0]
            p3.text = subtitle_text
            p3.font.name = "Helvetica Neue"
            p3.font.size = Pt(14)
            p3.font.color.rgb = TEXT_MUTED

    def add_card(slide, left, top, width, height, fill_color=CARD_BG, border_color=CARD_BORDER):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
        if border_color:
            shape.line.color.rgb = border_color
            shape.line.width = Pt(1.2)
        else:
            shape.line.fill.background()
        return shape

    # =========================================================================
    # SLIDE 1: Hero / Title Slide
    # =========================================================================
    slide1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide1)

    # Optional background nebula texture on right
    if os.path.exists("AstroSage-Web-S2S/frontend/public/space-bg.jpg"):
        bg_img = slide1.shapes.add_picture("AstroSage-Web-S2S/frontend/public/space-bg.jpg", Inches(5.5), Inches(0.5), width=Inches(7.2))
        # Add subtle dark overlay to keep Swiss contrast
        overlay = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(0.5), Inches(7.2), Inches(6.5))
        overlay.fill.solid()
        overlay.fill.fore_color.rgb = BG_COLOR
        # Overlay line transparent
        overlay.line.fill.background()

    # Left Hero Typography
    tag1 = slide1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(7.0), Inches(0.4))
    tf = tag1.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "●  ON-DEVICE SPEECH-TO-SPEECH OBSERVATORY"
    p.font.name = "SF Mono"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = CYAN_ACCENT

    title1 = slide1.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(7.5), Inches(1.4))
    tf2 = title1.text_frame
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    p2.text = "ASTROSAGE"
    p2.font.name = "Helvetica Neue"
    p2.font.size = Pt(56)
    p2.font.bold = True
    p2.font.color.rgb = TEXT_WHITE

    sub1 = slide1.shapes.add_textbox(Inches(1.0), Inches(3.6), Inches(6.5), Inches(1.1))
    tf3 = sub1.text_frame
    tf3.word_wrap = True
    p3 = tf3.paragraphs[0]
    p3.text = "Autonomous Voice-Driven Astronomical Intelligence. Runs 100% locally on Apple Silicon Metal with real-time celestial visual telemetry."
    p3.font.name = "Helvetica Neue"
    p3.font.size = Pt(16)
    p3.font.color.rgb = TEXT_MUTED

    # 4 Status Badges in a Row
    badges = [
        ("LOCAL S2S", "Apple Silicon Metal", EMERALD),
        ("WHISPER STT", "Dysarthric Alignment", CYAN_MUTED),
        ("KOKORO TTS", "Natural Single Voice", TEXT_WHITE),
        ("NASA TELEMETRY", "Verified Optical CDN", CYAN_ACCENT),
    ]
    badge_w = Inches(2.65)
    badge_h = Inches(1.1)
    for i, (b_title, b_sub, b_color) in enumerate(badges):
        b_x = Inches(1.0) + i * (badge_w + Inches(0.3))
        b_y = Inches(5.5)
        add_card(slide1, b_x, b_y, badge_w, badge_h, CARD_BG, CARD_BORDER)

        tbox = slide1.shapes.add_textbox(b_x + Inches(0.2), b_y + Inches(0.18), badge_w - Inches(0.4), badge_h - Inches(0.36))
        btf = tbox.text_frame
        btf.word_wrap = True
        bp1 = btf.paragraphs[0]
        bp1.text = b_title
        bp1.font.name = "SF Mono"
        bp1.font.size = Pt(11)
        bp1.font.bold = True
        bp1.font.color.rgb = b_color

        bp2 = btf.add_paragraph()
        bp2.text = b_sub
        bp2.font.name = "Helvetica Neue"
        bp2.font.size = Pt(11)
        bp2.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 2: The Core Challenge & Vision
    # =========================================================================
    slide2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide2)
    add_header(slide2, "01 // THE VISION & CHALLENGE", "Beyond Cloud AI Slop", "Why commercial voice assistants fail for astronomical exploration.")

    cards_data2 = [
        (
            "01",
            "Cloud Latency & Privacy",
            "Cloud speech-to-speech models impose 2,000ms+ roundtrip latency, expensive token metering, and upload private microphone feeds to external servers.",
            "Solution: 100% on-device Metal acceleration.",
            CYAN_ACCENT
        ),
        (
            "02",
            "Robotic Speech & Filler Words",
            "Generic chatbots speak with annoying filler sounds ('Ah', 'Um'), inconsistent alternating voices, and monotonous robotic cadences.",
            "Solution: Expressive, single-voice Kokoro engine.",
            TEXT_WHITE
        ),
        (
            "03",
            "The Visual Disconnect",
            "When users ask 'Show me Saturn', voice assistants simply recite text without projecting the true celestial imagery being discussed.",
            "Solution: Live synchronized NASA optical telemetry.",
            EMERALD
        )
    ]

    card_w2 = Inches(3.6)
    card_h2 = Inches(4.7)
    for i, (num, h_text, body_text, sol_text, acc_color) in enumerate(cards_data2):
        cx = Inches(0.9) + i * (card_w2 + Inches(0.35))
        cy = Inches(2.2)
        add_card(slide2, cx, cy, card_w2, card_h2)

        tb = slide2.shapes.add_textbox(cx + Inches(0.3), cy + Inches(0.3), card_w2 - Inches(0.6), card_h2 - Inches(0.6))
        ctf = tb.text_frame
        ctf.word_wrap = True

        p_num = ctf.paragraphs[0]
        p_num.text = f"// {num}"
        p_num.font.name = "SF Mono"
        p_num.font.size = Pt(12)
        p_num.font.bold = True
        p_num.font.color.rgb = acc_color

        p_h = ctf.add_paragraph()
        p_h.text = h_text
        p_h.font.name = "Helvetica Neue"
        p_h.font.size = Pt(18)
        p_h.font.bold = True
        p_h.font.color.rgb = TEXT_WHITE
        p_h.space_before = Pt(12)

        p_b = ctf.add_paragraph()
        p_b.text = body_text
        p_b.font.name = "Helvetica Neue"
        p_b.font.size = Pt(13)
        p_b.font.color.rgb = TEXT_MUTED
        p_b.space_before = Pt(14)

        p_sol = ctf.add_paragraph()
        p_sol.text = sol_text
        p_sol.font.name = "SF Mono"
        p_sol.font.size = Pt(11)
        p_sol.font.bold = True
        p_sol.font.color.rgb = acc_color
        p_sol.space_before = Pt(20)

    # =========================================================================
    # SLIDE 3: The Local Speech-to-Speech Architecture
    # =========================================================================
    slide3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide3)
    add_header(slide3, "02 // ARCHITECTURE", "End-to-End Local Execution", "High-performance pipeline orchestrated over a single WebSocket connection.")

    pipeline_steps = [
        ("PHASE 01", "Acoustic Capture", "Faster-Whisper STT", [
            "16kHz discrete PCM audio streaming",
            "Dysarthric phoneme normalization",
            "Instant cosmic target extraction"
        ], CYAN_ACCENT),
        ("PHASE 02", "Cosmic Reasoning", "AstroSage 8B Core", [
            "Apple Silicon Metal GPU acceleration",
            "Curated astrophysical knowledge base",
            "Concise, conversational persona"
        ], TEXT_WHITE),
        ("PHASE 03", "Neural Voice", "Kokoro TTS Engine", [
            "Consistent, natural single voice",
            "Real-time sentence chunk streaming",
            "Zero 'Ah' / robotic filler artefacts"
        ], EMERALD),
        ("PHASE 04", "Barge-In Control", "RMS Audio Interrupt", [
            "Live microphone energy thresholding",
            "Instant audio buffer invalidation",
            "Seamless conversational turn-taking"
        ], ROSE_ACCENT),
    ]

    pipe_w = Inches(2.7)
    pipe_h = Inches(4.7)
    for i, (ph, ph_title, engine_name, bullet_points, p_color) in enumerate(pipeline_steps):
        px = Inches(0.9) + i * (pipe_w + Inches(0.24))
        py = Inches(2.2)
        add_card(slide3, px, py, pipe_w, pipe_h)

        tb = slide3.shapes.add_textbox(px + Inches(0.25), py + Inches(0.25), pipe_w - Inches(0.5), pipe_h - Inches(0.5))
        ptf = tb.text_frame
        ptf.word_wrap = True

        p_ph = ptf.paragraphs[0]
        p_ph.text = ph
        p_ph.font.name = "SF Mono"
        p_ph.font.size = Pt(10)
        p_ph.font.bold = True
        p_ph.font.color.rgb = p_color

        p_title = ptf.add_paragraph()
        p_title.text = ph_title
        p_title.font.name = "Helvetica Neue"
        p_title.font.size = Pt(17)
        p_title.font.bold = True
        p_title.font.color.rgb = TEXT_WHITE
        p_title.space_before = Pt(6)

        p_eng = ptf.add_paragraph()
        p_eng.text = engine_name
        p_eng.font.name = "SF Mono"
        p_eng.font.size = Pt(11)
        p_eng.font.color.rgb = CYAN_MUTED
        p_eng.space_before = Pt(6)

        for pt in bullet_points:
            p_bullet = ptf.add_paragraph()
            p_bullet.text = f"•  {pt}"
            p_bullet.font.name = "Helvetica Neue"
            p_bullet.font.size = Pt(11.5)
            p_bullet.font.color.rgb = TEXT_MUTED
            p_bullet.space_before = Pt(10)

    # =========================================================================
    # SLIDE 4: Celestial Telemetry & Visual Verification
    # =========================================================================
    slide4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide4)
    add_header(slide4, "03 // VISUAL TELEMETRY", "Authentic Celestial Imagery", "Multi-stage verification guarantees only genuine astronomical data is projected.")

    # Left Column: Cassini Saturn Photo or Carina Nebula Card
    left_w = Inches(5.4)
    left_h = Inches(4.7)
    add_card(slide4, Inches(0.9), Inches(2.2), left_w, left_h)
    
    saturn_path = "presentation_assets/saturn.jpg"
    if os.path.exists(saturn_path):
        slide4.shapes.add_picture(saturn_path, Inches(1.15), Inches(2.45), width=Inches(4.9))

    # Caption box below Saturn photo
    cap_tb = slide4.shapes.add_textbox(Inches(1.15), Inches(5.6), Inches(4.9), Inches(1.1))
    captf = cap_tb.text_frame
    captf.word_wrap = True
    cp1 = captf.paragraphs[0]
    cp1.text = "SATURN // CASSINI ORBITER"
    cp1.font.name = "SF Mono"
    cp1.font.size = Pt(11)
    cp1.font.bold = True
    cp1.font.color.rgb = CYAN_ACCENT

    cp2 = captf.add_paragraph()
    cp2.text = "Target: Saturn System · Coordinates: RA 22h 30m · Distance: 9.5 AU (1.4B km)"
    cp2.font.name = "Helvetica Neue"
    cp2.font.size = Pt(11)
    cp2.font.color.rgb = TEXT_MUTED

    # Right Column: 2 Cards explaining the Verification Engine
    right_x = Inches(6.6)
    card_rw = Inches(5.8)
    card_rh = Inches(2.2)

    # Card 1: Verified NASA S3 Catalog
    add_card(slide4, right_x, Inches(2.2), card_rw, card_rh)
    tb_r1 = slide4.shapes.add_textbox(right_x + Inches(0.3), Inches(2.4), card_rw - Inches(0.6), card_rh - Inches(0.4))
    r1tf = tb_r1.text_frame
    r1tf.word_wrap = True
    rp1 = r1tf.paragraphs[0]
    rp1.text = "VERIFIED CELESTIAL CATALOG"
    rp1.font.name = "SF Mono"
    rp1.font.size = Pt(11)
    rp1.font.bold = True
    rp1.font.color.rgb = EMERALD

    rp2 = r1tf.add_paragraph()
    rp2.text = "Instant 0ms CDN Resolver for Iconic Cosmic Targets"
    rp2.font.name = "Helvetica Neue"
    rp2.font.size = Pt(15)
    rp2.font.bold = True
    rp2.font.color.rgb = TEXT_WHITE
    rp2.space_before = Pt(4)

    rp3 = r1tf.add_paragraph()
    rp3.text = "Permanent, verified Amazon S3 CDN assets for planets, nebulae, and deep fields (Jupiter, Milky Way, Saturn, Pillars of Creation, Webb Deep Field)."
    rp3.font.name = "Helvetica Neue"
    rp3.font.size = Pt(12)
    rp3.font.color.rgb = TEXT_MUTED
    rp3.space_before = Pt(6)

    # Card 2: Multi-Stage Anti-PR Rejection Filter
    add_card(slide4, right_x, Inches(4.7), card_rw, card_rh)
    tb_r2 = slide4.shapes.add_textbox(right_x + Inches(0.3), Inches(4.9), card_rw - Inches(0.6), card_rh - Inches(0.4))
    r2tf = tb_r2.text_frame
    r2tf.word_wrap = True
    rp2_1 = r2tf.paragraphs[0]
    rp2_1.text = "CELESTIAL RELEVANCE FILTER"
    rp2_1.font.name = "SF Mono"
    rp2_1.font.size = Pt(11)
    rp2_1.font.bold = True
    rp2_1.font.color.rgb = CYAN_ACCENT

    rp2_2 = r2tf.add_paragraph()
    rp2_2.text = "Anti-PR Blacklist & Positive Astronomical Scoring"
    rp2_2.font.name = "Helvetica Neue"
    rp2_2.font.size = Pt(15)
    rp2_2.font.bold = True
    rp2_2.font.color.rgb = TEXT_WHITE
    rp2_2.space_before = Pt(4)

    rp2_3 = r2tf.add_paragraph()
    rp2_3.text = "Eliminated irrelevant NASA administrative headshots (e.g. Derek Wang portrait issue fixed). Guarantees only deep-space bodies pass to the viewport."
    rp2_3.font.name = "Helvetica Neue"
    rp2_3.font.size = Pt(12)
    rp2_3.font.color.rgb = TEXT_MUTED
    rp2_3.space_before = Pt(6)

    # =========================================================================
    # SLIDE 5: Swiss UI/UX Design Architecture
    # =========================================================================
    slide5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide5)
    add_header(slide5, "04 // INTERFACE DESIGN", "Two-Box Split-Screen Architecture", "Award-winning Swiss design aesthetics engineered for focused cosmic exploration.")

    # Two Hero Boxes Side-by-Side
    box_w = Inches(5.6)
    box_h = Inches(3.6)

    # Box 1: Celestial Viewport
    add_card(slide5, Inches(0.9), Inches(2.2), box_w, box_h)
    tb_b1 = slide5.shapes.add_textbox(Inches(1.2), Inches(2.45), box_w - Inches(0.6), box_h - Inches(0.5))
    b1tf = tb_b1.text_frame
    b1tf.word_wrap = True
    bp1 = b1tf.paragraphs[0]
    bp1.text = "BOX 01  //  CELESTIAL VIEWPORT"
    bp1.font.name = "SF Mono"
    bp1.font.size = Pt(11)
    bp1.font.bold = True
    bp1.font.color.rgb = CYAN_ACCENT

    bp2 = b1tf.add_paragraph()
    bp2.text = "Unobstructed Optical Telemetry"
    bp2.font.name = "Helvetica Neue"
    bp2.font.size = Pt(18)
    bp2.font.bold = True
    bp2.font.color.rgb = TEXT_WHITE
    bp2.space_before = Pt(6)

    bullets_b1 = [
        "Cinema-grade high-resolution space photography frame",
        "Minimalist Swiss caption: Target, Distance, Mission Summary",
        "Fullscreen expansion with floating speech subtitle protection",
        "Zero developer clutter, badges, or military bracket tags"
    ]
    for b in bullets_b1:
        pb = b1tf.add_paragraph()
        pb.text = f"•  {b}"
        pb.font.name = "Helvetica Neue"
        pb.font.size = Pt(12)
        pb.font.color.rgb = TEXT_MUTED
        pb.space_before = Pt(6)

    # Box 2: Live Conversation
    add_card(slide5, Inches(6.8), Inches(2.2), box_w, box_h)
    tb_b2 = slide5.shapes.add_textbox(Inches(7.1), Inches(2.45), box_w - Inches(0.6), box_h - Inches(0.5))
    b2tf = tb_b2.text_frame
    b2tf.word_wrap = True
    bp2_1 = b2tf.paragraphs[0]
    bp2_1.text = "BOX 02  //  LIVE CONVERSATION"
    bp2_1.font.name = "SF Mono"
    bp2_1.font.size = Pt(11)
    bp2_1.font.bold = True
    bp2_1.font.color.rgb = EMERALD

    bp2_2 = b2tf.add_paragraph()
    bp2_2.text = "Real-Time Interactive Dialogue"
    bp2_2.font.name = "Helvetica Neue"
    bp2_2.font.size = Pt(18)
    bp2_2.font.bold = True
    bp2_2.font.color.rgb = TEXT_WHITE
    bp2_2.space_before = Pt(6)

    bullets_b2 = [
        "Persistent side-by-side chat stream never hidden behind modals",
        "Live typewriter text streaming in real time as voice plays",
        "Clear demarcation: User speech on right, AstroSage on left",
        "Dynamic status cues for Listening, Exploring, and Speaking"
    ]
    for b in bullets_b2:
        pb = b2tf.add_paragraph()
        pb.text = f"•  {b}"
        pb.font.name = "Helvetica Neue"
        pb.font.size = Pt(12)
        pb.font.color.rgb = TEXT_MUTED
        pb.space_before = Pt(6)

    # Bottom Full-Width Capsule Card
    capsule_w = Inches(11.5)
    capsule_h = Inches(0.95)
    add_card(slide5, Inches(0.9), Inches(6.05), capsule_w, capsule_h, RGBColor(8, 10, 16), CYAN_MUTED)

    tb_cap = slide5.shapes.add_textbox(Inches(1.2), Inches(6.15), capsule_w - Inches(0.6), capsule_h - Inches(0.2))
    captf2 = tb_cap.text_frame
    captf2.word_wrap = True
    cp = captf2.paragraphs[0]
    cp.text = "UNIFIED FLOATING COMMAND CAPSULE"
    cp.font.name = "SF Mono"
    cp.font.size = Pt(11)
    cp.font.bold = True
    cp.font.color.rgb = TEXT_WHITE

    cp_sub = captf2.add_paragraph()
    cp_sub.text = "High-contrast Voice Button (VOICE / MUTE)  ·  Live Audio Waveform  ·  Text Query Bar  ·  One-Click STOP Button"
    cp_sub.font.name = "Helvetica Neue"
    cp_sub.font.size = Pt(11.5)
    cp_sub.font.color.rgb = CYAN_ACCENT

    # =========================================================================
    # SLIDE 6: Unified Packaging & Delivery
    # =========================================================================
    slide6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide6)
    add_header(slide6, "05 // PACKAGING & DEPLOYMENT", "Zero-Friction Desktop Experience", "Packaged into a single native Mac application and automated background service.")

    deploy_cards = [
        (
            "SINGLE SERVER",
            "Unified FastAPI Architecture",
            "Eliminated the split Vite dev server requirement. A single FastAPI instance simultaneously serves the production React SPA and WebSocket audio pipeline on port 8000.",
            CYAN_ACCENT
        ),
        (
            "NATIVE APP",
            "/Applications/AstroSage.app",
            "Packaged into a single macOS application bundle. Launches in a dedicated standalone window with custom app icon and zero browser tabs or URL bars.",
            TEXT_WHITE
        ),
        (
            "AUTO DAEMON",
            "macOS Launchd Integration",
            "Installed background service (com.astrosage.server) boots automatically with macOS. Users never have to open a terminal or run commands manually.",
            EMERALD
        )
    ]

    card_w6 = Inches(3.6)
    card_h6 = Inches(4.7)
    for i, (tag, h_title, body, tag_color) in enumerate(deploy_cards):
        cx = Inches(0.9) + i * (card_w6 + Inches(0.35))
        cy = Inches(2.2)
        add_card(slide6, cx, cy, card_w6, card_h6)

        tb = slide6.shapes.add_textbox(cx + Inches(0.3), cy + Inches(0.3), card_w6 - Inches(0.6), card_h6 - Inches(0.6))
        ctf = tb.text_frame
        ctf.word_wrap = True

        ptag = ctf.paragraphs[0]
        ptag.text = f"// {tag}"
        ptag.font.name = "SF Mono"
        ptag.font.size = Pt(11)
        ptag.font.bold = True
        ptag.font.color.rgb = tag_color

        ph = ctf.add_paragraph()
        ph.text = h_title
        ph.font.name = "Helvetica Neue"
        ph.font.size = Pt(18)
        ph.font.bold = True
        ph.font.color.rgb = TEXT_WHITE
        ph.space_before = Pt(10)

        pb = ctf.add_paragraph()
        pb.text = body
        pb.font.name = "Helvetica Neue"
        pb.font.size = Pt(13)
        pb.font.color.rgb = TEXT_MUTED
        pb.space_before = Pt(14)

    # =========================================================================
    # SLIDE 7: Live Demonstration & Demo Prompts
    # =========================================================================
    slide7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(slide7)
    add_header(slide7, "06 // LIVE DEMO", "Observing the Cosmos in Real Time", "Ready for live spoken demonstration.")

    demo_prompts = [
        (
            "PROMPT 01",
            "'Show me Saturn'",
            "Triggers the Cassini Orbiter verified portrait, displaying golden cloud bands and icy rings while AstroSage explains its ring dynamics.",
            CYAN_ACCENT
        ),
        (
            "PROMPT 02",
            "'Let us talk about space'",
            "Directly resolves to the James Webb Deep Field survey (SMACS 0723), discussing galaxy formation at cosmic dawn with zero PR filler.",
            EMERALD
        ),
        (
            "PROMPT 03",
            "Voice Barge-In Interrupt",
            "Speak mid-sentence while AstroSage is talking or tap STOP. Audio immediately silences with zero latency and listens for your new query.",
            ROSE_ACCENT
        )
    ]

    card_w7 = Inches(3.6)
    card_h7 = Inches(3.4)
    for i, (tag, cmd, explanation, p_color) in enumerate(demo_prompts):
        cx = Inches(0.9) + i * (card_w7 + Inches(0.35))
        cy = Inches(2.2)
        add_card(slide7, cx, cy, card_w7, card_h7)

        tb = slide7.shapes.add_textbox(cx + Inches(0.3), cy + Inches(0.3), card_w7 - Inches(0.6), card_h7 - Inches(0.6))
        ctf = tb.text_frame
        ctf.word_wrap = True

        ptag = ctf.paragraphs[0]
        ptag.text = tag
        ptag.font.name = "SF Mono"
        ptag.font.size = Pt(11)
        ptag.font.bold = True
        ptag.font.color.rgb = p_color

        pcmd = ctf.add_paragraph()
        pcmd.text = cmd
        pcmd.font.name = "Helvetica Neue"
        pcmd.font.size = Pt(17)
        pcmd.font.bold = True
        pcmd.font.color.rgb = TEXT_WHITE
        pcmd.space_before = Pt(8)

        pexp = ctf.add_paragraph()
        pexp.text = explanation
        pexp.font.name = "Helvetica Neue"
        pexp.font.size = Pt(12.5)
        pexp.font.color.rgb = TEXT_MUTED
        pexp.space_before = Pt(12)

    # Demo Status Banner at bottom
    stat_card = add_card(slide7, Inches(0.9), Inches(5.85), Inches(11.5), Inches(0.9), CARD_BG, CYAN_ACCENT)
    tb_stat = slide7.shapes.add_textbox(Inches(1.2), Inches(6.0), Inches(11.0), Inches(0.6))
    stf = tb_stat.text_frame
    stf.word_wrap = True
    sp1 = stf.paragraphs[0]
    sp1.text = "●  ASTROSAGE SERVER RUNNING: http://localhost:8000  ·  APP: /Applications/AstroSage.app"
    sp1.font.name = "SF Mono"
    sp1.font.size = Pt(11.5)
    sp1.font.bold = True
    sp1.font.color.rgb = CYAN_ACCENT

    # Save presentation
    output_filename = "AstroSage_Presentation.pptx"
    prs.save(output_filename)
    print(f"Successfully generated {output_filename}")

if __name__ == "__main__":
    create_presentation()
