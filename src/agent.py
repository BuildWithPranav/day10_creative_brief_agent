"""Creative Brief Agent — LangGraph state machine.

Nodes: intake → channel_strategy → creative_brief → moodboard → assembly
All nodes are async. State flows through TypedDict. LLM calls have retry + fallback.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from datetime import datetime

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from .image_gen import ImageGenerator, create_image_generator
from .models import (
    CAMPAIGN_TYPE_CHANNELS,
    BUDGET_TIER_MULTIPLIER,
    CHANNEL_SPECS,
    HOOKS_DB,
    INDUSTRY_STYLES,
    AssetSpec,
    CampaignInput,
    CampaignPackage,
    CampaignType,
    Channel,
    ChannelStrategy,
    CreativeBrief,
    HookType,
    Industry,
    MoodBoardImage,
    VisualStyle,
)
from .state import AgentState

logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────────────────────

DEFAULT_LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o")
LLM_TEMP_CREATIVE = float(os.getenv("LLM_TEMPERATURE_CREATIVE", "0.8"))
LLM_TEMP_ANALYTICAL = float(os.getenv("LLM_TEMPERATURE_ANALYTICAL", "0.3"))
MOODBOARD_ENABLED = os.getenv("MOODBOARD_ENABLED", "true").lower() == "true"

# ── Lazy Clients ─────────────────────────────────────────────────────────────

_llm_client: AsyncOpenAI | None = None
_image_gen: ImageGenerator | None = None


def _get_llm() -> AsyncOpenAI:
    global _llm_client
    if _llm_client is None:
        _llm_client = AsyncOpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL"),
        )
    return _llm_client


def _get_image_gen() -> ImageGenerator:
    global _image_gen
    if _image_gen is None:
        _image_gen = create_image_generator(
            enabled=MOODBOARD_ENABLED,
            api_key=os.getenv("OPENAI_API_KEY"),
        )
    return _image_gen


def _llm_retry():
    return retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=15), reraise=True)


# ── Node 1: Intake ───────────────────────────────────────────────────────────


async def intake_node(state: AgentState) -> AgentState:
    """Parse campaign input from natural language using the LLM."""
    messages = state.get("messages", [])
    if not messages:
        return {**state, "errors": state.get("errors", []) + ["No campaign input provided"]}

    if state.get("campaign_input"):
        logger.info("CampaignInput already in state, skipping intake.")
        return state

    last_msg = messages[-1]
    raw_text = last_msg.content if hasattr(last_msg, "content") else str(last_msg)

    campaign_input = await _parse_campaign_from_text(raw_text)
    return {**state, "campaign_input": campaign_input, "messages": messages}


@_llm_retry()
async def _parse_campaign_from_text(text: str) -> CampaignInput:
    """Use LLM to extract structured CampaignInput from natural language."""
    client = _get_llm()

    system = """You are a campaign intake parser. Extract structured campaign data from natural language.
Return ONLY valid JSON:

{
  "campaign_name": "string (3-200 chars)",
  "campaign_type": "sale|launch|awareness|retargeting|seasonal|rebrand|event",
  "industry": "saas|ecommerce|fintech|healthtech|edtech|legaltech|d2c|b2b|gaming|real_estate|travel|food_beverage",
  "brand_name": "string",
  "product_service": "string",
  "core_message": "string (10-500 chars) — the single most important thing to communicate",
  "target_audience": "string (3-300 chars)",
  "offer_details": "string (or empty if not mentioned)",
  "brand_guidelines": "string (or empty)",
  "competitor_references": "string (or empty)",
  "budget_tier": "lean|mid|full",
  "generate_moodboards": true,
  "moodboard_count": 3
}

Rules:
- If "sale", "discount", "off" mentioned → campaign_type: "sale"
- If "new product", "launching", "introducing" → campaign_type: "launch"
- If "brand awareness", "visibility" → campaign_type: "awareness"
- If "retargeting", "remarketing" → campaign_type: "retargeting"
- Budget: "testing", "small", "MVP" → lean. "big", "major", "full campaign" → full. Default → mid."""

    response = await client.chat.completions.create(
        model=DEFAULT_LLM_MODEL,
        temperature=LLM_TEMP_ANALYTICAL,
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": system}, {"role": "user", "content": f"Parse this campaign:\n\n{text}"}],
    )

    raw_json = response.choices[0].message.content
    data = json.loads(raw_json)
    return CampaignInput(**data)


# ── Node 2: Channel Strategy ─────────────────────────────────────────────────


async def channel_strategy_node(state: AgentState) -> AgentState:
    """Deterministic channel selection — no LLM, pure business logic from rules DB."""
    campaign = state.get("campaign_input")
    if not campaign:
        return {**state, "errors": state.get("errors", []) + ["No campaign input for channel strategy"]}

    base_channels = CAMPAIGN_TYPE_CHANNELS.get(campaign.campaign_type.value, [])
    multiplier = BUDGET_TIER_MULTIPLIER.get(campaign.budget_tier, 2)

    if campaign.budget_tier == "lean":
        channels = base_channels[:4]
    elif campaign.budget_tier == "mid":
        channels = base_channels[:7]
    else:
        channels = base_channels

    asset_specs: list[AssetSpec] = []
    for channel in channels:
        spec = CHANNEL_SPECS.get(channel)
        if not spec:
            continue
        base_qty = 2 if channel in (Channel.META_STORY, Channel.TIKTOK_SPARK, Channel.WEB_SIDEBAR) else 1
        qty = min(base_qty * multiplier, 5)

        asset_specs.append(AssetSpec(
            channel=channel,
            dimensions=spec["dimensions"],
            aspect_ratio=spec["aspect_ratio"],
            format=spec["format"],
            max_file_size_mb=spec["max_file_size_mb"],
            placement=spec["placement"],
            quantity=qty,
            rationale=_rationale_for_channel(channel, campaign.campaign_type, campaign.industry),
        ))

    total = sum(a.quantity for a in asset_specs)
    strategy = ChannelStrategy(
        campaign_type=campaign.campaign_type,
        industry=campaign.industry,
        budget_tier=campaign.budget_tier,
        channels=channels,
        asset_specs=asset_specs,
        total_asset_count=total,
        estimated_design_hours_saved=total * 1.5,
        rationale_summary=f"{len(channels)} channels, {total} assets for {campaign.campaign_type.value} campaign at {campaign.budget_tier} tier.",
    )

    return {**state, "channel_strategy": strategy}


def _rationale_for_channel(channel: Channel, ct: CampaignType, ind: Industry) -> str:
    platform = channel.value.split("_")[0]
    placement = channel.value.replace("_", " ").title()
    rationales = {
        "meta": f"Meta {placement} — strongest for {ct.value} campaigns. High visual impact.",
        "tiktok": f"TikTok {placement} — top-of-funnel reach. Algorithm favors fresh creative.",
        "linkedin": f"LinkedIn {placement} — essential for B2B. High-intent professional traffic.",
        "twitter": f"Twitter/X {placement} — real-time engagement for {ct.value} announcements.",
        "youtube": f"YouTube {placement} — long-form impact. Highest staying power.",
        "email": f"Email {placement} — owned channel. Highest conversion for {ct.value} offers.",
        "web": f"Web {placement} — owned destination. Converts all other channel traffic.",
        "google": f"Google Display — retargeting workhorse. Low CPM, high frequency.",
    }
    return rationales.get(platform, f"{placement} — selected for {ct.value} campaign.")


# ── Node 3: Creative Brief Generation ────────────────────────────────────────


async def creative_brief_node(state: AgentState) -> AgentState:
    """Generate detailed creative briefs for each asset using the LLM."""
    campaign = state.get("campaign_input")
    strategy = state.get("channel_strategy")
    if not campaign or not strategy or not strategy.asset_specs:
        return {**state, "errors": state.get("errors", []) + ["Missing campaign or strategy"]}

    relevant_hooks = _select_hooks(campaign.campaign_type, campaign.industry)
    styles = INDUSTRY_STYLES.get(campaign.industry, INDUSTRY_STYLES[Industry.SAAS])

    sem = asyncio.Semaphore(5)

    async def _one(spec: AssetSpec, idx: int) -> CreativeBrief | None:
        async with sem:
            return await _generate_single_brief(campaign, spec, relevant_hooks, styles, idx)

    results = await asyncio.gather(*[_one(spec, i) for i, spec in enumerate(strategy.asset_specs)], return_exceptions=True)
    briefs = [r for r in results if not isinstance(r, Exception) and r is not None]

    return {**state, "creative_briefs": briefs}


def _select_hooks(ct: CampaignType, ind: Industry) -> list:
    scored = []
    for hook in HOOKS_DB:
        score = 3 if ct.value in hook.works_best_for else 0
        if hook.hook_type == HookType.SOCIAL_PROOF and ind in (Industry.SAAS, Industry.B2B): score += 2
        if hook.hook_type == HookType.SCARCITY and ct in (CampaignType.SALE, CampaignType.SEASONAL): score += 2
        if hook.hook_type == HookType.LOSS_AVERSION and ind in (Industry.FINTECH, Industry.B2B): score += 2
        if hook.hook_type == HookType.AUTHORITY and ind in (Industry.LEGALTECH, Industry.FINTECH, Industry.HEALTHTECH): score += 2
        if hook.hook_type == HookType.BEFORE_AFTER and ind in (Industry.D2C, Industry.HEALTHTECH): score += 2
        if hook.hook_type == HookType.EMOTIONAL and ct == CampaignType.AWARENESS: score += 2
        scored.append((score, hook))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [h for _, h in scored[:5]]


@_llm_retry()
async def _generate_single_brief(
    campaign: CampaignInput,
    spec: AssetSpec,
    hooks: list,
    styles: list[dict],
    index: int,
) -> CreativeBrief | None:
    client = _get_llm()
    style = styles[index % len(styles)]
    primary_hook = hooks[index % len(hooks)]
    secondary_hook = hooks[(index + 1) % len(hooks)] if len(hooks) > 1 else None
    best_practices = CHANNEL_SPECS.get(spec.channel, {}).get("best_practices", "")

    style_name = style["style"].value if isinstance(style["style"], VisualStyle) else style["style"]

    system = f"""You are a world-class creative director and direct-response copywriter for {campaign.industry.value} brands.

Write a complete creative brief for ONE asset. Be specific — no generic filler.

Platform: {spec.placement} | {spec.dimensions} | {spec.aspect_ratio}
Best practices: {best_practices}
Primary hook: {primary_hook.name} — {primary_hook.description}
Secondary hook: {secondary_hook.name + ' — ' + secondary_hook.description if secondary_hook else 'None'}
Visual style: {style_name}
Suggested palette: {', '.join(style['palette'])}
Typography: {style['typography']}

Return ONLY valid JSON:
{{
  "headline": "Primary headline — original, specific to this brand and campaign",
  "subheadline": "Supporting line or empty string",
  "body_copy": "Longer body text or empty string",
  "cta_text": "Short action CTA: Get, Start, Claim, Try, Join, See, Shop, Save",
  "primary_hook": "{primary_hook.hook_type.value}",
  "secondary_hook": "{secondary_hook.hook_type.value if secondary_hook else 'null'}",
  "visual_style": "{style_name}",
  "color_palette": ["hex1", "hex2", "hex3", "hex4", "hex5"],
  "typography_suggestion": "Font pairing",
  "composition_notes": "Layout, focal point, element positioning — reference actual dimensions ({spec.dimensions})",
  "image_description": "Vivid 2-3 sentence visual description for DALL-E or designer",
  "psychological_rationale": "Why these hooks work for this audience, platform, and campaign",
  "designer_notes": "Production details: safe zones, bleeds, file naming, variants"
}}

Rules: No placeholders. No 'TBD'. Every field must be complete and specific."""

    user = f"""Brand: {campaign.brand_name}
Product: {campaign.product_service}
Campaign: {campaign.campaign_name} ({campaign.campaign_type.value})
Core Message: {campaign.core_message}
Target Audience: {campaign.target_audience}
Offer: {campaign.offer_details or 'No specific offer'}
Brand Guidelines: {campaign.brand_guidelines or 'Use best judgment'}
Competitors: {campaign.competitor_references or 'Not specified'}
Asset: {spec.channel.value} | {spec.placement} | {spec.dimensions} | {spec.format}"""

    response = await client.chat.completions.create(
        model=DEFAULT_LLM_MODEL,
        temperature=LLM_TEMP_CREATIVE,
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )

    data = json.loads(response.choices[0].message.content)

    return CreativeBrief(
        asset_spec=spec,
        headline=data["headline"],
        subheadline=data.get("subheadline", ""),
        body_copy=data.get("body_copy", ""),
        cta_text=data["cta_text"],
        primary_hook=HookType(data["primary_hook"]),
        secondary_hook=HookType(data["secondary_hook"]) if data.get("secondary_hook") and data["secondary_hook"] != "null" else None,
        visual_style=VisualStyle(data["visual_style"]),
        color_palette=data.get("color_palette", style["palette"]),
        typography_suggestion=data.get("typography_suggestion", style["typography"]),
        composition_notes=data.get("composition_notes", ""),
        image_description=data.get("image_description", ""),
        psychological_rationale=data.get("psychological_rationale", ""),
        designer_notes=data.get("designer_notes", ""),
    )


# ── Node 4: Moodboard Generation ─────────────────────────────────────────────


async def moodboard_node(state: AgentState) -> AgentState:
    """Generate 3 AI mood-board concept images via DALL-E."""
    campaign = state.get("campaign_input")
    briefs = state.get("creative_briefs", [])

    if not campaign:
        return {**state, "errors": state.get("errors", []) + ["No campaign input for moodboard"]}
    if not campaign.generate_moodboards:
        return {**state, "moodboards": []}

    image_gen = _get_image_gen()
    moods = _build_moodboard_concepts(campaign, briefs)

    try:
        images = await image_gen.generate_batch([m["prompt"] for m in moods], size="1024x1024")
    except Exception as exc:
        logger.error(f"Moodboard generation failed: {exc}")
        moodboards = [
            MoodBoardImage(
                concept_name=m["name"],
                style_description=m["description"],
                prompt_used=m["prompt"],
                suitable_for=m.get("suitable_for", []),
            )
            for m in moods
        ]
        return {**state, "moodboards": moodboards}

    moodboards = []
    for i, (m, img) in enumerate(zip(moods, images)):
        moodboards.append(MoodBoardImage(
            concept_name=m["name"],
            style_description=m["description"],
            prompt_used=m["prompt"],
            image_url=img.url,
            image_path=img.local_path,
            palette=_concept_palette(i),
            suitable_for=m.get("suitable_for", []),
        ))

    return {**state, "moodboards": moodboards}


def _build_moodboard_concepts(campaign: CampaignInput, briefs: list[CreativeBrief]) -> list[dict]:
    brand = campaign.brand_name
    product = campaign.product_service
    message = campaign.core_message
    industry = campaign.industry.value
    styles = INDUSTRY_STYLES.get(campaign.industry, INDUSTRY_STYLES[Industry.SAAS])
    p0 = styles[0]["palette"]
    p1 = styles[min(1, len(styles) - 1)]["palette"]

    return [
        {
            "name": "Brand-Forward",
            "description": f"Polished, on-brand direction using {p0[0]} as dominant. Clean, premium, product-focused.",
            "prompt": (
                f"Professional {industry} brand advertisement for {brand}'s {product}. "
                f"Message: '{message}'. "
                f"Style: Clean, minimalist, premium. Dominant color {p0[0]} with {p0[2]} accents. "
                "High-end commercial photography aesthetic, soft studio lighting, centered composition. "
                "Professional, trustworthy, modern. No text in the image — visual mood only."
            ),
            "suitable_for": [Channel.META_FEED, Channel.LINKEDIN_FEED, Channel.WEB_HERO, Channel.EMAIL_HEADER],
        },
        {
            "name": "Bold Disruptor",
            "description": "Scroll-stopping, high-contrast. Bold color blocking, unexpected composition.",
            "prompt": (
                f"Bold, disruptive advertisement concept for {brand}'s {product}. "
                f"Message: '{message}'. "
                "Style: Bold color blocking, high contrast, unexpected composition. "
                "Modern graphic design aesthetic with abstract geometric elements. "
                f"Vibrant colors: {p1[0]}, {p1[2]}, {p1[3]}. "
                "Eye-catching, scroll-stopping, energetic. Dramatic lighting, dynamic angles. "
                "No text in the image — visual mood only."
            ),
            "suitable_for": [Channel.META_REELS, Channel.TIKTOK_FEED, Channel.META_STORY, Channel.TWITTER_FEED],
        },
        {
            "name": "Human Aspiration",
            "description": "Emotional, lifestyle-driven. Shows the outcome the customer wants.",
            "prompt": (
                f"Lifestyle and aspirational visual concept for {brand}'s {product}. "
                f"The feeling: {message}. "
                "Style: Warm, natural lighting, candid photography aesthetic. "
                "Focus on human experience and outcome. Lifestyle photography with warm tones, "
                "golden hour lighting, authentic moments. Relatable, aspirational, emotionally resonant. "
                "Soft focus background, people thriving. No text in the image — visual mood only."
            ),
            "suitable_for": [Channel.META_FEED, Channel.LINKEDIN_CAROUSEL, Channel.WEB_HERO, Channel.TIKTOK_SPARK],
        },
    ]


def _concept_palette(index: int) -> list[str]:
    palettes = [
        ["#6366F1", "#8B5CF6", "#EC4899", "#FFFFFF", "#0F172A"],
        ["#FF6B35", "#004E89", "#F7C59F", "#FFFFFF", "#1A1A1A"],
        ["#FAFAF5", "#E8E4D9", "#2D2D2D", "#C9A96E", "#88A2AA"],
    ]
    return palettes[index % len(palettes)]


# ── Node 5: Assembly ─────────────────────────────────────────────────────────


async def assembly_node(state: AgentState) -> AgentState:
    """Package everything into the final CampaignPackage."""
    campaign = state.get("campaign_input")
    strategy = state.get("channel_strategy")
    briefs = state.get("creative_briefs", [])
    moodboards = state.get("moodboards", [])

    if not campaign or not strategy:
        return {**state, "errors": state.get("errors", []) + ["Cannot assemble: missing campaign or strategy"]}

    summary = {
        "total_assets": strategy.total_asset_count,
        "total_briefs": len(briefs),
        "total_moodboards": len(moodboards),
        "channels_activated": len(strategy.channels),
        "design_hours_saved": round(strategy.estimated_design_hours_saved, 1),
        "hooks_deployed": list({b.primary_hook.value for b in briefs}),
        "visual_styles_used": list({b.visual_style.value for b in briefs}),
    }

    gen_meta = {
        "agent_version": "1.0.0",
        "llm_model": DEFAULT_LLM_MODEL,
        "generated_at": datetime.utcnow().isoformat(),
        "moodboard_enabled": MOODBOARD_ENABLED,
        "moodboard_images_generated": len([m for m in moodboards if m.image_url]),
        "budget_tier": campaign.budget_tier,
    }

    package = CampaignPackage(
        campaign_input=campaign,
        channel_strategy=strategy,
        creative_briefs=briefs,
        moodboards=moodboards,
        summary_stats=summary,
        generation_metadata=gen_meta,
    )

    return {**state, "final_package": package}


# ── Build the Graph ──────────────────────────────────────────────────────────


def build_graph() -> CompiledStateGraph:
    """Assemble LangGraph state machine: intake → strategy → briefs → moodboard → assembly."""
    graph = StateGraph(AgentState)

    graph.add_node("intake", intake_node)
    graph.add_node("channel_strategy", channel_strategy_node)
    graph.add_node("creative_brief", creative_brief_node)
    graph.add_node("moodboard", moodboard_node)
    graph.add_node("assembly", assembly_node)

    graph.set_entry_point("intake")
    graph.add_edge("intake", "channel_strategy")
    graph.add_edge("channel_strategy", "creative_brief")
    graph.add_edge("creative_brief", "moodboard")
    graph.add_edge("moodboard", "assembly")
    graph.add_edge("assembly", END)

    return graph.compile(checkpointer=MemorySaver())


# ── Runners ──────────────────────────────────────────────────────────────────


async def run_agent(campaign_text: str) -> CampaignPackage:
    """Run full agent pipeline from natural language campaign description."""
    from langchain_core.messages import HumanMessage

    graph = build_graph()
    initial: AgentState = {
        "messages": [HumanMessage(content=campaign_text)],
        "campaign_input": None,
        "channel_strategy": None,
        "creative_briefs": [],
        "moodboards": [],
        "final_package": None,
        "errors": [],
    }

    config = {"configurable": {"thread_id": "campaign-default"}}
    final = await graph.ainvoke(initial, config)

    if final.get("errors"):
        logger.warning(f"Agent completed with errors: {final['errors']}")

    pkg = final.get("final_package")
    if not pkg:
        raise RuntimeError(f"Agent failed: {final.get('errors', [])}")
    return pkg


async def run_agent_from_input(campaign: CampaignInput) -> CampaignPackage:
    """Run agent with pre-built CampaignInput (skip intake parsing)."""
    from langchain_core.messages import HumanMessage

    graph = build_graph()
    initial: AgentState = {
        "messages": [HumanMessage(content=campaign.core_message)],
        "campaign_input": campaign,
        "channel_strategy": None,
        "creative_briefs": [],
        "moodboards": [],
        "final_package": None,
        "errors": [],
    }

    config = {"configurable": {"thread_id": f"campaign-{campaign.campaign_name[:20]}"}}
    final = await graph.ainvoke(initial, config)

    pkg = final.get("final_package")
    if not pkg:
        raise RuntimeError(f"Agent failed: {final.get('errors', [])}")
    return pkg