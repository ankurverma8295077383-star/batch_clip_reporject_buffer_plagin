# -*- coding: utf-8 -*-
"""QGIS Plugin lifecycle class for Batch Clip Reproject & Buffer."""

import os

from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from .ui_dialog import BatchToolsDialog


class BatchToolsPlugin:
    """Registers toolbar icon and menu entry in QGIS."""

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.action = None
        self.dialog = None
        self.menu_name = "&Batch Clip Reproject && Buffer"

    def initGui(self):
        icon_path = os.path.join(self.plugin_dir, "icon.png")
        icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()

        self.action = QAction(
            icon,
            "Batch Clip, Reproject & Buffer",
            self.iface.mainWindow(),
        )
        self.action.setStatusTip(
            "Open Batch Clip, Batch Reproject (SHP/GDB/TIFF), and Batch Buffer tool"
        )
        self.action.triggered.connect(self.run)

        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToVectorMenu(self.menu_name, self.action)

    def unload(self):
        if self.action is not None:
            self.iface.removePluginVectorMenu(self.menu_name, self.action)
            self.iface.removeToolBarIcon(self.action)
            self.action = None
        if self.dialog is not None:
            self.dialog.close()
            self.dialog = None

    def run(self):
        if self.dialog is None:
            self.dialog = BatchToolsDialog(
                self.iface, parent=self.iface.mainWindow()
            )
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
