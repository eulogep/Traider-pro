# Sources immuables

`tools/library.py add` copie ici chaque source texte importée, dans `sources/<id>/`, **en lecture seule**, et inscrit son empreinte SHA-256 dans `catalog.json`. `verify` signale toute modification.

**Ces copies ne sont pas publiées dans git.** Ce sont des contenus de tiers (transcriptions de vidéos), et le dépôt est public. Elles restent sur la machine du propriétaire. Sur un autre clone, `verify` les déclare « non présentes localement » sans échouer, et l'empreinte permet de prouver qu'une copie retrouvée est identique.

Les vidéos ne sont jamais copiées ni ouvertes : seule leur empreinte est enregistrée. Les originaux du 2026-11-11 se trouvent dans `reels_instagram_et_transcriptions/`, dossier non suivi à la racine de la copie principale, et dans `~/Movies/Thybor /reels_instagram_et_transcriptions/`.
