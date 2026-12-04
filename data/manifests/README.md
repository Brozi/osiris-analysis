# Manifesty pobrania (metadane w repo)

Manifesty z checksumami i zakresem czasu żyją na storage zespołu:

`/net/pr2/projects/plgrid/plggziolko/osiris-analysis/manifests/`

Surowe pliki: `.../raw/<source_family>/<event_id>/...`

Ten katalog w Git służy tylko do opisu konwencji. W Etapie 2+ każdy job na **Aresie** zapisuje manifest JSON
z polami: źródło, `event_id`, ścieżki absolutne na `/net/pr2/...`, SHA-256, `retrieved_utc`.