<div align="center">

# PRIZM

### Feed it data. Watch AI scientists argue about what it means.

**A multi-agent data science engine that profiles your data, builds 3D visualizations, and deploys 7 AI agents to debate what the data actually means.**

[Quick Start](#quick-start) · [The 7 Agents](#the-7-agents) · [Visualization Types](#the-8-3d-visualization-types) · [How It Works](#how-it-works) · [Demo](#demo-datasets)

---

</div>

> **PRIZM doesn't answer the questions you ask. It figures out what questions are worth asking, answers them visually in 3D, then has specialized AI agents debate the meaning before producing a consensus insight report.**

<br>

## What Makes PRIZM Different

Every existing data tool waits for you to ask questions. PRIZM replaces that workflow:

| Traditional Analysis | PRIZM |
|---|---|
| You decide what to investigate | AI Cartographer maps what's interesting |
| You build charts manually | AI Architect designs 3D visualizations with purpose |
| You interpret results alone | 7 agents debate, validate, and challenge findings |
| You might miss Simpson's paradox | Automated detection of statistical traps |
| Static 2D charts | Interactive 3D scenes that encode genuine information |
| One perspective | Adversarial validation: optimist vs pessimist vs statistician |

### Under the Hood

```
                    ┌─────────────┐
                    │  Your Data  │
                    │ CSV/JSON/XL │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  PROFILER   │  Statistical profiling (pure Python)
                    │  13 analyses│  Distributions, correlations, outliers,
                    │  No LLM     │  Simpson's paradox, causal discovery...
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ CARTOGRAPHER│  Maps the data territory
                    │  (Haiku)    │  "What IS this data? What's interesting?"
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  ARCHITECT  │  Designs 3D visualizations
                    │  (Sonnet)   │  Picks chart types, axes, encodings
                    └──────┬──────┘
                           │
               ┌───────────┼───────────┐
               │                       │
        ┌──────▼──────┐         ┌──────▼──────┐
        │  OPTIMIST   │         │  PESSIMIST  │  Run in PARALLEL
        │  (Haiku)    │         │  (Haiku)    │  Bull case vs bear case
        └──────┬──────┘         └──────┬──────┘
               │                       │
               └───────────┬───────────┘
                           │
                    ┌──────▼──────┐
                    │ STATISTICIAN│  Validates EVERY claim
                    │  (Sonnet)   │  p-values, effect sizes, confounders
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   DEVIL'S   │  "What if everyone is wrong?"
                    │  ADVOCATE   │  Checks for cognitive biases
                    │  (Haiku)    │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ STORYTELLER │  Final McKinsey-style report
                    │  (Sonnet)   │  Situation → Complication → Resolution
                    └─────────────┘
```

## Quick Start

```bash
# Clone
git clone https://github.com/yourusername/prizm.git
cd prizm

# Backend
cd backend
pip install -r requirements.txt
cd ..

# Frontend
cd frontend
npm install
cd ..

# Set your API key (optional — demos work without it)
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Run
cd backend && python main.py &
cd frontend && npm run dev
```

Open `http://localhost:5173` — drop a CSV or click a demo dataset.

### Docker (One Command)

```bash
docker-compose up
```

## The 7 Agents

| Agent | Model | Role |
|-------|-------|------|
| 🗺 **Cartographer** | Haiku | Maps data territory. Detects domain, finds interesting patterns, decides what questions the data can answer |
| 📐 **Architect** | Sonnet | Designs 3D visualizations. Picks chart types and encodings that reveal specific insights |
| 📈 **Optimist** | Haiku | Builds the bull case. Finds growth signals, opportunities, and positive leading indicators |
| 📉 **Pessimist** | Haiku | Finds every red flag. Risks, anomalies, concerning trends, what could go wrong |
| 📊 **Statistician** | Sonnet | Validates both sides with mathematical rigor. Checks p-values, effect sizes, confounders |
| 😈 **Devil's Advocate** | Haiku | Challenges everything. Survivorship bias? Ecological fallacy? What if everyone is wrong? |
| 📖 **Storyteller** | Sonnet | Weaves validated findings into an executive-ready McKinsey-style insight report |

## The 8 3D Visualization Types

| Type | Use Case |
|------|----------|
| 🌀 **Temporal Helix** | Time series as 3D helix — reveals seasonality + trends simultaneously |
| ✨ **Correlation Constellation** | Variables as stars — correlated variables cluster together |
| 🏔 **Distribution Landscape** | 2D histogram as terrain — bimodal = mountain range, gaps = valleys |
| 🏝 **Segment Archipelago** | Clusters as islands — customer segments as physical geography |
| 🌆 **Anomaly Skyline** | Time series as city — outliers literally tower as skyscrapers |
| 🔮 **Scatter Volume** | True 3D scatter — relationships requiring 3+ variables |
| 🌊 **Flow River** | 3D Sankey — conversion funnels with animated particles |
| 🗺 **Surface Terrain** | Response surface — interaction effects between two predictors |

## How It Works

1. **Upload** any CSV, JSON, or Excel file (or pick a demo dataset)
2. **Profiling** runs 13 statistical analyses in pure Python — no AI needed yet
3. **Cartographer** reads the profile and maps what's interesting about the data
4. **Architect** designs 3D visualizations that reveal specific insights
5. **Optimist** and **Pessimist** run in parallel — bull case vs bear case
6. **Statistician** validates every claim with p-values, effect sizes, and confounder checks
7. **Devil's Advocate** challenges the consensus — cognitive biases, ecological fallacies, survivorship bias
8. **Storyteller** weaves it all into a McKinsey-style insight report

All agent outputs stream to the frontend via WebSocket in real time.

## Advanced Statistical Techniques

PRIZM's DataProfiler runs 13 analyses before any AI agent touches the data:

- **Semantic Type Detection** — Currency, percentage, ID, categorical, temporal, geographic
- **Missing Data Classification** — MCAR/MAR/MNAR mechanism detection
- **Distribution Analysis** — Normality tests, skewness, kurtosis
- **Full Correlation Matrix** — Pearson + Spearman + nonlinearity detection
- **Multi-method Outlier Detection** — IQR, Z-score, Isolation Forest
- **Temporal Pattern Detection** — Frequency, gaps, trend analysis
- **Cardinality Analysis** — High-cardinality flags, value distributions
- **Feature Importance** — Random Forest importance for every numeric target
- **Simpson's Paradox Detection** — Automated check for trend reversals in subgroups
- **Distribution Shift Detection** — KS-test regime change identification
- **Causal Discovery** — Partial correlation-based causal graph candidates
- **Mutual Information** — Non-linear relationship detection (high MI + low Pearson)
- **Power Analysis** — Is the dataset large enough to trust findings?

## Demo Datasets

Try PRIZM instantly without an API key — demos include precomputed agent outputs:

| Dataset | Rows | Highlight |
|---------|------|-----------|
| 🚢 Titanic Survival | 200+ | Simpson's paradox: class + gender interaction |
| 🏀 NBA Player Stats | 150 | Segment Archipelago with player archetypes |
| 📈 S&P 500 Returns | 120 | Distribution shift detection (COVID regime change) |
| 🛒 E-commerce Funnel | 500 | Flow River with conversion dropoffs |

## Cost

Analyzing a 10,000-row dataset costs approximately **$0.08** in API calls.

| Agent | Model | ~Cost per run |
|-------|-------|---------------|
| Cartographer | Haiku | $0.005 |
| Architect | Sonnet | $0.015 |
| Optimist | Haiku | $0.005 |
| Pessimist | Haiku | $0.005 |
| Statistician | Sonnet | $0.020 |
| Devil's Advocate | Haiku | $0.005 |
| Storyteller | Sonnet | $0.025 |
| **Total** | | **~$0.08** |

## Tech Stack

- **Backend:** Python, FastAPI, asyncio, WebSockets
- **Data:** pandas, numpy, scipy, scikit-learn, statsmodels
- **AI:** Anthropic Claude API (Haiku + Sonnet)
- **3D Visualization:** Three.js via React Three Fiber
- **Frontend:** React, TypeScript, Tailwind CSS
- **Storage:** SQLite

## License

MIT
