# India Business Lead Workflow

Collects **publicly listed business contact data** for Indian businesses via Google Maps, cleans and scores it, and outputs both **CSV and Excel** files. Built on top of [gosom/google-maps-scraper](https://github.com/gosom/google-maps-scraper).

Target use-case: finding **B2B outreach leads that lack their own website** (or only have a social-media page), which is a strong signal they need web presence services.

## Features

- Daily, non-repeating rotation of `niche in city` queries (12 niches × 15 cities)
- Interactive custom run: you type a **location** and a **niche** on the spot
- Website-gap filter: keeps only businesses with **no website** or a **social-only** link (facebook/instagram/youtube/whatsapp/linktree)
- India-only filter, duplicate removal, business-email extraction from public websites
- Lead scoring + `A/B/C` priority tiers
- Output as `.csv` **and** `.xlsx` (bold headers, auto-filter, frozen first row)
- Windows double-click launcher (`run_custom.bat`) that runs the interactive prompt via WSL

## Requirements

- Linux (Ubuntu recommended) or **WSL2 (Ubuntu)** on Windows
- `go` (to build the scraper), `python3` + `openpyxl`
- Playwright browser deps for the Go scraper (auto-installed by the scraper; system libs like `libnspr4`, `libnss3`, `libasound2t64` on Ubuntu 24.04)

## Setup

### 1. Build the scraper binary

```bash
git clone https://github.com/gosom/google-maps-scraper
cd google-maps-scraper
go build -o google-maps-scraper .
# first run downloads Chromium + ffmpeg automatically
```

### 2. Place the binary where the scripts expect it

Layout:

```
project-root/
├── lead-workflow/            <- this repo
└── google-maps-scraper/
    └── google-maps-scraper   <- built binary
```

The scripts look for the binary at `../google-maps-scraper/google-maps-scraper` relative to this repo. Alternatively set `GOOGLE_MAPS_SCRAPER_BIN=/path/to/binary`.

### 3. Install Python deps

```bash
sudo apt install python3-openpyxl   # Ubuntu / WSL
# or: pip install openpyxl
```

### 4. Make scripts executable

```bash
chmod +x run_daily.sh run_custom.sh process_leads.py
```

## Usage

### Interactive custom run (recommended for one-off targeting)

```bash
./run_custom.sh
```

It asks:

```
Location (city) - e.g. Indore, Mumbai, Pune [or 'all']:
Niche - e.g. dental clinic, salon, gym, hotel [or 'all']:
```

Typing `all` uses every entry from `config.json`. Output lands in `data/custom-<timestamp>.csv` / `.xlsx` so previous runs are never overwritten.

### Windows double-click

Double-click `run_custom.bat` — it opens a console and runs the same interactive prompt through WSL. The launcher converts the folder path to a WSL path automatically (assumes the default WSL distro and drive `C:`).

### Daily run (scheduled)

```bash
./run_daily.sh
```

Builds `data/queries-YYYY-MM-DD.txt` with a day-dependent rotation so consecutive days differ, scrapes with email extraction, cleans and writes `data/leads-YYYY-MM-DD.csv` + `.xlsx`.

Example cron (09:00 IST):

```cron
CRON_TZ=Asia/Kolkata
0 9 * * * /path/to/lead-workflow/run_daily.sh >> /path/to/lead-workflow/data/cron.log 2>&1
```

## Configuration (`config.json`)

| Key | Meaning |
|-----|---------|
| `niches` | Business categories to search |
| `cities` | Indian cities to search in |
| `only_india` | Drop non-India listings |
| `only_missing_website` | Keep only no-website / social-only businesses |
| `keep_personal_email_domains` | `false` = drop gmail/yahoo/hotmail etc. |
| `personal_email_domains` | Domains treated as personal |
| `generic_email_prefixes` | Preferred business-email prefixes (info@, contact@, ...) |
| `exclude_closed` | Skip permanently closed listings |
| `daily_target` | Planning target, not enforced by scripts |

## Output columns

`business_name`, `category`, `address`, `city`, `state`, `country`, `public_business_phone`, `public_business_email`, `website`, `website_status`, `source_listing_url`, `rating`, `reviews`, `lead_score`, `priority` (A/B/C), `qualification_reason`, `source_collected_at`, `outreach_status`.

## Speed tuning

The scraper runs with `-c 4 -pages-per-browser 4 -browser-pool-size 2 -exit-on-inactivity 90s`. On a typical machine this processes ~50 jobs/min (~3 min per niche with email extraction). Tune in `run_daily.sh` / `run_custom.sh`.

## Ethical use

This tool only collects **publicly listed business-level information** for research. It does **not** scrape personal phones/emails, bypass CAPTCHAs, evade proxies, or send messages. Verify the data source's terms and applicable privacy/telecom rules before any commercial outreach.

## License

This project is licensed under the [MIT License](LICENSE). Copyright (c) 2026 NaveenSalve.

## Credits

Powered by [gosom/google-maps-scraper](https://github.com/gosom/google-maps-scraper) (MIT licensed). Please star/support the original project.