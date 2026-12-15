#!/usr/bin/env python3
"""
make_marker_sheet.py — SkillSim ArUco marker sheet generator
=============================================================

Generates a printable PDF of a kraft-paper practice sheet for SkillSim.

The sheet has:
  - A border of ArUco markers (DICT_4X4_50) at exact physical scale.
  - A central target band for spraying.
  - A reference patch (unsprayed corner) for coverage normalisation.
  - An alignment cross at the reference calibration point.

The sheet_layout.json produced alongside the PDF is consumed by the Android
app to know each marker's real-world (X, Y, Z=0) position in millimetres,
with the origin at the top-left corner of the target band.

Usage:
    pip install -r requirements.txt
    python make_marker_sheet.py                      # A4, default output dir
    python make_marker_sheet.py --size A3            # A3
    python make_marker_sheet.py --size A4 --out /tmp  # custom output dir
    python make_marker_sheet.py --preview             # show with matplotlib

Outputs (in --out directory):
    skillsim_sheet_<size>.pdf
    sheet_layout.json  (also written to ../app/src/main/assets/ if it exists)
"""

import argparse
import json
import math
import os
import sys
from dataclasses import dataclass, field
from typing import List, Tuple

import cv2
import numpy as np

# ---------------------------------------------------------------------------
# Optional PDF backend: reportlab (preferred) or fallback to PIL/Pillow
# ---------------------------------------------------------------------------
try:
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas as rl_canvas
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

try:
    from PIL import Image as PilImage
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ---------------------------------------------------------------------------
# Sheet geometry constants
# ---------------------------------------------------------------------------

PAPER_SIZES_MM = {
    "A4": (210.0, 297.0),
    "A3": (297.0, 420.0),
}

# Physical marker size (side of the black border square), mm
MARKER_SIZE_MM = 20.0

# White quiet-zone around each marker, mm
QUIET_ZONE_MM = 4.0

# Cell pitch = marker + quiet zone on each side
CELL_SIZE_MM = MARKER_SIZE_MM + 2 * QUIET_ZONE_MM   # 28 mm

# Sheet margins, mm
MARGIN_MM = 8.0

# Target band: a horizontal strip in the centre of the sheet
TARGET_BAND_WIDTH_FRACTION = 0.55   # fraction of inner-area width
TARGET_BAND_HEIGHT_MM = 60.0        # fixed height

# Reference patch (for normalisation): top-right corner, inside margin
REF_PATCH_SIZE_MM = 20.0

# ArUco dictionary
ARUCO_DICT_ID = cv2.aruco.DICT_4X4_50
ARUCO_DICT_NAME = "DICT_4X4_50"

# DPI for raster rendering of markers (high res so they scan cleanly)
RENDER_DPI = 300

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class MarkerLayout:
    marker_id: int
    # Physical centre of the marker on the sheet, in mm from top-left corner
    cx_mm: float
    cy_mm: float
    # Physical corner positions (top-left, top-right, bottom-right, bottom-left)
    # in mm from top-left corner of the sheet.  Order matches OpenCV convention.
    corners_mm: List[Tuple[float, float]] = field(default_factory=list)
    # 3-D world coords of the four corners (Z = 0 = sheet plane)
    # Origin = top-left of sheet.  X right, Y down, Z out of sheet.
    corners_world_mm: List[Tuple[float, float, float]] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.marker_id,
            "cx_mm": round(self.cx_mm, 3),
            "cy_mm": round(self.cy_mm, 3),
            "corners_mm": [[round(x, 3), round(y, 3)] for x, y in self.corners_mm],
            "corners_world_mm": [
                [round(x, 3), round(y, 3), round(z, 3)]
                for x, y, z in self.corners_world_mm
            ],
        }


@dataclass
class SheetLayout:
    paper_size: str
    paper_width_mm: float
    paper_height_mm: float
    marker_size_mm: float
    quiet_zone_mm: float
    aruco_dict: str
    # top-left and bottom-right of the target band, mm from sheet top-left
    target_band_tl_mm: Tuple[float, float] = (0.0, 0.0)
    target_band_br_mm: Tuple[float, float] = (0.0, 0.0)
    # Reference patch top-left
    ref_patch_tl_mm: Tuple[float, float] = (0.0, 0.0)
    ref_patch_size_mm: float = REF_PATCH_SIZE_MM
    # Calibration cross centre (reference distance point)
    calib_cross_mm: Tuple[float, float] = (0.0, 0.0)
    markers: List[MarkerLayout] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "paper_size": self.paper_size,
            "paper_width_mm": self.paper_width_mm,
            "paper_height_mm": self.paper_height_mm,
            "marker_size_mm": self.marker_size_mm,
            "quiet_zone_mm": self.quiet_zone_mm,
            "aruco_dict": self.aruco_dict,
            "target_band_tl_mm": list(self.target_band_tl_mm),
            "target_band_br_mm": list(self.target_band_br_mm),
            "ref_patch_tl_mm": list(self.ref_patch_tl_mm),
            "ref_patch_size_mm": self.ref_patch_size_mm,
            "calib_cross_mm": list(self.calib_cross_mm),
            "markers": [m.to_dict() for m in self.markers],
        }


# ---------------------------------------------------------------------------
# Layout computation
# ---------------------------------------------------------------------------

def compute_layout(paper_size: str) -> SheetLayout:
    """
    Compute the full sheet layout: where each marker goes, where the target
    band is, and where the reference patch is.

    Coordinate system: origin = top-left of paper, X right, Y down (mm).
    """
    pw, ph = PAPER_SIZES_MM[paper_size]

    # Inner area after margin
    inner_x = MARGIN_MM
    inner_y = MARGIN_MM
    inner_w = pw - 2 * MARGIN_MM
    inner_h = ph - 2 * MARGIN_MM

    # How many marker cells fit along each edge?
    # We use full cells (marker + quiet zone) and distribute them evenly.
    n_cols = max(2, int(inner_w / CELL_SIZE_MM))  # cells along top/bottom
    n_rows = max(2, int(inner_h / CELL_SIZE_MM))  # cells along left/right

    # Actual pitch so they tile exactly within the inner area
    col_pitch = inner_w / n_cols
    row_pitch = inner_h / n_rows

    markers: List[MarkerLayout] = []
    marker_id = 0

    def add_marker(cx: float, cy: float) -> None:
        nonlocal marker_id
        half = MARKER_SIZE_MM / 2.0
        # 2-D corners (sheet coordinates)
        corners_mm = [
            (cx - half, cy - half),  # top-left
            (cx + half, cy - half),  # top-right
            (cx + half, cy + half),  # bottom-right
            (cx - half, cy + half),  # bottom-left
        ]
        # 3-D world coordinates (Z = 0)
        corners_world = [(x, y, 0.0) for x, y in corners_mm]
        markers.append(MarkerLayout(
            marker_id=marker_id,
            cx_mm=cx,
            cy_mm=cy,
            corners_mm=corners_mm,
            corners_world_mm=corners_world,
        ))
        marker_id += 1

    # --- Top row ---
    for col in range(n_cols):
        cx = inner_x + (col + 0.5) * col_pitch
        cy = inner_y + row_pitch * 0.5
        add_marker(cx, cy)

    # --- Bottom row ---
    for col in range(n_cols):
        cx = inner_x + (col + 0.5) * col_pitch
        cy = inner_y + inner_h - row_pitch * 0.5
        add_marker(cx, cy)

    # --- Left column (excluding corners already added) ---
    for row in range(1, n_rows - 1):
        cx = inner_x + col_pitch * 0.5
        cy = inner_y + (row + 0.5) * row_pitch
        add_marker(cx, cy)

    # --- Right column (excluding corners) ---
    for row in range(1, n_rows - 1):
        cx = inner_x + inner_w - col_pitch * 0.5
        cy = inner_y + (row + 0.5) * row_pitch
        add_marker(cx, cy)

    # Cap at DICT_4X4_50 size
    if marker_id > 50:
        raise ValueError(
            f"Layout requires {marker_id} markers but DICT_4X4_50 only has 50. "
            "Increase CELL_SIZE_MM or reduce the paper size."
        )

    # --- Target band: horizontal strip in the centre ---
    band_w = inner_w * TARGET_BAND_WIDTH_FRACTION
    band_x = inner_x + (inner_w - band_w) / 2.0
    band_y = inner_y + (inner_h - TARGET_BAND_HEIGHT_MM) / 2.0
    target_band_tl = (band_x, band_y)
    target_band_br = (band_x + band_w, band_y + TARGET_BAND_HEIGHT_MM)

    # --- Reference patch: top-right corner inside margin ---
    ref_tl = (pw - MARGIN_MM - REF_PATCH_SIZE_MM - CELL_SIZE_MM,
              MARGIN_MM + CELL_SIZE_MM)

    # --- Calibration cross: centre of the sheet ---
    calib_cross = (pw / 2.0, ph / 2.0)

    return SheetLayout(
        paper_size=paper_size,
        paper_width_mm=pw,
        paper_height_mm=ph,
        marker_size_mm=MARKER_SIZE_MM,
        quiet_zone_mm=QUIET_ZONE_MM,
        aruco_dict=ARUCO_DICT_NAME,
        target_band_tl_mm=target_band_tl,
        target_band_br_mm=target_band_br,
        ref_patch_tl_mm=ref_tl,
        ref_patch_size_mm=REF_PATCH_SIZE_MM,
        calib_cross_mm=calib_cross,
        markers=markers,
    )


# ---------------------------------------------------------------------------
# Raster rendering
# ---------------------------------------------------------------------------

def mm_to_px(mm_val: float, dpi: int) -> int:
    return int(round(mm_val / 25.4 * dpi))


def render_sheet_to_image(layout: SheetLayout, dpi: int = RENDER_DPI) -> np.ndarray:
    """
    Render the sheet as a full-resolution numpy RGB image.
    Returns a uint8 RGB array with shape (height_px, width_px, 3).
    """
    pw_px = mm_to_px(layout.paper_width_mm, dpi)
    ph_px = mm_to_px(layout.paper_height_mm, dpi)

    # White background
    img = np.ones((ph_px, pw_px, 3), dtype=np.uint8) * 255

    aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT_ID)

    # --- Draw each marker ---
    marker_px = mm_to_px(MARKER_SIZE_MM, dpi)
    for m in layout.markers:
        cx_px = mm_to_px(m.cx_mm, dpi)
        cy_px = mm_to_px(m.cy_mm, dpi)
        half = marker_px // 2

        # Generate marker image (marker_px × marker_px, single-channel)
        marker_img = cv2.aruco.generateImageMarker(aruco_dict, m.marker_id, marker_px)

        # Paste into sheet (grayscale -> RGB)
        x0 = cx_px - half
        y0 = cy_px - half
        x1 = x0 + marker_px
        y1 = y0 + marker_px

        # Clip to image bounds (shouldn't happen with correct layout)
        x0c = max(0, x0); y0c = max(0, y0)
        x1c = min(pw_px, x1); y1c = min(ph_px, y1)
        mx0 = x0c - x0; my0 = y0c - y0
        mx1 = mx0 + (x1c - x0c); my1 = my0 + (y1c - y0c)

        marker_rgb = cv2.cvtColor(marker_img[my0:my1, mx0:mx1], cv2.COLOR_GRAY2RGB)
        img[y0c:y1c, x0c:x1c] = marker_rgb

    # --- Draw target band outline ---
    tl = (mm_to_px(layout.target_band_tl_mm[0], dpi),
          mm_to_px(layout.target_band_tl_mm[1], dpi))
    br = (mm_to_px(layout.target_band_br_mm[0], dpi),
          mm_to_px(layout.target_band_br_mm[1], dpi))
    cv2.rectangle(img, tl, br, (180, 100, 40), mm_to_px(0.5, dpi))  # brown outline

    # Dashed centre line of the band
    band_cy = (tl[1] + br[1]) // 2
    dash_len = mm_to_px(5, dpi)
    gap_len = mm_to_px(3, dpi)
    x = tl[0]
    while x < br[0]:
        cv2.line(img, (x, band_cy), (min(x + dash_len, br[0]), band_cy),
                 (180, 100, 40), mm_to_px(0.3, dpi))
        x += dash_len + gap_len

    # --- Draw reference patch box ---
    rp_tl = (mm_to_px(layout.ref_patch_tl_mm[0], dpi),
             mm_to_px(layout.ref_patch_tl_mm[1], dpi))
    rp_br = (rp_tl[0] + mm_to_px(layout.ref_patch_size_mm, dpi),
             rp_tl[1] + mm_to_px(layout.ref_patch_size_mm, dpi))
    # Light hatching to indicate "do not spray here"
    cv2.rectangle(img, rp_tl, rp_br, (100, 100, 100), mm_to_px(0.4, dpi))
    hatch_step = mm_to_px(3, dpi)
    for i in range(rp_tl[0], rp_br[0] + rp_br[1] - rp_tl[1], hatch_step):
        x1 = max(rp_tl[0], i - (rp_br[1] - rp_tl[1]))
        y1 = min(rp_br[1], rp_tl[1] + (i - rp_tl[0]))
        x2 = min(rp_br[0], i)
        y2 = max(rp_tl[1], rp_br[1] - (rp_br[0] - i))
        if x1 < x2:
            cv2.line(img, (x1, y1), (x2, y2), (150, 150, 150), 1)

    # --- Draw calibration cross ---
    cc = (mm_to_px(layout.calib_cross_mm[0], dpi),
          mm_to_px(layout.calib_cross_mm[1], dpi))
    arm = mm_to_px(8, dpi)
    thick = mm_to_px(0.5, dpi)
    cv2.line(img, (cc[0] - arm, cc[1]), (cc[0] + arm, cc[1]), (0, 0, 0), thick)
    cv2.line(img, (cc[0], cc[1] - arm), (cc[0], cc[1] + arm), (0, 0, 0), thick)
    cv2.circle(img, cc, mm_to_px(2, dpi), (0, 0, 0), thick)

    # --- Labels (small, printed in dark grey) ---
    _add_labels(img, layout, dpi)

    return img


def _add_labels(img: np.ndarray, layout: SheetLayout, dpi: int) -> None:
    """Add printed labels for key areas."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    fs = mm_to_px(2.5, dpi) / 25.0  # font scale
    thick = max(1, mm_to_px(0.3, dpi))
    colour = (60, 60, 60)

    def put(text, x_mm, y_mm):
        cv2.putText(img, text,
                    (mm_to_px(x_mm, dpi), mm_to_px(y_mm, dpi)),
                    font, fs, colour, thick, cv2.LINE_AA)

    pw = layout.paper_width_mm
    ph = layout.paper_height_mm
    band_mid_y = (layout.target_band_tl_mm[1] + layout.target_band_br_mm[1]) / 2

    put("TARGET BAND", layout.target_band_tl_mm[0] + 2, band_mid_y - 4)
    put("REF PATCH", layout.ref_patch_tl_mm[0], layout.ref_patch_tl_mm[1] - 2)
    put("(do not spray)", layout.ref_patch_tl_mm[0], layout.ref_patch_tl_mm[1] - 1 + 3.5)
    put("CALIB CROSS", layout.calib_cross_mm[0] + 10, layout.calib_cross_mm[1])
    put(f"SkillSim | {layout.paper_size} | {layout.aruco_dict} | "
        f"{len(layout.markers)} markers | marker size {layout.marker_size_mm:.0f}mm",
        MARGIN_MM, ph - MARGIN_MM * 0.4)
    put("Print at 100% scale (no 'fit to page')", MARGIN_MM, ph - MARGIN_MM * 0.4 + 4)

    # Marker IDs in small text below each marker
    fs_id = mm_to_px(1.8, dpi) / 25.0
    for m in layout.markers:
        put(str(m.marker_id),
            m.cx_mm - 2,
            m.cy_mm + MARKER_SIZE_MM / 2 + 4)


# ---------------------------------------------------------------------------
# PDF export
# ---------------------------------------------------------------------------

def save_pdf_reportlab(img_rgb: np.ndarray, layout: SheetLayout,
                       out_path: str, dpi: int) -> None:
    """Save using reportlab (vector-compatible, correct physical size)."""
    pw_pt = layout.paper_width_mm * mm   # reportlab mm unit -> points
    ph_pt = layout.paper_height_mm * mm

    c = rl_canvas.Canvas(out_path, pagesize=(pw_pt, ph_pt))

    # Convert to PIL image and embed
    pil_img = PilImage.fromarray(img_rgb)
    import io
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG", dpi=(dpi, dpi))
    buf.seek(0)
    from reportlab.lib.utils import ImageReader
    ir = ImageReader(buf)
    c.drawImage(ir, 0, 0, width=pw_pt, height=ph_pt)
    c.save()


def save_pdf_pillow(img_rgb: np.ndarray, layout: SheetLayout,
                    out_path: str, dpi: int) -> None:
    """Fallback: save via Pillow. Embeds DPI metadata for correct print size."""
    pil_img = PilImage.fromarray(img_rgb)
    pil_img.save(out_path, "PDF", resolution=dpi,
                 title="SkillSim Marker Sheet")


def save_pdf(img_rgb: np.ndarray, layout: SheetLayout,
             out_path: str, dpi: int) -> None:
    if HAS_REPORTLAB and HAS_PIL:
        save_pdf_reportlab(img_rgb, layout, out_path, dpi)
    elif HAS_PIL:
        print("[WARN] reportlab not found — using Pillow fallback. "
              "Physical size encoding may differ; verify with a ruler after printing.")
        save_pdf_pillow(img_rgb, layout, out_path, dpi)
    else:
        raise RuntimeError(
            "Neither reportlab nor Pillow is installed. "
            "Run: pip install reportlab Pillow"
        )


# ---------------------------------------------------------------------------
# JSON export
# ---------------------------------------------------------------------------

def save_layout_json(layout: SheetLayout, out_path: str) -> None:
    data = layout.to_dict()
    # Add a schema version for the Android app to validate
    data["schema_version"] = 1
    data["generated_by"] = "tools/make_marker_sheet.py"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_layout(layout: SheetLayout) -> None:
    """
    Sanity-check the layout: verify that every marker can be detected by
    OpenCV's ArUco detector in the rendered image.
    """
    print(f"Validating layout: {len(layout.markers)} markers...")
    img = render_sheet_to_image(layout, dpi=150)  # lower res for speed
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

    aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT_ID)
    params = cv2.aruco.DetectorParameters()
    detector = cv2.aruco.ArucoDetector(aruco_dict, params)
    corners, ids, _ = detector.detectMarkers(gray)

    if ids is None:
        print("[WARN] No markers detected during validation. Check rendering.")
        return

    detected = set(int(i) for i in ids.flatten())
    expected = set(m.marker_id for m in layout.markers)
    missing = expected - detected
    extra = detected - expected

    if missing:
        print(f"[WARN] Markers not detected during validation: {sorted(missing)}")
    if extra:
        print(f"[WARN] Unexpected markers detected: {sorted(extra)}")
    if not missing and not extra:
        print(f"[OK]   All {len(detected)} markers detected successfully.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate SkillSim ArUco marker sheet PDF and layout JSON.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--size", choices=["A4", "A3"], default="A4",
                        help="Paper size (default: A4)")
    parser.add_argument("--out", default=".",
                        help="Output directory for PDF and JSON (default: .)")
    parser.add_argument("--dpi", type=int, default=RENDER_DPI,
                        help=f"Render DPI (default: {RENDER_DPI})")
    parser.add_argument("--no-validate", action="store_true",
                        help="Skip marker detection validation step")
    parser.add_argument("--preview", action="store_true",
                        help="Display the sheet with matplotlib before saving")
    parser.add_argument("--assets-dir", default=None,
                        help="Also copy sheet_layout.json here "
                             "(e.g. ../app/src/main/assets)")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)

    print(f"Computing {args.size} layout...")
    layout = compute_layout(args.size)
    print(f"  {len(layout.markers)} markers placed (IDs 0–{len(layout.markers)-1})")
    print(f"  Target band: {layout.target_band_tl_mm} -> {layout.target_band_br_mm} mm")
    print(f"  Ref patch:   {layout.ref_patch_tl_mm} mm")
    print(f"  Calib cross: {layout.calib_cross_mm} mm")

    if not args.no_validate:
        validate_layout(layout)

    print(f"Rendering at {args.dpi} DPI...")
    img = render_sheet_to_image(layout, dpi=args.dpi)
    print(f"  Image size: {img.shape[1]} × {img.shape[0]} px")

    if args.preview:
        try:
            import matplotlib.pyplot as plt
            plt.figure(figsize=(8, 11) if args.size == "A4" else (8, 11.3))
            plt.imshow(img)
            plt.axis("off")
            plt.title(f"SkillSim marker sheet ({args.size})")
            plt.tight_layout()
            plt.show()
        except ImportError:
            print("[WARN] matplotlib not installed; skipping preview.")

    pdf_name = f"skillsim_sheet_{args.size.lower()}.pdf"
    pdf_path = os.path.join(args.out, pdf_name)
    print(f"Saving PDF -> {pdf_path}")
    save_pdf(img, layout, pdf_path, args.dpi)

    json_name = "sheet_layout.json"
    json_path = os.path.join(args.out, json_name)
    print(f"Saving layout JSON -> {json_path}")
    save_layout_json(layout, json_path)

    # Also copy to assets dir if it exists or was specified
    assets_candidate = args.assets_dir or os.path.join(
        os.path.dirname(__file__), "..", "app", "src", "main", "assets"
    )
    assets_candidate = os.path.normpath(assets_candidate)
    if os.path.isdir(assets_candidate):
        import shutil
        dest = os.path.join(assets_candidate, json_name)
        shutil.copy2(json_path, dest)
        print(f"Copied layout JSON -> {dest}")
    else:
        print(f"[INFO] Assets dir not found ({assets_candidate}); "
              "copy sheet_layout.json there manually.")

    print("\nDone.")
    print(f"  PDF:  {pdf_path}")
    print(f"  JSON: {json_path}")
    print()
    print("IMPORTANT: Print the PDF at exactly 100% scale (disable 'fit to page').")
    print("After printing, measure one marker with a ruler: it should be "
          f"{MARKER_SIZE_MM:.0f} mm × {MARKER_SIZE_MM:.0f} mm.")
    print("If it differs, your printer is scaling. Use a different printer or "
          "adjust manually and re-run with the corrected MARKER_SIZE_MM constant.")


if __name__ == "__main__":
    main()
