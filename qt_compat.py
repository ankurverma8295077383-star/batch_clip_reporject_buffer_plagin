# -*- coding: utf-8 -*-
"""PyQt5 / PyQt6 compatibility helpers for QGIS 3.x and 4.x."""

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QAbstractItemView, QDialogButtonBox, QFrame, QMessageBox

# Alignment flags
ALIGN_LEFT = getattr(Qt, "AlignLeft", None) or Qt.AlignmentFlag.AlignLeft
ALIGN_RIGHT = getattr(Qt, "AlignRight", None) or Qt.AlignmentFlag.AlignRight
ALIGN_CENTER = getattr(Qt, "AlignCenter", None) or Qt.AlignmentFlag.AlignCenter

# Window flags & cursors & pixmap flags
NO_CONTEXT_HELP = (
    getattr(Qt, "WindowContextHelpButtonHint", None)
    or Qt.WindowType.WindowContextHelpButtonHint
)
KEEP_ASPECT_RATIO = (
    getattr(Qt, "KeepAspectRatio", None) or Qt.AspectRatioMode.KeepAspectRatio
)
SMOOTH_TRANSFORMATION = (
    getattr(Qt, "SmoothTransformation", None)
    or Qt.TransformationMode.SmoothTransformation
)
POINTING_HAND_CURSOR = (
    getattr(Qt, "PointingHandCursor", None) or Qt.CursorShape.PointingHandCursor
)

# Frame shape
FRAME_HLINE = getattr(QFrame, "HLine", None) or QFrame.Shape.HLine
FRAME_NO = getattr(QFrame, "NoFrame", None) or QFrame.Shape.NoFrame

# Selection mode
EXTENDED_SELECTION = (
    getattr(QAbstractItemView, "ExtendedSelection", None)
    or QAbstractItemView.SelectionMode.ExtendedSelection
)

# Standard buttons
MSG_OK = getattr(QMessageBox, "Ok", None) or QMessageBox.StandardButton.Ok
MSG_YES = getattr(QMessageBox, "Yes", None) or QMessageBox.StandardButton.Yes
MSG_NO = getattr(QMessageBox, "No", None) or QMessageBox.StandardButton.No

BTN_CLOSE = (
    getattr(QDialogButtonBox, "Close", None) or QDialogButtonBox.StandardButton.Close
)

# Item data role
USER_ROLE = getattr(Qt, "UserRole", None) or Qt.ItemDataRole.UserRole


def exec_dialog(dlg):
    """Execute a Qt dialog compatibly across PyQt5 and PyQt6."""
    if hasattr(dlg, "exec"):
        return dlg.exec()
    return dlg.exec_()
