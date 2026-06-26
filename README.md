# google-takeout-media

Extrait **uniquement les médias** (photos, vidéos, audios) d'un export Google Takeout.

- Ignore complètement les `.json` (métadonnées), `.html`, et autres fichiers textes/scripts.
- Zéro dépendance (Python stdlib uniquement).
- Réutilisable, non personnel.
- Gère les exports découpés en plusieurs parties (`takeout-...-001`, etc.).
- Déduplique automatiquement les fichiers identiques (même nom + même taille).

## Pourquoi ?

Un Takeout contient souvent des milliers de fichiers `.json` (un par photo/vidéo + historique + etc.) et des tonnes de `.html` (Mon activité).

Ce script copie **seulement** ce qui est photo, vidéo ou audio, et laisse le reste.

## Installation

```bash
git clone git@github.com:ledutheo/google-takeout-media.git
cd google-takeout-media
chmod +x takeout-media.sh google-takeout-media.py
```

## Usage

```bash
# Basique (structure préservée)
./takeout-media.sh ~/Downloads/Takeout

# Vers un dossier précis
./takeout-media.sh ~/Downloads/Takeout -o ~/takeout-medias

# Plusieurs parties d'export + tout à plat
./takeout-media.sh takeout-2024* -o ./mes-photos --flatten

# Voir ce qui serait copié sans rien faire
./takeout-media.sh /chemin/Takeout -n -v
```

### Options Python direct

```bash
python3 google-takeout-media.py /path/Takeout -o sortie
python3 google-takeout-media.py part1 part2 part3 --flatten -o sortie
python3 google-takeout-media.py . --by-year -o ~/medias-organises
python3 google-takeout-media.py . --dry-run
```

## Ce qui est copié par défaut

**Photos / images**
`.jpg .jpeg .png .gif .webp .heic .heif .raw .dng .tiff .tif .bmp .avif .jxl .cover`

**Vidéos**
`.mp4 .mov .avi .mkv .webm .m4v .3gp .mpg .mpeg .ts .mts .m2ts ...`

**Audio** (y compris enregistrements vocaux)
`.mp3 .m4a .aac .wav .flac .ogg .opus ...`

Les fichiers `.cover` (covers générés par Google pour photos/vidéos animées) sont inclus.

## Structure de sortie

Par défaut : la hiérarchie relative est préservée (ex: `Google Photos/Photos from 2024/...`).

Avec `--flatten` : tous les fichiers dans un seul dossier (les collisions de noms sont gérées en ajoutant `_1`, `_2`...).

Avec `--by-year` (fortement recommandé) : les médias sont placés dans des sous-dossiers par année (`2019/`, `2023/`, ...). 
L'année est extraite en priorité depuis le nom de fichier (PXL_2024..., "Photos from 2015", etc.) puis depuis la date du fichier.

Exemple avec `--by-year` :
```
takeout-media/
  2023/
    PXL_20230101_....jpg
  2024/
    ...
```

Les doublons exacts (même nom + même taille) sont ignorés, même s'ils apparaissent dans plusieurs parties de l'export.

## Exemple de résultat

Avant (dans le Takeout) :
```
Takeout/
  Google Photos/
    Photos from 2023/
      PXL_20230101_123456789.jpg
      PXL_20230101_123456789.jpg.json
      ...
  Mon activité/
    ...
```

Après :
```
takeout-media/
  Google Photos/
    Photos from 2023/
      PXL_20230101_123456789.jpg
      ...
```

Ou avec `--flatten` :
```
takeout-media/
  PXL_20230101_123456789.jpg
  ...
```

Avec `--by-year` (recommandé) :
```
takeout-media/
  2023/
    PXL_20230101_123456789.jpg
  2024/
    ...
```

## Licence

MIT — libre et simple.
