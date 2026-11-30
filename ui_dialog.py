# -*- coding: utf-8 -*-
"""Main tabbed dialog UI for Batch Clip, Reproject & Buffer plugin."""

import os

from qgis.PyQt.QtCore import pyqtSignal
from qgis.PyQt.QtGui import QIcon, QPixmap
from qgis.PyQt.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsMapLayerProxyModel,
    QgsProject,
)
from qgis.gui import QgsMapLayerComboBox, QgsProjectionSelectionWidget

from .processors import (
    BatchItem,
    discover_vector_sources,
    list_gdb_layers,
    run_batch_buffer,
    run_batch_clip,
    run_batch_reproject,
)
from .about_dialog import AboutDialog
from .qt_compat import (
    ALIGN_RIGHT,
    EXTENDED_SELECTION,
    FRAME_NO,
    KEEP_ASPECT_RATIO,
    SMOOTH_TRANSFORMATION,
    USER_ROLE,
    exec_dialog,
)


class BatchToolsDialog(QDialog):
    """Tabbed dialog providing Batch Clip, Batch Reproject, and Batch Buffer."""

    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self._cancelled = False
        self._running = False
        self._reproject_items = []

        self.setWindowTitle("Batch Clip, Reproject & Buffer")
        self.setMinimumSize(620, 560)
        self.resize(720, 610)

        plugin_dir = os.path.dirname(__file__)
        self._logo_path = os.path.join(plugin_dir, "assets", "logo.png")
        if not os.path.exists(self._logo_path):
            self._logo_path = os.path.join(plugin_dir, "icon.png")
        if os.path.exists(self._logo_path):
            self.setWindowIcon(QIcon(self._logo_path))

        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)

        # Top header with right-upper "Coding Lab Tool" + Logo
        header_row = QHBoxLayout()
        header_row.setContentsMargins(2, 0, 2, 4)

        title_lbl = QLabel("Batch Geoprocessing Suite")
        title_lbl.setStyleSheet("font-size: 13px; font-weight: bold; color: #0f172a;")
        header_row.addWidget(title_lbl)
        header_row.addStretch()

        brand_lbl = QLabel("Coding Lab Tool")
        brand_lbl.setStyleSheet(
            "font-size: 12px; font-weight: 800; color: #1d4ed8; padding-right: 6px;"
        )
        brand_lbl.setAlignment(ALIGN_RIGHT)
        header_row.addWidget(brand_lbl)

        if os.path.exists(self._logo_path):
            logo_lbl = QLabel()
            pix = QPixmap(self._logo_path).scaled(
                34, 34, KEEP_ASPECT_RATIO, SMOOTH_TRANSFORMATION
            )
            logo_lbl.setPixmap(pix)
            header_row.addWidget(logo_lbl)

        root.addLayout(header_row)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_clip_tab(), "Batch Clip")
        self.tabs.addTab(self._build_reproject_tab(), "Batch Reproject")
        self.tabs.addTab(self._build_buffer_tab(), "Batch Buffer")
        root.addWidget(self.tabs, stretch=0)

        # Shared progress & log area
        log_group = QGroupBox("Progress && Log")
        log_layout = QVBoxLayout(log_group)
        log_layout.setContentsMargins(8, 6, 8, 6)
        log_layout.setSpacing(5)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        log_layout.addWidget(self.progress_bar)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(65)
        self.log_box.setMaximumHeight(110)
        log_layout.addWidget(self.log_box)

        btn_row = QHBoxLayout()
        self.btn_clear_log = QPushButton("Clear Log")
        self.btn_clear_log.clicked.connect(self.log_box.clear)
        self.btn_about = QPushButton("About")
        self.btn_about.clicked.connect(self._open_about)
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._on_cancel)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)

        btn_row.addWidget(self.btn_clear_log)
        btn_row.addWidget(self.btn_about)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_close)
        log_layout.addLayout(btn_row)

        root.addWidget(log_group, stretch=1)

    # ------------------------------------------------------------------
    # Tab 1: Batch Clip
    # ------------------------------------------------------------------
    def _build_clip_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Input group
        in_group = QGroupBox("1. Input Vector Source (SHP Folder or .GDB)")
        in_layout = QVBoxLayout(in_group)

        row = QHBoxLayout()
        self.clip_input_edit = QLineEdit()
        self.clip_input_edit.setPlaceholderText(
            "Select a folder with .shp files or a .gdb folder..."
        )
        self.clip_input_edit.textChanged.connect(self._update_clip_count)
        btn_folder = QPushButton("Browse Folder (SHP)")
        btn_folder.clicked.connect(
            lambda: self._browse_folder(self.clip_input_edit, "Select Shapefile Folder")
        )
        btn_gdb = QPushButton("Browse .GDB")
        btn_gdb.clicked.connect(lambda: self._browse_gdb(self.clip_input_edit))
        row.addWidget(self.clip_input_edit)
        row.addWidget(btn_folder)
        row.addWidget(btn_gdb)
        in_layout.addLayout(row)

        sub_row = QHBoxLayout()
        self.clip_recursive_chk = QCheckBox("Include subfolders (SHP folder mode)")
        self.clip_recursive_chk.toggled.connect(self._update_clip_count)
        self.clip_count_lbl = QLabel("No source selected.")
        sub_row.addWidget(self.clip_recursive_chk)
        sub_row.addStretch()
        sub_row.addWidget(self.clip_count_lbl)
        in_layout.addLayout(sub_row)
        layout.addWidget(in_group)

        # Boundary group
        bnd_group = QGroupBox("2. Clip Boundary")
        bnd_layout = QVBoxLayout(bnd_group)

        self.clip_use_loaded_rb = QRadioButton("Use loaded QGIS layer:")
        self.clip_use_file_rb = QRadioButton("Browse boundary file (.shp / .gpkg / .geojson):")
        self.clip_use_file_rb.setChecked(True)

        self.clip_layer_combo = QgsMapLayerComboBox()
        self.clip_layer_combo.setFilters(QgsMapLayerProxyModel.PolygonLayer)
        self.clip_layer_combo.setEnabled(False)

        file_row = QHBoxLayout()
        self.clip_boundary_edit = QLineEdit()
        self.clip_boundary_edit.setPlaceholderText("Select clip boundary file...")
        btn_bnd = QPushButton("Browse Boundary...")
        btn_bnd.clicked.connect(self._browse_boundary_file)
        file_row.addWidget(self.clip_boundary_edit)
        file_row.addWidget(btn_bnd)

        self.clip_use_loaded_rb.toggled.connect(self._toggle_clip_boundary_mode)

        bnd_layout.addWidget(self.clip_use_loaded_rb)
        bnd_layout.addWidget(self.clip_layer_combo)
        bnd_layout.addWidget(self.clip_use_file_rb)
        bnd_layout.addLayout(file_row)
        layout.addWidget(bnd_group)

        # Output group
        out_group = QGroupBox("3. Output Settings")
        out_form = QFormLayout(out_group)

        out_row = QHBoxLayout()
        self.clip_output_edit = QLineEdit()
        self.clip_output_edit.setPlaceholderText("Select output folder...")
        btn_out = QPushButton("Browse...")
        btn_out.clicked.connect(
            lambda: self._browse_folder(self.clip_output_edit, "Select Output Folder")
        )
        out_row.addWidget(self.clip_output_edit)
        out_row.addWidget(btn_out)
        out_form.addRow("Output Folder:", out_row)

        self.clip_prefix_edit = QLineEdit("Clipped_")
        out_form.addRow("Filename Prefix:", self.clip_prefix_edit)

        opt_row = QHBoxLayout()
        self.clip_skip_empty_chk = QCheckBox("Skip empty outputs (0 features)")
        self.clip_skip_empty_chk.setChecked(True)
        self.clip_fix_geom_chk = QCheckBox("Fix geometries before clipping")
        self.clip_add_map_chk = QCheckBox("Add results to map")
        self.clip_add_map_chk.setChecked(True)
        opt_row.addWidget(self.clip_skip_empty_chk)
        opt_row.addWidget(self.clip_fix_geom_chk)
        opt_row.addWidget(self.clip_add_map_chk)
        out_form.addRow("Options:", opt_row)
        layout.addWidget(out_group)

        self.btn_run_clip = QPushButton("Run Batch Clip")
        self.btn_run_clip.setMinimumHeight(34)
        self.btn_run_clip.clicked.connect(self._run_clip)
        layout.addWidget(self.btn_run_clip)

        return tab

    # ------------------------------------------------------------------
    # Tab 2: Batch Reproject
    # ------------------------------------------------------------------
    def _build_reproject_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        in_group = QGroupBox("1. Input Layers (SHP, .GDB Feature Classes, GeoTIFF)")
        in_layout = QVBoxLayout(in_group)

        btn_bar = QHBoxLayout()
        btn_add_shp = QPushButton("+ Add Shapefiles (.shp)")
        btn_add_shp.clicked.connect(self._reproj_add_shp)
        btn_add_tif = QPushButton("+ Add GeoTIFFs (.tif)")
        btn_add_tif.clicked.connect(self._reproj_add_tif)
        btn_add_gdb = QPushButton("+ Add .GDB")
        btn_add_gdb.clicked.connect(self._reproj_add_gdb)
        btn_remove = QPushButton("Remove Selected")
        btn_remove.clicked.connect(self._reproj_remove_selected)
        btn_clear = QPushButton("Clear All")
        btn_clear.clicked.connect(self._reproj_clear)

        for b in (btn_add_shp, btn_add_tif, btn_add_gdb, btn_remove, btn_clear):
            btn_bar.addWidget(b)
        in_layout.addLayout(btn_bar)

        self.reproj_list = QListWidget()
        self.reproj_list.setSelectionMode(EXTENDED_SELECTION)
        self.reproj_list.setMinimumHeight(130)
        in_layout.addWidget(self.reproj_list)

        self.reproj_count_lbl = QLabel("0 items queued.")
        in_layout.addWidget(self.reproj_count_lbl)
        layout.addWidget(in_group)

        crs_group = QGroupBox("2. Target Coordinate Reference System (CRS)")
        crs_form = QFormLayout(crs_group)

        self.reproj_target_crs = QgsProjectionSelectionWidget()
        project_crs = QgsProject.instance().crs()
        if project_crs.isValid():
            self.reproj_target_crs.setCrs(project_crs)
        else:
            self.reproj_target_crs.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        crs_form.addRow("Target CRS (all outputs):", self.reproj_target_crs)

        self.reproj_assume_chk = QCheckBox("Assume CRS if input CRS is missing:")
        self.reproj_assume_chk.setChecked(True)
        self.reproj_assume_crs = QgsProjectionSelectionWidget()
        self.reproj_assume_crs.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        self.reproj_assume_chk.toggled.connect(self.reproj_assume_crs.setEnabled)
        crs_form.addRow(self.reproj_assume_chk, self.reproj_assume_crs)
        layout.addWidget(crs_group)

        out_group = QGroupBox("3. Output Settings")
        out_form = QFormLayout(out_group)

        out_row = QHBoxLayout()
        self.reproj_output_edit = QLineEdit()
        self.reproj_output_edit.setPlaceholderText("Select output folder...")
        btn_out = QPushButton("Browse...")
        btn_out.clicked.connect(
            lambda: self._browse_folder(self.reproj_output_edit, "Select Output Folder")
        )
        out_row.addWidget(self.reproj_output_edit)
        out_row.addWidget(btn_out)
        out_form.addRow("Output Folder:", out_row)

        self.reproj_suffix_edit = QLineEdit("_reproj")
        out_form.addRow("Filename Suffix:", self.reproj_suffix_edit)

        self.reproj_add_map_chk = QCheckBox("Add results to map")
        self.reproj_add_map_chk.setChecked(True)
        out_form.addRow("Options:", self.reproj_add_map_chk)
        layout.addWidget(out_group)

        self.btn_run_reproj = QPushButton("Run Batch Reproject")
        self.btn_run_reproj.setMinimumHeight(34)
        self.btn_run_reproj.clicked.connect(self._run_reproject)
        layout.addWidget(self.btn_run_reproj)

        return tab

    # ------------------------------------------------------------------
    # Tab 3: Batch Buffer
    # ------------------------------------------------------------------
    def _build_buffer_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        in_group = QGroupBox("1. Input Vector Source (SHP Folder or .GDB)")
        in_layout = QVBoxLayout(in_group)

        row = QHBoxLayout()
        self.buf_input_edit = QLineEdit()
        self.buf_input_edit.setPlaceholderText(
            "Select a folder with .shp files or a .gdb folder..."
        )
        self.buf_input_edit.textChanged.connect(self._update_buf_count)
        btn_folder = QPushButton("Browse Folder (SHP)")
        btn_folder.clicked.connect(
            lambda: self._browse_folder(self.buf_input_edit, "Select Shapefile Folder")
        )
        btn_gdb = QPushButton("Browse .GDB")
        btn_gdb.clicked.connect(lambda: self._browse_gdb(self.buf_input_edit))
        row.addWidget(self.buf_input_edit)
        row.addWidget(btn_folder)
        row.addWidget(btn_gdb)
        in_layout.addLayout(row)

        sub_row = QHBoxLayout()
        self.buf_recursive_chk = QCheckBox("Include subfolders (SHP folder mode)")
        self.buf_recursive_chk.toggled.connect(self._update_buf_count)
        self.buf_count_lbl = QLabel("No source selected.")
        sub_row.addWidget(self.buf_recursive_chk)
        sub_row.addStretch()
        sub_row.addWidget(self.buf_count_lbl)
        in_layout.addLayout(sub_row)
        layout.addWidget(in_group)

        param_group = QGroupBox("2. Buffer Parameters")
        param_form = QFormLayout(param_group)

        dist_row = QHBoxLayout()
        self.buf_dist_spin = QDoubleSpinBox()
        self.buf_dist_spin.setRange(0.0001, 10000000.0)
        self.buf_dist_spin.setDecimals(4)
        self.buf_dist_spin.setValue(100.0)
        self.buf_unit_combo = QComboBox()
        self.buf_unit_combo.addItems(
            ["Meters", "Kilometers", "Feet", "Miles", "Layer Units"]
        )
        dist_row.addWidget(self.buf_dist_spin)
        dist_row.addWidget(self.buf_unit_combo)
        param_form.addRow("Distance:", dist_row)

        self.buf_segments_spin = QSpinBox()
        self.buf_segments_spin.setRange(1, 100)
        self.buf_segments_spin.setValue(5)
        param_form.addRow("Segments:", self.buf_segments_spin)

        self.buf_cap_combo = QComboBox()
        self.buf_cap_combo.addItems(["Round", "Flat", "Square"])
        param_form.addRow("End Cap Style:", self.buf_cap_combo)

        self.buf_dissolve_chk = QCheckBox("Dissolve buffer result")
        param_form.addRow("", self.buf_dissolve_chk)
        layout.addWidget(param_group)

        out_group = QGroupBox("3. Output Settings")
        out_form = QFormLayout(out_group)

        out_row = QHBoxLayout()
        self.buf_output_edit = QLineEdit()
        self.buf_output_edit.setPlaceholderText("Select output folder...")
        btn_out = QPushButton("Browse...")
        btn_out.clicked.connect(
            lambda: self._browse_folder(self.buf_output_edit, "Select Output Folder")
        )
        out_row.addWidget(self.buf_output_edit)
        out_row.addWidget(btn_out)
        out_form.addRow("Output Folder:", out_row)

        self.buf_suffix_edit = QLineEdit("_buf")
        out_form.addRow("Filename Suffix:", self.buf_suffix_edit)

        self.buf_add_map_chk = QCheckBox("Add results to map")
        self.buf_add_map_chk.setChecked(True)
        out_form.addRow("Options:", self.buf_add_map_chk)
        layout.addWidget(out_group)

        self.btn_run_buf = QPushButton("Run Batch Buffer")
        self.btn_run_buf.setMinimumHeight(34)
        self.btn_run_buf.clicked.connect(self._run_buffer)
        layout.addWidget(self.btn_run_buf)

        return tab

    # ------------------------------------------------------------------
    # Browse & UI Helpers
    # ------------------------------------------------------------------
    def _browse_folder(self, line_edit: QLineEdit, title: str):
        folder = QFileDialog.getExistingDirectory(self, title, line_edit.text() or "")
        if folder:
            line_edit.setText(os.path.normpath(folder))

    def _browse_gdb(self, line_edit: QLineEdit):
        folder = QFileDialog.getExistingDirectory(
            self, "Select File Geodatabase (.gdb folder)", line_edit.text() or ""
        )
        if folder:
            norm = os.path.normpath(folder)
            if not norm.lower().endswith(".gdb"):
                QMessageBox.warning(
                    self,
                    "Not a .gdb",
                    "Selected folder does not end with '.gdb'. Please select a valid .gdb directory.",
                )
                return
            line_edit.setText(norm)

    def _browse_boundary_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Clip Boundary Layer",
            self.clip_boundary_edit.text() or "",
            "Vector Layers (*.shp *.gpkg *.geojson *.json);;All Files (*.*)",
        )
        if path:
            self.clip_boundary_edit.setText(os.path.normpath(path))
            self.clip_use_file_rb.setChecked(True)

    def _toggle_clip_boundary_mode(self, use_loaded: bool):
        self.clip_layer_combo.setEnabled(use_loaded)
        self.clip_boundary_edit.setEnabled(not use_loaded)

    def _update_clip_count(self):
        self._update_source_count(
            self.clip_input_edit.text(),
            self.clip_recursive_chk.isChecked(),
            self.clip_count_lbl,
        )

    def _update_buf_count(self):
        self._update_source_count(
            self.buf_input_edit.text(),
            self.buf_recursive_chk.isChecked(),
            self.buf_count_lbl,
        )

    def _update_source_count(self, path: str, recursive: bool, label: QLabel):
        path = path.strip()
        if not path:
            label.setText("No source selected.")
            return
        try:
            items = discover_vector_sources(path, recursive=recursive)
            kind = "feature classes in .gdb" if path.lower().endswith(".gdb") else "shapefiles"
            label.setText(f"Found {len(items)} {kind}.")
        except Exception as exc:
            label.setText(f"Error: {exc}")

    # ------------------------------------------------------------------
    # Reproject List Management
    # ------------------------------------------------------------------
    def _reproj_add_shp(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Shapefiles", "", "Shapefiles (*.shp)"
        )
        for f in files:
            norm = os.path.normpath(f)
            name = os.path.splitext(os.path.basename(norm))[0]
            self._add_reproj_item(BatchItem(kind="vector", name=name, uri=norm))

    def _reproj_add_tif(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select GeoTIFF Rasters", "", "GeoTIFF (*.tif *.tiff)"
        )
        for f in files:
            norm = os.path.normpath(f)
            name = os.path.splitext(os.path.basename(norm))[0]
            self._add_reproj_item(BatchItem(kind="raster", name=name, uri=norm))

    def _reproj_add_gdb(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select File Geodatabase (.gdb folder)"
        )
        if not folder:
            return
        norm = os.path.normpath(folder)
        if not norm.lower().endswith(".gdb"):
            QMessageBox.warning(
                self, "Not a .gdb", "Please select a folder ending with '.gdb'."
            )
            return
        try:
            layers = list_gdb_layers(norm)
            if not layers:
                QMessageBox.information(
                    self, "Empty .gdb", "No vector feature classes found in this .gdb."
                )
                return
            for name, uri in layers:
                self._add_reproj_item(BatchItem(kind="vector", name=name, uri=uri))
        except Exception as exc:
            QMessageBox.critical(self, "GDB Error", str(exc))

    def _add_reproj_item(self, item: BatchItem):
        existing_uris = {x.uri.lower() for x in self._reproject_items}
        if item.uri.lower() in existing_uris:
            return
        self._reproject_items.append(item)
        tag = "RASTER" if item.kind == "raster" else "VECTOR"
        lw_item = QListWidgetItem(f"[{tag}] {item.name}  —  {item.uri}")
        lw_item.setData(USER_ROLE, item.uri)
        self.reproj_list.addItem(lw_item)
        self._refresh_reproj_count()

    def _reproj_remove_selected(self):
        selected = self.reproj_list.selectedItems()
        if not selected:
            return
        uris_to_remove = {s.data(USER_ROLE) for s in selected}
        self._reproject_items = [
            x for x in self._reproject_items if x.uri not in uris_to_remove
        ]
        for s in selected:
            row = self.reproj_list.row(s)
            self.reproj_list.takeItem(row)
        self._refresh_reproj_count()

    def _reproj_clear(self):
        self._reproject_items.clear()
        self.reproj_list.clear()
        self._refresh_reproj_count()

    def _refresh_reproj_count(self):
        vec = sum(1 for x in self._reproject_items if x.kind == "vector")
        ras = sum(1 for x in self._reproject_items if x.kind == "raster")
        self.reproj_count_lbl.setText(
            f"{len(self._reproject_items)} items queued ({vec} vector, {ras} raster)."
        )

    # ------------------------------------------------------------------
    # Execution & Logging
    # ------------------------------------------------------------------
    def _log(self, text: str):
        self.log_box.append(text)
        QApplication.processEvents()

    def _update_progress(self, current: int, total: int):
        if total > 0:
            self.progress_bar.setMaximum(total)
            self.progress_bar.setValue(current)
        QApplication.processEvents()

    def _set_running(self, running: bool):
        self._running = running
        self._cancelled = False
        self.btn_cancel.setEnabled(running)
        self.btn_run_clip.setEnabled(not running)
        self.btn_run_reproj.setEnabled(not running)
        self.btn_run_buf.setEnabled(not running)

    def _on_cancel(self):
        if self._running:
            self._cancelled = True
            self._log("Cancelling after current layer...")

    def _open_about(self):
        dlg = AboutDialog(self)
        exec_dialog(dlg)

    def _add_outputs_to_map(self, paths):
        project = QgsProject.instance()
        for p in paths:
            ext = os.path.splitext(p)[1].lower()
            name = os.path.splitext(os.path.basename(p))[0]
            if ext in (".tif", ".tiff"):
                self.iface.addRasterLayer(p, name)
            else:
                self.iface.addVectorLayer(p, name, "ogr")

    # ------------------------------------------------------------------
    # Run Handlers
    # ------------------------------------------------------------------
    def _run_clip(self):
        src = self.clip_input_edit.text().strip()
        out_dir = self.clip_output_edit.text().strip()
        if not src:
            QMessageBox.warning(self, "Missing Input", "Please select an input SHP folder or .gdb.")
            return
        if not out_dir:
            QMessageBox.warning(self, "Missing Output", "Please select an output folder.")
            return

        if self.clip_use_loaded_rb.isChecked():
            boundary = self.clip_layer_combo.currentLayer()
            if boundary is None:
                QMessageBox.warning(self, "Missing Boundary", "Please select a loaded polygon layer.")
                return
        else:
            boundary = self.clip_boundary_edit.text().strip()
            if not boundary or not os.path.exists(boundary):
                QMessageBox.warning(self, "Missing Boundary", "Please select a valid boundary file.")
                return

        try:
            items = discover_vector_sources(src, recursive=self.clip_recursive_chk.isChecked())
        except Exception as exc:
            QMessageBox.critical(self, "Input Error", str(exc))
            return

        if not items:
            QMessageBox.information(self, "No Layers", "No vector layers found in the selected source.")
            return

        self._set_running(True)
        self.progress_bar.setValue(0)
        self._log(f"=== Starting Batch Clip ({len(items)} layers) ===")

        try:
            ok, skipped, errors, out_paths = run_batch_clip(
                items=items,
                boundary_source=boundary,
                output_folder=out_dir,
                prefix=self.clip_prefix_edit.text() or "Clipped_",
                fix_geometries=self.clip_fix_geom_chk.isChecked(),
                skip_empty=self.clip_skip_empty_chk.isChecked(),
                cancel_check=lambda: self._cancelled,
                log_cb=self._log,
                progress_cb=self._update_progress,
            )
            if self.clip_add_map_chk.isChecked() and out_paths:
                self._add_outputs_to_map(out_paths)
            self._log(
                f"=== Batch Clip Done: {ok} clipped, {skipped} empty skipped, {len(errors)} errors ==="
            )
        finally:
            self._set_running(False)

    def _run_reproject(self):
        if not self._reproject_items:
            QMessageBox.warning(self, "No Inputs", "Please add at least one SHP, .GDB, or TIFF input.")
            return
        out_dir = self.reproj_output_edit.text().strip()
        if not out_dir:
            QMessageBox.warning(self, "Missing Output", "Please select an output folder.")
            return
        target_crs = self.reproj_target_crs.crs()
        if not target_crs.isValid():
            QMessageBox.warning(self, "Invalid CRS", "Please select a valid Target CRS.")
            return

        assume_crs = (
            self.reproj_assume_crs.crs() if self.reproj_assume_chk.isChecked() else None
        )

        self._set_running(True)
        self.progress_bar.setValue(0)
        self._log(
            f"=== Starting Batch Reproject ({len(self._reproject_items)} items -> {target_crs.authid()}) ==="
        )

        try:
            ok, errors, out_paths = run_batch_reproject(
                items=self._reproject_items,
                target_crs=target_crs,
                output_folder=out_dir,
                assume_missing_crs=assume_crs,
                suffix=self.reproj_suffix_edit.text() or "_reproj",
                cancel_check=lambda: self._cancelled,
                log_cb=self._log,
                progress_cb=self._update_progress,
            )
            if self.reproj_add_map_chk.isChecked() and out_paths:
                self._add_outputs_to_map(out_paths)
            self._log(
                f"=== Batch Reproject Done: {ok} succeeded, {len(errors)} errors ==="
            )
        finally:
            self._set_running(False)

    def _run_buffer(self):
        src = self.buf_input_edit.text().strip()
        out_dir = self.buf_output_edit.text().strip()
        if not src:
            QMessageBox.warning(self, "Missing Input", "Please select an input SHP folder or .gdb.")
            return
        if not out_dir:
            QMessageBox.warning(self, "Missing Output", "Please select an output folder.")
            return

        try:
            items = discover_vector_sources(src, recursive=self.buf_recursive_chk.isChecked())
        except Exception as exc:
            QMessageBox.critical(self, "Input Error", str(exc))
            return

        if not items:
            QMessageBox.information(self, "No Layers", "No vector layers found in the selected source.")
            return

        self._set_running(True)
        self.progress_bar.setValue(0)
        self._log(f"=== Starting Batch Buffer ({len(items)} layers) ===")

        try:
            ok, errors, out_paths = run_batch_buffer(
                items=items,
                distance=self.buf_dist_spin.value(),
                unit=self.buf_unit_combo.currentText(),
                segments=self.buf_segments_spin.value(),
                end_cap_style=self.buf_cap_combo.currentIndex(),
                dissolve=self.buf_dissolve_chk.isChecked(),
                output_folder=out_dir,
                suffix=self.buf_suffix_edit.text() or "_buf",
                cancel_check=lambda: self._cancelled,
                log_cb=self._log,
                progress_cb=self._update_progress,
            )
            if self.buf_add_map_chk.isChecked() and out_paths:
                self._add_outputs_to_map(out_paths)
            self._log(
                f"=== Batch Buffer Done: {ok} buffered, {len(errors)} errors ==="
            )
        finally:
            self._set_running(False)
