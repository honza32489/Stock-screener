#!/usr/bin/env python3
"""
Undervalued US stock screen -- RESEARCH ONLY (no trading, no logins).

Data sources (all free, no API keys):
  * SEC EDGAR  -- universe (company_tickers_exchange.json), SIC codes / filer type
                  (submissions), and all fundamentals (XBRL companyfacts).
  * Yahoo Finance via the `yfinance` package -- latest closing price and a
                  market-cap cross-check. (Unofficial, free, rate-limited.)

Rules baked in:
  * No number is estimated or imputed. Anything missing is "N/A" and flagged.
  * A stock with N/A in any required field does NOT pass; if it failed no
    computable filter it is written to unverifiable.csv with the reason.
  * Every row carries source URLs and as-of dates.

Usage:
  pip install yfinance pandas requests
  python screen.py                 # bulk mode: downloads SEC bulk zips (~3 GB) once per day
  python screen.py --mode api      # per-company SEC API calls instead (slower, less disk)
  python screen.py --limit 200     # quick test on the first 200 companies
"""

# =============================================================================
# EDITABLE THRESHOLDS
# =============================================================================
MIN_MARKET_CAP = 500e6          # USD
PE_MIN, PE_MAX = 0.0, 15.0      # trailing P/E must satisfy PE_MIN < P/E <= PE_MAX
PB_MAX = 3.0                    # Price / Book  <  PB_MAX
EV_EBITDA_MAX = 10.0            # 0 < EV/EBITDA < EV_EBITDA_MAX (EBITDA must be positive)
FCF_YIELD_MIN = 0.06            # FCF / market cap  >  FCF_YIELD_MIN
DE_MAX = 1.0                    # Total debt / equity  <  DE_MAX
CURRENT_RATIO_MIN = 1.5         # Current assets / current liabilities  >  CURRENT_RATIO_MIN
ROE_MIN = 0.10                  # TTM net income / avg equity  >  ROE_MIN
NI_POSITIVE_YEARS = 5           # net income > 0 in each of the last N fiscal years
REVENUE_YEARS = 5               # latest FY revenue >= revenue (REVENUE_YEARS-1) fiscal years earlier

# Data-quality settings
STALE_DAYS = 300                # latest 10-K/10-Q period end must be within this many days
MCAP_MISMATCH_FLAG = 0.10       # flag if SEC-shares market cap differs from Yahoo's by >10%

# SEC requires a descriptive User-Agent with contact info. Put your own email here.
SEC_USER_AGENT = "EquityResearchScreen research@example.com"

# Universe exclusions (SIC codes)
EXCLUDE_SIC_RANGES = {
    "bank/thrift": [(6000, 6099)],
    "insurance carrier": [(6300, 6399)],
    "REIT": [(6798, 6798)],
    "SPAC/blank check": [(6770, 6770)],
    "fund/trust": [(6221, 6221), (6722, 6722), (6726, 6726)],
}
# =============================================================================

import argparse
import datetime as dt
import gzip
import json
import math
import os
import re
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
TICKERS_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
BULK_FACTS_URL = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"
BULK_SUBS_URL = "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"
API_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
API_SUBS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
SEC_HEADERS = {"User-Agent": os.environ.get("SEC_USER_AGENT", SEC_USER_AGENT), "Accept-Encoding": "gzip, deflate"}
TODAY = dt.date.today()

# ---------------------------------------------------------------------------
# XBRL concept lists (first match wins unless noted)
# ---------------------------------------------------------------------------
REVENUE_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet",
                "SalesRevenueGoodsNet", "SalesRevenueServicesNet", "RevenuesNetOfInterestExpense"]
NI_TAGS = ["NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic", "ProfitLoss"]
OPINC_TAGS = ["OperatingIncomeLoss"]
PRETAX_TAGS = ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesDomestic"]
INTEREST_TAGS = ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt",
                 "InterestAndDebtExpense"]
DA_TAGS = ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
           "DepreciationAndAmortization", "DepreciationAmortizationAndOther"]
CFO_TAGS = ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
CAPEX_TAGS = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
              "PaymentsForCapitalImprovements", "PaymentsToAcquireOtherPropertyPlantAndEquipment"]
EQUITY_TAGS = ["StockholdersEquity",
               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
CA_TAGS = ["AssetsCurrent"]
CL_TAGS = ["LiabilitiesCurrent"]
CASH_TAGS = ["CashAndCashEquivalentsAtCarryingValue",
             "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents", "Cash"]
STI_TAGS = ["ShortTermInvestments", "MarketableSecuritiesCurrent",
            "AvailableForSaleSecuritiesDebtSecuritiesCurrent"]
# Debt pieces
DEBT_CURRENT_TOTAL = ["DebtCurrent"]
DEBT_CURRENT_LTD = ["LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"]
DEBT_CURRENT_OTHER = ["ShortTermBorrowings", "CommercialPaper", "LinesOfCreditCurrent",
                      "NotesPayableCurrent", "ConvertibleNotesPayableCurrent"]
DEBT_NONCURRENT = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations",
                   "LongTermNotesPayable", "ConvertibleNotesPayableNoncurrent",
                   "ConvertibleLongTermNotesPayable", "SeniorLongTermNotes", "LongTermLineOfCredit",
                   "OtherLongTermDebtNoncurrent", "UnsecuredLongTermDebt", "SecuredLongTermDebt"]
DEBT_TOTAL_LTD = ["LongTermDebt"]  # incl. current maturities
ALL_DEBT_TAGS = (DEBT_CURRENT_TOTAL + DEBT_CURRENT_LTD + DEBT_CURRENT_OTHER + DEBT_NONCURRENT
                 + DEBT_TOTAL_LTD + ["DebtInstrumentCarryingAmount", "LongTermDebtFairValue"])
# value-trap helpers
GROSS_TAGS = ["GrossProfit"]
NONOP_TAGS = ["NonoperatingIncomeExpense", "OtherNonoperatingIncomeExpense"]
GAIN_TAGS = ["GainLossOnSaleOfPropertyPlantEquipment", "GainLossOnDispositionOfAssets",
             "GainLossOnSaleOfBusiness", "DisposalGroupNotDiscontinuedOperationGainLossOnDisposal",
             "GainLossOnInvestments", "EquitySecuritiesFvNiGainLoss",
             "GainLossOnSaleOfOtherAssets", "GainsLossesOnExtinguishmentOfDebt"]
DISCOPS_TAGS = ["IncomeLossFromDiscontinuedOperationsNetOfTax",
                "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity"]
TAX_TAGS = ["IncomeTaxExpenseBenefit"]
DILUTED_SH_TAGS = ["WeightedAverageNumberOfDilutedSharesOutstanding"]
DPS_TAGS = ["CommonStockDividendsPerShareDeclared", "CommonStockDividendsPerShareCashPaid"]

VALID_FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A", "10-KT", "10-KT/A"}


# ---------------------------------------------------------------------------
# HTTP / SEC access
# ---------------------------------------------------------------------------
_last_req = [0.0]


def sec_get(url, stream=False, tries=4):
    for i in range(tries):
        wait = 0.12 - (time.time() - _last_req[0])  # stay under SEC's 10 req/s limit
        if wait > 0:
            time.sleep(wait)
        _last_req[0] = time.time()
        try:
            r = requests.get(url, headers=SEC_HEADERS, timeout=60, stream=stream)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(2 ** i)
    return None


def download_if_stale(url, path, max_age_hours=24):
    if os.path.exists(path) and os.path.getsize(path) > 1e6 and \
            time.time() - os.path.getmtime(path) < max_age_hours * 3600:
        return
    print(f"Downloading {url} -> {path}")
    r = sec_get(url, stream=True)
    if r is None:
        sys.exit(f"Could not download {url}")
    with open(path + ".part", "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
    os.replace(path + ".part", path)


class SecSource:
    def __init__(self, mode):
        self.mode = mode
        os.makedirs(DATA_DIR, exist_ok=True)
        if mode == "bulk":
            fp, sp = os.path.join(DATA_DIR, "companyfacts.zip"), os.path.join(DATA_DIR, "submissions.zip")
            download_if_stale(BULK_FACTS_URL, fp)
            download_if_stale(BULK_SUBS_URL, sp)
            self.fz, self.sz = zipfile.ZipFile(fp), zipfile.ZipFile(sp)
            self.fnames, self.snames = set(self.fz.namelist()), set(self.sz.namelist())
            self.facts_asof = dt.datetime.fromtimestamp(os.path.getmtime(fp)).date().isoformat()
        else:
            self.cache = os.path.join(DATA_DIR, "cache")
            os.makedirs(self.cache, exist_ok=True)
            self.facts_asof = TODAY.isoformat()

    def _api(self, url, key):
        p = os.path.join(self.cache, key + ".json.gz")
        if os.path.exists(p) and time.time() - os.path.getmtime(p) < 86400:
            with gzip.open(p, "rt") as f:
                return json.load(f)
        r = sec_get(url)
        if r is None:
            return None
        d = r.json()
        with gzip.open(p, "wt") as f:
            json.dump(d, f)
        return d

    def facts(self, cik):
        name = f"CIK{cik:010d}.json"
        if self.mode == "bulk":
            return json.loads(self.fz.read(name)) if name in self.fnames else None
        return self._api(API_FACTS_URL.format(cik=cik), "facts_" + name[:-5])

    def submissions(self, cik):
        name = f"CIK{cik:010d}.json"
        if self.mode == "bulk":
            return json.loads(self.sz.read(name)) if name in self.snames else None
        return self._api(API_SUBS_URL.format(cik=cik), "subs_" + name[:-5])


# ---------------------------------------------------------------------------
# XBRL helpers
# ---------------------------------------------------------------------------
def D(s):
    return dt.date.fromisoformat(s)


def days(a, b):
    return (D(b) - D(a)).days


def _entries(facts, tag, unit="USD", ns="us-gaap"):
    lst = facts.get("facts", {}).get(ns, {}).get(tag, {}).get("units", {}).get(unit) or []
    return [e for e in lst if e.get("form") in VALID_FORMS]


def durations(facts, tag, unit="USD"):
    """{(start, end): entry} keeping the most recently filed value (captures restatements)."""
    out = {}
    for e in _entries(facts, tag, unit):
        if "start" not in e:
            continue
        k = (e["start"], e["end"])
        if k not in out or e["filed"] > out[k]["filed"]:
            out[k] = e
    return out


def _find(dur, end, tol, dmin, dmax):
    best = None
    for (s, e), x in dur.items():
        if abs(days(e, end)) <= tol and dmin <= days(s, e) <= dmax:
            if best is None or x["filed"] > best[1]["filed"]:
                best = ((s, e), x)
    return best


def ttm_from_dur(dur, E, tol=5):
    """Trailing-twelve-month value ending at date E, built only from reported figures."""
    hit = _find(dur, E, tol, 340, 380)
    if hit:
        return hit[1]["val"], "FY"
    ytds = sorted([(k, x) for k, x in dur.items() if abs(days(k[1], E)) <= tol and 75 <= days(k[0], k[1]) <= 300],
                  key=lambda kv: -days(kv[0][0], kv[0][1]))
    for (s, e), x in ytds:
        n = days(s, e)
        prior_fy_end = (D(s) - dt.timedelta(days=1)).isoformat()
        A = _find(dur, prior_fy_end, 7, 340, 380)
        P = _find(dur, (D(E) - dt.timedelta(days=365)).isoformat(), 10, n - 10, n + 10)
        if A and P:
            return A[1]["val"] + x["val"] - P[1]["val"], "FY+YTD-PYTD"
    qs, end = [], E
    for _ in range(4):
        q = _find(dur, end, 7, 80, 100)
        if not q:
            break
        qs.append(q)
        end = (D(q[0][0]) - dt.timedelta(days=1)).isoformat()
    if len(qs) == 4:
        return sum(q[1]["val"] for q in qs), "4Q"
    return None, None


def ttm(facts, tags, E, unit="USD"):
    for t in tags:
        v, m = ttm_from_dur(durations(facts, t, unit), E)
        if v is not None:
            return v, t, m
    return None, None, None


def instant(facts, tags, E, tol=5, unit="USD"):
    for t in tags:
        best = None
        for e in _entries(facts, t, unit):
            if "start" in e:
                continue
            if abs(days(e["end"], E)) <= tol and (best is None or e["filed"] > best["filed"]):
                best = e
        if best:
            return best["val"], t
    return None, None


def annual_series(facts, tag, unit="USD"):
    out = {}
    for (s, e), x in durations(facts, tag, unit).items():
        if 340 <= days(s, e) <= 380 and (e not in out or x["filed"] > out[e]["filed"]):
            out[e] = x
    return out


def annual_merged(facts, tags, unit="USD"):
    """Annual series; primary tag = one with the most recent fiscal year, gaps filled by others."""
    series = [(t, annual_series(facts, t, unit)) for t in tags]
    series = [(t, s) for t, s in series if s]
    if not series:
        return [], None
    series.sort(key=lambda ts: max(ts[1]), reverse=True)  # stable: keeps tag order on ties
    primary_tag, merged = series[0][0], {e: x["val"] for e, x in series[0][1].items()}
    for _, s in series[1:]:
        for e, x in s.items():
            if all(abs(days(e, m)) > 20 for m in merged):
                merged[e] = x["val"]
    return sorted(merged.items(), reverse=True), primary_tag


def last_n_years(series, n, latest_end_max=None):
    """n consecutive fiscal years (most recent first) or None."""
    s = [(e, v) for e, v in series if latest_end_max is None or e <= latest_end_max]
    if len(s) < n:
        return None
    out = [s[0]]
    for e, v in s[1:]:
        gap = days(e, out[-1][0])
        if 340 <= gap <= 390:
            out.append((e, v))
            if len(out) == n:
                return out
        elif gap > 390:
            return None
    return out if len(out) == n else None


def shares_outstanding(facts, E):
    lst = facts.get("facts", {}).get("dei", {}).get("EntityCommonStockSharesOutstanding", {}) \
        .get("units", {}).get("shares") or []
    lst = [e for e in lst if e.get("form") in VALID_FORMS and days(E, e["end"]) >= -120]
    if lst:
        last_end = max(e["end"] for e in lst)
        same = [e for e in lst if e["end"] == last_end]
        accn = max(same, key=lambda e: e["filed"])["accn"]
        vals = {e["val"] for e in same if e["accn"] == accn}
        return sum(vals), f"dei:EntityCommonStockSharesOutstanding@{last_end}"
    v, t = instant(facts, ["CommonStockSharesOutstanding"], E, unit="shares")
    if v:
        return v, f"us-gaap:CommonStockSharesOutstanding@{E}"
    return None, None


def total_debt(facts, E):
    """Returns (debt, method, flag). Debt excludes lease liabilities unless combined by the filer."""
    parts, method = 0.0, []
    cur_total, t = instant(facts, DEBT_CURRENT_TOTAL, E)
    found = False
    if cur_total is not None:
        parts += cur_total; method.append(t); found = True
    else:
        v, t = instant(facts, DEBT_CURRENT_LTD, E)
        if v is not None:
            parts += v; method.append(t); found = True
        for tag in DEBT_CURRENT_OTHER:
            v, _ = instant(facts, [tag], E)
            if v is not None:
                parts += v; method.append(tag); found = True
    nc, t = instant(facts, DEBT_NONCURRENT, E)
    if nc is not None:
        parts += nc; method.append(t); found = True
    elif cur_total is None:
        ltd, t = instant(facts, DEBT_TOTAL_LTD, E)
        if ltd is not None:
            cur_ltd, t2 = instant(facts, DEBT_CURRENT_LTD, E)
            parts += ltd - (cur_ltd or 0); method.append(t); found = True  # avoid double count
    if found:
        return parts, "+".join(method), ""
    # Nothing tagged at E. If the company tagged debt in the last ~2 years, we can't tell -> N/A.
    recent = False
    for tag in ALL_DEBT_TAGS:
        for e in _entries(facts, tag):
            if "start" not in e and days(e["end"], E) <= 730 and e["val"] and e["val"] > 0:
                recent = True
                break
        if recent:
            break
    if recent:
        return None, None, "debt tags reported previously but not at latest period"
    return 0.0, "none tagged", "no debt concepts tagged in filings; debt treated as 0 (verify)"


# ---------------------------------------------------------------------------
# Per-company analysis
# ---------------------------------------------------------------------------
def latest_period_end(facts):
    ends = []
    for t in NI_TAGS + REVENUE_TAGS:
        for e in _entries(facts, t):
            if "start" in e:
                ends.append((e["end"], e["filed"], e["accn"], e["form"]))
    if not ends:
        return None
    return max(ends)


def safe_div(a, b):
    if a is None or b is None or b == 0:
        return None
    return a / b


def analyze_fundamentals(facts):
    """Price-independent metrics. Returns dict; None values mean N/A."""
    r, flags = {}, []
    lp = latest_period_end(facts)
    if not lp:
        curs = set()
        for t in NI_TAGS + REVENUE_TAGS:
            curs |= set(facts.get("facts", {}).get("us-gaap", {}).get(t, {}).get("units", {}).keys())
        curs.discard("USD")
        if curs:
            return {"na": [f"financials reported in {'/'.join(sorted(curs))} (no FX conversion done)"],
                    "flags": [f"non-USD reporter ({'/'.join(sorted(curs))})"]}
        return {"na": ["no income-statement facts"], "flags": []}
    E, filed, accn, form = lp
    r.update(period_end=E, latest_filed=filed, latest_accn=accn, latest_form=form)
    na = []
    if days(E, TODAY.isoformat()) > STALE_DAYS:
        na.append(f"stale data (latest period {E})")

    ni, ni_tag, ni_m = ttm(facts, NI_TAGS, E)
    r.update(ttm_net_income=ni, ni_tag=ni_tag, ni_method=ni_m)
    rev_ttm, _, _ = ttm(facts, REVENUE_TAGS, E)
    r["ttm_revenue"] = rev_ttm
    opi, _, _ = ttm(facts, OPINC_TAGS, E)
    da, da_tag, _ = ttm(facts, DA_TAGS, E)
    if da is None:
        dep, _, _ = ttm(facts, ["Depreciation"], E)
        amo, _, _ = ttm(facts, ["AmortizationOfIntangibleAssets"], E)
        if dep is not None:
            da, da_tag = dep + (amo or 0), "Depreciation+AmortizationOfIntangibleAssets"
    ebitda, ebitda_method = None, None
    if da is not None and opi is not None:
        ebitda, ebitda_method = opi + da, f"OperatingIncomeLoss+{da_tag}"
    elif da is not None:
        pt, pt_tag, _ = ttm(facts, PRETAX_TAGS, E)
        ie, ie_tag, _ = ttm(facts, INTEREST_TAGS, E)
        if pt is not None and ie is not None:
            ebitda, ebitda_method = pt + ie + da, f"PretaxIncome+{ie_tag}+{da_tag}"
    r.update(ttm_ebitda=ebitda, ebitda_method=ebitda_method, ttm_operating_income=opi, ttm_da=da)

    cfo, _, _ = ttm(facts, CFO_TAGS, E)
    capex, capex_tag, _ = ttm(facts, CAPEX_TAGS, E)
    fcf = cfo - capex if (cfo is not None and capex is not None) else None
    r.update(ttm_cfo=cfo, ttm_capex=capex, capex_tag=capex_tag, ttm_fcf=fcf)

    eq, eq_tag = instant(facts, EQUITY_TAGS, E)
    eq_prev, _ = instant(facts, [eq_tag] if eq_tag else EQUITY_TAGS,
                         (D(E) - dt.timedelta(days=365)).isoformat(), tol=10)
    ca, _ = instant(facts, CA_TAGS, E)
    cl, _ = instant(facts, CL_TAGS, E)
    cash, _ = instant(facts, CASH_TAGS, E)
    sti, _ = instant(facts, STI_TAGS, E)
    debt, debt_method, debt_flag = total_debt(facts, E)
    if debt_flag:
        flags.append(debt_flag)
    r.update(equity=eq, equity_tag=eq_tag, equity_year_ago=eq_prev, current_assets=ca,
             current_liabilities=cl, cash=cash, short_term_investments=sti or 0.0,
             total_debt=debt, debt_method=debt_method)

    r["current_ratio"] = safe_div(ca, cl)
    r["debt_to_equity"] = safe_div(debt, eq) if (eq and eq > 0) else None
    if eq is not None and eq <= 0:
        r["debt_to_equity"] = float("inf")  # negative equity: fails D/E
    if eq and eq > 0 and eq_prev and eq_prev > 0:
        r["roe"], r["roe_basis"] = safe_div(ni, (eq + eq_prev) / 2), "avg equity"
    else:
        r["roe"], r["roe_basis"] = safe_div(ni, eq) if eq and eq > 0 else None, "ending equity"
        if eq and eq > 0:
            flags.append("ROE on ending equity (year-ago equity N/A)")

    ni_series, _ = annual_merged(facts, NI_TAGS)
    ni5 = last_n_years(ni_series, NI_POSITIVE_YEARS, latest_end_max=E)
    r["ni_annual"] = "; ".join(f"{e}:{v:.0f}" for e, v in ni5) if ni5 else None
    r["ni_all_positive"] = all(v > 0 for _, v in ni5) if ni5 else None

    rev_series, rev_tag = annual_merged(facts, REVENUE_TAGS)
    rev5 = last_n_years(rev_series, REVENUE_YEARS, latest_end_max=E)
    r["revenue_annual"] = "; ".join(f"{e}:{v:.0f}" for e, v in rev5) if rev5 else None
    r["revenue_tag"] = rev_tag
    r["revenue_not_declining"] = (rev5[0][1] >= rev5[-1][1]) if rev5 else None
    if rev5:
        r["revenue_cagr"] = (rev5[0][1] / rev5[-1][1]) ** (1 / (REVENUE_YEARS - 1)) - 1 if rev5[-1][1] > 0 else None

    sh, sh_src = shares_outstanding(facts, E)
    r.update(shares_outstanding=sh, shares_source=sh_src)

    for k, label in [("ttm_net_income", "TTM net income"), ("ttm_ebitda", "TTM EBITDA"),
                     ("ttm_fcf", "TTM FCF"), ("equity", "equity"), ("current_ratio", "current ratio"),
                     ("total_debt", "total debt"), ("cash", "cash"), ("roe", "ROE"),
                     ("ni_all_positive", f"{NI_POSITIVE_YEARS}y net income history"),
                     ("revenue_not_declining", f"{REVENUE_YEARS}y revenue history"),
                     ("shares_outstanding", "shares outstanding")]:
        if r.get(k) is None:
            na.append(label)
    r["na"], r["flags"] = na, flags
    r.update(value_trap_metrics(facts, E, rev_series, ni))
    return r


def value_trap_metrics(facts, E, rev_series, ni_ttm):
    """Automated red-flag metrics; interpretation happens in the report."""
    out = {}
    rev = dict(rev_series)

    def margin_trend(tags, label):
        s, _ = annual_merged(facts, tags)
        s = last_n_years(s, 4, latest_end_max=E)
        if s and s[0][0] in rev and s[-1][0] in rev and rev[s[0][0]] and rev[s[-1][0]]:
            out[f"{label}_margin_latest_fy"] = s[0][1] / rev[s[0][0]]
            out[f"{label}_margin_3y_ago"] = s[-1][1] / rev[s[-1][0]]

    margin_trend(GROSS_TAGS, "gross")
    margin_trend(OPINC_TAGS, "operating")
    pt, _, _ = ttm(facts, PRETAX_TAGS, E)
    nonop, _, _ = ttm(facts, NONOP_TAGS, E)
    out["ttm_pretax"] = pt
    out["nonop_share_of_pretax"] = safe_div(nonop, pt) if pt and pt > 0 else None
    gains = 0.0
    gain_tags = []
    for t in GAIN_TAGS:
        v, _, _ = ttm(facts, [t], E)
        if v:
            gains += v
            gain_tags.append(f"{t}={v:.0f}")
    out["ttm_gains_tagged"] = "; ".join(gain_tags) if gain_tags else ""
    out["gains_share_of_pretax"] = safe_div(gains, pt) if (pt and pt > 0 and gain_tags) else None
    dops, _, _ = ttm(facts, DISCOPS_TAGS, E)
    out["ttm_discontinued_ops"] = dops
    tax, _, _ = ttm(facts, TAX_TAGS, E)
    out["effective_tax_rate"] = safe_div(tax, pt) if pt and pt > 0 else None
    sh, _ = annual_merged(facts, DILUTED_SH_TAGS, unit="shares")
    sh = last_n_years(sh, 4, latest_end_max=E)
    out["diluted_shares_change_3y"] = (sh[0][1] / sh[-1][1] - 1) if sh and sh[-1][1] else None
    dps, _ = annual_merged(facts, DPS_TAGS, unit="USD/shares")
    dps = last_n_years(dps, 3, latest_end_max=E)
    out["dps_annual"] = "; ".join(f"{e}:{v:.4g}" for e, v in dps) if dps else None
    out["dividend_cut"] = (any(dps[i][1] < dps[i + 1][1] * 0.98 for i in range(len(dps) - 1))) if dps else None
    ni_series, _ = annual_merged(facts, NI_TAGS)
    out["ni_last_fy"] = ni_series[0][1] if ni_series else None
    return out


# ---------------------------------------------------------------------------
# Universe
# ---------------------------------------------------------------------------
NONCOMMON_RE = re.compile(r"-(P[A-Z]*|W[S]?|U|R|RT|WT)$")


def is_noncommon_ticker(t, exch):
    if NONCOMMON_RE.search(t):
        return True
    if exch == "Nasdaq" and len(t) == 5 and t[-1] in "WRUPOMLNZ":
        return True
    return False


def sic_exclusion(sic):
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return None
    for label, ranges in EXCLUDE_SIC_RANGES.items():
        if any(lo <= s <= hi for lo, hi in ranges):
            return label
    return None


NAME_EXCL = [(re.compile(r"\b(BANCORP|BANCSHARES|BANKSHARES|BANCORPORATION)\b", re.I), "bank/thrift"),
             (re.compile(r"\bREIT\b|REAL ESTATE INVESTMENT TRUST", re.I), "REIT"),
             (re.compile(r"\bACQUISITION CORP", re.I), "SPAC/blank check")]


def filer_profile(subs):
    rec = subs.get("filings", {}).get("recent", {})
    forms, dates, files = rec.get("form", []), rec.get("filingDate", []), rec.get("fileNumber", [])
    annual = [(d, f) for f, d in zip(forms, dates) if f in ("10-K", "20-F", "40-F", "10-KT")]
    last_annual = max(annual)[1] if annual else None
    is_bdc = any(str(x).startswith("814-") for x in files)
    return last_annual, is_bdc


def filing_url(cik, accn, subs):
    rec = subs.get("filings", {}).get("recent", {}) if subs else {}
    nodash = accn.replace("-", "")
    try:
        i = rec["accessionNumber"].index(accn)
        return f"https://www.sec.gov/Archives/edgar/data/{cik}/{nodash}/{rec['primaryDocument'][i]}"
    except (KeyError, ValueError):
        return f"https://www.sec.gov/Archives/edgar/data/{cik}/{nodash}/"


# ---------------------------------------------------------------------------
# Prices (Yahoo Finance via yfinance)
# ---------------------------------------------------------------------------
def last_completed_close(hist):
    """Drop today's bar if the US session hasn't closed yet (before 16:15 New York time)."""
    if hist is None or hist.empty:
        return None, None
    hist = hist.dropna()
    if hist.empty:
        return None, None
    try:
        from zoneinfo import ZoneInfo
        now_ny = dt.datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        now_ny = dt.datetime.utcnow() - dt.timedelta(hours=5)
    last_date = hist.index[-1].date()
    if last_date == now_ny.date() and (now_ny.hour, now_ny.minute) < (16, 15) and len(hist) > 1:
        hist = hist.iloc[:-1]
    return float(hist.iloc[-1]), hist.index[-1].date().isoformat()


def fetch_prices(tickers):
    import yfinance as yf
    out = {}
    for i in range(0, len(tickers), 100):
        chunk = tickers[i:i + 100]
        for attempt in range(3):
            try:
                df = yf.download(chunk, period="10d", interval="1d", auto_adjust=False,
                                 progress=False, threads=True, group_by="ticker")
                break
            except Exception:
                time.sleep(5)
        else:
            continue
        for t in chunk:
            try:
                col = df[t]["Close"] if len(chunk) > 1 else df["Close"]
                if isinstance(col, pd.DataFrame):
                    col = col.iloc[:, 0]
                p, d = last_completed_close(col)
                if p:
                    out[t] = (p, d)
            except Exception:
                pass
        time.sleep(1)
    missing = [t for t in tickers if t not in out]
    for t in missing:  # one retry, individually
        try:
            p, d = last_completed_close(yf.Ticker(t).history(period="10d")["Close"])
            if p:
                out[t] = (p, d)
        except Exception:
            pass
    return out


def fetch_yahoo_mcap(tickers):
    import warnings
    import yfinance as yf
    warnings.filterwarnings("ignore")

    def one(t):
        for _ in range(2):
            try:
                fi = yf.Ticker(t).fast_info
                return t, (fi["marketCap"], fi["shares"])
            except Exception:
                try:
                    info = yf.Ticker(t).info
                    if info.get("marketCap"):
                        return t, (info.get("marketCap"), info.get("sharesOutstanding"))
                except Exception:
                    pass
                time.sleep(2)
        return t, (None, None)

    with ThreadPoolExecutor(4) as ex:
        return dict(ex.map(one, tickers))


# ---------------------------------------------------------------------------
# Main screen
# ---------------------------------------------------------------------------
def fmt(x):
    return "N/A" if x is None or (isinstance(x, float) and math.isnan(x)) else x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["bulk", "api"], default="bulk")
    ap.add_argument("--limit", type=int, default=0, help="screen only first N companies (testing)")
    ap.add_argument("--out", default=os.path.join(HERE, "output"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    run_ts = dt.datetime.now().isoformat(timespec="seconds")
    log = {"run_timestamp": run_ts, "thresholds": {k: v for k, v in globals().items()
                                                   if k.isupper() and isinstance(v, (int, float))}}

    # 1) Universe ----------------------------------------------------------
    tick = sec_get(TICKERS_URL).json()
    rows = [dict(zip(tick["fields"], r)) for r in tick["data"]]
    rows = [r for r in rows if r["exchange"] in ("NYSE", "Nasdaq")]
    log["nyse_nasdaq_listings"] = len(rows)
    by_cik = {}
    for r in rows:  # SEC lists a company's primary ticker first
        if is_noncommon_ticker(r["ticker"], r["exchange"]):
            continue
        by_cik.setdefault(r["cik"], r)
    log["unique_companies_nyse_nasdaq"] = len({r["cik"] for r in rows})
    log["companies_with_common_ticker"] = len(by_cik)
    companies = list(by_cik.values())
    if args.limit:
        companies = companies[:args.limit]

    sec = SecSource(args.mode)
    log["sec_facts_asof"] = sec.facts_asof
    excl_counts, universe = {}, []
    for c in companies:
        subs = sec.submissions(c["cik"])
        if not subs:
            excl_counts["no SEC submissions"] = excl_counts.get("no SEC submissions", 0) + 1
            continue
        last_annual, is_bdc = filer_profile(subs)
        reason = None
        if last_annual in ("20-F", "40-F"):
            reason = "foreign private issuer / ADR (20-F/40-F filer)"
        elif is_bdc:
            reason = "BDC / closed-end fund"
        else:
            reason = sic_exclusion(subs.get("sic"))
            if not reason:
                for rx, lab in NAME_EXCL:
                    if rx.search(c["name"]):
                        reason = lab
                        break
        if reason:
            excl_counts[reason] = excl_counts.get(reason, 0) + 1
            continue
        c["sic"], c["sic_desc"] = subs.get("sic"), subs.get("sicDescription")
        c["_subs"] = subs
        universe.append(c)
    log["exclusions"] = excl_counts
    print(f"Universe after exclusions: {len(universe)}")

    # 2) Fundamentals --------------------------------------------------------
    results = []
    for i, c in enumerate(universe):
        facts = sec.facts(c["cik"])
        if not facts or "us-gaap" not in facts.get("facts", {}):
            excl_counts["no US-GAAP XBRL facts"] = excl_counts.get("no US-GAAP XBRL facts", 0) + 1
            continue
        try:
            f = analyze_fundamentals(facts)
        except Exception as e:  # never silently invent: record as N/A
            f = {"na": [f"parse error: {e}"], "flags": []}
        f.update(ticker=c["ticker"], name=c["name"], cik=c["cik"], exchange=c["exchange"],
                 sic=c["sic"], sic_desc=c["sic_desc"])
        f["companyfacts_url"] = API_FACTS_URL.format(cik=c["cik"])
        f["filing_url"] = filing_url(c["cik"], f["latest_accn"], c["_subs"]) if f.get("latest_accn") else None
        f["sec_data_asof"] = sec.facts_asof
        results.append(f)
        if (i + 1) % 500 == 0:
            print(f"  fundamentals: {i + 1}/{len(universe)}")
    log["companies_screened_with_xbrl"] = len(results)

    # 3) Price-independent filters --------------------------------------------
    def nonprice_checks(f):
        return {
            "de": (f.get("debt_to_equity"), lambda v: v < DE_MAX),
            "current_ratio": (f.get("current_ratio"), lambda v: v > CURRENT_RATIO_MIN),
            "roe": (f.get("roe"), lambda v: v > ROE_MIN),
            "ni_5y_positive": (f.get("ni_all_positive"), lambda v: v is True),
            "revenue_not_declining": (f.get("revenue_not_declining"), lambda v: v is True),
        }

    need_price = []
    for f in results:
        fails, nas = [], []
        for k, (v, test) in nonprice_checks(f).items():
            if v is None:
                nas.append(k)
            elif not test(v):
                fails.append(k)
        f["_fails"], f["_nas"] = fails, nas
        if not fails:
            need_price.append(f)
    log["passed_price_independent_filters_or_NA"] = len(need_price)
    print(f"Need prices for {len(need_price)} companies")

    # 4) Prices, Yahoo market-cap cross-check & valuation ----------------------
    prices = fetch_prices([f["ticker"] for f in need_price])
    ymc = fetch_yahoo_mcap([f["ticker"] for f in need_price])
    log["prices_found"] = len(prices)

    def valuation(f, mcap):
        """Valuation metrics + pass/fail for a given market cap."""
        m = {"market_cap": mcap}
        debt, cash = f.get("total_debt"), f.get("cash")
        m["ev"] = mcap + debt - cash - (f.get("short_term_investments") or 0) \
            if None not in (mcap, debt, cash) else None
        m["pe"] = safe_div(mcap, f.get("ttm_net_income"))
        m["pb"] = safe_div(mcap, f.get("equity"))
        ebitda = f.get("ttm_ebitda")
        m["ev_ebitda"] = safe_div(m["ev"], ebitda)
        m["fcf_yield"] = safe_div(f.get("ttm_fcf"), mcap)
        checks = {
            "market_cap": (mcap, lambda v: v > MIN_MARKET_CAP),
            "pe": (m["pe"], lambda v: PE_MIN < v <= PE_MAX),
            "pb": (m["pb"], lambda v: 0 < v < PB_MAX),
            "ev_ebitda": (m["ev_ebitda"], lambda v: ebitda > 0 and 0 < v < EV_EBITDA_MAX),
            "fcf_yield": (m["fcf_yield"], lambda v: v > FCF_YIELD_MIN),
        }
        fails, nas = [], []
        for k, (v, test) in checks.items():
            if v is None:
                nas.append(k)
            elif not test(v):
                fails.append(k)
        return m, fails, nas

    for f in need_price:
        p = prices.get(f["ticker"])
        f["price"], f["price_date"] = (p if p else (None, None))
        f["price_source"] = f"https://finance.yahoo.com/quote/{f['ticker']}"
        y_mcap, y_sh = ymc.get(f["ticker"], (None, None))
        f["yahoo_market_cap"], f["yahoo_shares"] = y_mcap, y_sh
        sh = f.get("shares_outstanding")
        if not sh and y_sh:  # SEC share count N/A (often dual-class) -> use Yahoo's reported count
            sh = f["shares_outstanding"] = y_sh
            f["shares_source"] = "Yahoo Finance sharesOutstanding (SEC dei N/A)"
            f["flags"].append("share count from Yahoo (SEC N/A)")
        mcap = f["price"] * sh if (f["price"] and sh) else None
        m, fails, nas = valuation(f, mcap)
        if mcap and y_mcap:
            gap = mcap / y_mcap - 1
            f["mcap_gap_vs_yahoo"] = gap
            if abs(gap) > MCAP_MISMATCH_FLAG:
                # Conflicting share counts: must pass under BOTH market caps, else unverifiable.
                f["flags"].append(f"SEC-shares market cap differs from Yahoo by {gap:+.0%} (share classes?)")
                _, fails_y, nas_y = valuation(f, y_mcap)
                if bool(fails) != bool(fails_y):
                    nas.append("market_cap_conflict")
                    fails = [x for x in fails if x in fails_y]
        elif mcap:
            f["flags"].append("Yahoo market cap N/A for cross-check")
        f.update(m)
        f["_fails"] += fails
        f["_nas"] += nas

    passers = [f for f in need_price if not f["_fails"] and not f["_nas"]]
    unverifiable = [f for f in need_price if not f["_fails"] and f["_nas"]]

    # rank: average of FCF-yield rank (desc) and EV/EBITDA rank (asc)
    if passers:
        df = pd.DataFrame(passers)
        df["rank_fcf_yield"] = df["fcf_yield"].rank(ascending=False, method="min")
        df["rank_ev_ebitda"] = df["ev_ebitda"].rank(ascending=True, method="min")
        df["composite_rank_score"] = (df["rank_fcf_yield"] + df["rank_ev_ebitda"]) / 2
        df = df.sort_values(["composite_rank_score", "fcf_yield"], ascending=[True, False])
        df["rank"] = range(1, len(df) + 1)
    else:
        df = pd.DataFrame()

    # fail-reason tally (whole screened universe)
    tally = {}
    for f in results:
        for k in f.get("_fails", []):
            tally[k] = tally.get(k, 0) + 1
    log["fail_counts_by_filter"] = tally
    log["passers"] = len(passers)
    log["unverifiable_NA"] = len(unverifiable)

    cols = ["rank", "ticker", "name", "exchange", "sic", "sic_desc", "price", "price_date", "shares_outstanding",
            "shares_source", "yahoo_shares", "market_cap", "yahoo_market_cap", "mcap_gap_vs_yahoo", "pe", "pb", "ev",
            "ev_ebitda", "fcf_yield", "debt_to_equity", "current_ratio", "roe", "roe_basis",
            "ttm_net_income", "ttm_revenue", "ttm_ebitda", "ebitda_method", "ttm_cfo", "ttm_capex", "ttm_fcf",
            "equity", "total_debt", "debt_method", "cash", "short_term_investments", "ni_annual",
            "revenue_annual", "revenue_cagr", "revenue_tag", "gross_margin_latest_fy", "gross_margin_3y_ago",
            "operating_margin_latest_fy", "operating_margin_3y_ago", "nonop_share_of_pretax",
            "gains_share_of_pretax", "ttm_gains_tagged", "ttm_discontinued_ops", "effective_tax_rate",
            "diluted_shares_change_3y", "dps_annual", "dividend_cut", "period_end", "latest_form",
            "latest_filed", "filing_url", "companyfacts_url", "price_source", "sec_data_asof", "flags",
            "rank_fcf_yield", "rank_ev_ebitda", "composite_rank_score"]
    if not df.empty:
        df["flags"] = df["flags"].apply(lambda x: " | ".join(x))
        out = df[[c for c in cols if c in df.columns]].copy()
        out = out.astype(object).where(out.notna(), "N/A")
        out.to_csv(os.path.join(args.out, "passing_stocks.csv"), index=False)
    else:
        pd.DataFrame(columns=cols).to_csv(os.path.join(args.out, "passing_stocks.csv"), index=False)
    if unverifiable:
        u = pd.DataFrame(unverifiable)
        u["na_fields"] = u["_nas"].apply(lambda x: ", ".join(x))
        u["na_detail"] = u["na"].apply(lambda x: "; ".join(x) if isinstance(x, list) else "")
        u["flags"] = u["flags"].apply(lambda x: " | ".join(x))
        u = u[["ticker", "name", "na_fields", "na_detail"] + [c for c in cols if c in u.columns and c not in ("rank", "ticker", "name")]]
        u.astype(object).where(u.notna(), "N/A").to_csv(os.path.join(args.out, "unverifiable.csv"), index=False)
    else:
        u_cols = ["ticker", "name", "na_fields", "na_detail"] + [c for c in cols if c not in ("rank", "ticker", "name")]
        pd.DataFrame(columns=u_cols).to_csv(os.path.join(args.out, "unverifiable.csv"), index=False)
    with open(os.path.join(args.out, "screen_log.json"), "w") as fh:
        json.dump(log, fh, indent=2, default=str)
    print(json.dumps(log, indent=2, default=str))
    print(f"\nPassers: {len(passers)}  |  Unverifiable (N/A): {len(unverifiable)}  |  Output: {args.out}")


if __name__ == "__main__":
    main()
