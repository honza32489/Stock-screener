#!/usr/bin/env python3
"""
Agentic Qualitative Analyst (`analyze.py`) -- RESEARCH ONLY.

Reads quantitative output from `screen.py` (`output/passing_stocks.csv` and
`output/screen_log.json`), gathers qualitative evidence from each candidate's
latest SEC EDGAR filing and recent Yahoo Finance news headlines, and queries an
LLM agent ONLY for qualitative research & value-trap assessment.

All financial metrics, ratios, dates, and source URLs are copied deterministically
from `passing_stocks.csv` without alteration or hallucination (missing values
remain `"N/A"`).

Supported LLM providers (via environment variables -- NO hardcoded keys):
  1. Primary:  OpenRouter (`OPENROUTER_API_KEY`), model set via `LLM_MODEL`
               (default: `nousresearch/hermes-4-405b`).
  2. Fallback: Google Gemini (`GEMINI_API_KEY`), model set via `GEMINI_MODEL`
               (or `LLM_MODEL` when prefixed with `gemini-`, default:
               `gemini-2.5-flash`).

Outputs:
  * `output/top10_report.json`  -- strict JSON schema for the mobile PWA
  * `output/top10_report.md`    -- human-readable Markdown equity research report
  * `docs/data/top10_report.json` -- mirrored copy when `docs/` exists so GitHub
                                     Pages (`/docs` root) can also load same-origin
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import os
import random
import re
import shutil
import sys
import time
from typing import Any

import pandas as pd
import requests

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional fallback if dotenv isn't installed yet
    load_dotenv = None

HERE = os.path.dirname(os.path.abspath(__file__))
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
GEMINI_URL_TMPL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

DEFAULT_OPENROUTER_MODEL = "nousresearch/hermes-4-405b"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_SEC_UA = "EquityResearchScreen research@example.com"

RETRYABLE_STATUS = {408, 425, 429, 500, 502, 503, 504}
VALID_RISK_LEVELS = {"Low", "Medium", "High"}


# ---------------------------------------------------------------------------
# Environment & data sanitization helpers
# ---------------------------------------------------------------------------
def load_env_file(env_path: str | None = None) -> None:
    path = env_path or os.path.join(HERE, ".env")
    if load_dotenv is not None:
        load_dotenv(path, override=False)
        return
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


def is_na(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return True
    if isinstance(val, str) and val.strip().upper() in ("", "N/A", "NAN", "NONE", "NULL"):
        return True
    return False


def clean_num(val: Any, digits: int | None = None, as_int: bool = False) -> int | float | str:
    """Return exact numeric value from CSV or 'N/A' -- never invent a number."""
    if is_na(val):
        return "N/A"
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return "N/A"
        if as_int:
            return int(round(f))
        return round(f, digits) if digits is not None else f
    except (TypeError, ValueError):
        return "N/A"


def clean_str(val: Any) -> str:
    if is_na(val):
        return "N/A"
    return str(val).strip()


def clean_bool(val: Any) -> bool | str:
    if is_na(val):
        return "N/A"
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no"):
        return False
    return "N/A"


# ---------------------------------------------------------------------------
# Qualitative evidence gatherer (SEC filing excerpts + recent Yahoo news)
# ---------------------------------------------------------------------------
_last_sec_call = [0.0]


def fetch_sec_qualitative_excerpt(filing_url: str, max_chars: int = 5500) -> str:
    """Pull Legal Proceedings, Contingencies, and key unusual-item snippets from the filing."""
    if is_na(filing_url) or not str(filing_url).startswith("http"):
        return "Latest SEC filing URL unavailable (N/A)."
    wait = 0.15 - (time.time() - _last_sec_call[0])
    if wait > 0:
        time.sleep(wait)
    _last_sec_call[0] = time.time()
    headers = {
        "User-Agent": os.environ.get("SEC_USER_AGENT", DEFAULT_SEC_UA),
        "Accept-Encoding": "gzip, deflate",
    }
    try:
        resp = requests.get(filing_url, headers=headers, timeout=30)
        if resp.status_code != 200:
            return f"SEC filing fetch returned HTTP {resp.status_code}."
        txt = html.unescape(re.sub(r"<[^>]+>", " ", resp.text))
        txt = re.sub(r"\s+", " ", txt)
        u_idx = txt.find("UNITED STATES")
        if u_idx > 0:
            txt = txt[u_idx:]
    except requests.RequestException as exc:
        return f"SEC filing fetch error: {exc}"

    snippets: list[str] = []
    patterns = [
        ("Legal Proceedings", r"Item\s+[13]\.?\s+Legal\s+Proceedings", 1300),
        ("Contingencies / Litigation Note", r"Note\s+\d+\s*[:.\-–—]\s*(?:Commitments\s+and\s+)?(?:Contingencies|Litigation|Legal)", 1300),
        ("Unusual / One-Off / Regulatory Items", r"(?:tariff\s+refund|IEEPA|warning\s+letter|discontinued\s+operations|goodwill\s+impairment|sale\s+of\s+business|convertible\s+senior\s+notes)", 1100),
    ]
    for label, pat, span in patterns:
        matches = [m.start() for m in re.finditer(pat, txt, re.I)]
        if matches:
            idx = matches[-1] if label == "Legal Proceedings" else matches[0]
            excerpt = txt[max(0, idx - 60): idx + span].strip()
            snippets.append(f"[{label}] {excerpt}")

    if not snippets:
        snippets.append("[Filing Excerpt] " + txt[:2000].strip())

    joined = "\n\n".join(snippets)
    return joined[:max_chars]


def fetch_recent_news(ticker: str, max_items: int = 6) -> list[dict[str, str]]:
    """Fetch recent Yahoo Finance headlines via yfinance (free, no key needed)."""
    try:
        import yfinance as yf
        raw = yf.Ticker(ticker).news or []
    except Exception:
        return []
    items: list[dict[str, str]] = []
    for entry in raw[:max_items]:
        content = entry.get("content") if isinstance(entry, dict) else None
        if isinstance(content, dict):
            title = content.get("title") or ""
            pub = (content.get("provider") or {}).get("displayName", "")
            date_s = (content.get("pubDate") or "")[:10]
            url = ((content.get("canonicalUrl") or {}).get("url")
                   or (content.get("clickThroughUrl") or {}).get("url") or "")
        elif isinstance(entry, dict):
            title = entry.get("title") or ""
            pub = entry.get("publisher") or ""
            ts = entry.get("providerPublishTime")
            date_s = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d") if ts else ""
            url = entry.get("link") or ""
        else:
            continue
        if title:
            items.append({"title": title.strip(), "publisher": pub, "date": date_s, "url": url})
    return items


# ---------------------------------------------------------------------------
# LLM Agent Client (OpenRouter primary -> Gemini fallback, with retries)
# ---------------------------------------------------------------------------
def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Strip reasoning tags (<think>...</think>) & code fences and parse JSON object."""
    if not raw_text or not raw_text.strip():
        raise ValueError("Empty LLM response")
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.S | re.I).strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        obj = json.loads(cleaned[start: end + 1])
        if isinstance(obj, dict):
            return obj
    raise ValueError(f"Could not parse JSON object from LLM output: {raw_text[:240]!r}")


class LLMClient:
    def __init__(self) -> None:
        self.openrouter_key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
        self.gemini_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
        env_model = (os.environ.get("LLM_MODEL") or "").strip()
        env_gemini_model = (os.environ.get("GEMINI_MODEL") or "").strip()

        if env_model.lower().startswith("gemini-") and not self.openrouter_key:
            self.openrouter_model = DEFAULT_OPENROUTER_MODEL
            self.gemini_model = env_model
        else:
            self.openrouter_model = env_model or DEFAULT_OPENROUTER_MODEL
            self.gemini_model = (
                env_gemini_model
                or (env_model if env_model.lower().startswith("gemini-") else DEFAULT_GEMINI_MODEL)
            )

        self.max_retries = int(os.environ.get("LLM_MAX_RETRIES", "5"))
        self.timeout = int(os.environ.get("LLM_TIMEOUT_SECONDS", "90"))
        self.active_provider: str = "none"
        self.active_model: str = "none"

    @property
    def is_configured(self) -> bool:
        return bool(self.openrouter_key or self.gemini_key)

    def _sleep_backoff(self, attempt: int, resp: requests.Response | None = None) -> None:
        retry_after = None
        if resp is not None:
            ra = resp.headers.get("Retry-After")
            if ra:
                try:
                    retry_after = min(float(ra), 60.0)
                except ValueError:
                    retry_after = None
        delay = retry_after if retry_after is not None else min(2 ** attempt, 32) + random.uniform(0.2, 1.2)
        print(f"    [retry] sleeping {delay:.1f}s before attempt {attempt + 2}...", file=sys.stderr)
        time.sleep(delay)

    def _call_openrouter(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.openrouter_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": os.environ.get("OPENROUTER_SITE_URL", "https://github.com/equity-value-screener"),
            "X-Title": "Daily Agentic Value Screener",
        }
        use_json_format = True
        last_err: Exception | None = None

        for attempt in range(self.max_retries):
            payload: dict[str, Any] = {
                "model": self.openrouter_model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            if use_json_format:
                payload["response_format"] = {"type": "json_object"}
            try:
                resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=self.timeout)
                if resp.status_code == 400 and use_json_format:
                    # Some OpenRouter model providers reject response_format; retry immediately without it.
                    use_json_format = False
                    continue
                if resp.status_code in RETRYABLE_STATUS:
                    last_err = RuntimeError(f"OpenRouter HTTP {resp.status_code}: {resp.text[:200]}")
                    if attempt + 1 < self.max_retries:
                        self._sleep_backoff(attempt, resp)
                        continue
                    raise last_err
                if resp.status_code != 200:
                    raise RuntimeError(f"OpenRouter HTTP {resp.status_code}: {resp.text[:300]}")
                data = resp.json()
                if "error" in data:
                    err_code = int((data["error"] or {}).get("code") or 500)
                    last_err = RuntimeError(f"OpenRouter payload error: {data['error']}")
                    if err_code in RETRYABLE_STATUS and attempt + 1 < self.max_retries:
                        self._sleep_backoff(attempt, resp)
                        continue
                    raise last_err
                content = data["choices"][0]["message"]["content"]
                parsed = extract_json_object(content)
                self.active_provider = "openrouter"
                self.active_model = self.openrouter_model
                return parsed
            except (requests.RequestException, ValueError, KeyError, IndexError) as exc:
                last_err = exc
                if attempt + 1 < self.max_retries:
                    self._sleep_backoff(attempt)
                    continue
        raise RuntimeError(f"OpenRouter failed after {self.max_retries} attempts: {last_err}")

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        url = GEMINI_URL_TMPL.format(model=self.gemini_model)
        headers = {
            "x-goog-api-key": self.gemini_key,
            "Content-Type": "application/json",
        }
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
                if resp.status_code in RETRYABLE_STATUS:
                    last_err = RuntimeError(f"Gemini HTTP {resp.status_code}: {resp.text[:200]}")
                    if attempt + 1 < self.max_retries:
                        self._sleep_backoff(attempt, resp)
                        continue
                    raise last_err
                if resp.status_code != 200:
                    raise RuntimeError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
                data = resp.json()
                parts = data["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts)
                parsed = extract_json_object(text)
                self.active_provider = "gemini"
                self.active_model = self.gemini_model
                return parsed
            except (requests.RequestException, ValueError, KeyError, IndexError) as exc:
                last_err = exc
                if attempt + 1 < self.max_retries:
                    self._sleep_backoff(attempt)
                    continue
        raise RuntimeError(f"Gemini failed after {self.max_retries} attempts: {last_err}")

    def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if self.openrouter_key:
            try:
                return self._call_openrouter(system_prompt, user_prompt)
            except Exception as exc:
                if not self.gemini_key:
                    raise
                print(f"  [warn] OpenRouter failed ({exc}); falling back to Gemini...", file=sys.stderr)
        if self.gemini_key:
            return self._call_gemini(system_prompt, user_prompt)
        raise RuntimeError(
            "No LLM API key configured. Set OPENROUTER_API_KEY (recommended) or GEMINI_API_KEY."
        )


# ---------------------------------------------------------------------------
# Prompting & qualitative schema validation
# ---------------------------------------------------------------------------
STOCK_SYSTEM_PROMPT = """You are a senior institutional equity research analyst performing a qualitative value-trap audit on a US stock that passed a strict quantitative value screen.

CRITICAL DATA INTEGRITY RULES:
1. NEVER invent, estimate, or alter any financial number, ratio, date, or filing fact.
2. Only cite numbers that appear verbatim in the provided quantitative snapshot or SEC filing excerpt. If a piece of data is missing or 'N/A', treat it as 'N/A'.
3. Specifically audit for value-trap red flags:
   - One-off gains, customs/tariff refunds, tax benefits, or divestitures inflating GAAP earnings or FCF
   - Multi-year margin compression or cyclical peak earnings (e.g., commodity/refining spikes)
   - Material lawsuits, regulatory investigations, or FDA warning letters
   - Share dilution, convertible note settlements, or dual-class non-voting governance
   - Dividend cuts or secular industry decline (e.g., AI search traffic erosion, ICE transition)

Respond ONLY with a valid JSON object matching this exact schema:
{
  "core_thesis": "2-3 concise sentences summarizing what the company does, business quality, and why it screens cheap.",
  "bull_case": [
    "Specific catalyst or balance-sheet/cash-flow strength #1",
    "Specific catalyst or competitive advantage #2",
    "Specific capital-allocation or valuation upside point #3"
  ],
  "bear_case": [
    "Specific operational, cyclical, or structural risk #1",
    "Specific margin, regulatory, litigation, or dilution risk #2",
    "Specific downside trigger #3"
  ],
  "value_trap_risk": "Low | Medium | High",
  "value_trap_justification": "1-2 crisp sentences explaining the exact reason for the Low, Medium, or High rating based on filings and news.",
  "watch_items": ["Short tag 1 (max 5 words)", "Short tag 2 (max 5 words)"]
}"""

SUMMARY_SYSTEM_PROMPT = """You are an equity strategist summarizing today's automated US value screen results.
Do NOT invent any numbers. Use only the counts and stock assessments provided.
Respond ONLY with a valid JSON object matching this exact schema:
{
  "headline": "One crisp 10-18 word headline capturing today's value screen results and earnings quality.",
  "overview": "2-3 sentences summarizing how many stocks were screened, how many passed, sector/valuation themes, and key value-trap findings.",
  "top_themes": [
    "Concise theme #1 observed across today's passing stocks",
    "Concise theme #2 observed across today's passing stocks",
    "Concise theme #3 observed across today's passing stocks"
  ]
}"""


def normalize_bullets(val: Any, fallback_text: str) -> list[str]:
    if isinstance(val, list):
        out = [str(x).strip().lstrip("•-* ").strip() for x in val if str(x).strip()]
        if out:
            return out[:4]
    if isinstance(val, str) and val.strip():
        parts = [p.strip().lstrip("•-* ").strip() for p in re.split(r"[\n;]+", val) if p.strip()]
        if parts:
            return parts[:4]
    return [fallback_text]


def validate_stock_analysis(raw: dict[str, Any]) -> dict[str, Any]:
    risk_raw = str(raw.get("value_trap_risk", "Medium")).strip().capitalize()
    for lvl in VALID_RISK_LEVELS:
        if risk_raw.lower().startswith(lvl.lower()):
            risk_raw = lvl
            break
    if risk_raw not in VALID_RISK_LEVELS:
        risk_raw = "Medium"

    thesis = str(raw.get("core_thesis") or "").strip()
    just = str(raw.get("value_trap_justification") or "").strip()
    if not thesis:
        raise ValueError("LLM response missing 'core_thesis'")
    if not just:
        raise ValueError("LLM response missing 'value_trap_justification'")

    bull = normalize_bullets(raw.get("bull_case"), "Strong trailing FCF yield and conservative balance-sheet leverage.")
    bear = normalize_bullets(raw.get("bear_case"), "Potential cyclical earnings normalization or competitive margin pressure.")
    watch = normalize_bullets(raw.get("watch_items"), "Monitor quarterly SEC filings")[:4]

    return {
        "value_trap_risk": risk_raw,
        "value_trap_justification": just,
        "core_thesis": thesis,
        "bull_case": bull,
        "bear_case": bear,
        "watch_items": watch,
    }


# ---------------------------------------------------------------------------
# Deterministic record builder (locks exact CSV metrics & links)
# ---------------------------------------------------------------------------
def build_quant_record(row: pd.Series) -> dict[str, Any]:
    ticker = clean_str(row.get("ticker"))
    cash = clean_num(row.get("cash"), 0, as_int=True)
    sti = clean_num(row.get("short_term_investments"), 0, as_int=True)
    cash_and_sti: int | str = (
        (cash + (0 if sti == "N/A" else int(sti))) if isinstance(cash, int) else "N/A"
    )

    return {
        "rank": clean_num(row.get("rank"), as_int=True),
        "ticker": ticker,
        "name": clean_str(row.get("name")),
        "exchange": clean_str(row.get("exchange")),
        "sic": clean_str(row.get("sic")),
        "industry": clean_str(row.get("sic_desc")),
        "ranking": {
            "composite_rank_score": clean_num(row.get("composite_rank_score"), 2),
            "rank_fcf_yield": clean_num(row.get("rank_fcf_yield"), as_int=True),
            "rank_ev_ebitda": clean_num(row.get("rank_ev_ebitda"), as_int=True),
        },
        "metrics": {
            "price": clean_num(row.get("price"), 2),
            "price_date": clean_str(row.get("price_date")),
            "shares_outstanding": clean_num(row.get("shares_outstanding"), as_int=True),
            "shares_source": clean_str(row.get("shares_source")),
            "market_cap": clean_num(row.get("market_cap"), as_int=True),
            "yahoo_market_cap": clean_num(row.get("yahoo_market_cap"), as_int=True),
            "mcap_gap_vs_yahoo": clean_num(row.get("mcap_gap_vs_yahoo"), 4),
            "enterprise_value": clean_num(row.get("ev"), as_int=True),
            "pe_trailing": clean_num(row.get("pe"), 2),
            "pb": clean_num(row.get("pb"), 2),
            "ev_ebitda": clean_num(row.get("ev_ebitda"), 2),
            "fcf_yield": clean_num(row.get("fcf_yield"), 4),
            "debt_to_equity": clean_num(row.get("debt_to_equity"), 4),
            "current_ratio": clean_num(row.get("current_ratio"), 2),
            "roe": clean_num(row.get("roe"), 4),
            "roe_basis": clean_str(row.get("roe_basis")),
            "revenue_cagr_5y": clean_num(row.get("revenue_cagr"), 4),
            "ttm_revenue": clean_num(row.get("ttm_revenue"), as_int=True),
            "ttm_net_income": clean_num(row.get("ttm_net_income"), as_int=True),
            "ttm_ebitda": clean_num(row.get("ttm_ebitda"), as_int=True),
            "ttm_cfo": clean_num(row.get("ttm_cfo"), as_int=True),
            "ttm_capex": clean_num(row.get("ttm_capex"), as_int=True),
            "ttm_fcf": clean_num(row.get("ttm_fcf"), as_int=True),
            "equity": clean_num(row.get("equity"), as_int=True),
            "total_debt": clean_num(row.get("total_debt"), as_int=True),
            "debt_method": clean_str(row.get("debt_method")),
            "cash_and_sti": cash_and_sti,
            "gross_margin_latest_fy": clean_num(row.get("gross_margin_latest_fy"), 4),
            "gross_margin_3y_ago": clean_num(row.get("gross_margin_3y_ago"), 4),
            "operating_margin_latest_fy": clean_num(row.get("operating_margin_latest_fy"), 4),
            "operating_margin_3y_ago": clean_num(row.get("operating_margin_3y_ago"), 4),
            "nonop_share_of_pretax": clean_num(row.get("nonop_share_of_pretax"), 4),
            "gains_share_of_pretax": clean_num(row.get("gains_share_of_pretax"), 4),
            "ttm_gains_tagged": clean_str(row.get("ttm_gains_tagged")),
            "diluted_shares_change_3y": clean_num(row.get("diluted_shares_change_3y"), 4),
            "dps_annual": clean_str(row.get("dps_annual")),
            "dividend_cut": clean_bool(row.get("dividend_cut")),
            "ni_annual": clean_str(row.get("ni_annual")),
            "revenue_annual": clean_str(row.get("revenue_annual")),
            "period_end": clean_str(row.get("period_end")),
            "latest_form": clean_str(row.get("latest_form")),
            "latest_filed": clean_str(row.get("latest_filed")),
            "flags": clean_str(row.get("flags")),
        },
        "sources": {
            "sec_filing_url": clean_str(row.get("filing_url")),
            "sec_companyfacts_url": clean_str(row.get("companyfacts_url")),
            "yahoo_finance_url": clean_str(row.get("price_source"))
            if not is_na(row.get("price_source"))
            else f"https://finance.yahoo.com/quote/{ticker}",
            "stockanalysis_url": f"https://stockanalysis.com/stocks/{ticker.lower()}/",
            "sec_data_asof": clean_str(row.get("sec_data_asof")),
            "price_asof": clean_str(row.get("price_date")),
        },
    }


def build_stock_user_prompt(rec: dict[str, Any], filing_excerpt: str, news: list[dict[str, str]]) -> str:
    news_lines = (
        "\n".join(f"- [{n['date']}] {n['title']} ({n['publisher']})" for n in news)
        if news
        else "- No recent Yahoo Finance headlines returned."
    )
    return (
        f"COMPANY: {rec['ticker']} ({rec['name']}) | Exchange: {rec['exchange']} | Industry (SIC): {rec['sic']} - {rec['industry']}\n"
        f"SCREEN RANK: #{rec['rank']} (Composite score: {rec['ranking']['composite_rank_score']}; "
        f"FCF Yield rank #{rec['ranking']['rank_fcf_yield']}, EV/EBITDA rank #{rec['ranking']['rank_ev_ebitda']})\n\n"
        f"LOCKED QUANTITATIVE SNAPSHOT (from SEC XBRL & Yahoo Finance close {rec['metrics']['price_date']}):\n"
        f"{json.dumps(rec['metrics'], indent=2)}\n\n"
        f"RECENT NEWS HEADLINES:\n{news_lines}\n\n"
        f"LATEST SEC FILING EXCERPT ({rec['metrics']['latest_form']} filed {rec['metrics']['latest_filed']}, period end {rec['metrics']['period_end']}):\n"
        f"{filing_excerpt}\n"
    )


# ---------------------------------------------------------------------------
# Markdown Renderer (regenerates output/top10_report.md from report JSON)
# ---------------------------------------------------------------------------
def fmt_money(val: Any) -> str:
    if is_na(val) or not isinstance(val, (int, float)):
        return "N/A"
    a = abs(val)
    sign = "-" if val < 0 else ""
    if a >= 1e9:
        return f"{sign}${a / 1e9:.2f}B"
    if a >= 1e6:
        return f"{sign}${a / 1e6:.1f}M"
    return f"{sign}${a:,.0f}"


def fmt_pct(val: Any) -> str:
    if is_na(val) or not isinstance(val, (int, float)):
        return "N/A"
    return f"{val * 100:.1f}%"


def fmt_mult(val: Any, suffix: str = "x") -> str:
    if is_na(val) or not isinstance(val, (int, float)):
        return "N/A"
    return f"{val:.2f}{suffix}"


def render_markdown(report: dict[str, Any]) -> str:
    uf = report["universe_funnel"]
    ms = report["market_summary"]
    rb = ms["risk_breakdown"]
    lines: list[str] = [
        "# Daily Agentic US Value Screen — Top 10 Report",
        "",
        f"**Last Updated (UTC):** `{report['last_updated']}`  ",
        f"**Qualitative Agent:** `{report['generator']['provider']}` (`{report['generator']['model']}`) | "
        f"**Quantitative Engine:** `{report['generator']['quant_engine']}`  ",
        "*Research only — not investment advice. No financial figures are estimated or imputed.*",
        "",
        "## 1. Market & Coverage Summary",
        "",
        f"**{ms['headline']}**",
        "",
        ms["overview"],
        "",
        f"- **Actual Coverage Screened:** **{uf['companies_screened_with_xbrl']:,}** US-GAAP XBRL companies "
        f"(from {uf['nyse_nasdaq_listings']:,} NYSE/Nasdaq listings / {uf['unique_companies']:,} unique issuers; "
        f"SEC data as of `{uf['sec_facts_asof']}`).",
        f"- **Passing All Filters:** **{uf['passed_all_filters']}** stocks "
        f"(**{uf['analyzed_count']}** analyzed in depth below; **{uf['excluded_unverifiable_na']}** excluded due to `N/A` fields).",
        f"- **Value-Trap Risk Breakdown (Top {uf['analyzed_count']}):** "
        f"`Low: {rb['Low']}` | `Medium: {rb['Medium']}` | `High: {rb['High']}`",
        "",
    ]
    if ms.get("top_themes"):
        lines.append("### Key Screening Themes")
        for th in ms["top_themes"]:
            lines.append(f"- {th}")
        lines.append("")

    stocks = report.get("stocks", [])
    if not stocks:
        lines.append("## 2. Passing Stocks\n\nNo stocks passed all quantitative thresholds in this run.\n")
        return "\n".join(lines)

    lines.extend([
        "## 2. Top-10 Passing Candidates Overview",
        "",
        "| Rank | Ticker | Company | Price | Mkt Cap | P/E | P/B | EV/EBITDA | FCF Yield | D/E | Curr. Ratio | ROE | Trap Risk |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ])
    for s in stocks:
        m = s["metrics"]
        p_str = f"${m['price']:.2f}" if isinstance(m["price"], (int, float)) else "N/A"
        lines.append(
            f"| {s['rank']} | **{s['ticker']}** | {s['name']} | {p_str} | {fmt_money(m['market_cap'])} | "
            f"{fmt_mult(m['pe_trailing'])} | {fmt_mult(m['pb'])} | {fmt_mult(m['ev_ebitda'])} | "
            f"{fmt_pct(m['fcf_yield'])} | {fmt_mult(m['debt_to_equity'], '')} | "
            f"{fmt_mult(m['current_ratio'])} | {fmt_pct(m['roe'])} | **{s['analysis']['value_trap_risk']}** |"
        )
    lines.append("")

    lines.append("## 3. Qualitative Deep Dives & Value-Trap Checks")
    lines.append("")
    for s in stocks:
        m = s["metrics"]
        a = s["analysis"]
        src = s["sources"]
        p_str = f"${m['price']:.2f}" if isinstance(m["price"], (int, float)) else "N/A"
        lines.extend([
            f"### #{s['rank']}. {s['name']} (`{s['ticker']}`) — {s['exchange']}",
            f"- **Industry (SIC):** {s['sic']} — {s['industry']}",
            f"- **Value-Trap Risk:** **{a['value_trap_risk']}** — {a['value_trap_justification']}",
            f"- **Valuation & Quality (Price as of `{m['price_date']}`, Period End `{m['period_end']}`):** "
            f"Price {p_str} | Mkt Cap {fmt_money(m['market_cap'])} | EV {fmt_money(m['enterprise_value'])} | "
            f"P/E {fmt_mult(m['pe_trailing'])} | P/B {fmt_mult(m['pb'])} | EV/EBITDA {fmt_mult(m['ev_ebitda'])} | "
            f"FCF Yield {fmt_pct(m['fcf_yield'])} | D/E {fmt_mult(m['debt_to_equity'], '')} | "
            f"Current Ratio {fmt_mult(m['current_ratio'])} | ROE {fmt_pct(m['roe'])} | "
            f"5Y Rev CAGR {fmt_pct(m['revenue_cagr_5y'])}",
            f"- **Core Thesis:** {a['core_thesis']}",
            "- **Bull Case:**",
        ])
        for b in a["bull_case"]:
            lines.append(f"  - {b}")
        lines.append("- **Bear Case:**")
        for b in a["bear_case"]:
            lines.append(f"  - {b}")
        if a.get("watch_items"):
            lines.append("- **Watch Items:** " + " · ".join(f"`{w}`" for w in a["watch_items"]))
        lines.append(
            f"- **Sources:** [SEC {m['latest_form']} ({m['latest_filed']})]({src['sec_filing_url']}) | "
            f"[SEC XBRL ({src['sec_data_asof']})]({src['sec_companyfacts_url']}) | "
            f"[Yahoo Finance ({src['price_asof']})]({src['yahoo_finance_url']}) | "
            f"[StockAnalysis]({src['stockanalysis_url']})"
        )
        lines.append("")

    others = report.get("other_passing_stocks", [])
    if others:
        lines.extend([
            "## 4. Additional Passing Stocks (Ranks #11+)",
            "",
            "| Rank | Ticker | Company | Mkt Cap | P/E | EV/EBITDA | FCF Yield | D/E | Latest SEC Filing |",
            "|---:|---|---|---:|---:|---:|---:|---:|---|",
        ])
        for o in others:
            m = o["metrics"]
            src = o["sources"]
            lines.append(
                f"| {o['rank']} | **{o['ticker']}** | {o['name']} | {fmt_money(m['market_cap'])} | "
                f"{fmt_mult(m['pe_trailing'])} | {fmt_mult(m['ev_ebitda'])} | {fmt_pct(m['fcf_yield'])} | "
                f"{fmt_mult(m['debt_to_equity'], '')} | "
                f"[{m['latest_form']} ({m['latest_filed']})]({src['sec_filing_url']}) |"
            )
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Seed / fallback qualitative builder (used ONLY when --seed-file is supplied)
# ---------------------------------------------------------------------------
def load_seed_analyses(seed_file: str) -> dict[str, dict[str, Any]]:
    with open(seed_file, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {k.upper(): validate_stock_analysis(v) for k, v in raw.get("stocks", {}).items()}


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description="Run agentic qualitative analysis on passing value stocks.")
    ap.add_argument("--input-dir", default=os.path.join(HERE, "output"), help="Directory containing passing_stocks.csv")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "output"), help="Directory to write top10_report.json & .md")
    ap.add_argument("--top-n", type=int, default=10, help="Maximum number of passing stocks to analyze (default: 10)")
    ap.add_argument("--docs-dir", default=os.path.join(HERE, "docs"), help="PWA docs directory for mirrored JSON data")
    ap.add_argument("--seed-file", default="", help="Optional verified JSON seed file for offline bootstrap without API calls")
    args = ap.parse_args()

    load_env_file()
    os.makedirs(args.out_dir, exist_ok=True)

    csv_path = os.path.join(args.input_dir, "passing_stocks.csv")
    log_path = os.path.join(args.input_dir, "screen_log.json")
    if not os.path.exists(csv_path):
        sys.exit(f"Error: {csv_path} not found. Run `python screen.py` first.")

    screen_log: dict[str, Any] = {}
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as fh:
            screen_log = json.load(fh)

    df = pd.read_csv(csv_path)
    if not df.empty and "rank" in df.columns:
        df = df.sort_values("rank", ascending=True).reset_index(drop=True)

    llm = LLMClient()
    seed_map: dict[str, dict[str, Any]] = {}
    seed_summary: dict[str, Any] = {}
    if args.seed_file:
        seed_map = load_seed_analyses(args.seed_file)
        with open(args.seed_file, encoding="utf-8") as fh:
            seed_summary = json.load(fh).get("market_summary", {})
        llm.active_provider = "verified-filing-audit"
        llm.active_model = "sec-edgar-manual-seed"
    elif not df.empty and not llm.is_configured:
        sys.exit(
            "Error: Neither OPENROUTER_API_KEY nor GEMINI_API_KEY is set in the environment.\n"
            "Copy `.env.example` to `.env` and add your API key before running `analyze.py`."
        )

    top_df = df.head(args.top_n)
    rest_df = df.iloc[args.top_n:] if len(df) > args.top_n else pd.DataFrame()

    analyzed_stocks: list[dict[str, Any]] = []
    for idx, (_, row) in enumerate(top_df.iterrows(), start=1):
        rec = build_quant_record(row)
        tk = rec["ticker"]
        print(f"[{idx}/{len(top_df)}] Analyzing {tk} ({rec['name']})...")
        if tk in seed_map:
            rec["analysis"] = seed_map[tk]
        else:
            filing_excerpt = fetch_sec_qualitative_excerpt(rec["sources"]["sec_filing_url"])
            news = fetch_recent_news(tk)
            user_prompt = build_stock_user_prompt(rec, filing_excerpt, news)
            raw_analysis = llm.complete_json(STOCK_SYSTEM_PROMPT, user_prompt)
            rec["analysis"] = validate_stock_analysis(raw_analysis)
        analyzed_stocks.append(rec)

    other_stocks = [build_quant_record(row) for _, row in rest_df.iterrows()]

    risk_counts = {"Low": 0, "Medium": 0, "High": 0}
    for s in analyzed_stocks:
        lvl = s["analysis"]["value_trap_risk"]
        risk_counts[lvl] = risk_counts.get(lvl, 0) + 1

    screened_n = int(screen_log.get("companies_screened_with_xbrl") or 0)
    passed_n = len(df)

    if not analyzed_stocks:
        market_summary = {
            "headline": "Zero US stocks cleared all ten quantitative value and quality thresholds today.",
            "overview": (
                f"Screened {screened_n:,} US-GAAP XBRL operating companies on NYSE and Nasdaq; "
                "0 candidates simultaneously satisfied all valuation, balance-sheet, profitability, and FCF filters."
            ),
            "risk_breakdown": risk_counts,
            "top_themes": ["Strict valuation + balance-sheet discipline left zero qualifying names today."],
        }
        if llm.active_provider == "none":
            llm.active_provider = "openrouter" if llm.openrouter_key else ("gemini" if llm.gemini_key else "none")
            llm.active_model = llm.openrouter_model if llm.openrouter_key else llm.gemini_model
    elif seed_summary:
        market_summary = {
            "headline": seed_summary["headline"],
            "overview": seed_summary["overview"],
            "risk_breakdown": risk_counts,
            "top_themes": seed_summary.get("top_themes", []),
        }
    else:
        digest = [
            {
                "rank": s["rank"],
                "ticker": s["ticker"],
                "name": s["name"],
                "industry": s["industry"],
                "pe": s["metrics"]["pe_trailing"],
                "ev_ebitda": s["metrics"]["ev_ebitda"],
                "fcf_yield": s["metrics"]["fcf_yield"],
                "value_trap_risk": s["analysis"]["value_trap_risk"],
                "justification": s["analysis"]["value_trap_justification"],
            }
            for s in analyzed_stocks
        ]
        sum_prompt = (
            f"Companies screened with US-GAAP XBRL: {screened_n}\n"
            f"Total passing all 10 filters: {passed_n} (Top {len(analyzed_stocks)} analyzed)\n"
            f"Risk breakdown: {json.dumps(risk_counts)}\n"
            f"Analyzed candidates:\n{json.dumps(digest, indent=2)}"
        )
        try:
            raw_sum = llm.complete_json(SUMMARY_SYSTEM_PROMPT, sum_prompt)
            market_summary = {
                "headline": str(raw_sum.get("headline") or f"{passed_n} US stocks passed all 10 value filters.").strip(),
                "overview": str(raw_sum.get("overview") or "").strip(),
                "risk_breakdown": risk_counts,
                "top_themes": normalize_bullets(raw_sum.get("top_themes"), "Selective deep-value opportunities across cyclical and cash-rich issuers.")[:4],
            }
        except Exception as exc:
            print(f"  [warn] Summary synthesis fallback triggered ({exc})", file=sys.stderr)
            market_summary = {
                "headline": f"{passed_n} US stocks passed all 10 filters across {screened_n:,} screened issuers.",
                "overview": (
                    f"Out of {screened_n:,} US-GAAP XBRL companies screened, {passed_n} passed every valuation and "
                    f"balance-sheet filter. Among the top {len(analyzed_stocks)}, value-trap risk rated "
                    f"{risk_counts['Low']} Low, {risk_counts['Medium']} Medium, and {risk_counts['High']} High."
                ),
                "risk_breakdown": risk_counts,
                "top_themes": ["Review SEC filing notes for one-off gains, tariff refunds, and cyclical margin peaks."],
            }

    now_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report: dict[str, Any] = {
        "schema_version": "1.0",
        "last_updated": now_utc,
        "generator": {
            "provider": llm.active_provider,
            "model": llm.active_model,
            "quant_engine": "screen.py",
        },
        "universe_funnel": {
            "nyse_nasdaq_listings": int(screen_log.get("nyse_nasdaq_listings") or 0),
            "unique_companies": int(screen_log.get("unique_companies_nyse_nasdaq") or 0),
            "companies_screened_with_xbrl": screened_n,
            "passed_all_filters": passed_n,
            "analyzed_count": len(analyzed_stocks),
            "excluded_unverifiable_na": int(screen_log.get("unverifiable_NA") or 0),
            "sec_facts_asof": str(screen_log.get("sec_facts_asof") or "N/A"),
            "thresholds": screen_log.get("thresholds") or {},
        },
        "market_summary": market_summary,
        "stocks": analyzed_stocks,
        "other_passing_stocks": other_stocks,
    }

    json_out = os.path.join(args.out_dir, "top10_report.json")
    md_out = os.path.join(args.out_dir, "top10_report.md")
    with open(json_out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    with open(md_out, "w", encoding="utf-8") as fh:
        fh.write(render_markdown(report))

    if args.docs_dir and os.path.isdir(args.docs_dir):
        docs_data_dir = os.path.join(args.docs_dir, "data")
        os.makedirs(docs_data_dir, exist_ok=True)
        shutil.copyfile(json_out, os.path.join(docs_data_dir, "top10_report.json"))

    print(f"Saved JSON report -> {json_out}")
    print(f"Saved Markdown report -> {md_out}")


if __name__ == "__main__":
    main()
