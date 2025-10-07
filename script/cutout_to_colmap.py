# This script is used to convert the cutout images to colmap format
# JPG is recommended in this script

#!/usr/bin/env python3
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


# -------------------------------
# User-editable defaults (in-script "flags")
# Override these here, or via CLI flags.
INPUT_FOLDER = "/data/I_2019_8671_Great_Diving_Beetle/stacked" # e.g., "/TLTK_Scanned_0005_Biston_betularia_4/stacked"
WORKSPACE_FOLDER = "/data/bettle/sfm"    # e.g., "/sfm"
IMAGES_SUBFOLDER = "images"
FILENAME_SUFFIX = "cutout.jpg" # png is also supported, need to change the suffix
USE_GPU = True
# -------------------------------


def run(cmd, cwd=None):
    print(f"[RUN] {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


def find_model_subdir(sparse_dir: Path) -> Path:
    if not sparse_dir.exists():
        return None
    # COLMAP mapper writes numbered subdirs (0,1,...) under sparse/
    subdirs = sorted([p for p in sparse_dir.iterdir() if p.is_dir()])
    return subdirs[0] if subdirs else None


def copy_cutouts(src_dir: Path, dst_images_dir: Path, pattern_suffix: str):
    dst_images_dir.mkdir(parents=True, exist_ok=True)
    # Collect files ending with the suffix (default: "cutout.jpg")
    selected = []
    for p in sorted(src_dir.iterdir()):
        if not p.is_file():
            continue
        name = p.name
        if name.endswith(pattern_suffix):
            selected.append(p)

    if not selected:
        raise RuntimeError(f"No images found in {src_dir} matching '*{pattern_suffix}'")

    print(f"Found {len(selected)} images. Copying to {dst_images_dir} ...")
    for src in selected:
        dst = dst_images_dir / src.name
        if dst.exists():
            # Overwrite to be deterministic
            dst.unlink()
        # Prefer hardlink (fast, saves space); fallback to copy if not possible
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
    print("Copy complete.")


def ensure_colmap_available():
    try:
        subprocess.run(["colmap", "--help"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    except Exception as e:
        raise RuntimeError(
            "COLMAP binary not found in PATH. Please install COLMAP and ensure 'colmap' is callable."
        ) from e


def run_sfm(images_dir: Path, work_dir: Path, use_gpu=True):
    work_dir.mkdir(parents=True, exist_ok=True)
    database_path = work_dir / "database.db"
    sparse_dir = work_dir / "sparse"
    sparse_dir.mkdir(exist_ok=True)

    # Remove any previous database to avoid conflicts
    if database_path.exists():
        database_path.unlink()

    # Feature extraction
    fe_cmd = [
        "colmap", "feature_extractor",
        "--database_path", str(database_path),
        "--image_path", str(images_dir),
        "--ImageReader.camera_model", "PINHOLE",
        "--SiftExtraction.use_gpu", "1" if use_gpu else "0",
    ]
    run(fe_cmd)

    # Matching (exhaustive matcher is robust for small/medium sets)
    match_cmd = [
        "colmap", "exhaustive_matcher",
        "--database_path", str(database_path),
        "--SiftMatching.use_gpu", "1" if use_gpu else "0",
    ]
    run(match_cmd)

    # Mapping
    mapper_cmd = [
        "colmap", "mapper",
        "--database_path", str(database_path),
        "--image_path", str(images_dir),
        "--output_path", str(sparse_dir),
        "--Mapper.ba_use_gpu", "1" if use_gpu else "0",
    ]
    run(mapper_cmd)

    # Find first model and export to TXT
    model_dir = find_model_subdir(sparse_dir)
    if not model_dir:
        raise RuntimeError(f"No COLMAP model produced in {sparse_dir}. Check inputs and matches.")
    print(f"Model produced at: {model_dir}")

    # Export to TXT for convenience
    run([
        "colmap", "model_converter",
        "--input_path", str(model_dir),
        "--output_path", str(model_dir),
        "--output_type", "TXT",
    ])

    print(f"TXT model exported in: {model_dir}")


def parse_args():
    p = argparse.ArgumentParser(
        description="Ingest '*cutout.jpg' images from an input folder and run COLMAP SfM."
    )
    p.add_argument(
        "--input_dir",
        type=str,
        default=INPUT_FOLDER,
        help="Folder containing images (default: INPUT_FOLDER above)",
    )
    p.add_argument(
        "--workspace_dir",
        type=str,
        default=WORKSPACE_FOLDER,
        help="Workspace directory for SfM outputs (default: WORKSPACE_FOLDER above)",
    )
    p.add_argument(
        "--images_subdir",
        type=str,
        default=IMAGES_SUBFOLDER,
        help="Subdir under workspace where images will be placed",
    )
    p.add_argument(
        "--suffix",
        type=str,
        default=FILENAME_SUFFIX,
        help="Filename suffix to select images",
    )
    p.add_argument(
        "--no_gpu",
        action="store_true",
        help="Disable GPU for SIFT extraction/matching (overrides USE_GPU above).",
    )
    return p.parse_args()


def _coerce_path(p):
    if p is None:
        return None
    return Path(p)


def main():
    args = parse_args()

    # Merge CLI args with in-script defaults
    input_dir = _coerce_path(args.input_dir) or (_coerce_path(INPUT_FOLDER))
    workspace_dir = _coerce_path(args.workspace_dir) or (_coerce_path(WORKSPACE_FOLDER))
    images_dir = ((workspace_dir / args.images_subdir).resolve()) if workspace_dir else None
    use_gpu = (not args.no_gpu) if USE_GPU else (False and not args.no_gpu)
    # If CLI provided --no_gpu, force False
    if args.no_gpu:
        use_gpu = False

    # Validate required paths
    if input_dir is None or workspace_dir is None:
        print("Please set INPUT_FOLDER and WORKSPACE_FOLDER at the top of the script, or pass --input_dir and --workspace_dir.", file=sys.stderr)
        sys.exit(2)

    input_dir = input_dir.resolve()
    workspace_dir = workspace_dir.resolve()
    images_dir = images_dir.resolve()

    if not input_dir.exists():
        print(f"Input directory does not exist: {input_dir}", file=sys.stderr)
        sys.exit(1)

    print(f"Input dir: {input_dir}")
    print(f"Workspace dir: {workspace_dir}")
    print(f"Images dir: {images_dir}")
    print(f"Suffix: *{args.suffix}")
    print(f"Use GPU: {use_gpu}")

    ensure_colmap_available()
    copy_cutouts(input_dir, images_dir, args.suffix)
    run_sfm(images_dir, workspace_dir, use_gpu=use_gpu)

    print("Done.")


if __name__ == "__main__":
    main()