# -*- coding: utf-8 -*-
"""Core batch geoprocessing logic for Clip, Reproject, and Buffer."""

import os
import re
from dataclasses import dataclass

from osgeo import ogr
import processing
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsProcessingContext,
    QgsProcessingFeedback,
    QgsRasterLayer,
    QgsUnitTypes,
    QgsVectorFileWriter,
    QgsVectorLayer,
)


RASTER_EXTENSIONS = {".tif", ".tiff"}
VECTOR_EXTENSIONS = {".shp"}


@dataclass
class BatchItem:
    """Represents a single input layer for batch processing."""

    kind: str  # "vector" or "raster"
    name: str
    uri: str


def sanitize_filename(name: str) -> str:
    """Replace characters invalid in Windows filenames with underscores."""
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", name.strip())
    return cleaned or "layer"


def ensure_folder(folder_path: str) -> None:
    """Create output directory if it does not already exist."""
    if folder_path and not os.path.exists(folder_path):
        os.makedirs(folder_path, exist_ok=True)


def list_shapefiles(folder_path: str, recursive: bool = False):
    """Return list of (stem, full_path) for .shp files in folder_path."""
    results = []
    if not folder_path or not os.path.isdir(folder_path):
        return results

    if recursive:
        for root, _, files in os.walk(folder_path):
            for fname in sorted(files):
                if fname.lower().endswith(".shp"):
                    stem = os.path.splitext(fname)[0]
                    results.append((stem, os.path.join(root, fname)))
    else:
        for fname in sorted(os.listdir(folder_path)):
            full_path = os.path.join(folder_path, fname)
            if os.path.isfile(full_path) and fname.lower().endswith(".shp"):
                stem = os.path.splitext(fname)[0]
                results.append((stem, full_path))
    return results


def list_gdb_layers(gdb_path: str):
    """Return list of (layer_name, uri) for vector feature classes in a .gdb."""
    results = []
    if not gdb_path or not os.path.exists(gdb_path):
        return results

    ds = ogr.Open(gdb_path, 0)
    if ds is None:
        raise RuntimeError(f"Could not open File Geodatabase: {gdb_path}")

    try:
        for idx in range(ds.GetLayerCount()):
            layer = ds.GetLayerByIndex(idx)
            if layer is None:
                continue
            layer_name = layer.GetName()
            uri = f"{gdb_path}|layername={layer_name}"
            results.append((layer_name, uri))
    finally:
        ds = None

    return results


def discover_vector_sources(source_path: str, recursive: bool = False):
    """Auto-detect .gdb, folder of .shp, or single .shp and return (name, uri) list."""
    if not source_path:
        return []
    norm = os.path.normpath(source_path)
    if norm.lower().endswith(".gdb") and os.path.exists(norm):
        return list_gdb_layers(norm)
    if os.path.isdir(norm):
        return list_shapefiles(norm, recursive=recursive)
    if os.path.isfile(norm) and norm.lower().endswith(".shp"):
        return [(os.path.splitext(os.path.basename(norm))[0], norm)]
    return []


def _make_feedback(cancel_check=None):
    """Create a QgsProcessingFeedback that respects an external cancel flag."""
    feedback = QgsProcessingFeedback()
    if cancel_check and cancel_check():
        feedback.cancel()
    return feedback


def _remove_shapefile(shp_path: str) -> None:
    """Delete a shapefile and its sidecar files if they exist."""
    if not shp_path:
        return
    base, _ = os.path.splitext(shp_path)
    for ext in (".shp", ".dbf", ".shx", ".prj", ".cpg", ".qmd"):
        candidate = base + ext
        if os.path.exists(candidate):
            try:
                os.remove(candidate)
            except OSError:
                pass


def _unique_path(folder: str, stem: str, ext: str, used_paths: set) -> str:
    """Generate a non-colliding output file path within a batch run."""
    candidate = os.path.join(folder, f"{stem}{ext}")
    counter = 1
    while candidate.lower() in used_paths:
        candidate = os.path.join(folder, f"{stem}_{counter}{ext}")
        counter += 1
    used_paths.add(candidate.lower())
    return candidate


def _local_utm_crs(vlayer: QgsVectorLayer) -> QgsCoordinateReferenceSystem:
    """Compute an appropriate UTM CRS from the layer's geographic extent center."""
    extent = vlayer.extent()
    center = extent.center()
    lon = center.x()
    lat = center.y()
    zone = int((lon + 180.0) / 6.0) + 1
    zone = max(1, min(60, zone))
    epsg = (32600 + zone) if lat >= 0 else (32700 + zone)
    return QgsCoordinateReferenceSystem(f"EPSG:{epsg}")


def run_batch_clip(
    items,
    boundary_source,
    output_folder: str,
    prefix: str = "Clipped_",
    fix_geometries: bool = False,
    skip_empty: bool = True,
    cancel_check=None,
    log_cb=None,
    progress_cb=None,
):
    """Clip all vector items against boundary_source and save to output_folder."""
    ensure_folder(output_folder)
    context = QgsProcessingContext()
    total = len(items)
    success_count = 0
    skipped_count = 0
    errors = []
    output_paths = []
    used_paths = set()

    for idx, (name, uri) in enumerate(items, start=1):
        if cancel_check and cancel_check():
            if log_cb:
                log_cb("Batch Clip cancelled by user.")
            break

        safe_name = sanitize_filename(name)
        out_path = _unique_path(output_folder, f"{prefix}{safe_name}", ".shp", used_paths)

        if log_cb:
            log_cb(f"[{idx}/{total}] Clipping: {name}...")

        try:
            feedback = _make_feedback(cancel_check)
            clip_input = uri
            if fix_geometries:
                fixed = processing.run(
                    "native:fixgeometries",
                    {"INPUT": uri, "OUTPUT": "memory:"},
                    context=context,
                    feedback=feedback,
                )
                clip_input = fixed["OUTPUT"]

            processing.run(
                "native:clip",
                {
                    "INPUT": clip_input,
                    "OVERLAY": boundary_source,
                    "OUTPUT": out_path,
                },
                context=context,
                feedback=feedback,
            )

            if skip_empty and os.path.exists(out_path):
                check_layer = QgsVectorLayer(out_path, safe_name, "ogr")
                if check_layer.isValid() and check_layer.featureCount() == 0:
                    del check_layer
                    _remove_shapefile(out_path)
                    skipped_count += 1
                    if log_cb:
                        log_cb(f"  -> Skipped (0 features inside boundary): {name}")
                    if progress_cb:
                        progress_cb(idx, total)
                    continue

            success_count += 1
            output_paths.append(out_path)
            if log_cb:
                log_cb(f"  -> Saved: {out_path}")
        except Exception as exc:
            errors.append((name, str(exc)))
            if log_cb:
                log_cb(f"  -> ERROR clipping {name}: {exc}")

        if progress_cb:
            progress_cb(idx, total)

    return success_count, skipped_count, errors, output_paths


def run_batch_reproject(
    items,
    target_crs: QgsCoordinateReferenceSystem,
    output_folder: str,
    assume_missing_crs: QgsCoordinateReferenceSystem = None,
    suffix: str = "_reproj",
    cancel_check=None,
    log_cb=None,
    progress_cb=None,
):
    """Reproject a mixed list of BatchItem (vector/raster) to target_crs."""
    ensure_folder(output_folder)
    context = QgsProcessingContext()
    total = len(items)
    success_count = 0
    errors = []
    output_paths = []
    used_paths = set()

    for idx, item in enumerate(items, start=1):
        if cancel_check and cancel_check():
            if log_cb:
                log_cb("Batch Reproject cancelled by user.")
            break

        safe_name = sanitize_filename(item.name)
        ext = ".tif" if item.kind == "raster" else ".shp"
        out_path = _unique_path(output_folder, f"{safe_name}{suffix}", ext, used_paths)

        if log_cb:
            log_cb(f"[{idx}/{total}] Reprojecting ({item.kind}): {item.name}...")

        try:
            feedback = _make_feedback(cancel_check)

            if item.kind == "vector":
                vlayer = QgsVectorLayer(item.uri, item.name, "ogr")
                if not vlayer.isValid():
                    raise RuntimeError(f"Invalid vector layer: {item.uri}")

                if not vlayer.crs().isValid():
                    if assume_missing_crs and assume_missing_crs.isValid():
                        vlayer.setCrs(assume_missing_crs)
                        if log_cb:
                            log_cb(
                                f"  -> CRS missing; assumed {assume_missing_crs.authid()}"
                            )
                    else:
                        raise RuntimeError(
                            "Layer has no valid CRS and no fallback CRS is enabled."
                        )

                processing.run(
                    "native:reprojectlayer",
                    {
                        "INPUT": vlayer,
                        "TARGET_CRS": target_crs,
                        "OUTPUT": out_path,
                    },
                    context=context,
                    feedback=feedback,
                )
            elif item.kind == "raster":
                rlayer = QgsRasterLayer(item.uri, item.name)
                if not rlayer.isValid():
                    raise RuntimeError(f"Invalid raster layer: {item.uri}")

                source_crs = rlayer.crs()
                if not source_crs.isValid():
                    if assume_missing_crs and assume_missing_crs.isValid():
                        source_crs = assume_missing_crs
                        if log_cb:
                            log_cb(
                                f"  -> Raster CRS missing; assumed {assume_missing_crs.authid()}"
                            )
                    else:
                        raise RuntimeError(
                            "Raster has no valid CRS and no fallback CRS is enabled."
                        )

                processing.run(
                    "gdal:warpreproject",
                    {
                        "INPUT": item.uri,
                        "SOURCE_CRS": source_crs,
                        "TARGET_CRS": target_crs,
                        "RESAMPLING": 0,
                        "NODATA": None,
                        "TARGET_RESOLUTION": None,
                        "OPTIONS": "",
                        "DATA_TYPE": 0,
                        "TARGET_EXTENT": None,
                        "TARGET_EXTENT_CRS": None,
                        "MULTITHREADING": False,
                        "EXTRA": "",
                        "OUTPUT": out_path,
                    },
                    context=context,
                    feedback=feedback,
                )
            else:
                raise RuntimeError(f"Unsupported item kind: {item.kind}")

            success_count += 1
            output_paths.append(out_path)
            if log_cb:
                log_cb(f"  -> Saved ({target_crs.authid()}): {out_path}")
        except Exception as exc:
            errors.append((item.name, str(exc)))
            if log_cb:
                log_cb(f"  -> ERROR reprojecting {item.name}: {exc}")

        if progress_cb:
            progress_cb(idx, total)

    return success_count, errors, output_paths


UNIT_TO_METERS = {
    "Meters": 1.0,
    "Kilometers": 1000.0,
    "Feet": 0.3048,
    "Miles": 1609.344,
}


def run_batch_buffer(
    items,
    distance: float,
    unit: str,
    segments: int,
    end_cap_style: int,
    dissolve: bool,
    output_folder: str,
    suffix: str = "_buf",
    cancel_check=None,
    log_cb=None,
    progress_cb=None,
):
    """Apply standard buffer to all vector items and save to output_folder."""
    ensure_folder(output_folder)
    context = QgsProcessingContext()
    total = len(items)
    success_count = 0
    errors = []
    output_paths = []
    used_paths = set()

    for idx, (name, uri) in enumerate(items, start=1):
        if cancel_check and cancel_check():
            if log_cb:
                log_cb("Batch Buffer cancelled by user.")
            break

        safe_name = sanitize_filename(name)
        out_path = _unique_path(output_folder, f"{safe_name}{suffix}", ".shp", used_paths)

        if log_cb:
            log_cb(f"[{idx}/{total}] Buffering ({distance} {unit}): {name}...")

        try:
            feedback = _make_feedback(cancel_check)
            vlayer = QgsVectorLayer(uri, name, "ogr")
            if not vlayer.isValid():
                raise RuntimeError(f"Invalid vector layer: {uri}")

            if unit == "Layer Units" or unit not in UNIT_TO_METERS:
                processing.run(
                    "native:buffer",
                    {
                        "INPUT": vlayer,
                        "DISTANCE": distance,
                        "SEGMENTS": segments,
                        "END_CAP_STYLE": end_cap_style,
                        "JOIN_STYLE": 0,
                        "MITER_LIMIT": 2,
                        "DISSOLVE": dissolve,
                        "OUTPUT": out_path,
                    },
                    context=context,
                    feedback=feedback,
                )
            else:
                dist_meters = distance * UNIT_TO_METERS[unit]
                layer_crs = vlayer.crs()

                if layer_crs.isValid() and layer_crs.isGeographic():
                    utm_crs = _local_utm_crs(vlayer)
                    if log_cb:
                        log_cb(
                            f"  -> Geographic CRS detected; buffering in {utm_crs.authid()} (meters)"
                        )
                    reproj = processing.run(
                        "native:reprojectlayer",
                        {
                            "INPUT": vlayer,
                            "TARGET_CRS": utm_crs,
                            "OUTPUT": "memory:",
                        },
                        context=context,
                        feedback=feedback,
                    )
                    buffered = processing.run(
                        "native:buffer",
                        {
                            "INPUT": reproj["OUTPUT"],
                            "DISTANCE": dist_meters,
                            "SEGMENTS": segments,
                            "END_CAP_STYLE": end_cap_style,
                            "JOIN_STYLE": 0,
                            "MITER_LIMIT": 2,
                            "DISSOLVE": dissolve,
                            "OUTPUT": "memory:",
                        },
                        context=context,
                        feedback=feedback,
                    )
                    processing.run(
                        "native:reprojectlayer",
                        {
                            "INPUT": buffered["OUTPUT"],
                            "TARGET_CRS": layer_crs,
                            "OUTPUT": out_path,
                        },
                        context=context,
                        feedback=feedback,
                    )
                else:
                    # Projected CRS: convert meters to layer's map unit
                    map_unit = layer_crs.mapUnits() if layer_crs.isValid() else QgsUnitTypes.DistanceMeters
                    factor = QgsUnitTypes.fromUnitToUnitFactor(
                        QgsUnitTypes.DistanceMeters, map_unit
                    )
                    if factor <= 0:
                        factor = 1.0
                    layer_dist = dist_meters * factor
                    processing.run(
                        "native:buffer",
                        {
                            "INPUT": vlayer,
                            "DISTANCE": layer_dist,
                            "SEGMENTS": segments,
                            "END_CAP_STYLE": end_cap_style,
                            "JOIN_STYLE": 0,
                            "MITER_LIMIT": 2,
                            "DISSOLVE": dissolve,
                            "OUTPUT": out_path,
                        },
                        context=context,
                        feedback=feedback,
                    )

            success_count += 1
            output_paths.append(out_path)
            if log_cb:
                log_cb(f"  -> Saved: {out_path}")
        except Exception as exc:
            errors.append((name, str(exc)))
            if log_cb:
                log_cb(f"  -> ERROR buffering {name}: {exc}")

        if progress_cb:
            progress_cb(idx, total)

    return success_count, errors, output_paths
