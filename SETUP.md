# Setup & Deployment Guide — Automated Agentic US Value Screener

This repository runs an automated weekday US equity value screen (`screen.py`) using free **SEC EDGAR XBRL** filings and **Yahoo Finance** closing prices, passes the top candidates to an LLM qualitative research agent (`analyze.py`) via **OpenRouter** (e.g., Nous Hermes 4) or **Google Gemini**, and serves the results as an installable dark-mode **Mobile PWA** (`docs/`) via **GitHub Pages**.

---

## Project Layout

```text
.
├── screen.py                         # Quantitative SEC XBRL + Yahoo Finance screener (editable thresholds at top)
├── analyze.py                        # Agentic qualitative & value-trap researcher (OpenRouter / Gemini fallback)
├── requirements.txt                  # Python dependencies
├── .env.example                      # Environment variable template (no hardcoded keys)
├── .github/workflows/
│   └── daily_screen.yml              # Weekday 14:00 UTC + manual GitHub Actions pipeline
├── output/
│   ├── passing_stocks.csv            # All stocks passing all 10 quantitative filters
│   ├── unverifiable.csv              # Stocks failing zero filters but missing >=1 required field (N/A)
│   ├── screen_log.json               # Universe funnel & filter failure counts
│   ├── top10_report.json             # Structured JSON consumed by the mobile PWA
│   └── top10_report.md               # Human-readable Markdown report
└── docs/                             # Mobile-first PWA served by GitHub Pages
    ├── index.html
    ├── manifest.json
    ├── sw.js
    ├── icon.svg
    └── data/top10_report.json        # Same-origin mirrored report JSON for offline & /docs Pages mode
```

---

## Step 1: Push the Project to GitHub

Create a new repository on GitHub (public repositories get GitHub Pages and Actions minutes at no cost), then run from this folder:

```bash
git init -b main
git add .
git commit -m "Initial commit: automated agentic US value screener & PWA"
git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
git push -u origin main
```

*(Note: `.gitignore` automatically excludes `.env` secrets and the ~3 GB local `data/` SEC bulk cache.)*

---

## Step 2: Add Your LLM API Key in Repository Secrets

1. Open your GitHub repository and go to **Settings → Secrets and variables → Actions**.
2. Under **Repository secrets**, click **New repository secret** and add:
   - **`OPENROUTER_API_KEY`** *(Recommended primary)* — your key from [openrouter.ai/keys](https://openrouter.ai/keys).
   - **`GEMINI_API_KEY`** *(Optional fallback)* — your key from [aistudio.google.com/apikey](https://aistudio.google.com/apikey). Used automatically if `OPENROUTER_API_KEY` is unset or hits rate/quota limits.
3. *(Optional)* Switch to the **Variables** tab and click **New repository variable** to customize:
   - **`LLM_MODEL`** — defaults to `nousresearch/hermes-4-405b` (you can set `nousresearch/hermes-3-llama-3.1-405b`, `deepseek/deepseek-chat`, etc.).
   - **`SEC_USER_AGENT`** — e.g. `EquityResearchScreen your.email@example.com` (SEC EDGAR requests a descriptive User-Agent with contact email).

---

## Step 3: Enable GitHub Actions Write Permissions

So the daily workflow can commit updated `output/*` and `docs/data/top10_report.json` files back to your branch:

1. Go to **Settings → Actions → General**.
2. Scroll down to **Workflow permissions**.
3. Select **Read and write permissions** and click **Save**.

---

## Step 4: Turn On GitHub Pages for the Mobile PWA

1. Go to **Settings → Pages**.
2. Under **Build and deployment → Source**, choose **Deploy from a branch**.
3. Select branch **`main`** and folder **`/docs`**, then click **Save**.
4. Wait ~60 seconds, then open `https://<YOUR_USERNAME>.github.io/<YOUR_REPO>/` on your phone:
   - **iOS (Safari):** Tap **Share → Add to Home Screen** to install as a standalone dark-mode app.
   - **Android (Chrome):** Tap the menu **⋮ → Install app / Add to Home screen**.

---

## Step 5: Trigger Your First Automated Run

- **Manual trigger anytime:** Go to **Actions → Daily Agentic US Value Screen → Run workflow → Run workflow**.
- **Automatic schedule:** Runs every weekday (**Monday–Friday at 14:00 UTC**, 30 minutes before the 9:30 AM EST US market open) and commits only when output data changes.

---

## Running Locally (Optional)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and paste OPENROUTER_API_KEY (or GEMINI_API_KEY)

python screen.py --out output
python analyze.py --input-dir output --out-dir output --docs-dir docs

# Preview the PWA locally (fetches ../output/top10_report.json)
python -m http.server 8080
# Open http://localhost:8080/docs/
```
