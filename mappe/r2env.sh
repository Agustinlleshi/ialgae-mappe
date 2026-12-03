#!/bin/bash
# accetta l'ID account da solo oppure l'indirizzo intero copiato da Cloudflare
ID=$(printf '%s' "${R2_ID:-}" | tr -d ' \n\r' | sed -E 's#^https?://##; s#\.r2\.cloudflarestorage\.com.*$##; s#/.*$##')
R2="https://$ID.r2.cloudflarestorage.com"

# R2 a volte rifiuta la connessione (errore TLS "handshake failure") per pochi
# secondi: ogni comando aws riprova da solo fino a 6 volte prima di arrendersi.
aws() {
  local t
  for t in 1 2 3 4 5 6; do
    command aws "$@" && return 0
    [ "$t" = 6 ] && { echo "aws: non riuscito dopo 6 tentativi"; return 1; }
    echo "aws: connessione a R2 non riuscita (tentativo $t), riprovo tra $((t * 15)) secondi"; sleep $((t * 15))
  done
}
