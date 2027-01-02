# Changelog — `Othello-Android`

## [2.3.0] - 2027-01-02
- Replaced dark emerald velvet & gold palette with bright mint-sage canvas, crisp white cards/borders, leaf/sky/coral buttons, and clean standard red/white itch.io + sky-blue GitHub icons.

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Complete version control & release governance (`.gitignore`, `.gitattributes`, `VERSIONING.md`, `CONTRIBUTING.md`, `CHANGELOG.md`).

## [2.2.0] - 2026-12-30

### Changed & Fixed
- Replaced double-bouncing `place.ogg` with a synthesized single 65ms wooden *tock* `place.wav` and removed overlapping flip sound on player moves.
- Dynamically sized Game Over card width so messages like `"Computer won by 10 points."` never clip on either side.
- Scaled in-game HUD and `RESET`/`HINTS` buttons cleanly using `min(width, height)` so both portrait and landscape fit with generous padding.

## [2.1.0] - 2026-12-30

### Changed & Added
- Added 5-file audio pack (`bgm.ogg`, `place.ogg`, `flip.wav`, `win.wav`, `click.ogg`) & `SOUND` toggle
- Cached 3D emerald-felt tactile buttons in `ui.py`
- Fixed landscape `itch.io`/`GitHub` medallion overlap on `QUIT`

### Fixed (CI)
- Replaced missing `curl`/`unzip` with Python stdlib `urllib.request` + `zipfile` in `.github/workflows/build.yml` for reliable automated itch.io deploys inside `kivy/buildozer:latest`.

## [2.0.0] - 2026-12-29

### Added
- Bespoke emerald/gold `itch.io` & `GitHub` medallions
- Full publication assets & automated itch.io/GitHub releases

## [1.0.0]

- Initial Android port packaged with Buildozer + `pygame-ce`.
