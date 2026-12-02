ACR Pak Manager 0.3.1 — Hattori Rally Portugal Lousã

- Adds Hattori Rally's Portugal Lousã. Its menu entry is named "Hattori Rally" (Portugal flag). Install it with its own installer, then press Scan with ACR closed. The stage is built on each PC, so it is accepted by content; its merged stage list is replaced by the manager's menu (backed up) only if every row is the game's, Lousã's or a stage the manager already has.
- Scan no longer stops with "Missing installed custom image" when the installed menu omits an image the manager had already saved.
- A manually imported exporter menu is read to keep its presentation; a failed remembered scan or backup size no longer breaks the operation.
- The installer removes the old "ACR Mod Manager" Start menu entry.

Español: añade Portugal Lousã de Hattori Rally (instálalo con su instalador y pulsa Scan con ACR cerrado). Scan ya no se detiene por una imagen que el menú instalado omite. El instalador quita el acceso antiguo "ACR Mod Manager".

Validation: 76 Python tests (75 passed, one optional fixture skipped), 4 JavaScript tests; Lousã integration and table build checked twice on a copy of the state against the real installed files. No install with rollback and no in-game driving test is claimed.

---


ACR Pak Manager 0.3.0 — Sando Finland Leustu, per-stage route line, remembered scan, lighter backups

- Adds Sando Rally's Finland Leustu (0.2.1). It is integrated from your own installed registry, like BioBio, and an updated release of the mod is accepted by content instead of exact checksums (same level, no menu tables of its own, registry rows checked against your game's originals). Installing a second Sando mod no longer breaks the first one: Sando reuses one registry name for every stage.
- Arvaja, Pihlajakoski, Laukaa, Harju and the Finland shakedown now carry their own card, background, rally logo/background and description instead of template images.
- The route line and elevation profile of each stage are kept when the exporter's menu is installed at scan time, instead of being replaced by Hafren South's template. Without the exporter's menu the template is still used.
- The manager remembers its last scan. On opening it compares the size and date of your pak/toc/ucas files and catalogs: if nothing changed it shows "MODS FUNCIONANDO"; otherwise it says how many files are new, removed or modified. A new manager version asks for one scan.
- Backups: finished backups of other mods' files no longer stop automatic cleanup, only the latest 3 are kept, and an old level backup is removed only if the live file shares its data. Settings shows how much disk space the backups really use.

Español: añade Finland Leustu de Sando Rally (0.2.1), integrado desde tu registro instalado; una versión actualizada se acepta por contenido, sin checksums exactos, e instalar un segundo mod de Sando ya no rompe el primero. Arvaja, Pihlajakoski y el resto de Finlandia llevan sus propias imágenes y descripción. El trazado y la elevación de cada mapa se conservan si el menú del exportador está instalado al escanear. El gestor recuerda el último escaneo: al abrir compara tamaño y fecha de tus archivos y solo pide escanear si algo cambió o hay versión nueva. Respaldos: la limpieza ya no se detiene por respaldos de otros mods, se conservan los 3 últimos y un respaldo de nivel antiguo solo se borra si el archivo vivo comparte sus datos; Ajustes muestra lo que ocupan. Instala con el gestor cerrado y pulsa Scan con ACR cerrado.

Validation: 74 Python tests (73 passed, one optional fixture skipped), 4 JavaScript tests; Leustu adoption and a repeat run checked on a copy of the state against the real installed files. No full Sync with rollback and no in-game driving test is claimed.

---


ACR Pak Manager 0.2.9 — update from inside the app

- Updates > Update now downloads the latest installer from the official release, verifies its SHA256 against the release's SHA256SUMS.txt, closes the manager and installs the new version. Your mods, backups and settings are kept. "View on GitHub" is still available.
- The button works from this version onward (older versions cannot update themselves). Windows may show its unsigned-installer warning.

Español: Updates > Update now descarga el último instalador de la release oficial, verifica su SHA256 y cierra el gestor para instalar la nueva versión, conservando tus mods, respaldos y ajustes. Funciona a partir de esta versión.

Validation: 68 Python tests (67 passed, one optional fixture skipped), 4 JavaScript tests; installer self-test. The in-app download path is checked against a real release before the next one.

---

ACR Pak Manager 0.2.8 — BioBio works with any registry Sando's installer writes

- Sando's installer writes a slightly different menu registry on every installation, so earlier versions rejected it unless its hash was already known. The manager now checks the registry's content instead: the mod's own rows are taken from it and every other row must match your game's original tables. A registry with foreign data is left untouched.
- If you reinstall the mod and its registry changes, the manager integrates it again automatically. Menus created by 0.2.5 are rebuilt from the installed registry.
- The same check is available to any reviewed external mod whose installer generates its own registry.

Español: el instalador de Sando genera un registro de menú distinto en cada instalación, y las versiones anteriores lo rechazaban si su hash no era conocido. Ahora se comprueba su contenido: se toman las filas del mod y todas las demás deben coincidir con las tablas originales de tu juego. Si reinstalas el mod, el gestor lo integra de nuevo solo. Instala esta versión con el gestor cerrado y pulsa Scan con ACR cerrado.

Validation: 68 Python tests (67 passed, one optional fixture skipped), 4 JavaScript tests; isolated clean profile with the registry produced by a real Sando 0.4.5 installation: first integration, repeat sync without changes, rollback, and re-integration over an older manifest. No in-game driving test is claimed.

---

ACR Pak Manager 0.2.7 — smaller installer

- The installer is about a third smaller (310 MB to about 206 MB): the application payload is compressed with Brotli and eight unused duplicate preview images were removed. The program, its data and its behavior are unchanged.
- Installation needs about 420 MB of temporary disk space for a couple of seconds while the payload is unpacked.

Español: el instalador pesa un tercio menos (de 310 MB a unos 206 MB). El programa y sus datos no cambian. Durante la instalación se necesitan unos 420 MB temporales de disco unos segundos.

Validation: 66 Python tests (65 passed, one optional fixture skipped), 4 JavaScript tests; installer self-test (isolated extraction, idempotent install, 160 official definitions); extracted files byte-identical to 0.2.6 except the removed duplicate images.

---

ACR Pak Manager 0.2.6 — BioBio from Sando's own installer

- Removes the direct import of the Sando download that 0.2.5 introduced. Install Chile BioBio with Sando's own installer, then click Scan with ACR closed.
- Recognizes the BioBio level and the menu registry written by Sando's installer (0.4.4 and 0.4.5). Only BioBio's own rows and images are taken from it; the final menu is built from your game's original tables plus every supported mod, in one backed-up transaction. Unchanged rows of other maps are preserved.
- Keeps all 0.2.4 features: Thiérache 3.3 / 3.4, automatic package organization, enable/disable and backups. No third-party level or registry is redistributed.

Español: elimina la importación directa de la descarga de Sando (0.2.5). Instala Chile BioBio con el instalador de Sando y pulsa Scan con ACR cerrado. Reconoce el nivel y el registro de menú que deja su instalador (0.4.4 y 0.4.5), toma solo las filas e imágenes de BioBio y construye el menú con las tablas originales de tu juego más los mods soportados, con respaldo.

Validation: 66 Python tests (65 passed, one optional fixture skipped), 4 JavaScript tests; real BioBio 0.4.5 installed by Sando: scan recognized it, menu rows verified against the game's original tables (no original row changed or lost), second scan made no changes. No in-game driving test is claimed.

---

ACR Pak Manager 0.2.4 — Thiérache updates and automatic package organization

- Adds Thiérache S1 3.4 while retaining 3.3 support.
- A changed Thiérache level binary can be recognized locally when retoc verifies its integrity, its package paths and IDs match the reviewed layout, its small legacy .pak is unchanged, and the original menu registry is identical. Cached verified registry rows/images can be reused after an update. Changed layouts, registries and game builds still need review. BioBio 0.4.4 retains its existing exact-release policy.
- Manual Scan, with ACR closed, discovers recognized packages in Paks and its subfolders and gathers them into ~mods. The menu replacement, relocations and retirement of recognized registries share a backed-up transaction. Identical duplicates can be removed with backup; different versions stop for review. Disable also retires managed identical active copies.
- Native game packages, unknown mods and backup/work folders are not moved or deleted. Existing artwork and descriptions are preserved. No third-party level or original registry is redistributed.

Install with ACR Pak Manager closed, then click Scan with ACR closed. For first manual import of Thiérache, select its extracted ~mods folder and keep menu/S1_seule beside it in the original extracted layout. Do not delete its original registry before first integration. Shared registries that also register unreviewed maps remain blocked.

Validation: py_compile, 65 Python tests (64 passed, one optional fixture skipped), 4 JavaScript tests; real Thiérache 3.4 isolated menu generation/readback with images, native menu row preservation, migration from cached 3.3 without its original registry, uncatalogued same-layout binary recognition, relocation/rollback and duplicate disable/enable. No new in-game driving test is claimed. Isolated installer extraction, standalone imports (including the new discovery module and both Thiérache releases), reinstall and data-preservation checks passed.

Español: añade Thiérache 3.4, conserva 3.3 y permite reconocer actualizaciones con la misma estructura y registro. Scan reúne los paquetes soportados de Paks y sus subcarpetas en ~mods, con respaldo y recuperación. Los archivos originales del juego y los mods desconocidos quedan intactos. Cierra el gestor para instalar y ACR para usar Scan.
