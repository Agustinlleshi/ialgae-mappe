#!/bin/bash
# accetta l'ID account da solo oppure l'indirizzo intero copiato da Cloudflare
ID=$(printf '%s' "${R2_ID:-}" | tr -d ' \n\r' | sed -E 's#^https?://##; s#\.r2\.cloudflarestorage\.com.*$##; s#/.*$##')
R2="https://$ID.r2.cloudflarestorage.com"
