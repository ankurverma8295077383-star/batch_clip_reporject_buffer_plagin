# Batch Clip, Reproject & Buffer (QGIS Plugin)

Automated Batch Geoprocessing Suite for **QGIS 3.x & 4.x** developed by **GeoSpatial Coding Lab** (Ankur Verma).

---

## Core Features

### 1. Batch Clip
- **Flexible Input**: Select a folder containing `.shp` files (with optional subfolder scan) **or** a File Geodatabase (`.gdb` — all vector feature classes are auto-detected).
- **Clip Boundary**: Use a loaded QGIS polygon layer or browse a `.shp` / `.gpkg` / `.geojson` file.
- **Smart Output**: Exports `Clipped_<layer>.shp` to your output folder with optional geometry fixing and empty-output skipping.

### 2. Batch Reproject (SHP + .GDB + GeoTIFF)
- **Mixed Batch Queue**: Add `.shp` files, `.tif`/`.tiff` rasters, and `.gdb` feature classes together in one unified list.
- **Unified Target CRS**: Reprojects all vectors and rasters into the exact same Target CRS.
- **Missing CRS Fallback**: Optionally assign a fallback CRS (default `EPSG:4326`) to inputs lacking CRS metadata.

### 3. Batch Buffer
- **Standard Batch Buffering**: Buffer all `.shp` files in a folder or feature classes in a `.gdb`.
- **Automatic Unit Handling**: Supports `Meters`, `Kilometers`, `Feet`, `Miles`, and `Layer Units`. Automatically buffers geographic CRS layers (e.g., `EPSG:4326`) in their local UTM zone when linear units are selected.

---

## Developer & Official Links
- **Instructor / Developer**: Ankur Verma
- **Platform**: GeoSpatial Coding Lab
- **Website**: [GIS Source Site](https://ankurverma8295077383-star.github.io/_GIS_SOURCE_SITE_ANKUR_VERMA/)
- **YouTube**: [@ankur77383](https://youtube.com/@ankur77383?si=Mbk6wqpp8KsIzXIE)
- **LinkedIn**: [Ankur Verma LinkedIn](https://www.linkedin.com/in/ankur-verma-748449376)

---

## License
Licensed under the **GNU General Public License v3.0 or later (GPL-3.0-or-later)**. See [LICENSE](LICENSE) for details.
