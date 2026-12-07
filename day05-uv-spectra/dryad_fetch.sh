#!/usr/bin/env bash
# Download Dryad datasets as whole-version zips (token from ~/.config/secrets.env) into raw/dryad/<name>.zip.
# curl follows the redirect to storage without forwarding the token. 3 s between requests; existing zips skipped.
set -eu
declare -A SETS=([Ohashi]=10.5061/dryad.8fh42 [LeCroy]=10.5061/dryad.v41ns1rtq [Shrestha2016]=10.5061/dryad.1k09d
  [KempEllis]=10.5061/dryad.4pn6413 [Coetzee]=10.5061/dryad.6djh9w1gz [Dalrymple2014]=10.5061/dryad.c47vc)
set -a; . ~/.config/secrets.env; set +a
TOK=$(curl -sS -m 30 -X POST https://datadryad.org/oauth/token -A research-client \
  -d "client_id=$DRYAD_CLIENT_ID&client_secret=$DRYAD_CLIENT_SECRET&grant_type=client_credentials" |
  python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
for name in "$@"; do
  out=raw/dryad/$name.zip
  if [ -s "$out" ] && unzip -tq "$out" >/dev/null 2>&1; then echo "$name already here"; continue; fi
  sleep 3
  doi=$(python3 -c "import urllib.parse,sys; print(urllib.parse.quote('doi:'+sys.argv[1], safe=''))" "${SETS[$name]}")
  code=$(curl -sS -L -m 3600 -A research-client -H "Authorization: Bearer $TOK" -o "$out.part" -w "%{http_code}" \
    "https://datadryad.org/api/v2/datasets/$doi/download")
  [ "$code" = 200 ] || { echo "$name FAILED http $code"; rm -f "$out.part"; continue; }
  mv "$out.part" "$out"; echo "$name done $(du -h "$out" | cut -f1), zip test: $(unzip -tq "$out" 2>&1 | tail -1)"
done
