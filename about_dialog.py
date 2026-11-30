# -*- coding: utf-8 -*-
"""
About Dialog for Batch Clip Reproject & Buffer.
Presents developer profile, GeoSpatial Coding Lab branding, and social links.
"""

import os
import webbrowser

from qgis.PyQt.QtCore import QUrl
from qgis.PyQt.QtGui import QIcon, QPixmap
from qgis.PyQt.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from .qt_compat import (
    ALIGN_CENTER,
    FRAME_HLINE,
    KEEP_ASPECT_RATIO,
    NO_CONTEXT_HELP,
    POINTING_HAND_CURSOR,
    SMOOTH_TRANSFORMATION,
)


def safe_open_url(url):
    """Open URL in system default browser with Qt fallback."""
    try:
        webbrowser.open_new_tab(url)
    except Exception:
        from qgis.PyQt.QtGui import QDesktopServices

        QDesktopServices.openUrl(QUrl(url))


class AboutDialog(QDialog):
    """Developer & GeoSpatial Coding Lab About dialog."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About Developer - Batch Clip Reproject & Buffer")
        self.setFixedSize(450, 530)
        self.setWindowFlags(self.windowFlags() & ~NO_CONTEXT_HELP)

        self.plugin_dir = os.path.dirname(__file__)
        self.assets_dir = os.path.join(self.plugin_dir, "assets")
        logo_icon = os.path.join(self.assets_dir, "logo.png")
        if os.path.exists(logo_icon):
            self.setWindowIcon(QIcon(logo_icon))
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        # 1. Header with Logo & Title
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        logo_path = os.path.join(self.assets_dir, "logo.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(self.plugin_dir, "icon.png")
        if os.path.exists(logo_path):
            logo_lbl = QLabel()
            pix = QPixmap(logo_path).scaled(
                56, 56, KEEP_ASPECT_RATIO, SMOOTH_TRANSFORMATION
            )
            logo_lbl.setPixmap(pix)
            header_layout.addWidget(logo_lbl)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        app_title = QLabel("BATCH CLIP, REPROJECT & BUFFER")
        app_title.setStyleSheet("font-size: 14px; font-weight: 800; color: #0f172a;")
        title_box.addWidget(app_title)

        sub_brand = QLabel("CODING LAB • v1.0.0")
        sub_brand.setStyleSheet("font-size: 11px; font-weight: bold; color: #2563eb;")
        title_box.addWidget(sub_brand)

        tagline = QLabel("Automated Batch Clipping, CRS Unification & Buffering")
        tagline.setStyleSheet("font-size: 10px; color: #64748b;")
        title_box.addWidget(tagline)

        header_layout.addLayout(title_box)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # Divider
        line = QFrame()
        line.setFrameShape(FRAME_HLINE)
        line.setStyleSheet("color: #e2e8f0;")
        layout.addWidget(line)

        # 2. Developer Card
        card = QFrame()
        card.setObjectName("devCard")
        card.setStyleSheet(
            """
            QFrame#devCard {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 #f8fafc);
                border: 1px solid #cbd5e1;
                border-radius: 10px;
                padding: 12px;
            }
            """
        )
        c_layout = QVBoxLayout(card)
        c_layout.setSpacing(6)
        c_layout.setAlignment(ALIGN_CENTER)

        photo_path = os.path.join(self.assets_dir, "author_avatar.png")
        if not os.path.exists(photo_path):
            photo_path = os.path.join(self.assets_dir, "author_photo.jpg")

        if os.path.exists(photo_path):
            photo_lbl = QLabel()
            photo_lbl.setFixedSize(104, 104)
            pix_photo = QPixmap(photo_path).scaled(
                100, 100, KEEP_ASPECT_RATIO, SMOOTH_TRANSFORMATION
            )
            photo_lbl.setPixmap(pix_photo)
            photo_lbl.setAlignment(ALIGN_CENTER)
            c_layout.addWidget(photo_lbl, alignment=ALIGN_CENTER)

        name_lbl = QLabel("Ankur Verma")
        name_lbl.setStyleSheet("font-size: 15px; font-weight: bold; color: #1e293b;")
        name_lbl.setAlignment(ALIGN_CENTER)
        c_layout.addWidget(name_lbl)

        role_lbl = QLabel("GIS Instructor & Geospatial Developer")
        role_lbl.setStyleSheet("font-size: 11px; font-weight: 600; color: #0284c7;")
        role_lbl.setAlignment(ALIGN_CENTER)
        c_layout.addWidget(role_lbl)

        org_lbl = QLabel("Founder, GeoSpatial Coding Lab")
        org_lbl.setStyleSheet("font-size: 11px; color: #475569;")
        org_lbl.setAlignment(ALIGN_CENTER)
        c_layout.addWidget(org_lbl)

        desc_lbl = QLabel(
            "Dedicated to GIS automation, Python for geospatial workflows, and smart mapping tools."
        )
        desc_lbl.setStyleSheet("font-size: 10px; color: #64748b;")
        desc_lbl.setWordWrap(True)
        desc_lbl.setAlignment(ALIGN_CENTER)
        c_layout.addWidget(desc_lbl)

        layout.addWidget(card)

        # 3. Social Link Buttons
        links_label = QLabel("Connect & Follow Coding Lab:")
        links_label.setStyleSheet("font-size: 11px; font-weight: bold; color: #334155;")
        layout.addWidget(links_label)

        links_layout = QHBoxLayout()
        links_layout.setSpacing(8)

        yt_btn = QPushButton(" YouTube")
        yt_icon = os.path.join(self.assets_dir, "icon_youtube.png")
        if os.path.exists(yt_icon):
            yt_btn.setIcon(QIcon(yt_icon))
        yt_btn.setMinimumHeight(34)
        yt_btn.setCursor(POINTING_HAND_CURSOR)
        yt_btn.setStyleSheet(
            """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ef4444, stop:1 #dc2626);
                color: white; font-weight: bold; font-size: 11px;
                border: 1px solid #b91c1c; border-bottom: 3px solid #991b1b;
                border-radius: 6px; padding: 4px 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f87171, stop:1 #ef4444);
            }
            QPushButton:pressed { border-bottom: 1px solid #991b1b; margin-top: 2px; }
            """
        )
        yt_btn.clicked.connect(
            lambda: safe_open_url("https://youtube.com/@ankur77383?si=Mbk6wqpp8KsIzXIE")
        )
        links_layout.addWidget(yt_btn)

        li_btn = QPushButton(" LinkedIn")
        li_icon = os.path.join(self.assets_dir, "icon_linkedin.png")
        if os.path.exists(li_icon):
            li_btn.setIcon(QIcon(li_icon))
        li_btn.setMinimumHeight(34)
        li_btn.setCursor(POINTING_HAND_CURSOR)
        li_btn.setStyleSheet(
            """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0284c7, stop:1 #0369a1);
                color: white; font-weight: bold; font-size: 11px;
                border: 1px solid #075985; border-bottom: 3px solid #0c4a6e;
                border-radius: 6px; padding: 4px 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #38bdf8, stop:1 #0284c7);
            }
            QPushButton:pressed { border-bottom: 1px solid #0c4a6e; margin-top: 2px; }
            """
        )
        li_btn.clicked.connect(
            lambda: safe_open_url("https://www.linkedin.com/in/ankur-verma-748449376")
        )
        links_layout.addWidget(li_btn)

        web_btn = QPushButton(" Website")
        web_icon = os.path.join(self.assets_dir, "icon_web.png")
        if os.path.exists(web_icon):
            web_btn.setIcon(QIcon(web_icon))
        web_btn.setMinimumHeight(34)
        web_btn.setCursor(POINTING_HAND_CURSOR)
        web_btn.setStyleSheet(
            """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #10b981, stop:1 #059669);
                color: white; font-weight: bold; font-size: 11px;
                border: 1px solid #047857; border-bottom: 3px solid #065f46;
                border-radius: 6px; padding: 4px 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #34d399, stop:1 #10b981);
            }
            QPushButton:pressed { border-bottom: 1px solid #065f46; margin-top: 2px; }
            """
        )
        web_btn.clicked.connect(
            lambda: safe_open_url(
                "https://ankurverma8295077383-star.github.io/_GIS_SOURCE_SITE_ANKUR_VERMA/"
            )
        )
        links_layout.addWidget(web_btn)

        layout.addLayout(links_layout)

        btn_close = QPushButton("Close")
        btn_close.setMinimumHeight(28)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)
