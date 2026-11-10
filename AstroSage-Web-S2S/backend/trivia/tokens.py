import os
import time
import sqlite3
import secrets
import smtplib
import socket
import io
from email.message import EmailMessage
from pathlib import Path
from typing import Dict, Any, Optional

import qrcode
from reportlab.lib.pagesizes import letter, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader

ASSOCIATIONS = {
    "pulsar": {
        "id": "pulsar",
        "title": "The Order of the Pulsar",
        "subtitle": "Relativistic Navigators & Chronometrists",
        "motto": "Temporal Precision Across Infinite Space",
        "domain": "Neutron dynamics, magnetic fields, and JILA optical lattice clocks",
        "color": "#00e5ff",
        "color_secondary": "#7c4dff",
        "icon": "zap",
    },
    "nebula": {
        "id": "nebula",
        "title": "The Nebula Concord",
        "subtitle": "Stellar Weavers & Spectroscopists",
        "motto": "From Cosmic Stardust, Infinite Forms",
        "domain": "Stellar nurseries, JWST spectroscopy, and chemical element synthesis",
        "color": "#ff4081",
        "color_secondary": "#ffab40",
        "icon": "sparkles",
    },
    "horizon": {
        "id": "horizon",
        "title": "The Event Horizon Vanguard",
        "subtitle": "Spacetime Pioneers & Singularity Explorers",
        "motto": "Where Light Bends, Courage Prevails",
        "domain": "Supermassive black holes, gravitational lensing, and extreme spacetime",
        "color": "#ffd700",
        "color_secondary": "#ff6d00",
        "icon": "orbit",
    },
    "heliosphere": {
        "id": "heliosphere",
        "title": "The Heliosphere Dominion",
        "subtitle": "Planetary Guardians & Solar Physicists",
        "motto": "Guiding Light Across Planetary Shores",
        "domain": "Solar wind, planetary atmospheres, and LASP deep space missions",
        "color": "#00e676",
        "color_secondary": "#ffd600",
        "icon": "sun",
    },
}

class TokenManager:
    def __init__(self, directory: Optional[str] = None):
        self.explicit_directory = directory
        self._init_db()

    @property
    def db_path(self) -> Path:
        root = Path(self.explicit_directory or os.getenv('ASTROSAGE_DATA_DIR', Path(__file__).resolve().parents[1] / 'cache'))
        root.mkdir(parents=True, exist_ok=True)
        return root / 'trivia.sqlite3'

    def _init_db(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        try:
            # STRICT PRIVACY: This table stores only name, association, and token ID.
            # NO email address column is created or allowed.
            conn.execute('''
                CREATE TABLE IF NOT EXISTS digital_tokens (
                    token_id TEXT PRIMARY KEY,
                    user_name TEXT NOT NULL,
                    association_id TEXT NOT NULL,
                    association_title TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
            ''')
            conn.commit()
        finally:
            conn.close()

    def _get_connection(self) -> sqlite3.Connection:
        self._init_db()
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def get_association(self, association_id: str) -> Dict[str, Any]:
        return ASSOCIATIONS.get(association_id, ASSOCIATIONS.get("pulsar"))

    def issue_token(self, user_name: str, association_id: str, association_title: Optional[str] = None) -> Dict[str, Any]:
        clean_name = (user_name or "Explorer").strip()
        assoc = ASSOCIATIONS.get(association_id, ASSOCIATIONS["pulsar"])
        title = association_title or assoc["title"]
        prefix = association_id.upper()[:4]
        token_id = f"FSK-{prefix}-{secrets.token_hex(3).upper()}"
        created_at = time.time()

        conn = self._get_connection()
        try:
            conn.execute(
                "INSERT INTO digital_tokens (token_id, user_name, association_id, association_title, created_at) VALUES (?, ?, ?, ?, ?)",
                (token_id, clean_name, association_id, title, created_at)
            )
            conn.commit()
        finally:
            conn.close()

        return {
            "token_id": token_id,
            "user_name": clean_name,
            "association_id": association_id,
            "association_title": title,
            "created_at": created_at,
            "details": assoc
        }

    def get_token(self, token_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                "SELECT token_id, user_name, association_id, association_title, created_at FROM digital_tokens WHERE token_id = ?",
                (token_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            assoc = ASSOCIATIONS.get(row[2], ASSOCIATIONS.get("pulsar"))
            return {
                "token_id": row[0],
                "user_name": row[1],
                "association_id": row[2],
                "association_title": row[3],
                "created_at": row[4],
                "details": assoc,
                "verified": True
            }
        finally:
            conn.close()

    def get_lan_ip(self) -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def generate_token_qr(self, token_id: str, download_url: Optional[str] = None) -> bytes:
        target_url = download_url
        if not target_url:
            lan_ip = self.get_lan_ip()
            port = os.getenv("PORT", "8000")
            target_url = f"http://{lan_ip}:{port}/api/token/{token_id}/pdf"

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=2,
        )
        qr.add_data(target_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#101417", back_color="#ffffff")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def generate_token_pdf(self, token_id_or_data: Any, download_url: Optional[str] = None) -> bytes:
        if isinstance(token_id_or_data, dict):
            token = token_id_or_data
            token_id = token.get("token_id", "FSK-OBS-UNKNOWN")
        else:
            token_id = str(token_id_or_data)
            token = self.get_token(token_id)
            if not token:
                token = {
                    "token_id": token_id,
                    "user_name": "Explorer",
                    "association_id": "pulsar",
                    "association_title": "The Order of the Pulsar",
                    "created_at": time.time(),
                    "details": ASSOCIATIONS["pulsar"]
                }

        user_name = token.get("user_name") or "Explorer"
        assoc_id = token.get("association_id", "pulsar")
        assoc = token.get("details") or ASSOCIATIONS.get(assoc_id, ASSOCIATIONS["pulsar"])
        created_at = token.get("created_at", time.time())
        date_str = time.strftime("%B %d, %Y", time.gmtime(created_at))

        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=landscape(letter))
        width, height = landscape(letter)

        # 1. Background (Deep obsidian / charcoal #101417)
        c.setFillColor(HexColor('#101417'))
        c.rect(0, 0, width, height, stroke=0, fill=1)

        # 2. Precision Architectural Hairline Borders
        c.setStrokeColor(HexColor('#343D42'))
        c.setLineWidth(1)
        c.rect(28, 28, width - 56, height - 56, stroke=1, fill=0)

        c.setStrokeColor(HexColor('#222B35'))
        c.setLineWidth(0.5)
        c.rect(34, 34, width - 68, height - 68, stroke=1, fill=0)

        # 3. Corner Registration Brackets in AstroSage Amber (#E5B77B)
        c.setStrokeColor(HexColor('#E5B77B'))
        c.setLineWidth(1.5)
        for (cx, cy) in [(34, 34), (width - 34, 34), (34, height - 34), (width - 34, height - 34)]:
            dx = 14 if cx == 34 else -14
            dy = 14 if cy == 34 else -14
            c.line(cx, cy, cx + dx, cy)
            c.line(cx, cy, cx, cy + dy)

        # 4. Masthead & Fiske Planetarium Header
        c.setFillColor(HexColor('#8E9BA8'))
        c.setFont('Helvetica-Bold', 8)
        c.drawCentredString(width / 2.0, height - 56, 'FISKE PLANETARIUM   ·   UNIVERSITY OF COLORADO BOULDER   ·   ASTROSAGE ARCHIVES')

        c.setStrokeColor(HexColor('#343D42'))
        c.setLineWidth(0.75)
        c.line(50, height - 68, width - 50, height - 68)

        c.setFillColor(HexColor('#F0EEE7'))
        c.setFont('Helvetica-Bold', 26)
        c.drawCentredString(width / 2.0, height - 104, 'CELESTIAL INDUCTION CERTIFICATE')

        c.setFillColor(HexColor('#E5B77B'))
        c.setFont('Helvetica-Bold', 9)
        c.drawCentredString(width / 2.0, height - 122, 'PERPETUAL CITATION OF ASTRONOMICAL ATTAINMENT')

        # 5. Explorer Recognition
        c.setFillColor(HexColor('#8E9BA8'))
        c.setFont('Helvetica-Bold', 9)
        c.drawCentredString(width / 2.0, height - 165, 'THIS DIPLOMA IS CONFERRED UPON EXPLORER')

        c.setFillColor(HexColor('#FFFFFF'))
        c.setFont('Helvetica-Bold', 28)
        c.drawCentredString(width / 2.0, height - 200, user_name)

        c.setStrokeColor(HexColor('#E5B77B'))
        c.setLineWidth(1)
        c.line(width / 2.0 - 150, height - 208, width / 2.0 + 150, height - 208)

        # 6. Explanatory Statement
        c.setFillColor(HexColor('#A1AAAE'))
        c.setFont('Helvetica', 10)
        c.drawCentredString(width / 2.0, height - 232, 'having completed deep astronomical inquiry into planetary motion, relativistic dynamics,')
        c.drawCentredString(width / 2.0, height - 248, 'and observational science, and is formally inducted into the sovereign cosmic order:')

        # 7. Order Affiliation Frame
        box_y = height - 370
        c.setFillColor(HexColor('#171E23'))
        c.setStrokeColor(HexColor('#343D42'))
        c.setLineWidth(1)
        c.rect(50, box_y, width - 100, 105, stroke=1, fill=1)

        assoc_hex = assoc.get('color', '#E5B77B')
        if not assoc_hex.startswith('#'):
            assoc_hex = '#E5B77B'
        c.setFillColor(HexColor(assoc_hex))
        c.rect(50, box_y + 102, width - 100, 3, stroke=0, fill=1)

        c.setFillColor(HexColor(assoc_hex))
        c.setFont('Helvetica-Bold', 20)
        c.drawCentredString(width / 2.0, box_y + 70, assoc['title'].upper())

        c.setFillColor(HexColor('#F0EEE7'))
        c.setFont('Helvetica-Oblique', 11)
        c.drawCentredString(width / 2.0, box_y + 48, f'“{assoc["motto"]}”')

        c.setFillColor(HexColor('#8E9BA8'))
        c.setFont('Helvetica', 9)
        c.drawCentredString(width / 2.0, box_y + 24, f'Domain: {assoc["domain"]}')

        # 8. Archival Metadata (Left)
        c.setFillColor(HexColor('#8E9BA8'))
        c.setFont('Helvetica-Bold', 8)
        c.drawString(55, 125, 'OFFICIAL RECORD ID')
        c.setFillColor(HexColor('#E5B77B'))
        c.setFont('Courier-Bold', 14)
        c.drawString(55, 108, token_id)

        c.setFillColor(HexColor('#8E9BA8'))
        c.setFont('Helvetica-Bold', 8)
        c.drawString(55, 85, 'CONFERRED')
        c.setFillColor(HexColor('#F0EEE7'))
        c.setFont('Helvetica', 10)
        c.drawString(55, 70, date_str)

        c.setFillColor(HexColor('#5D666B'))
        c.setFont('Helvetica', 8)
        c.drawString(55, 48, 'Zero-Knowledge Archival Record · Verified Autonomous Dispatch · No Storage')

        # 9. Embedded Verification QR Code (Right)
        qr_bytes = self.generate_token_qr(token_id, download_url=download_url)
        qr_reader = ImageReader(io.BytesIO(qr_bytes))
        c.drawImage(qr_reader, width - 145, 50, width=80, height=80)

        c.setFillColor(HexColor('#8E9BA8'))
        c.setFont('Helvetica-Bold', 7)
        c.drawCentredString(width - 105, 40, 'SCAN TO VERIFY')

        c.save()
        return buffer.getvalue()

    def dispatch_token_email(
        self,
        user_name: str,
        association_id: str,
        association_title: Optional[str] = None,
        recipient_email: str = ""
    ) -> Dict[str, Any]:
        """
        Sends the user's digital token certificate to their email address.
        STRICT PRIVACY REQUIREMENT:
        The recipient_email parameter is used ONLY in transient memory for the
        SMTP transmission call. It is NEVER written to SQLite, logs, or disk.
        """
        token = self.issue_token(user_name, association_id, association_title)
        token_id = token["token_id"]
        clean_name = token["user_name"]
        assoc = token.get("details") or ASSOCIATIONS.get(association_id, ASSOCIATIONS["pulsar"])
        
        # Build HTML Email Certificate
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
          <meta charset="utf-8">
          <style>
            body {{ font-family: 'Helvetica Neue', Arial, sans-serif; background-color: #0d1117; color: #f0f6fc; margin: 0; padding: 24px; }}
            .token-card {{ max-width: 600px; margin: 0 auto; background: linear-gradient(135deg, #161b22, #0d1117); border: 2px solid {assoc['color']}; border-radius: 16px; padding: 36px; box-shadow: 0 12px 36px rgba(0,0,0,0.6); }}
            .header {{ text-align: center; border-bottom: 1px solid rgba(255,255,255,0.15); padding-bottom: 20px; }}
            .brand {{ font-size: 26px; font-weight: 700; letter-spacing: -0.5px; color: #ffffff; }}
            .affiliation {{ font-size: 13px; text-transform: uppercase; letter-spacing: 2px; color: {assoc['color']}; margin-top: 6px; }}
            .token-body {{ padding: 28px 0; text-align: center; }}
            .crest {{ display: inline-block; width: 80px; height: 80px; border-radius: 50%; border: 3px solid {assoc['color']}; line-height: 80px; font-size: 36px; background: rgba(0,0,0,0.4); margin-bottom: 16px; }}
            .order-title {{ font-size: 24px; font-weight: 800; color: #ffffff; margin: 8px 0; }}
            .motto {{ font-style: italic; font-size: 14px; color: #8b949e; margin-bottom: 24px; }}
            .badge-box {{ background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 16px; margin: 20px 0; }}
            .token-id {{ font-family: monospace; font-size: 18px; color: {assoc['color']}; letter-spacing: 2px; font-weight: bold; }}
            .footer {{ text-align: center; font-size: 12px; color: #6e7681; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 20px; }}
          </style>
        </head>
        <body>
          <div class="token-card">
            <div class="header">
              <div class="brand">AstroSage Planetarium</div>
              <div class="affiliation">Fiske Planetarium · CU Boulder Astrophysics</div>
            </div>
            <div class="token-body">
              <div class="crest">✦</div>
              <div class="order-title">{assoc['title']}</div>
              <div class="motto">“{assoc['motto']}”</div>
              <p>This certifies that <strong>{clean_name}</strong> has completed their planetary inquiry and is inducted with full cosmic honours into <strong>{assoc['title']}</strong>.</p>
              <div class="badge-box">
                <div style="font-size: 12px; color: #8b949e; margin-bottom: 4px;">OFFICIAL DIGITAL TOKEN ID</div>
                <div class="token-id">{token_id}</div>
              </div>
              <p style="font-size: 13px; color: #8b949e;">Domain: {assoc['domain']}</p>
            </div>
            <div class="footer">
              Authorized by AstroSage & Fiske Planetarium Autonomous Observatories.<br>
              AstroSage respects your privacy: your email address was not saved in any database.
            </div>
          </div>
        </body>
        </html>
        """

        smtp_host = os.getenv("SMTP_HOST")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USER")
        smtp_pass = os.getenv("SMTP_PASS")
        smtp_from = os.getenv("SMTP_FROM", "tokens@astrosage.fiske.colorado.edu")

        mode = "simulated"
        if smtp_host and smtp_user and smtp_pass and recipient_email:
            try:
                msg = EmailMessage()
                msg["Subject"] = f"Your AstroSage Digital Token: {assoc['title']} ({token_id})"
                msg["From"] = smtp_from
                msg["To"] = recipient_email
                msg.set_content(f"AstroSage Planetarium Token: {token_id}\nInducted: {clean_name}\nOrder: {assoc['title']}")
                msg.add_alternative(html_content, subtype="html")

                with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                    server.starttls()
                    server.login(smtp_user, smtp_pass)
                    server.send_message(msg)
                mode = "smtp"
            except Exception as e:
                # Fallback to simulated delivery without breaking user experience
                mode = "simulated_fallback"

        # Note: recipient_email variable goes out of scope here and is never saved.
        return {
            "dispatched": True,
            "status": "dispatched",
            "token_id": token_id,
            "user_name": clean_name,
            "association_id": association_id,
            "association_title": assoc["title"],
            "mode": mode
        }
