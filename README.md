# ACR Pak Manager

Manage supported community stages for Assetto Corsa Rally

**[Download the Windows installer](https://github.com/Faviogames/ACR-Mod-Manager/releases/latest)

[Your records online!](https://acrsplits.online/)**


## Get started

1. Install and open ACR Pak Manager. Steam libraries are detected automatically; if necessary, select your Steam folder. Selecting the game folder remains an advanced fallback.
2. Install a supported mod normally, or put its complete `.pak` / `.utoc` / `.ucas` set in `Paks` or `~mods`. Keep its original registry for first integration.
3. Close ACR and click **Scan**. It finds recognized packages in `Paks` and its subfolders, gathers them in `~mods` and replaces recognized old registries with a merged menu in one backed-up transaction. Native game packages, unknown mods and backup/work folders remain untouched. Different duplicate versions stop for review. Scanning is manual.
4. Use **Enable / Disable** to apply changes immediately; disabled stages are kept outside the game packages folder.

The manager builds menu tables from your installed game's originals and the supported stages it finds. It preserves stage images and descriptions, keeps backups, and offers **Restore backup**. See Settings for the backup locations. No level packs or game originals are distributed here.

Windows x64, Microsoft Edge WebView2 Runtime and a compatible ACR installation are required. This release targets ACR build **26756580**. The installer bundles Python and .NET; Stage Exporter and its closed core are not required. The first table extraction requires Internet for retoc's SHA256-checked compression dependency. The installer is not code-signed.

English / EspaÃ±ol are available in the app. Updates opens the official release page when a newer stable installer is available; run that installer with the app closed. User settings and manager data remain separate from application versions.


## Sando BioBio 0.4.5

Extract the original download, close ACR and use **Add manually** to select the complete folder containing `files/stage.json`. Selecting `files/` or `files/stage/` also works. No prior Sando installer run or old SandoRegistry is required. The manager reads the reviewed registration recipe and original PNGs and builds menu rows/textures from the user's current game originals. Both directions, Chile artwork and descriptions are included; unchanged level files are reused.

A generated SandoRegistry is retired with backup only when every registration, original-game auxiliary table and original image matches the reviewed merge. Registries with extra stages, custom changes or different images remain untouched and block synchronization. If Sando is already installed, add its original download once to provide the verified metadata and images.

Package version-only changes can be recognized when the reviewed level bytes, registration recipe and original images stay identical. Changed content or game builds still require review. This is menu compatibility, not a driving-quality guarantee.

## Reviewed external mods

- **Chile BioBio 0.4.4 / 0.4.5 â€” Sando Rally:** Both directions supported. Legacy 0.4.4 uses its original registry; 0.4.5 can be imported directly from its complete download folder.
- **ThiÃ©rache S1 3.3 / 3.4 â€” Oxmod:** First integration needs its original registry triplet installed alongside the level files.


Thiérache updates can also be recognized locally if retoc verifies their integrity, their package paths/IDs match the reviewed layout, the small legacy .pak is unchanged, and the menu registry is identical. Cached verified registry rows/images can be reused after updating the level. Changed layouts, registries and game builds still need review; Legacy BioBio 0.4.4 remains supported; see the 0.4.5 recipe import above. Menu compatibility is not an in-game driving test.

For manual Thiérache import, select its extracted `~mods` folder and keep `menu/S1_seule/` beside it in the original layout. Combined registries that also register unreviewed maps are not retired automatically.

## Mod authors

Use **Submit a mod** in the app for the request template. Contact **faviogames** on [Discord](https://discord.com/users/180799704412585984). Include the mod's version, download link, target game build, dependencies, whether it works alone, which menu tables it replaces, and permission to adapt its menu entries. Nothing is uploaded or sent automatically.

## Source and builds

This repository contains the manager engine, web interface, native host, installer and build scripts. The curated runtime catalogue `official_database.json` and tool binaries are supplied in the installer, not committed to Git. To rebuild, copy `official_database.json`, `official_presentation.json`, `python/`, and `bin/` from an installed release next to these sources, install the .NET 10 SDK, then run `powershell -ExecutionPolicy Bypass -File build_installer.ps1`. NuGet restores WebView2 from its official feed. Do not add your game files, local profiles, backups or private caches to Git.

Checks: `python/python.exe -m unittest test_content test_content_app test_manual_and_backups test_updates test_discovery_cleanup test_brand_assets test_reviewed_paths test_presentation test_external_discovery test_sando_recipe` and `node --test test_ui.cjs`. The installer also supports `--self-test <absolute-report-path>` for isolated extraction and persistence checks; this does not replace an in-game test.

Third-party notices are in [licenses](licenses/). Game names and trademarks belong to their respective owners. This project is independent of the game developers.

Developer presentation refresh: run `prepare_official_catalog.py --exporter <exporter-root>` and `build_official_database.py --exporter <exporter-root> --worker <isolated-worker.exe>`. Copy `developer/_cm_cook_authored.py` into the isolated worker's `_internal/` first. No exporter work cache or game paks are modified by this authored-art build. `official_presentation.json` carries definition revisions; the developer worker is never part of the standalone runtime.
