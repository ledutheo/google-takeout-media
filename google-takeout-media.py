#!/usr/bin/env python3
"""Extrait les médias (photos, vidéos, audios) depuis un export Google Takeout.

Script simple, sans dépendances, réutilisable et non personnel.
Ignore les fichiers .json, .html et métadonnées associées.
Copie les vrais médias en préservant (ou non) la structure.

Usage de base :
  python3 google-takeout-media.py ~/chemin/vers/Takeout -o ~/takeout-media
  python3 google-takeout-media.py part1 part2 part3 -o sortie --flatten
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

# Extensions considérées comme médias (photo / vidéo / audio)
MEDIA_EXTS: set[str] = {
    # Images / photos
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif",
    ".raw", ".dng", ".tiff", ".tif", ".bmp", ".avif", ".jxl",
    # Vidéos
    ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".3gp",
    ".mpg", ".mpeg", ".ts", ".mts", ".m2ts", ".wmv", ".flv",
    # Audio (y compris enregistrements vocaux Google)
    ".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".wma",
    # Divers issus de Takeout (covers de photos animées / vidéos)
    ".cover",
}

# Toujours exclus même si on élargit plus tard
ALWAYS_EXCLUDE: set[str] = {".json", ".html", ".htm"}


def human_size(n: int) -> str:
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "o" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} Po"


def is_media_file(p: Path) -> bool:
    ext = p.suffix.lower()
    if ext in ALWAYS_EXCLUDE:
        return False
    return ext in MEDIA_EXTS


def iter_media_files(roots: Iterable[Path]) -> Iterable[Path]:
    for root in roots:
        if not root.exists():
            print(f"[attention] Dossier introuvable : {root}", file=sys.stderr)
            continue
        for p in root.rglob("*"):
            if p.is_file() and is_media_file(p):
                yield p


def clean_relative_path(rel: Path) -> Path:
    """Nettoie le chemin relatif : supprime les segments Takeout / takeout-xxx parasites."""
    cleaned = []
    for part in rel.parts:
        low = part.lower()
        if part in {"Takeout", "takeout"} or low.startswith("takeout-"):
            continue
        cleaned.append(part)
    return Path(*cleaned) if cleaned else Path(rel.name)


def get_media_year(p: Path) -> int | None:
    """Extrait année (bon pour Google, prudent pour les autres)."""
    # Nom du fichier d abord
    for m in re.finditer(r'\b(19|20)\d{2}\b', p.name):
        y = int(m.group(0))
        if 1990 <= y <= 2035:
            return y

    # Dossiers (sauf préfixes export)
    parts = list(p.parts)
    for i, part in enumerate(parts):
        if i < 2 and any(x in part.lower() for x in ["takeout", "facebook", "export"]):
            continue
        for m in re.finditer(r'\b(19|20)\d{2}\b', str(part)):
            y = int(m.group(0))
            if 1990 <= y <= 2035:
                return y

    # mtime
    try:
        y = datetime.fromtimestamp(p.stat().st_mtime).year
        if 1990 <= y <= 2035:
            return y
    except Exception:
        pass
    return None


def extract_media(
    inputs: list[Path],
    output: Path,
    *,
    flatten: bool = False,
    by_year: bool = False,
    dry_run: bool = False,
    verbose: bool = False,
) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)

    seen: dict[tuple[str, int], Path] = {}  # (basename, size) -> premier chemin vu
    copied = 0
    skipped_dup = 0
    skipped_nonmedia = 0  # pas utilisé ici mais pour futur
    total_bytes = 0

    files = list(iter_media_files(inputs))
    total_candidates = len(files)

    print(f"Trouvé {total_candidates} fichiers médias candidats dans {len(inputs)} source(s).")

    for src in files:
        key = (src.name, src.stat().st_size)

        if key in seen:
            skipped_dup += 1
            if verbose:
                print(f"  doublon ignoré: {src}")
            continue

        # === Calcul de la destination (avec support --by-year) ===
        year = get_media_year(src) if by_year else None
        if by_year:
            year_dir = str(year) if year else "date_inconnue"
        else:
            year_dir = None

        if flatten:
            # À plat + éventuellement sous YYYY/
            name = src.name
            base_dir = output / year_dir if year_dir else output
            target = base_dir / name

            # Gérer collisions (même nom dans le même year_dir ou racine)
            if target.exists():
                if target.stat().st_size == src.stat().st_size:
                    skipped_dup += 1
                    seen[key] = target
                    continue
                stem = src.stem
                suffix = src.suffix
                i = 1
                while True:
                    candidate = base_dir / f"{stem}_{i}{suffix}"
                    if not candidate.exists():
                        target = candidate
                        break
                    if candidate.stat().st_size == src.stat().st_size:
                        skipped_dup += 1
                        target = None  # type: ignore
                        break
                    i += 1
                if target is None:
                    continue
        else:
            # Structure préservée (nettoyée) + éventuellement YYYY/
            rel = None
            for inp in inputs:
                try:
                    if src.is_relative_to(inp):
                        rel = src.relative_to(inp)
                        break
                except Exception:
                    pass
            if rel is None:
                rel = Path(src.name)
            rel = clean_relative_path(rel)

            if year_dir:
                target = output / year_dir / rel
            else:
                target = output / rel

        target.parent.mkdir(parents=True, exist_ok=True)

        # Dernière vérif si existe déjà avec même taille
        if target.exists():
            try:
                if target.stat().st_size == src.stat().st_size:
                    skipped_dup += 1
                    seen[key] = target
                    continue
            except OSError:
                pass

        if verbose:
            print(f"  {'[dry] ' if dry_run else ''}{src} -> {target}")

        if not dry_run:
            try:
                shutil.copy2(src, target)
            except Exception as e:
                print(f"[erreur] copie impossible {src} : {e}", file=sys.stderr)
                continue

        seen[key] = target
        copied += 1
        total_bytes += src.stat().st_size

        if copied % 200 == 0:
            print(f"  ... {copied} copiés")

    return {
        "copied": copied,
        "skipped_dup": skipped_dup,
        "total_bytes": total_bytes,
        "candidates": total_candidates,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extrait médias (photos, vidéos, audio) d'un Google Takeout.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples :
  python3 google-takeout-media.py ~/Downloads/Takeout -o ~/takeout-media
  python3 google-takeout-media.py Takeout1 Takeout2 --by-year -o ./medias
  python3 google-takeout-media.py . --flatten --by-year -n -v
""",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="Un ou plusieurs dossiers racine d'export Takeout (décompressés)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("takeout-media"),
        help="Dossier de destination (créé si nécessaire)",
    )
    parser.add_argument(
        "--flatten",
        action="store_true",
        help="Copier tous les fichiers à plat (sans sous-dossiers)",
    )
    parser.add_argument(
        "-y",
        "--by-year",
        "--organize-by-year",
        dest="by_year",
        action="store_true",
        help="Trier les médias par année (sous-dossiers 2018/, 2019/, ...)",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Ne rien copier, juste afficher ce qui serait fait",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Afficher chaque fichier copié",
    )

    args = parser.parse_args(argv)

    print("=== Extracteur médias Google Takeout ===")
    print(f"Entrées  : {', '.join(str(p) for p in args.inputs)}")
    print(f"Sortie   : {args.output}")
    mode = []
    if args.flatten:
        mode.append("FLATTEN")
    if args.by_year:
        mode.append("PAR ANNÉE")
    print(f"Mode     : {' + '.join(mode) if mode else 'structure préservée'}")
    if args.dry_run:
        print("         (DRY-RUN : rien ne sera écrit)")
    print()

    result = extract_media(
        inputs=args.inputs,
        output=args.output,
        flatten=args.flatten,
        by_year=args.by_year,
        dry_run=args.dry_run,
        verbose=args.verbose,
    )

    print()
    print("=== Résumé ===")
    print(f"  Fichiers candidats : {result['candidates']}")
    print(f"  Copiés             : {result['copied']}")
    print(f"  Doublons ignorés   : {result['skipped_dup']}")
    print(f"  Volume copié       : {human_size(result['total_bytes'])}")
    if args.dry_run:
        print("  (dry-run : aucun fichier écrit)")
    print(f"\nMédias disponibles dans : {args.output.resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
