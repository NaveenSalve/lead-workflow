#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
CONFIG="$ROOT/config.json"
BIN="${GOOGLE_MAPS_SCRAPER_BIN:-$ROOT/../google-maps-scraper/google-maps-scraper}"
DATE="$(date -u +%F)"
DAY="$(date -u +%j)"
RAW="$ROOT/data/raw-$DATE.csv"
CLEAN="$ROOT/data/leads-$DATE.csv"
QUERIES="$ROOT/data/queries-$DATE.txt"
mkdir -p "$ROOT/data"

if [[ ! -x "$BIN" ]]; then
  echo "Scraper binary not found or not executable: $BIN" >&2
  echo "Build gosom/google-maps-scraper first, or set GOOGLE_MAPS_SCRAPER_BIN." >&2
  exit 1
fi

python3 - "$CONFIG" "$QUERIES" "$DAY" <<'PY'
import json, sys
cfg=json.load(open(sys.argv[1]))
out=sys.argv[2]
day=int(sys.argv[3])
niches=cfg["niches"]
cities=cfg["cities"]
# Rotate city/niche pairs so consecutive days are not identical.
shift=(day-1) % len(cities)
with open(out,"w",encoding="utf-8") as f:
    for i, niche in enumerate(niches):
        city=cities[(i+shift) % len(cities)]
        f.write(f"{niche} in {city}, India\n")
PY

# Email extraction is intentionally enabled only for publicly listed business websites.
"$BIN" -input "$QUERIES" -results "$RAW" -email -c 4 -pages-per-browser 4 -browser-pool-size 2 -exit-on-inactivity 90s
python3 "$ROOT/process_leads.py" "$CONFIG" "$RAW" "$CLEAN"

echo "Created: $CLEAN"
