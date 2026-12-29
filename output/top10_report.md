# Daily Agentic US Value Screen — Top 10 Report

**Last Updated (UTC):** `2026-12-29T21:07:35Z`  
**Qualitative Agent:** `gemini` (`gemini-3.5-flash-lite`) | **Quantitative Engine:** `screen.py`  
*Research only — not investment advice. No financial figures are estimated or imputed.*

## 1. Market & Coverage Summary

**Out of 3493 screened US companies, 22 passed all filters with mixed value-trap risk profiles.**

From a total of 3,493 US-GAAP companies screened, exactly 22 passed all 10 value filters, with the top 10 analyzed yielding 3 low-risk, 6 medium-risk, and 1 high-risk value candidates. Passing stocks generally feature low single-digit P/E multiples and robust free cash flow yields, though cyclical earnings compression and structural headwinds present notable value-trap hazards across several sectors.

- **Actual Coverage Screened:** **3,493** US-GAAP XBRL companies (from 7,529 NYSE/Nasdaq listings / 5,990 unique issuers; SEC data as of `2026-12-29`).
- **Passing All Filters:** **22** stocks (**10** analyzed in depth below; **108** excluded due to `N/A` fields).
- **Value-Trap Risk Breakdown (Top 10):** `Low: 3` | `Medium: 6` | `High: 1`

### Key Screening Themes
- Single-digit P/E ratios and high free cash flow yields dominate the passing candidate pool
- Cyclical industries like energy and refining show multi-year margin compression and peak earnings behavior
- Regulatory sensitivity, platform shifts, and one-off items create widespread medium-to-high value-trap risks

## 2. Top-10 Passing Candidates Overview

| Rank | Ticker | Company | Price | Mkt Cap | P/E | P/B | EV/EBITDA | FCF Yield | D/E | Curr. Ratio | ROE | Trap Risk |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **DINO** | HF Sinclair Corp | $88.66 | $15.19B | 4.31x | 1.30x | 2.59x | 21.5% | 0.24 | 2.27x | 33.4% | **Medium** |
| 2 | **PRDO** | PERDOCEO EDUCATION Corp | $27.85 | $1.73B | 9.50x | 1.65x | 3.76x | 14.8% | 0.00 | 4.54x | 17.8% | **Medium** |
| 3 | **YELP** | YELP INC | $17.96 | $978.7M | 8.04x | 1.46x | 4.00x | 26.9% | 0.11 | 1.76x | 17.3% | **Medium** |
| 4 | **LULU** | lululemon athletica inc. | $99.08 | $10.19B | 7.82x | 2.16x | 3.81x | 12.8% | 0.00 | 2.09x | 28.3% | **High** |
| 5 | **EOG** | EOG RESOURCES INC | $148.39 | $76.94B | 9.40x | 2.32x | 5.06x | 17.6% | 0.24 | 1.90x | 25.8% | **Medium** |
| 6 | **CF** | CF Industries Holdings, Inc. | $111.56 | $16.32B | 7.48x | 2.85x | 3.97x | 12.8% | 0.56 | 2.98x | 41.2% | **Medium** |
| 7 | **LRN** | Stride, Inc. | $81.09 | $3.41B | 10.20x | 2.04x | 5.08x | 14.8% | 0.25 | 2.56x | 20.9% | **Low** |
| 8 | **AEO** | AMERICAN EAGLE OUTFITTERS INC | $19.38 | $3.25B | 10.13x | 1.80x | 4.97x | 8.9% | 0.04 | 1.60x | 18.7% | **Low** |
| 9 | **GNTX** | GENTEX CORP | $20.10 | $4.13B | 10.40x | 1.66x | 6.61x | 10.9% | 0.00 | 2.92x | 15.9% | **Low** |
| 10 | **EZPW** | EZCORP INC | $22.43 | $1.38B | 8.29x | 1.15x | 5.76x | 10.2% | 0.44 | 4.54x | 15.0% | **Medium** |

## 3. Qualitative Deep Dives & Value-Trap Checks

### #1. HF Sinclair Corp (`DINO`) — NYSE
- **Industry (SIC):** 4610 — Pipe Lines (No Natural Gas)
- **Value-Trap Risk:** **Medium** — The company trades at single-digit valuation multiples (P/E of 4.31, EV/EBITDA of 2.59) because its earnings and operating margins have experienced significant multi-year compression, reflecting typical cyclical peak behavior in the independent refining industry.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $88.66 | Mkt Cap $15.19B | EV $14.63B | P/E 4.31x | P/B 1.30x | EV/EBITDA 2.59x | FCF Yield 21.5% | D/E 0.24 | Current Ratio 2.27x | ROE 33.4% | 5Y Rev CAGR 9.9%
- **Core Thesis:** HF Sinclair Corp operates petroleum refineries and related pipelines, screening extremely cheap on low trailing price-to-earnings and high free cash flow yields due to cyclical peak refining margins. The business demonstrates solid balance sheet metrics and cash generation, but remains vulnerable to the highly cyclical nature of the independent refining sector.
- **Bull Case:**
  - Strong free cash flow yield of 0.2153 backed by robust TTM FCF of $3,271,000,000.
  - Conservative capital structure with a low debt-to-equity ratio of 0.2367 and significant cash and short-term investments of $3,333,000,000.
  - Active share repurchase programs and consistent dividend payouts, evidenced by a 3-year diluted shares reduction of 0.0795.
- **Bear Case:**
  - Multi-year operating margin compression, with operating margins falling from 0.1061 three years ago to 0.0345 in the latest fiscal year.
  - Cyclical peak earnings vulnerability driven by volatile crack spreads, tight product markets, and shifting crude discounts.
  - Regulatory exposure related to EPA small refinery exemption (SRE) petitions and ongoing litigation regarding renewable fuel standards.
- **Watch Items:** `Refining crack spreads` · `EPA SRE litigation` · `Operating margin trends` · `Free cash flow conversion`
- **Sources:** [SEC 10-Q (2026-10-28)](https://www.sec.gov/Archives/edgar/data/1915657/000191565726000074/dino-20260930.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0001915657.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/DINO) | [StockAnalysis](https://stockanalysis.com/stocks/dino/)

### #2. PERDOCEO EDUCATION Corp (`PRDO`) — Nasdaq
- **Industry (SIC):** 8200 — Services-Educational Services
- **Value-Trap Risk:** **Medium** — While Perdoceo features pristine financial metrics such as zero debt, high cash balances, and a 3.76 EV/EBITDA, the for-profit education sector permanently carries medium value-trap risk owing to heightened regulatory sensitivity and political headline risk that can compress valuation multiples indefinitely.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $27.85 | Mkt Cap $1.73B | EV $949.6M | P/E 9.50x | P/B 1.65x | EV/EBITDA 3.76x | FCF Yield 14.8% | D/E 0.00 | Current Ratio 4.54x | ROE 17.8% | 5Y Rev CAGR 5.1%
- **Core Thesis:** Perdoceo Education Corp operates post-secondary educational institutions, offering online and campus-based academic programs through universities such as Colorado Technical University and American InterContinental University. The company exhibits strong operational profitability and a fortress balance sheet with zero debt and substantial cash, yet trades at a low valuation due to sector-wide regulatory overhangs associated with for-profit higher education.
- **Bull Case:**
  - Primes a fortress balance sheet with $776,552,000 in cash and short-term investments and zero total debt.
  - Generates robust free cash flow, yielding 14.84% on a trailing basis with minimal capital expenditure requirements.
  - Supports shareholder returns through active capital allocation, including a $100.0 million stock repurchase program authorized in January 2026 and growing annual dividends.
- **Bear Case:**
  - Faces ongoing structural and regulatory risks inherent to the for-profit education sector, including Department of Education oversight and compliance burdens.
  - Subject to cyclical enrollment trends and heightened competition from traditional non-profit universities offering expanded online curricula.
  - Vulnerable to potential negative headline risks or regulatory changes impacting student loan access and institutional eligibility.
- **Watch Items:** `Regulatory and Department of Education policies` · `Student enrollment trends and growth` · `Share repurchase execution pace`
- **Sources:** [SEC 10-Q (2026-11-05)](https://www.sec.gov/Archives/edgar/data/1046568/000119312526449730/prdo-20260930.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0001046568.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/PRDO) | [StockAnalysis](https://stockanalysis.com/stocks/prdo/)

### #3. YELP INC (`YELP`) — NYSE
- **Industry (SIC):** 7200 — Services-Personal Services
- **Value-Trap Risk:** **Medium** — While current profitability and free cash flow yield are highly attractive, structural headwinds from AI search engines and competitive platform shifts present long-term risks to traffic acquisition.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $17.96 | Mkt Cap $978.7M | EV $933.9M | P/E 8.04x | P/B 1.46x | EV/EBITDA 4.00x | FCF Yield 26.9% | D/E 0.11 | Current Ratio 1.76x | ROE 17.3% | 5Y Rev CAGR 9.2%
- **Core Thesis:** Yelp Inc. operates a prominent local advertising and review platform that screens exceptionally cheap due to strong free cash flow generation and low valuation multiples. The business benefits from consistent revenue growth and margin expansion, supported by active share buybacks that have reduced diluted shares over a multi-year period.
- **Bull Case:**
  - High free cash flow yield of 26.88% with robust TTM free cash flow of $263,034,000.
  - Conservative balance sheet featuring low debt-to-equity of 0.1116 and a current ratio of 1.76.
  - Disciplined capital allocation demonstrated by a 11.32% reduction in diluted shares over the last three years.
- **Bear Case:**
  - Structural threat from AI search integration and dominant search engines potentially diverting local search traffic.
  - Ongoing antitrust litigation against Google LLC involves high uncertainty with a trial not scheduled until September 2028.
  - Cyclical advertising spend sensitivity and competitive pressures within the local services market.
- **Watch Items:** `AI search traffic impact` · `Google antitrust lawsuit progress` · `Operating margin sustainability` · `Free cash flow conversion`
- **Sources:** [SEC 10-Q (2026-11-06)](https://www.sec.gov/Archives/edgar/data/1345016/000134501626000075/yelp-20260930.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0001345016.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/YELP) | [StockAnalysis](https://stockanalysis.com/stocks/yelp/)

### #4. lululemon athletica inc. (`LULU`) — Nasdaq
- **Industry (SIC):** 2300 — Apparel & Other Finishd Prods of  Fabrics & Similar Matl
- **Value-Trap Risk:** **High** — Although the quantitative screen highlights a very low P/E and high FCF yield, earnings are temporarily flattered by substantial one-off tariff refunds, and the core business is facing severe structural competition and brand fatigue that could permanently impair earnings power.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-11-01`):** Price $99.08 | Mkt Cap $10.19B | EV $9.03B | P/E 7.82x | P/B 2.16x | EV/EBITDA 3.81x | FCF Yield 12.8% | D/E 0.00 | Current Ratio 2.09x | ROE 28.3% | 5Y Rev CAGR 15.4%
- **Core Thesis:** Lululemon Athletica Inc. designs, distributes, and retails athletic apparel and accessories under the lululemon brand, boasting high historical profitability and strong free cash flow generation. Despite robust quantitative value metrics like a P/E of 7.82 and FCF yield of 12.82%, the stock screens cheap due to intense competitive pressures, severe recent stock price erosion, and holiday performance concerns.
- **Bull Case:**
  - Strong balance sheet featuring zero total debt and $1,159,872,000 in cash and short-term investments.
  - Compelling valuation multiples including an enterprise value to EBITDA of 3.81 and a trailing P/E of 7.82.
  - Robust historical cash conversion with TTM free cash flow of $1,305,413,000.
- **Bear Case:**
  - Intensifying competition from private peers like Alo opening nearby stores, contributing to a reported 'terrible holiday' season.
  - Potential overstatement of recent profitability driven by one-off items, such as $85.5 million and $219.9 million in IEEPA tariff refunds recognized in 2026.
  - Secular headwinds and analyst warnings suggesting it could take until 2029 to restore profitability.
- **Watch Items:** `Holiday sales execution` · `Tariff refund sustainability` · `Competitive store expansion` · `Brand margin compression`
- **Sources:** [SEC 10-Q (2026-12-08)](https://www.sec.gov/Archives/edgar/data/1397187/000139718726000150/lulu-20261101.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0001397187.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/LULU) | [StockAnalysis](https://stockanalysis.com/stocks/lulu/)

### #5. EOG RESOURCES INC (`EOG`) — NYSE
- **Industry (SIC):** 1311 — Crude Petroleum & Natural Gas
- **Value-Trap Risk:** **Medium** — While EOG generates strong free cash flow and maintains low leverage, its multi-year declines in net income and variable dividend history reflect typical commodity cyclicality.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $148.39 | Mkt Cap $76.94B | EV $79.11B | P/E 9.40x | P/B 2.32x | EV/EBITDA 5.06x | FCF Yield 17.6% | D/E 0.24 | Current Ratio 1.90x | ROE 25.8% | 5Y Rev CAGR 5.0%
- **Core Thesis:** EOG Resources Inc. is a major independent crude oil and natural gas producer that screens cheap due to low valuation multiples, including a trailing P/E of 9.4 and EV/EBITDA of 5.06. The company boasts robust financial quality, highlighted by a strong balance sheet with a debt-to-equity ratio of 0.2393 and substantial free cash flow generation.
- **Bull Case:**
  - Low-cost operations driving strong profit margins and resilient cash generation.
  - Strong balance sheet supported by low debt levels and a current ratio of 1.9.
  - Attractive shareholder returns backed by high free cash flow yields of 17.59%.
- **Bear Case:**
  - Exposure to volatile commodity cycles and fluctuating crude oil and natural gas prices.
  - Historical multi-year net income compression from peak levels in 2022 and 2023.
  - Dividend cuts noted in historical data reflecting cyclical payout adjustments.
- **Watch Items:** `Commodity price volatility` · `Operating margin trends` · `Capital expenditure discipline`
- **Sources:** [SEC 10-Q (2026-11-05)](https://www.sec.gov/Archives/edgar/data/821189/000082118926000227/eog-20260930.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0000821189.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/EOG) | [StockAnalysis](https://stockanalysis.com/stocks/eog/)

### #6. CF Industries Holdings, Inc. (`CF`) — NYSE
- **Industry (SIC):** 2870 — Agricultural Chemicals
- **Value-Trap Risk:** **Medium** — While current cash flow and valuation metrics are highly attractive, the company exhibits multi-year margin compression from historical peaks and faces a newly filed antitrust class-action lawsuit, introducing potential structural and legal overhangs.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $111.56 | Mkt Cap $16.32B | EV $16.72B | P/E 7.48x | P/B 2.85x | EV/EBITDA 3.97x | FCF Yield 12.8% | D/E 0.56 | Current Ratio 2.98x | ROE 41.2% | 5Y Rev CAGR 2.0%
- **Core Thesis:** CF Industries Holdings, Inc. is a leading manufacturer of agricultural fertilizers, particularly nitrogen-based products, trading cheaply due to its cyclical earnings profile. The company screens attractively with a TTM P/E of 7.48, EV/EBITDA of 3.97, and a robust FCF yield of 12.75% backed by strong cash generation.
- **Bull Case:**
  - Substantial free cash flow yield of 12.75% and strong TTM cash flow from operations of $3,083 million.
  - Significant share count reduction, evidenced by a 20.57% decrease in diluted shares over the past 3 years.
  - Strategic tailwinds from low domestic natural gas feedstock costs and geopolitical disruptions benefiting North American producers.
- **Bear Case:**
  - Multi-year gross and operating margin compression compared to peak levels 3 years ago.
  - Pending antitrust class action litigation alleging NPK fertilizer price-fixing conspiracies under the Sherman Act.
  - Cyclical vulnerability to volatile global nitrogen pricing and geopolitical shifts impacting input costs.
- **Watch Items:** `Antitrust litigation updates` · `Nitrogen pricing trends` · `Natural gas feedstock costs` · `Free cash flow conversion`
- **Sources:** [SEC 10-Q (2026-11-05)](https://www.sec.gov/Archives/edgar/data/1324404/000132440426000025/cf-20260930.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0001324404.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/CF) | [StockAnalysis](https://stockanalysis.com/stocks/cf/)

### #7. Stride, Inc. (`LRN`) — NYSE
- **Industry (SIC):** 8200 — Services-Educational Services
- **Value-Trap Risk:** **Low** — Earnings and cash flows are strongly backed by actual multi-year revenue growth and operational scaling rather than one-off gains or accounting anomalies.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $81.09 | Mkt Cap $3.41B | EV $3.04B | P/E 10.20x | P/B 2.04x | EV/EBITDA 5.08x | FCF Yield 14.8% | D/E 0.25 | Current Ratio 2.56x | ROE 20.9% | 5Y Rev CAGR 10.5%
- **Core Thesis:** Stride, Inc. provides innovative online and blended education solutions, predominantly for K-12 students through virtual public charter schools. The business has scaled rapidly with expanding operating margins and robust free cash flow, yet screens cheaply at a trailing P/E of 10.2 and EV/EBITDA of 5.08 due to historical skepticism surrounding virtual education quality and regulatory oversight.
- **Bull Case:**
  - Strong free cash flow generation with a TTM FCF of $504,522,000 yielding nearly 14.8% on market capitalization.
  - Consistent top-line growth backed by a 5-year revenue CAGR of 10.54% and improving operating margins from 9.01% three years ago to 17.9% in the latest fiscal year.
  - A clean balance sheet featuring $789,175,000 in cash and short-term investments against total debt of $418,431,000, alongside an active share repurchase authorization.
- **Bear Case:**
  - Headwinds from potential declining gross margins offset by SG&A efficiency.
  - Dilution risk evidenced by a 10.78% increase in diluted shares over the past three years.
  - Heavy reliance on public funding and state-level policy frameworks governing charter and online schools, exposing the business to regulatory and budgetary shifts.
- **Watch Items:** `Enrollment trends` · `State funding policy changes` · `Gross margin trajectory` · `Share repurchase execution`
- **Sources:** [SEC 10-Q (2026-10-21)](https://www.sec.gov/Archives/edgar/data/1157408/000110465926117480/lrn-20260930x10q.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0001157408.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/LRN) | [StockAnalysis](https://stockanalysis.com/stocks/lrn/)

### #8. AMERICAN EAGLE OUTFITTERS INC (`AEO`) — NYSE
- **Industry (SIC):** 5651 — Retail-Family Clothing Stores
- **Value-Trap Risk:** **Low** — The low value-trap risk is justified by clean financials, absence of material one-off gains inflating earnings, low leverage, and consistent share count reduction without dividend cuts.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-10-31`):** Price $19.38 | Mkt Cap $3.25B | EV $3.24B | P/E 10.13x | P/B 1.80x | EV/EBITDA 4.97x | FCF Yield 8.9% | D/E 0.04 | Current Ratio 1.60x | ROE 18.7% | 5Y Rev CAGR 2.6%
- **Core Thesis:** American Eagle Outfitters operates specialty family clothing stores focusing on denim and casual apparel, trading cheaply due to cyclical retail sentiment and valuation compression. The business generates consistent free cash flow backed by low leverage, an 8.92% FCF yield, and a solid current ratio of 1.6.
- **Bull Case:**
  - Strong free cash flow yield of 8.92% supported by $289,818,000 in TTM FCF.
  - Conservative balance sheet with minimal debt-to-equity of 0.0368 and total debt of only $66,500,000.
  - Shareholder-friendly capital return history, with diluted share count decreasing by 14.17% over a 3-year period.
- **Bear Case:**
  - Vulnerability to discretionary apparel spending trends and intense competition within the retail family clothing sector.
  - Historical net income volatility with multi-year fluctuations ranging from $125,136,000 to $329,380,000.
  - Secular shifts in apparel trends and promotional pressures that could compress operating margins.
- **Watch Items:** `Denim trend adoption rates` · `Quarterly gross margin trajectory` · `Inventory levels and promotional depth` · `Back-to-school and holiday sales`
- **Sources:** [SEC 10-Q (2026-12-04)](https://www.sec.gov/Archives/edgar/data/919012/000119312526488505/aeo-20261031.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0000919012.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/AEO) | [StockAnalysis](https://stockanalysis.com/stocks/aeo/)

### #9. GENTEX CORP (`GNTX`) — Nasdaq
- **Industry (SIC):** 3714 — Motor Vehicle Parts & Accessories
- **Value-Trap Risk:** **Low** — Gentex maintains a pristine debt-free balance sheet, consistent multi-year revenue growth, stable gross margins, and high organic cash generation without reliance on one-off accounting gains.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $20.10 | Mkt Cap $4.13B | EV $3.98B | P/E 10.40x | P/B 1.66x | EV/EBITDA 6.61x | FCF Yield 10.9% | D/E 0.00 | Current Ratio 2.92x | ROE 15.9% | 5Y Rev CAGR 10.0%
- **Core Thesis:** Gentex Corporation designs and manufactures auto-dimming rearview mirrors, electronics, and dimmable glass for the global automotive industry, featuring a pristine balance sheet and high cash conversion. The company screens cheap on a trailing P/E of 10.4x and a robust FCF yield of 10.89% despite ongoing multi-year revenue growth.
- **Bull Case:**
  - Zero long-term debt with substantial cash and short-term investments of $145.67 million supporting financial flexibility.
  - Strong free cash generation, with TTM free cash flow reaching $449.39 million and a high current ratio of 2.92.
  - Strategic expansion beyond traditional auto-mirrors into a larger $2 billion electronics opportunity including acquisitions like VOXX.
- **Bear Case:**
  - Cyclical exposure to global automotive production trends and supply chain dynamics, alongside tightening competitive or tariff environments.
  - Operating margin compression risk, moving slightly from 19.28% three years ago to 18.7% in the latest fiscal year.
  - Uncertainty around the timing and availability of future IEEPA tariff refunds and integration expenses related to recent acquisitions like VOXX.
- **Watch Items:** `Tariff refunds and IEEPA developments` · `VOXX acquisition integration expenses` · `Automotive production volume trends` · `Free cash flow conversion rates`
- **Sources:** [SEC 10-Q (2026-11-06)](https://www.sec.gov/Archives/edgar/data/355811/000035581126000065/gntx-20260930.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0000355811.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/GNTX) | [StockAnalysis](https://stockanalysis.com/stocks/gntx/)

### #10. EZCORP INC (`EZPW`) — Nasdaq
- **Industry (SIC):** 5900 — Retail-Miscellaneous Retail
- **Value-Trap Risk:** **Medium** — While fundamentals show solid multi-year earnings growth and low valuation multiples, the stock has experienced sharp historical runs followed by analyst skepticism regarding cyclical earnings sustainability and dual-class governance.
- **Valuation & Quality (Price as of `2026-12-28`, Period End `2026-09-30`):** Price $22.43 | Mkt Cap $1.38B | EV $1.60B | P/E 8.29x | P/B 1.15x | EV/EBITDA 5.76x | FCF Yield 10.2% | D/E 0.44 | Current Ratio 4.54x | ROE 15.0% | 5Y Rev CAGR 17.6%
- **Core Thesis:** EZCORP Inc provides pawn loans and buys/sells previously owned merchandise across the US and Latin America. The business screens cheap on low trailing P/E and EV/EBITDA multiples following strong multi-year revenue and operating margin expansion, driven by favorable pawn demand. However, historical volatility, dual-class governance, and cyclical risks keep investor skepticism high.
- **Bull Case:**
  - Solid free cash flow generation with an attractive TTM FCF yield of 10.23% based on $140,760,000 of TTM FCF.
  - Strong revenue growth profile with a 5-year revenue CAGR of 17.59% and TTM revenue reaching $1,694,710,000.
  - Robust operating margin expansion from 8.78% three years ago to 14.14% in the latest fiscal year.
- **Bear Case:**
  - Recent pullback in share price and negative analyst sentiment (Zacks Bear of the Day designations) highlight concerns over whether earnings have peaked.
  - Dual-class share structure featuring non-voting Class A Common Stock and tightly held Class B Voting Common Stock limits general shareholder governance influence.
  - Potential downside trigger if pawn loan demand normalizes or operating expenses outpace gross profit gains, compressing the improved margins.
- **Watch Items:** `Pawn loan balance trends` · `Operating margin sustainability` · `Class B voting control` · `Latin American segment performance`
- **Sources:** [SEC 10-K (2026-11-12)](https://www.sec.gov/Archives/edgar/data/876523/000087652326000076/ezpw-20260930.htm) | [SEC XBRL (2026-12-29)](https://data.sec.gov/api/xbrl/companyfacts/CIK0000876523.json) | [Yahoo Finance (2026-12-28)](https://finance.yahoo.com/quote/EZPW) | [StockAnalysis](https://stockanalysis.com/stocks/ezpw/)

## 4. Additional Passing Stocks (Ranks #11+)

| Rank | Ticker | Company | Mkt Cap | P/E | EV/EBITDA | FCF Yield | D/E | Latest SEC Filing |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 11 | **ENS** | EnerSys | $4.62B | 12.36x | 8.15x | 14.1% | 0.43 | [10-Q (2026-11-12)](https://www.sec.gov/Archives/edgar/data/1289308/000162828026073034/ens-20261004.htm) |
| 12 | **ZD** | ZIFF DAVIS, INC. | $1.60B | 2.58x | 3.94x | 6.8% | 0.41 | [10-Q (2026-11-06)](https://www.sec.gov/Archives/edgar/data/1084048/000108404826000052/zd-20260930.htm) |
| 13 | **AMPH** | Amphastar Pharmaceuticals, Inc. | $1.27B | 12.79x | 8.31x | 11.0% | 0.75 | [10-Q (2026-11-05)](https://www.sec.gov/Archives/edgar/data/1297184/000129718426000053/amph-20260930x10q.htm) |
| 14 | **APOG** | APOGEE ENTERPRISES, INC. | $904.4M | 13.48x | 7.78x | 10.5% | 0.64 | [10-Q (2026-10-06)](https://www.sec.gov/Archives/edgar/data/6845/000000684526000103/apog-20260829.htm) |
| 15 | **PHIN** | PHINIA INC. | $2.58B | 13.66x | 6.96x | 8.8% | 0.72 | [10-Q (2026-10-29)](https://www.sec.gov/Archives/edgar/data/1968915/000196891526000154/phin-20260930.htm) |
| 16 | **CTSH** | COGNIZANT TECHNOLOGY SOLUTIONS CORP | $27.30B | 10.61x | 6.80x | 8.7% | 0.11 | [10-Q (2026-10-29)](https://www.sec.gov/Archives/edgar/data/1058290/000105829026000041/ctsh-20260930.htm) |
| 17 | **TILE** | INTERFACE INC | $1.63B | 11.77x | 7.05x | 8.3% | 0.18 | [10-Q (2026-11-10)](https://www.sec.gov/Archives/edgar/data/715787/000071578726000029/tile-20261004.htm) |
| 18 | **INGR** | Ingredion Inc | $5.45B | 9.68x | 6.03x | 6.4% | 0.39 | [10-Q (2026-11-06)](https://www.sec.gov/Archives/edgar/data/1046257/000162828026071518/ingr-20260930.htm) |
| 19 | **CRUS** | CIRRUS LOGIC, INC. | $5.44B | 13.15x | 9.20x | 9.7% | 0.00 | [10-Q (2026-11-04)](https://www.sec.gov/Archives/edgar/data/772406/000077240626000054/crus-20260926.htm) |
| 20 | **COLM** | COLUMBIA SPORTSWEAR CO | $3.38B | 14.15x | 8.87x | 8.2% | 0.00 | [10-Q (2026-11-05)](https://www.sec.gov/Archives/edgar/data/1050797/000105079726000162/colm-20260930.htm) |
| 21 | **HAL** | HALLIBURTON CO | $25.78B | 12.88x | 7.74x | 6.2% | 0.64 | [10-Q (2026-10-23)](https://www.sec.gov/Archives/edgar/data/45012/000004501226000074/hal-20260930.htm) |
| 22 | **KFY** | KORN FERRY | $3.75B | 14.97x | 9.11x | 7.7% | 0.46 | [10-Q (2026-12-09)](https://www.sec.gov/Archives/edgar/data/56679/000005667926000045/kfy-20261031.htm) |
