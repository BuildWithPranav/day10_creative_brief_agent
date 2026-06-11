# 🎨 Creative Brief Agent

> **A production-grade AI agent that generates complete campaign creative packages — channel strategy, per-asset briefs with psychological hooks, color palettes, and DALL-E 3 moodboards — ready to hand off to any designer.**

---

## 📸 Overview

Marketing teams waste hours briefing designers across 15+ channels. This agent takes a campaign idea and outputs a complete creative package: which channels to activate, how many assets, full briefs per asset with headlines, CTAs, psychological hooks, visual style, and AI-generated moodboard images.

One input. Complete campaign blueprint in minutes.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI REST API                          │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│           LangGraph State Machine (5 nodes)                 │
│                                                             │
│  intake → channel_strategy → creative_brief →              │
│  moodboard → assembly                                       │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Node 1: Intake                                      │   │
│  │  Validates CampaignInput, sets state                 │   │
│  └──────────────────────┬───────────────────────────────┘   │
│                         │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │  Node 2: Channel Strategy (GPT-4o)                   │   │
│  │  Picks channels + asset counts per budget tier       │   │
│  │  lean: 3-5 channels · mid: 6-9 · full: 10-15        │   │
│  └──────────────────────┬───────────────────────────────┘   │
│                         │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │  Node 3: Creative Brief (GPT-4o, temp=0.8)           │   │
│  │  Per-asset: headline, CTA, hook type, visual style,  │   │
│  │  color palette, composition, psychological rationale │   │
│  └──────────────────────┬───────────────────────────────┘   │
│                         │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │  Node 4: Moodboard (DALL-E 3)                        │   │
│  │  3-5 concept images per campaign, channel-tagged     │   │
│  └──────────────────────┬───────────────────────────────┘   │
│                         │                                   │
│  ┌──────────────────────▼───────────────────────────────┐   │
│  │  Node 5: Assembly → CampaignPackage                  │   │
│  │  Full structured output, ready to send to designer   │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🤖 What the Agent Outputs

For every campaign, you get a complete `CampaignPackage`:

### Channel Strategy
```json
{
  "channels": ["meta_feed", "meta_story", "linkedin_feed", "email_header"],
  "total_asset_count": 7,
  "estimated_design_hours_saved": 14.5,
  "rationale_summary": "SaaS launch — LinkedIn for B2B awareness, Meta for retargeting..."
}
```

### Per-Asset Creative Brief
```json
{
  "channel": "meta_feed",
  "dimensions": "1080x1080",
  "headline": "Your team ships 3x faster. Here's how.",
  "cta_text": "Start Free Trial",
  "primary_hook": "social_proof",
  "visual_style": "minimal_clean",
  "color_palette": ["#0F172A", "#6366F1", "#F8FAFC"],
  "composition_notes": "Center-weighted, product screenshot left, headline right",
  "psychological_rationale": "Social proof reduces risk perception for B2B buyers..."
}
```

### DALL-E 3 Moodboard
3–5 AI-generated concept images per campaign, tagged by channel and visual style.

---

## 🎯 Supported Channels (15)

| Platform | Formats |
|----------|---------|
| **Meta** | Feed (1080x1080) · Story (1080x1920) · Reels |
| **TikTok** | Feed · Spark Ads |
| **LinkedIn** | Feed (1200x627) · Carousel |
| **YouTube** | Thumbnail (1280x720) · Pre-Roll |
| **Twitter/X** | Feed (1200x675) |
| **Email** | Header (600x200) · Inline (600x300) |
| **Web** | Hero (1920x600) · Sidebar (300x250) |
| **Google** | Display (300x250) |

---

## 🧠 Psychological Hooks

10 hook types the agent picks from based on campaign type + industry:

`SCARCITY` · `SOCIAL_PROOF` · `CURIOSITY_GAP` · `AUTHORITY` · `RECIPROCITY` · `LOSS_AVERSION` · `BANDWAGON` · `EMOTIONAL` · `PROBLEM_SOLUTION` · `BEFORE_AFTER`

---

## 📁 Folder Structure

```
creative_brief_agent/
├── src/
│   ├── agent.py         # LangGraph state machine (5 nodes)
│   ├── models.py        # All Pydantic models + channel specs database
│   ├── state.py         # AgentState TypedDict
│   ├── image_gen.py     # DALL-E 3 abstraction layer (swappable)
│   └── api.py           # FastAPI endpoints
├── main.py              # App entrypoint
├── .env.example
├── requirements.txt
└── Dockerfile
```

---

## ⚡ Quick Start

### 1. Clone & Configure
```bash
git clone <repo-url>
cd creative_brief_agent
cp .env.example .env
# Add OPENAI_API_KEY
```

### 2. Run Locally
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### 3. Run with Docker
```bash
docker build -t creative-brief-agent .
docker run -p 8000:8000 --env-file .env creative-brief-agent
```

### 4. Generate a Campaign
```bash
curl -X POST http://localhost:8000/campaigns \
  -H "Content-Type: application/json" \
  -d '{
    "campaign_name": "Summer Sale Launch",
    "campaign_type": "sale",
    "industry": "ecommerce",
    "brand_name": "MyBrand",
    "product_service": "Premium sneakers",
    "core_message": "Up to 50% off — this weekend only",
    "target_audience": "Urban millennials 22-35",
    "budget_tier": "mid",
    "generate_moodboards": true
  }'
```

Open API docs: http://localhost:8000/docs

---

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/campaigns` | Generate full campaign package |
| `GET` | `/campaigns/{id}` | Get campaign package |
| `GET` | `/campaigns/{id}/briefs` | Get all creative briefs |
| `GET` | `/campaigns/{id}/moodboards` | Get moodboard images |
| `GET` | `/health` | Health check |

---

## ⚙️ Configuration

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | GPT-4o + DALL-E 3 |
| `LLM_MODEL` | LLM to use (default: gpt-4o) |
| `LLM_TEMPERATURE_CREATIVE` | Creative temp (default: 0.8) |
| `LLM_TEMPERATURE_ANALYTICAL` | Strategy temp (default: 0.3) |
| `MOODBOARD_ENABLED` | Enable DALL-E 3 generation (default: true) |

---

## 🚀 Scaling Path

| Stage | Upgrade |
|-------|---------|
| **Now** | Single run + JSON output |
| **Agency** | PostgreSQL history, team dashboard, PDF export |
| **SaaS** | Per-client brand kits, Figma export, design tool integrations |
| **Enterprise** | Brand compliance checks, multi-language briefs, A/B variant generation |

---

## 📦 Built With

- **FastAPI** — REST API
- **LangGraph** — Stateful 5-node pipeline
- **GPT-4o** — Channel strategy + creative brief generation
- **DALL-E 3** — Moodboard concept image generation
- **Pydantic v2** — Strictly typed models for every input/output
- **Tenacity** — LLM retry with exponential backoff
- **Docker** — Reproducible deployment

---

*Day 10/27 — Built by Pranav | IIT Kharagpur · AI Automation Agency*