#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
CONFIG="$ROOT/config.json"
BIN="${GOOGLE_MAPS_SCRAPER_BIN:-$ROOT/../google-maps-scraper/google-maps-scraper}"
STAMP="$(date -u +%Y-%m-%dT%H%M%S)"
RAW="$ROOT/data/custom-raw-$STAMP.csv"
CLEAN="$ROOT/data/custom-leads-$STAMP.csv"
QUERIES="$ROOT/data/custom-queries-$STAMP.txt"
mkdir -p "$ROOT/data"

if [[ ! -x "$BIN" ]]; then
  echo "Scraper binary not found or not executable: $BIN" >&2
  echo "Build gosom/google-maps-scraper first, or set GOOGLE_MAPS_SCRAPER_BIN." >&2
  exit 1
fi

echo "=============================================="
echo " India Business Lead Scraper (custom run)"
echo "=============================================="

read -r -p "Location (city) - e.g. Indore, Mumbai, Pune [or 'all']: " LOCATION
read -r -p "Niche - e.g. dental clinic, salon, gym, hotel [or 'all']: " NICHE

python3 - "$CONFIG" "$QUERIES" "$LOCATION" "$NICHE" <<'PY'
import json, sys
cfg = json.load(open(sys.argv[1]))
out = sys.argv[2]
location = sys.argv[3].strip().lower()
niche = sys.argv[4].strip().lower()

cities = cfg["cities"] if location in ("", "all") else [location]
niches = cfg["niches"] if niche in ("", "all") else [niche]

if not cities or not niches:
    raise SystemExit("Empty location/niche after normalization")

with open(out, "w", encoding="utf-8") as f:
    for n in niches:
        for c in cities:
            f.write(f"{n} in {c}, India\n")
print(f"Queries: {len(niches) * len(cities)}")
for line in open(out, encoding="utf-8"):
    print("  " + line.strip())
PY

echo "=============================================="
echo " Scraping (this may take a few minutes)..."
echo "=============================================="
"$BIN" -input "$QUERIES" -results "$RAW" -email -c 4 -pages-per-browser 4 -browser-pool-size 2 -exit-on-inactivity 90s

echo "=============================================="
echo " Cleaning + scoring..."
echo "=============================================="
python3 "$ROOT/process_leads.py" "$CONFIG" "$RAW" "$CLEAN"

echo "=============================================="
echo " Done!"
echo " CSV : $CLEAN"
echo " Excel : ${CLEAN%.csv}.xlsx"
echo "=============================================="