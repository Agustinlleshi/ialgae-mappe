#!/bin/bash
# Carica i file di una cartella: su Cloudflare R2 (DEST=r2) o su una release GitHub di prova (DEST=prova).
set -euo pipefail
cartella="$1"
source "$(dirname "$0")/r2env.sh"
for f in "$cartella"/*; do
  n=$(basename "$f")
  case "$n" in
    *.json) tipo="application/json"; cache="no-cache" ;;
    *.tsv) tipo="text/tab-separated-values; charset=utf-8"; cache="public, max-age=86400" ;;
    *) tipo="application/octet-stream"; cache="public, max-age=86400" ;;
  esac
  [ "$n" = "base.json" ] && cache="public, max-age=86400"
  if [ "$DEST" = "r2" ]; then
    [ -n "${AWS_ACCESS_KEY_ID:-}" ] || { echo "Mancano i segreti R2 su GitHub"; exit 1; }
    aws configure set default.s3.multipart_chunksize 64MB; aws configure set default.s3.max_concurrent_requests 8
    # se la connessione cade (es. errore TLS) riprova fino a 5 volte
    for t in 1 2 3 4 5; do
      aws s3 cp "$f" "s3://$BUCKET/$n" --endpoint-url "$R2" --content-type "$tipo" --cache-control "$cache" --only-show-errors && break
      [ "$t" = 5 ] && { echo "caricamento di $n non riuscito dopo 5 tentativi"; exit 1; }
      echo "caricamento di $n interrotto (tentativo $t), riprovo tra 20 secondi"; sleep 20
    done
  else
    gh release view "$PROVA_TAG" >/dev/null 2>&1 || gh release create "$PROVA_TAG" --prerelease --title "Mappe offline di prova" --notes "Solo per prove interne. Dati © OpenStreetMap contributors (ODbL)." || true
    gh release upload "$PROVA_TAG" "$f" --clobber
  fi
  echo "caricato $n ($(du -h "$f" | cut -f1))"
done
