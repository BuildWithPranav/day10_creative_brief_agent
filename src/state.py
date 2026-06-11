"""LangGraph agent state and hooks library."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages

from .models import (
    CampaignInput,
    CampaignPackage,
    Channel,
    ChannelStrategy,
    CreativeBrief,
    HookType,
    Industry,
    MoodBoardImage,
    VisualStyle,
)


# ── Agent State ──────────────────────────────────────────────────────────────


class AgentState(TypedDict):
    """Shared state flowing through the LangGraph pipeline."""

    messages: Annotated[list[Any], add_messages]
    campaign_input: CampaignInput | None
    channel_strategy: ChannelStrategy | None
    creative_briefs: list[CreativeBrief]
    moodboards: list[MoodBoardImage]
    final_package: CampaignPackage | None
    errors: list[str]


# ── Psychological Hooks Database ─────────────────────────────────────────────


@dataclass
class Hook:
    """A psychological hook with its application rules."""

    name: str
    hook_type: HookType
    description: str
    headline_templates: list[str]
    works_best_for: list[str]
    visual_cues: list[str]
    example: str


HOOKS_DB: list[Hook] = [
    Hook(
        name="Limited-Time Scarcity",
        hook_type=HookType.SCARCITY,
        description="Creates urgency through time-limited availability. Triggers fear of missing a deal.",
        headline_templates=[
            "Only [X] hours left: [offer]",
            "Summer Sale ends midnight — [X]% off everything",
            "Last chance: [offer] won't come back this year",
            "[X] spots remaining at this price",
        ],
        works_best_for=["sale", "seasonal", "launch"],
        visual_cues=["Countdown timers", "Red/orange urgency badges", "Depleting stock bars", "Clock icons"],
        example='"48 hours left: 30% off annual plans. Prices go up Saturday."',
    ),
    Hook(
        name="Social Proof",
        hook_type=HookType.SOCIAL_PROOF,
        description="Leverages herd behavior — people trust what others already trust.",
        headline_templates=[
            "Join [X]+ [industry] teams using [product]",
            '"Best decision we made this year" — [X] reviews can\'t be wrong',
            "Trusted by [X] companies in [industry]",
            "The #1 choice for [audience] in [year]",
        ],
        works_best_for=["awareness", "retargeting"],
        visual_cues=["Customer logos wall", "Star ratings", "Testimonial quotes", "Counter numbers", "Badges/awards"],
        example='"Join 15,000+ SaaS teams already scaling with Pipeline Pro."',
    ),
    Hook(
        name="Curiosity Gap",
        hook_type=HookType.CURIOSITY_GAP,
        description="Opens a knowledge gap the brain wants to close. The user clicks to resolve the tension.",
        headline_templates=[
            "The [X] mistake 90% of [audience] are making",
            "What top [industry] teams know that you don't",
            "We tested [X] strategies — only one worked",
            "Nobody talks about this [problem] fix",
        ],
        works_best_for=["awareness", "launch"],
        visual_cues=["Reveal concepts", "Before/after splits", "Hidden/revealed elements", "Question marks"],
        example='"The CRM mistake costing SaaS founders 20+ hours per week."',
    ),
    Hook(
        name="Authority & Credibility",
        hook_type=HookType.AUTHORITY,
        description="Establishes expertise and trustworthiness. The brand is the expert in the room.",
        headline_templates=[
            "Built by [X] former [major company] engineers",
            "The [industry] playbook — by the team that invented [X]",
            "Backed by [X] years of [industry] research",
            "As seen in [prestigious publication]",
        ],
        works_best_for=["fintech", "legaltech", "healthtech", "b2b"],
        visual_cues=["Certifications", "Press logos", "Data/charts", "White papers", "Expert headshots"],
        example='"The compliance framework built by former Stripe and Plaid engineers."',
    ),
    Hook(
        name="Loss Aversion",
        hook_type=HookType.LOSS_AVERSION,
        description="People fear loss 2x more than they value gain. Frame as what they'll LOSE.",
        headline_templates=[
            "Every day without [product] costs you [X]",
            "Stop losing [X] per month to [problem]",
            "Your competitors are already using [product]",
            "Don't let [problem] cost you another [X]",
        ],
        works_best_for=["saas", "fintech", "b2b", "retargeting"],
        visual_cues=["Downward graphs (red)", "Money leaking", "Competitor comparison", "Cost calculator"],
        example='"Every day without automated follow-ups costs you 3 deals."',
    ),
    Hook(
        name="Bandwagon Effect",
        hook_type=HookType.BANDWAGON,
        description="Everyone's doing it — creates social momentum. FOMO for trends.",
        headline_templates=[
            "[Year] is the year of [trend] — are you in?",
            "The [industry] world is switching to [product]",
            "Why [X] teams moved to [product] this quarter",
            "The fastest-growing [category] tool of [year]",
        ],
        works_best_for=["launch", "seasonal", "rebrand"],
        visual_cues=["Motion/energy", "Crowds", "Growth graphs", "Trend lines", "Community imagery"],
        example='"2026 is the year of AI-native CRM. 8,000 teams already switched."',
    ),
    Hook(
        name="Emotional Storytelling",
        hook_type=HookType.EMOTIONAL,
        description="Connects through emotion first, logic second. Stories are 22x more memorable than facts.",
        headline_templates=[
            "I was [problem] until I found [solution]",
            "From [pain point] to [success] in [X] months",
            "The [industry] story nobody's telling",
            "What [personal experience] taught me about [industry]",
        ],
        works_best_for=["awareness", "d2c", "healthtech", "rebrand"],
        visual_cues=["Human faces", "Warm lighting", "Authentic moments", "Emotion-forward imagery", "Lifestyle photos"],
        example='"I lost $50K to bad lead routing. Here\'s what I built to fix it."',
    ),
    Hook(
        name="Problem-Solution",
        hook_type=HookType.PROBLEM_SOLUTION,
        description="Classic direct-response: name the pain, present the cure. Clean, effective.",
        headline_templates=[
            "Tired of [pain]? Meet [product].",
            "[Problem] sucks. Here's the fix.",
            "Finally: [solution] that actually works for [audience]",
            "The [X] tool that solves [problem] in [timeframe]",
        ],
        works_best_for=["sale", "saas", "fintech", "b2b"],
        visual_cues=["Problem → solution arrow", "Comparison sliders", "Product demo shots", "Clean UI screenshots"],
        example='"Spreadsheets can\'t handle your pipeline. Meet DealFlow — built for SaaS."',
    ),
    Hook(
        name="Before-After Transformation",
        hook_type=HookType.BEFORE_AFTER,
        description="Shows the transformation arc. The most powerful visual proof pattern in marketing.",
        headline_templates=[
            "Before [product]: [pain]. After: [gain].",
            "[X] weeks ago vs. today",
            "What changed when we switched to [product]",
            "The [X] transformation: [metric] to [improved metric]",
        ],
        works_best_for=["d2c", "healthtech", "edtech", "saas"],
        visual_cues=["Side-by-side comparisons", "Split screen", "Progress bars", "Transformation timelines"],
        example='"Before: 4 hours/day on outreach. After DealFlow: 20 minutes. Same pipeline."',
    ),
]


# ── Visual Style Recommendations by Industry ─────────────────────────────────


INDUSTRY_STYLES: dict[Industry, list[dict]] = {
    Industry.SAAS: [
        {"style": VisualStyle.GRADIENT_MODERN, "palette": ["#6366F1", "#8B5CF6", "#EC4899", "#FFFFFF", "#0F172A"], "typography": "Inter + Cal Sans"},
        {"style": VisualStyle.MINIMAL_CLEAN, "palette": ["#FFFFFF", "#F8FAFC", "#0F172A", "#3B82F6", "#64748B"], "typography": "Inter + Source Serif"},
        {"style": VisualStyle.BOLD_ENERGETIC, "palette": ["#7C3AED", "#F43F5E", "#FBBF24", "#FFFFFF", "#18181B"], "typography": "Clash Display + Inter"},
    ],
    Industry.ECOMMERCE: [
        {"style": VisualStyle.PHOTO_FOCUSED, "palette": ["#FFFFFF", "#F5F5F5", "#1A1A1A", "#E11D48", "#F59E0B"], "typography": "Satoshi + General Sans"},
        {"style": VisualStyle.BOLD_ENERGETIC, "palette": ["#FF6B35", "#004E89", "#F7C59F", "#FFFFFF", "#1A1A1A"], "typography": "Clash Display + DM Sans"},
        {"style": VisualStyle.LIGHT_AIRY, "palette": ["#FAFAF5", "#E8E4D9", "#2D2D2D", "#C9A96E", "#88A2AA"], "typography": "Cormorant + Montserrat"},
    ],
    Industry.FINTECH: [
        {"style": VisualStyle.CORPORATE_POLISHED, "palette": ["#0A0F1E", "#1E3A5F", "#3B82F6", "#FFFFFF", "#10B981"], "typography": "Inter + JetBrains Mono"},
        {"style": VisualStyle.MINIMAL_CLEAN, "palette": ["#FFFFFF", "#F1F5F9", "#0F172A", "#2563EB", "#64748B"], "typography": "Inter + DM Sans"},
        {"style": VisualStyle.DARK_MOODY, "palette": ["#0B1120", "#1E293B", "#38BDF8", "#A78BFA", "#FFFFFF"], "typography": "Satoshi + Fira Code"},
    ],
    Industry.HEALTHTECH: [
        {"style": VisualStyle.LIGHT_AIRY, "palette": ["#FFFFFF", "#F0F9FF", "#0369A1", "#14B8A6", "#F0FDF4"], "typography": "Inter + Merriweather"},
        {"style": VisualStyle.MINIMAL_CLEAN, "palette": ["#FAFAFA", "#E2E8F0", "#0C4A6E", "#0891B2", "#34D399"], "typography": "DM Sans + PT Serif"},
    ],
    Industry.EDTECH: [
        {"style": VisualStyle.BOLD_ENERGETIC, "palette": ["#FF6B00", "#7C3AED", "#FFD700", "#FFFFFF", "#1E1B4B"], "typography": "Clash Display + Satoshi"},
        {"style": VisualStyle.ILLUSTRATIVE, "palette": ["#FEF3C7", "#F59E0B", "#3B82F6", "#1E293B", "#10B981"], "typography": "Fredoka + Nunito"},
    ],
    Industry.B2B: [
        {"style": VisualStyle.CORPORATE_POLISHED, "palette": ["#0F172A", "#334155", "#3B82F6", "#FFFFFF", "#94A3B8"], "typography": "Inter + IBM Plex Serif"},
        {"style": VisualStyle.MINIMAL_CLEAN, "palette": ["#FFFFFF", "#F8FAFC", "#1E293B", "#2563EB", "#64748B"], "typography": "Inter + Source Sans"},
    ],
    Industry.GAMING: [
        {"style": VisualStyle.BOLD_ENERGETIC, "palette": ["#FF006E", "#8338EC", "#FFBE0B", "#000000", "#3A86FF"], "typography": "Orbitron + Rajdhani"},
        {"style": VisualStyle.DARK_MOODY, "palette": ["#0A0A0A", "#1A1A2E", "#E94560", "#16213E", "#0F3460"], "typography": "Press Start 2P + Inter"},
    ],
    Industry.D2C: [
        {"style": VisualStyle.PHOTO_FOCUSED, "palette": ["#FFFFFF", "#FEFAF6", "#1C1C1C", "#D4A574", "#E8D5B7"], "typography": "Playfair Display + Lato"},
        {"style": VisualStyle.MINIMAL_CLEAN, "palette": ["#FFFFFF", "#F5F5F5", "#171717", "#A3A3A3", "#404040"], "typography": "Inter + Cormorant Garamond"},
    ],
    Industry.REAL_ESTATE: [
        {"style": VisualStyle.CORPORATE_POLISHED, "palette": ["#1B2A4A", "#FFFFFF", "#C9A96E", "#D4AF37", "#2D3748"], "typography": "Playfair Display + Montserrat"},
        {"style": VisualStyle.PHOTO_FOCUSED, "palette": ["#F5F5F0", "#FFFFFF", "#1A1A2E", "#8B7355", "#2D5016"], "typography": "Cormorant + DM Sans"},
    ],
    Industry.LEGALTECH: [
        {"style": VisualStyle.CORPORATE_POLISHED, "palette": ["#1A1A2E", "#16213E", "#0F3460", "#FFFFFF", "#C9A96E"], "typography": "Inter + EB Garamond"},
        {"style": VisualStyle.MINIMAL_CLEAN, "palette": ["#FFFFFF", "#F8F9FA", "#212529", "#495057", "#ADB5BD"], "typography": "Lato + Merriweather"},
    ],
    Industry.TRAVEL: [
        {"style": VisualStyle.LIGHT_AIRY, "palette": ["#FFFFFF", "#FFF8F0", "#2D9CDB", "#F2994A", "#219653"], "typography": "Playfair Display + Raleway"},
        {"style": VisualStyle.PHOTO_FOCUSED, "palette": ["#FFFBF0", "#F5E6CC", "#264653", "#E76F51", "#2A9D8F"], "typography": "Cormorant + Inter"},
    ],
    Industry.FOOD_BEVERAGE: [
        {"style": VisualStyle.BOLD_ENERGETIC, "palette": ["#E63946", "#F4A261", "#2A9D8F", "#FAF0E6", "#264653"], "typography": "Playfair Display + Karla"},
        {"style": VisualStyle.PHOTO_FOCUSED, "palette": ["#FFFDF9", "#F7F3E8", "#2D1B00", "#D4765D", "#6B8E23"], "typography": "Cormorant Garamond + Nunito"},
    ],
}


# ── Budget Tier → Asset Quantity Multiplier ──────────────────────────────────

BUDGET_TIER_MULTIPLIER: dict[str, int] = {
    "lean": 1,
    "mid": 2,
    "full": 3,
}


# ── Channel Selection Rules by Campaign Type ─────────────────────────────────

CAMPAIGN_TYPE_CHANNELS: dict[str, list[Channel]] = {
    "sale": [
        Channel.META_FEED, Channel.META_STORY, Channel.META_REELS,
        Channel.TIKTOK_FEED, Channel.EMAIL_HEADER, Channel.WEB_HERO,
        Channel.GOOGLE_DISPLAY, Channel.TWITTER_FEED,
    ],
    "launch": [
        Channel.META_FEED, Channel.META_REELS, Channel.TIKTOK_FEED,
        Channel.LINKEDIN_CAROUSEL, Channel.EMAIL_HEADER, Channel.WEB_HERO,
        Channel.YOUTUBE_THUMBNAIL, Channel.TWITTER_FEED,
    ],
    "awareness": [
        Channel.META_REELS, Channel.TIKTOK_FEED, Channel.TIKTOK_SPARK,
        Channel.LINKEDIN_FEED, Channel.YOUTUBE_PREROLL, Channel.WEB_HERO,
        Channel.TWITTER_FEED,
    ],
    "retargeting": [
        Channel.META_FEED, Channel.META_STORY, Channel.GOOGLE_DISPLAY,
        Channel.EMAIL_HEADER, Channel.EMAIL_INLINE, Channel.WEB_SIDEBAR,
    ],
    "seasonal": [
        Channel.META_FEED, Channel.META_STORY, Channel.TIKTOK_FEED,
        Channel.EMAIL_HEADER, Channel.WEB_HERO, Channel.GOOGLE_DISPLAY,
    ],
    "rebrand": [
        Channel.LINKEDIN_CAROUSEL, Channel.LINKEDIN_FEED, Channel.WEB_HERO,
        Channel.EMAIL_HEADER, Channel.META_FEED, Channel.YOUTUBE_PREROLL,
    ],
    "event": [
        Channel.META_FEED, Channel.META_STORY, Channel.LINKEDIN_FEED,
        Channel.EMAIL_HEADER, Channel.WEB_HERO, Channel.TWITTER_FEED,
    ],
}