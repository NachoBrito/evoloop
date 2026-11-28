#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""Minimalistic CLI to install or update Evoloop skills in `.agents/skills`."""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Sequence

try:
    from . import __version__
except ImportError:
    __version__ = "0.1.0"

DEFAULT_SKILLS_SUBDIR = Path(".agents") / "skills"
IGNORED_DIR_NAMES = frozenset({"__pycache__", ".git", ".pytest_cache"})
IGNORED_FILE_NAMES = frozenset({".DS_Store"})
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo", ".iml"})

SyncStatus = Literal["installed", "updated", "up-to-date"]


@dataclass(frozen=True)
class SkillSyncResult:
    name: str
    status: SyncStatus
    file_count: int


@dataclass(frozen=True)
class SyncReport:
    source: Path
    destination: Path
    created_destination: bool
    dry_run: bool
    results: tuple[SkillSyncResult, ...]


def discover_skills(skills_source: Path) -> list[Path]:
    """Return sorted skill directories under `skills_source` that contain `SKILL.md`."""
    if not skills_source.is_dir():
        raise FileNotFoundError(f"Skills source directory does not exist: {skills_source}")
    return [
        entry
        for entry in sorted(skills_source.iterdir())
        if entry.is_dir() and (entry / "SKILL.md").is_file()
    ]


def resolve_skills_source(explicit_source: Path | None = None) -> Path:
    """Locate bundled skills inside the installed package or the local repository."""
    if explicit_source is not None:
        source = explicit_source.expanduser().resolve()
        if not source.is_dir():
            raise FileNotFoundError(f"Skills source directory does not exist: {source}")
        return source

    module_dir = Path(__file__).resolve().parent
    bundled_skills = module_dir / "_skills"
    if bundled_skills.is_dir() and discover_skills(bundled_skills):
        return bundled_skills

    for parent in module_dir.parents:
        candidate = parent / DEFAULT_SKILLS_SUBDIR
        if candidate.is_dir() and discover_skills(candidate):
            return candidate

    raise FileNotFoundError(
        "Could not locate bundled Evoloop skills. "
        "Reinstall evoloop-cli or pass --source <path-to-.agents/skills>."
    )


def _is_ignored(rel_parts: tuple[str, ...], file_path: Path) -> bool:
    if any(part in IGNORED_DIR_NAMES for part in rel_parts[:-1]):
        return True
    return file_path.name in IGNORED_FILE_NAMES or file_path.suffix in IGNORED_SUFFIXES


def collect_skill_files(skill_dir: Path) -> dict[str, Path]:
    """Return relative POSIX paths to non-ignored files within `skill_dir`."""
    files: dict[str, Path] = {}
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(skill_dir)
        if _is_ignored(rel.parts, path):
            continue
        files[rel.as_posix()] = path
    return files


def _is_skill_up_to_date(src_files: dict[str, Path], dst_dir: Path) -> bool:
    if not dst_dir.is_dir():
        return False
    dst_files = collect_skill_files(dst_dir)
    if set(src_files.keys()) != set(dst_files.keys()):
        return False
    for rel_path, src_file in src_files.items():
        if src_file.read_bytes() != dst_files[rel_path].read_bytes():
            return False
    return True


def _write_skill_dir(src_files: dict[str, Path], dst_dir: Path) -> None:
    """Write `src_files` into `dst_dir` cleanly via a staging sibling directory."""
    staging_parent = dst_dir.parent
    staging_dir = Path(tempfile.mkdtemp(prefix=f".{dst_dir.name}.tmp-", dir=staging_parent))
    try:
        for rel_path, src_file in src_files.items():
            out_file = staging_dir / rel_path
            out_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, out_file)

        if dst_dir.exists():
            shutil.rmtree(dst_dir)
        staging_dir.rename(dst_dir)
    except Exception:
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)
        raise


def sync_skills(
    target_dir: Path,
    *,
    skills_dir: Path = DEFAULT_SKILLS_SUBDIR,
    source_dir: Path | None = None,
    dry_run: bool = False,
) -> SyncReport:
    """Create `.agents/skills` if needed and copy or update every Evoloop skill."""
    resolved_source = resolve_skills_source(source_dir)
    skills = discover_skills(resolved_source)
    if not skills:
        raise FileNotFoundError(f"No skills with SKILL.md found in {resolved_source}")

    dest_skills_dir = (
        skills_dir.expanduser().resolve()
        if skills_dir.is_absolute()
        else (target_dir.expanduser().resolve() / skills_dir).resolve()
    )

    if resolved_source == dest_skills_dir:
        raise ValueError(
            f"Source and destination skills directories are the same: {dest_skills_dir}"
        )

    created_destination = not dest_skills_dir.exists()
    if not dry_run:
        dest_skills_dir.mkdir(parents=True, exist_ok=True)

    results: list[SkillSyncResult] = []
    for skill_src in skills:
        src_files = collect_skill_files(skill_src)
        skill_dst = dest_skills_dir / skill_src.name

        if not skill_dst.exists():
            status: SyncStatus = "installed"
            if not dry_run:
                _write_skill_dir(src_files, skill_dst)
        elif _is_skill_up_to_date(src_files, skill_dst):
            status = "up-to-date"
        else:
            status = "updated"
            if not dry_run:
                _write_skill_dir(src_files, skill_dst)

        results.append(
            SkillSyncResult(name=skill_src.name, status=status, file_count=len(src_files))
        )

    return SyncReport(
        source=resolved_source,
        destination=dest_skills_dir,
        created_destination=created_destination,
        dry_run=dry_run,
        results=tuple(results),
    )


def _add_sync_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Target project directory (default: current directory).",
    )
    parser.add_argument(
        "--here",
        action="store_true",
        help="Install or update skills in the current directory.",
    )
    parser.add_argument(
        "--skills-dir",
        type=Path,
        default=DEFAULT_SKILLS_SUBDIR,
        help="Destination skills directory, relative to target or absolute (default: .agents/skills).",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Optional custom source directory containing skill folders.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview skill changes without writing files.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evoloop",
        description="Bootstrap and update Evoloop skills in .agents/skills.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"evoloop-cli {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")

    init_parser = subparsers.add_parser(
        "init",
        help="Create .agents/skills if needed and install or update every Evoloop skill.",
    )
    _add_sync_arguments(init_parser)

    update_parser = subparsers.add_parser(
        "update",
        help="Update every Evoloop skill in .agents/skills (alias of init).",
    )
    _add_sync_arguments(update_parser)

    list_parser = subparsers.add_parser(
        "list",
        help="List bundled Evoloop skills.",
    )
    list_parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Optional custom source directory containing skill folders.",
    )

    subparsers.add_parser("version", help="Print the installed evoloop-cli version.")
    return parser


def _print_sync_report(report: SyncReport) -> None:
    prefix = "[dry-run] " if report.dry_run else ""
    if report.created_destination:
        action = "Would create" if report.dry_run else "Created"
        print(f"{prefix}{action} {report.destination}")

    for item in report.results:
        label = item.status.upper().ljust(10)
        print(f"{prefix}  {label} {item.name} ({item.file_count} files)")

    installed = sum(1 for item in report.results if item.status == "installed")
    updated = sum(1 for item in report.results if item.status == "updated")
    up_to_date = sum(1 for item in report.results if item.status == "up-to-date")

    print(
        f"{prefix}Synced {len(report.results)} skills in {report.destination} "
        f"({installed} installed, {updated} updated, {up_to_date} up-to-date)."
    )
    if not report.dry_run and (installed > 0 or updated > 0):
        print(
            "Next step: run evoloop-new in an empty directory, "
            "or evoloop-constitution in an existing repository."
        )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "version":
        print(f"evoloop-cli {__version__}")
        return 0

    if args.command == "list":
        try:
            source = resolve_skills_source(args.source)
            skills = discover_skills(source)
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        for skill_dir in skills:
            print(skill_dir.name)
        return 0

    if args.command in ("init", "update"):
        if args.here and args.target is not None:
            print("Error: pass either a target directory or --here, not both.", file=sys.stderr)
            return 2
        target_dir = Path(".") if (args.here or args.target is None) else Path(args.target)
        try:
            report = sync_skills(
                target_dir,
                skills_dir=args.skills_dir,
                source_dir=args.source,
                dry_run=args.dry_run,
            )
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        _print_sync_report(report)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
