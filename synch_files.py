import argparse
import logging
import os
import shutil
from datetime import datetime
from pathlib import Path

IGNORED_EXTENSIONS = (".Rhistory", ".tmp", ".lock")

# ------------------------------------------------------------
# --- Functions
# ------------------------------------------------------------

def delete_extra_files(reference_dir: Path, target_dir: Path, dry_run: bool = False):
    """Delete files and folders in target_dir that do not exist in reference_dir."""
    for root, dirs, files in os.walk(target_dir, topdown=False):
        rel_path = Path(root).relative_to(target_dir)
        ref_path = reference_dir / rel_path

        for filename in files:
            target_file = Path(root) / filename
            ref_file = ref_path / filename
            if not ref_file.exists():
                if dry_run:
                    logging.info(f"[Dry-run] Would delete file: {target_file}")
                else:
                    try:
                        target_file.unlink()
                        logging.info(f"Deleted extra file: {target_file}")
                    except OSError as e:
                        logging.error(f"Failed to delete file {target_file}: {e}")

        for dirname in dirs:
            target_subdir = Path(root) / dirname
            ref_subdir = ref_path / dirname
            if not ref_subdir.exists():
                if dry_run:
                    logging.info(f"[Dry-run] Would delete directory: {target_subdir}")
                else:
                    try:
                        shutil.rmtree(target_subdir)
                        logging.info(f"Deleted extra directory: {target_subdir}")
                    except OSError as e:
                        logging.error(f"Failed to delete directory {target_subdir}: {e}")


def copy_file(src: Path, dst: Path, dry_run: bool = False):
    """Copy one file, preserving metadata and creating destination directories."""
    try:
        if any(src.name.endswith(ext) for ext in IGNORED_EXTENSIONS):
            logging.info(f"Skipped ignored file: {src}")
            return

        if dry_run:
            logging.info(f"[Dry-run] Would copy: {src} -> {dst}")
            return

        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        logging.info(f"Copied: {src} -> {dst}")

    except PermissionError as e:
        logging.warning(f"Permission denied copying {src} to {dst}: {e}")
    except OSError as e:
        logging.error(f"Failed to copy {src} to {dst}: {e}")


def sync_dirs(src_dir: Path, dst_dir: Path, dry_run: bool = False):
    """Copy new or newer files recursively from src_dir to dst_dir."""
    for root, dirs, files in os.walk(src_dir):
        rel_path = Path(root).relative_to(src_dir)
        for filename in files:
            src_file = Path(root) / filename
            dst_file = dst_dir / rel_path / filename

            try:
                if not dst_file.exists() or os.path.getmtime(src_file) > os.path.getmtime(dst_file):
                    copy_file(src_file, dst_file, dry_run=dry_run)
            except OSError as e:
                logging.error(f"Error comparing {src_file} and {dst_file}: {e}")


def bi_directional_sync(dir1: Path, dir2: Path, dry_run: bool = False):
    """Copy newer files in both directions without propagating deletions."""
    logging.info(f"Syncing from {dir1} to {dir2}")
    sync_dirs(dir1, dir2, dry_run=dry_run)

    logging.info(f"Syncing from {dir2} to {dir1}")
    sync_dirs(dir2, dir1, dry_run=dry_run)


# ------------------------------------------------------------
# --- Main functionality
# ------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(description="Bi-directional file sync")
    parser.add_argument("--src", help="Source directory", required=True)
    parser.add_argument("--dst", help="Destination directory", required=True)
    parser.add_argument(
        "-r",
        "--reference",
        choices=["source", "destination"],
        help="If specified, only syncs from one side to the other.",
    )
    parser.add_argument(
        "--mirror",
        action="store_true",
        help="With --reference, delete target files absent from the reference.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview copy and delete actions without making changes.",
    )
    return parser


def configure_logging():
    log_file = Path(__file__).with_name("sync_log.txt")
    handler = logging.FileHandler(str(log_file), mode="w", encoding="utf-8")
    logging.basicConfig(
        handlers=[handler],
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    src_dir = Path(args.src)
    dst_dir = Path(args.dst)

    if args.mirror and not args.reference:
        parser.error("--mirror requires --reference")
    if not src_dir.is_dir():
        parser.error(f"Source directory does not exist or is not a directory: {src_dir}")
    if not dst_dir.is_dir():
        parser.error(f"Destination directory does not exist or is not a directory: {dst_dir}")

    configure_logging()

    start_time = datetime.now()
    logging.info("=== Sync started ===")

    if args.reference == "source":
        logging.info("Reference mode: syncing source -> destination only")
        sync_dirs(src_dir, dst_dir, dry_run=args.dry_run)
        if args.mirror:
            logging.info("Mirror mode: deleting extra files in destination")
            delete_extra_files(src_dir, dst_dir, dry_run=args.dry_run)
    elif args.reference == "destination":
        logging.info("Reference mode: syncing destination -> source only")
        sync_dirs(dst_dir, src_dir, dry_run=args.dry_run)
        if args.mirror:
            logging.info("Mirror mode: deleting extra files in source")
            delete_extra_files(dst_dir, src_dir, dry_run=args.dry_run)
    else:
        logging.info("Bi-directional sync mode")
        bi_directional_sync(src_dir, dst_dir, dry_run=args.dry_run)

    logging.info(f"✅ Sync complete. Duration: {datetime.now() - start_time}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())