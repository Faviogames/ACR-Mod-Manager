ACR Pak Manager 0.2.4 — Thiérache updates and automatic package organization

- Adds Thiérache S1 3.4 while retaining 3.3 support.
- A changed Thiérache level binary can be recognized locally when retoc verifies its integrity, its package paths and IDs match the reviewed layout, its small legacy .pak is unchanged, and the original menu registry is identical. Cached verified registry rows/images can be reused after an update. Changed layouts, registries and game builds still need review. BioBio 0.4.4 retains its existing exact-release policy.
- Manual Scan, with ACR closed, discovers recognized packages in Paks and its subfolders and gathers them into ~mods. The menu replacement, relocations and retirement of recognized registries share a backed-up transaction. Identical duplicates can be removed with backup; different versions stop for review. Disable also retires managed identical active copies.
- Native game packages, unknown mods and backup/work folders are not moved or deleted. Existing artwork and descriptions are preserved. No third-party level or original registry is redistributed.

Install with ACR Pak Manager closed, then click Scan with ACR closed. For first manual import of Thiérache, select its extracted ~mods folder and keep menu/S1_seule beside it in the original extracted layout. Do not delete its original registry before first integration. Shared registries that also register unreviewed maps remain blocked.

Validation: py_compile, 65 Python tests (64 passed, one optional fixture skipped), 4 JavaScript tests; real Thiérache 3.4 isolated menu generation/readback with images, native menu row preservation, migration from cached 3.3 without its original registry, uncatalogued same-layout binary recognition, relocation/rollback and duplicate disable/enable. No new in-game driving test is claimed. Isolated installer extraction, standalone imports (including the new discovery module and both Thiérache releases), reinstall and data-preservation checks passed.

Español: añade Thiérache 3.4, conserva 3.3 y permite reconocer actualizaciones con la misma estructura y registro. Scan reúne los paquetes soportados de Paks y sus subcarpetas en ~mods, con respaldo y recuperación. Los archivos originales del juego y los mods desconocidos quedan intactos. Cierra el gestor para instalar y ACR para usar Scan.
