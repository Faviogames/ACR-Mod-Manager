# ACR Pak Manager

Manage supported community stages for Assetto Corsa Rally without Stage Exporter or WRC Generations.

**[Download the Windows installer](https://github.com/Faviogames/ACR-Mod-Manager/releases/latest)** Â· **[Your records online!](https://acrsplits.online/)**

[Roadmap](ROADMAP.md) â€” storage, compatibility and future improvements.


## Get started

1. Install and open ACR Pak Manager. Steam libraries are detected automatically; if necessary, select your Steam folder. Selecting the game folder remains an advanced fallback.
2. Put each supported stage's complete `.pak` / `.utoc` / `.ucas` set in the mods folder.
3. Close ACR and click **Scan**. Scanning is manual.
4. Use **Enable / Disable** to apply changes immediately; disabled stages are kept outside the game packages folder.

The manager builds menu tables from your installed game's originals and the supported stages it finds. It preserves stage images and descriptions, keeps backups, and offers **Restore backup**. See Settings for the backup locations. No level packs or game originals are distributed here.

The catalogue covers 160 WRC Generations routes. Recognition does not mean every exported route has been driven or individually tested. Chile BioBio 0.4.4 (forward + reverse) has an exact-release integration using the registry supplied with the mod. On first integration, keep its original registry triplet installed alongside its level files. The manager reads these locally; it does not redistribute the mod or its assets. Chile BioBio 0.4.4 (forward + reverse) has an exact-release integration using the registry supplied with the mod. On first integration, keep its original registry triplet installed alongside its level files. The manager reads these locally; it does not redistribute the mod or its assets. Unknown third-party mods are marked **Not supported**; detected table conflicts identify the package. Arbitrary third-party compatibility is not guaranteed.

Windows x64, Microsoft Edge WebView2 Runtime and a compatible ACR installation are required. This release targets ACR build **26756580**. The installer bundles Python and .NET; Stage Exporter and its closed core are not required. The first table extraction requires Internet for retoc's SHA256-checked compression dependency. The installer is not code-signed.

English / EspaÃ±ol are available in the app. Updates opens the official release page when a newer stable installer is available; run that installer with the app closed. User settings and manager data remain separate from application versions.


## Reviewed external mods

- **Chile BioBio 0.4.4 â€” Sando Rally:** forward and reverse managed together. First integration needs its original registry triplet installed alongside the level files.
- **ThiÃ©rache S1 3.3 â€” Oxmod:** First integration needs its original registry triplet installed alongside the level files.


## Mod authors

Use **Submit a mod** in the app for the request template. Contact **faviogames** on [Discord](https://discord.com/users/180799704412585984). Include the mod's version, download link, target game build, dependencies, whether it works alone, which menu tables it replaces, and permission to adapt its menu entries. Nothing is uploaded or sent automatically.

## Source and builds

This repository contains the manager engine, web interface, native host, installer and build scripts. The curated runtime catalogue `official_database.json` and tool binaries are supplied in the installer, not committed to Git. To rebuild, copy `official_database.json`, `official_presentation.json`, `python/`, and `bin/` from an installed release next to these sources, install the .NET 10 SDK, then run `powershell -ExecutionPolicy Bypass -File build_installer.ps1`. NuGet restores WebView2 from its official feed. Do not add your game files, local profiles, backups or private caches to Git.

Checks: `python/python.exe -m unittest test_content test_content_app test_manual_and_backups test_updates test_discovery_cleanup test_brand_assets test_reviewed_paths test_presentation` and `node --test test_ui.cjs`. The installer also supports `--self-test <absolute-report-path>` for isolated extraction and persistence checks; this does not replace an in-game test.

Third-party notices are in [licenses](licenses/). Game names and trademarks belong to their respective owners. This project is independent of the game developers.

Developer presentation refresh: run `prepare_official_catalog.py --exporter <exporter-root>` and `build_official_database.py --exporter <exporter-root> --worker <isolated-worker.exe>`. Copy `developer/_cm_cook_authored.py` into the isolated worker's `_internal/` first. No exporter work cache or game paks are modified by this authored-art build. `official_presentation.json` carries definition revisions; the developer worker is never part of the standalone runtime.
