# SolPulse

> **Show what the numbers mean, not just the numbers: mathematical "Why Did It Move?" forensics & shareable Solana data stories.**

- **Live Deployment:** https://solpulse-rg3e.onrender.com
- **Source Code:** https://github.com/amazing200guy1-a11y/solpulse
- **Hackathon Track:** `Analytics, Data & Media` (Long Tail Solana Hackathon — CoinGecko API + Superteam)

### 10-Second Judge Summary
- **The Problem:** When a Solana token jumps `+40%`, readers can't tell whether it had a real catalyst, just rode SOL's coattails, or spiked on thin liquidity.
- **The Solution:** **SolPulse** pulls 24h hourly pool OHLCV, SOL benchmarks, and sector categories from the **CoinGecko Analyst API**, runs a compiled **C++17 (`g++ -O3`) forensic attribution engine** (`OLS Beta`, `Alpha`, `Return/Volume Z-Scores`, `Amihud Illiquidity`), and turns the math into a **live candlestick story + 1-click X thread**.
- **C++17 Attribution Formulas (`cpp_forensics/move_math.cpp`):**
  $$\beta = \frac{\text{Cov}(r_i, r_{\text{SOL}})}{\text{Var}(r_{\text{SOL}})}, \quad \alpha = R_i - \beta R_{\text{SOL}}, \quad Z_r = \frac{r_t - \bar{r}}{\sigma_r}, \quad \text{ILLIQ} = \frac{1}{N}\sum \frac{|r_t|}{\text{Vol}_t}$$

## Try It in Two Minutes

| Step | What to do | What you should see |
| :--- | :--- | :--- |
| **1** | Open https://solpulse-rg3e.onrender.com *(allow ~25s cold start on free tier)* | **24h Candlestick Storyboard**, live `OLS Beta`, `Alpha`, `Z-Score`, and `Amihud Illiquidity` |
| **2** | Switch to **Solana Sector Rotation** | Live category leaders ranked cleanly from CoinGecko Categories |
| **3** | Open **Forensic Math Lab** | Compiled `g++ -O3` benchmark computing statistical attribution across **5,000 tokens** |

## What Is Verified vs. Current Boundary

| What is live and verified | Where the boundary is |
| :--- | :--- |
| Live CoinGecko 24h pool OHLCV, SOL benchmark curve, and `/coins/categories` data | Forensic verdict & X-thread summaries are generated **deterministically** in C++/Python from real OHLCV stats — no fabricated social claims |
| Compiled **C++17 (`g++ -O3`)** OLS Beta / Z-Score / Amihud kernel | SolPulse does **not** auto-post to X via bots; one-click opens the pre-filled thread for the user to review & post |
| Local verification suite: `python -m pytest` (**3 passed**) & live `/api/health` (**200 OK**) | Render free tier sleeps when idle (~20–30s first wake) |

---

## System Architecture

```mermaid
flowchart LR
    A["CoinGecko Analyst API\n(Trending Pools + 24h OHLCV + SOL)"] --> B["C++17 Forensic Math Kernel\n(g++ -O3 OLS Beta, Z-Score, Amihud)"]
    B --> C["Story & X-Thread Engine\n(Plain-English Attribution Brief)"]
    D["CoinGecko Categories API"] --> E["Solana Sector Rotation Tracker"]
```

---

## How Coingecko API is used

- `GET /onchain/networks/solana/trending_pools` — discovers active movers on Solana.
- `GET /onchain/networks/solana/pools/{pool_address}/ohlcv/hour` & `/pools/{pool_address}` — pulls 24h hourly candles, reserves, and 24h buy/sell transaction counts.
- `GET /coins/solana/market_chart` — provides SOL's 24h return curve for Beta vs. Alpha decomposition.
- `GET /coins/categories` — powers the **Solana Sector Rotation** tab.

## How Solana is used

- Performs real-time forensic return attribution across live Solana DEX pools (`Raydium`, `Orca`, `Meteora`, `Pump.fun`), decomposing token moves against SOL itself.

---

## Screenshots

### 1. Mathematical "Why Did It Move?" Storyboard & 24h OHLCV Chart
![SolPulse Forensic Storyboard](assets/tab1-forensics.png)

### 2. Solana Narrative & Sector Rotation Tracker
![SolPulse Solana Sector Rotation](assets/tab2-sectors.png)

### 3. C++17 Forensic Math Lab (5,000-Token Benchmark — 520x Faster)
![SolPulse C++17 Forensic Lab](assets/tab3-lab.png)

---

## Setup (`.env.example`)

```bash
cp .env.example .env   # add COINGECKO_API_KEY
pip install -r requirements.txt
pytest -v
uvicorn backend.main:app --reload
```

> *Built originally during the Long Tail Solana Hackathon (`Analytics, Data & Media` track). Data powered by CoinGecko API.*
