<div align="center">

<a href="https://github.com/chiefhamim/noorjahan-potplayer/releases/latest"><img src=".github/assets/banner.png" alt="Noorjahan, a skin for PotPlayer by chiefhamim" width="100%"></a>

<br>

**A calm, colourful skin for PotPlayer.**<br>
Dark and Light · coloured Fluent icons · the Inter typeface

<br>

[![Version](https://img.shields.io/badge/version-1.0.0-1D786B?style=flat-square)](CHANGELOG.md)
[![PotPlayer](https://img.shields.io/badge/PotPlayer-64--bit-55514C?style=flat-square)](https://potplayer.daum.net/)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-55514C?style=flat-square)](#install)
[![License](https://img.shields.io/badge/license-MIT-55514C?style=flat-square)](LICENSE)

<b><a href="https://github.com/chiefhamim/noorjahan-potplayer/releases/latest">Download</a></b>
&nbsp;&nbsp;·&nbsp;&nbsp;
<a href="#gallery">Gallery</a>
&nbsp;&nbsp;·&nbsp;&nbsp;
<a href="#install">Install</a>
&nbsp;&nbsp;·&nbsp;&nbsp;
<a href="CHANGELOG.md">Changelog</a>

</div>

<br>

## <picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/headings/what-it-changes-dark.svg"><img src=".github/assets/headings/what-it-changes-light.svg" alt="What it changes" height="31"></picture>

**Quiet surfaces, one teal accent, and icons that each have their own colour.** The bar stays the same 62 px as PotPlayer's default.

<table>
<tr>
<td width="33%" valign="top"><b>Centred transport</b><br><sub>Previous · play/pause · next sit in the middle under the seek bar at every window size.</sub></td>
<td width="33%" valign="top"><b>Coloured Fluent icons</b><br><sub>Open, stop, subtitles, audio, repeat, screenshot, playlist and more, each in its own soft colour.</sub></td>
<td width="33%" valign="top"><b>Narrow-window aware</b><br><sub>Small windows drop the least-used buttons first. The volume slider never disappears.</sub></td>
</tr>
<tr>
<td valign="top"><b>Playlist dock</b><br><sub>Pill tabs, a search field and a clean list that matches the player.</sub></td>
<td valign="top"><b>Control panel (F7)</b><br><sub>Video, audio, subtitle and playback pages with teal sliders and flat buttons.</sub></td>
<td valign="top"><b>Everywhere you look</b><br><sub>Audio window, mini player, right-click menus and dialog frames are themed too.</sub></td>
</tr>
</table>

<a id="gallery"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/headings/gallery-dark.svg"><img src=".github/assets/headings/gallery-light.svg" alt="Gallery" height="31"></picture>

<p align="center">
  <img src=".github/assets/gallery/01-main-dark.png" alt="Main window, Dark" width="49%">
  <img src=".github/assets/gallery/02-main-light.png" alt="Main window, Light" width="49%">
</p>
<p align="center">
  <img src=".github/assets/gallery/03-playlist-dark.png" alt="Playlist, Dark" width="49%">
  <img src=".github/assets/gallery/04-playlist-light.png" alt="Playlist, Light" width="49%">
</p>
<p align="center">
  <img src=".github/assets/gallery/05-panel-dark.png" alt="Control panel, Dark" width="32%">
  <img src=".github/assets/gallery/06-panel-light.png" alt="Control panel, Light" width="32%">
  <img src=".github/assets/gallery/07-menu.png" alt="Right-click menu" width="33%">
</p>

<a id="install"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/headings/install-dark.svg"><img src=".github/assets/headings/install-light.svg" alt="Install" height="31"></picture>

1. Download `Noorjahan.Dark.dsf` and/or `Noorjahan.Light.dsf` from the **[latest release](https://github.com/chiefhamim/noorjahan-potplayer/releases/latest)**.
2. Copy them into PotPlayer's `Skins` folder, usually `C:\Program Files\DAUM\PotPlayer\Skins`.
3. In PotPlayer: right-click → **Skins** → pick **Noorjahan.Dark** or **Noorjahan.Light**
   (or Preferences → General → Skins).

## <picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/headings/known-limits-dark.svg"><img src=".github/assets/headings/known-limits-light.svg" alt="Known limits" height="31"></picture>

<sub>These come from PotPlayer itself, not the skin.</sub>

- **Menus are dark in both themes.** PotPlayer draws submenu arrows, ticks and radio dots in the Windows theme colour
  (white when Windows is in dark mode), so a white menu would hide them.
- The menu hover highlight has a slight gradient that PotPlayer draws; a skin cannot make it flat.
- The inside of Preferences and other dialogs is standard Windows controls; the skin themes their frame, tabs and buttons.

## <picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/headings/build-dark.svg"><img src=".github/assets/headings/build-light.svg" alt="Build from source" height="31"></picture>

Needs Windows, Python 3.10+ and PotPlayer installed (the build starts from PotPlayer's own `Default.dsf`,
which is not redistributed here).
```
pip install -r requirements.txt
python build.py            # -> dist\Noorjahan Dark.dsf, dist\Noorjahan Light.dsf
```
If PotPlayer is installed somewhere else, set `POTPLAYER_DEFAULT_DSF` to the path of its `Skins\Default.dsf`.

| file | what it does |
|---|---|
| `build.py` | unpacks Default, repaints every sprite sheet to the Noorjahan palette, runs the stages, zips the .dsf |
| `sheet.py` | `Noorjahan.png`, the skin's own sprite sheet: palette, buttons, sliders, title bar, frame |
| `layout.py` | the seek row and control row |
| `patch.py` | everything else: title bar, menus, playlist, dock, control panel, dialogs, audio band, mini player |
| `tools/readme_art.py` | this page's banner, headings and gallery |

## <picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/headings/credits-dark.svg"><img src=".github/assets/headings/credits-light.svg" alt="Credits" height="31"></picture>

- [PotPlayer](https://potplayer.daum.net/) by Kakao. This skin is built on PotPlayer's Default skin and uses PotPlayer's own logo; it is not affiliated with Kakao.
- Icons: [Fluent UI System Icons](https://github.com/microsoft/fluentui-system-icons) (MIT, `fluent/LICENSE`).
- Font: [Inter](https://github.com/rsms/inter) (SIL Open Font License 1.1, `fonts/OFL.txt`).
- Also by chiefhamim: [Noorjahan for qBittorrent](https://github.com/chiefhamim/noorjahan-qbittorrent).

## <picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/headings/license-dark.svg"><img src=".github/assets/headings/license-light.svg" alt="License" height="31"></picture>

MIT for the skin's own code and artwork ([LICENSE](LICENSE)). Inter, the Fluent icons and PotPlayer keep their own terms: see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
