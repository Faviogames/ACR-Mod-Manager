ACR Pak Manager 0.2.3 — Stage images and metadata recovery

Fixes missing Belgium images and generic descriptions for ZonneBeke, Dikkebus and Kemmelberg. The bundled catalogue now includes current authored artwork and descriptions.

The manager preserves presentation from recognized exporter menus before retiring them. A newly supplied menu triggers processing even if the installed stage set has not changed. App previews can be recovered from the verified authored UI texture layout without Stage Exporter or its closed core. Unsupported texture layouts are not guessed; level-only packages cannot provide artwork they do not contain.

Install with ACR Pak Manager closed, then click Scan with ACR closed. Existing settings, stages and genuine menu edits are preserved. Stage re-export is not required. The installer is unsigned and requires Windows x64, WebView2 and compatible ACR build26756580.

Validated with56 Python tests (one optional fixture skipped),4 JavaScript tests, isolated installer extraction/reinstallation/data-preservation checks, the owner's real Belgium data, and an isolated nine-stage menu package built from fresh installed-game original tables. Serialized tables read back successfully; all1234 compressed blocks matched their source. No new in-game visual test is claimed. Level packages, original game tables and the closed exporter core are not included.

Español: corrige imágenes y descripciones de los nuevos tramos de Bélgica y recupera la presentación de los menús del exportador antes de sustituirlos. Instala con el gestor cerrado y pulsa Scan con ACR cerrado. No hace falta reexportar.
