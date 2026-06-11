"""Creative Brief Agent — Pydantic data models.

Every input and output is strictly typed. No stringly-typed garbage.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


# ── Enums ────────────────────────────────────────────────────────────────────


class CampaignType(str, Enum):
    SALE = "sale"
    LAUNCH = "launch"
    AWARENESS = "awareness"
    RETARGETING = "retargeting"
    SEASONAL = "seasonal"
    REBRAND = "rebrand"
    EVENT = "event"


class Industry(str, Enum):
    SAAS = "saas"
    ECOMMERCE = "ecommerce"
    FINTECH = "fintech"
    HEALTHTECH = "healthtech"
    EDTECH = "edtech"
    LEGALTECH = "legaltech"
    D2C = "d2c"
    B2B = "b2b"
    GAMING = "gaming"
    REAL_ESTATE = "real_estate"
    TRAVEL = "travel"
    FOOD_BEVERAGE = "food_beverage"


class Channel(str, Enum):
    META_FEED = "meta_feed"
    META_STORY = "meta_story"
    META_REELS = "meta_reels"
    TIKTOK_FEED = "tiktok_feed"
    TIKTOK_SPARK = "tiktok_spark"
    LINKEDIN_FEED = "linkedin_feed"
    LINKEDIN_CAROUSEL = "linkedin_carousel"
    TWITTER_FEED = "twitter_feed"
    YOUTUBE_THUMBNAIL = "youtube_thumbnail"
    YOUTUBE_PREROLL = "youtube_preroll"
    EMAIL_HEADER = "email_header"
    EMAIL_INLINE = "email_inline"
    WEB_HERO = "web_hero"
    WEB_SIDEBAR = "web_sidebar"
    GOOGLE_DISPLAY = "google_display"


class HookType(str, Enum):
    SCARCITY = "scarcity"
    SOCIAL_PROOF = "social_proof"
    CURIOSITY_GAP = "curiosity_gap"
    AUTHORITY = "authority"
    RECIPROCITY = "reciprocity"
    LOSS_AVERSION = "loss_aversion"
    BANDWAGON = "bandwagon"
    EMOTIONAL = "emotional"
    PROBLEM_SOLUTION = "problem_solution"
    BEFORE_AFTER = "before_after"


class VisualStyle(str, Enum):
    MINIMAL_CLEAN = "minimal_clean"
    BOLD_ENERGETIC = "bold_energetic"
    DARK_MOODY = "dark_moody"
    LIGHT_AIRY = "light_airy"
    CORPORATE_POLISHED = "corporate_polished"
    GRUNGY_TEXTURED = "grungy_textured"
    GRADIENT_MODERN = "gradient_modern"
    ILLUSTRATIVE = "illustrative"
    PHOTO_FOCUSED = "photo_focused"
    TYPOGRAPHY_FIRST = "typography_first"


# ── Channel Specs Database ────────────────────────────────────────────────────


CHANNEL_SPECS: dict[Channel, dict] = {
    Channel.META_FEED: {
        "dimensions": "1080x1080",
        "aspect_ratio": "1:1",
        "format": "jpg/png",
        "max_file_size_mb": 30,
        "text_limit": 125,
        "headline_limit": 40,
        "description_limit": 30,
        "placement": "Facebook/Instagram Feed",
        "best_practices": "Center-weighted composition, 20% text rule, strong focal point",
    },
    Channel.META_STORY: {
        "dimensions": "1080x1920",
        "aspect_ratio": "9:16",
        "format": "jpg/png/mp4",
        "max_file_size_mb": 30,
        "text_limit": 40,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "Facebook/Instagram Stories",
        "best_practices": "Full-bleed vertical, top 25% for key message, swipe-up zone at bottom 20%",
    },
    Channel.META_REELS: {
        "dimensions": "1080x1920",
        "aspect_ratio": "9:16",
        "format": "mp4",
        "max_file_size_mb": 250,
        "text_limit": 2200,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "Instagram Reels / Facebook Reels",
        "best_practices": "First 3 seconds hook critical, text-safe zone center 60%, trending audio preferred",
    },
    Channel.TIKTOK_FEED: {
        "dimensions": "1080x1920",
        "aspect_ratio": "9:16",
        "format": "mp4",
        "max_file_size_mb": 287,
        "text_limit": 4000,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "TikTok In-Feed",
        "best_practices": "Raw/authentic aesthetic, first 1.5s scroll-stopper, native captions on-screen, trending sounds",
    },
    Channel.TIKTOK_SPARK: {
        "dimensions": "1080x1920",
        "aspect_ratio": "9:16",
        "format": "mp4",
        "max_file_size_mb": 287,
        "text_limit": 4000,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "TikTok Spark Ads",
        "best_practices": "UGC-style format, creator-forward, natural lighting, minimal branding overlay",
    },
    Channel.LINKEDIN_FEED: {
        "dimensions": "1200x627",
        "aspect_ratio": "1.91:1",
        "format": "jpg/png",
        "max_file_size_mb": 5,
        "text_limit": 150,
        "headline_limit": 70,
        "description_limit": 100,
        "placement": "LinkedIn Feed",
        "best_practices": "Professional aesthetic, data/charts if relevant, people-centric imagery, clean typography",
    },
    Channel.LINKEDIN_CAROUSEL: {
        "dimensions": "1080x1080",
        "aspect_ratio": "1:1",
        "format": "pdf/jpg",
        "max_file_size_mb": 10,
        "text_limit": 150,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "LinkedIn Carousel / Document Ad",
        "best_practices": "1 insight per slide, swipe-worthy reveals, strong cover card, 5-10 slides optimal",
    },
    Channel.TWITTER_FEED: {
        "dimensions": "1200x675",
        "aspect_ratio": "16:9",
        "format": "jpg/png/gif",
        "max_file_size_mb": 5,
        "text_limit": 280,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "Twitter/X Feed",
        "best_practices": "Bold single message, high contrast, meme-friendly formats work, minimal text on image",
    },
    Channel.YOUTUBE_THUMBNAIL: {
        "dimensions": "1280x720",
        "aspect_ratio": "16:9",
        "format": "jpg/png",
        "max_file_size_mb": 2,
        "text_limit": 0,
        "headline_limit": 100,
        "description_limit": 0,
        "placement": "YouTube Thumbnail",
        "best_practices": "High contrast, face close-ups, 3 elements max, red/yellow accent colors, readable at small scale",
    },
    Channel.YOUTUBE_PREROLL: {
        "dimensions": "1920x1080",
        "aspect_ratio": "16:9",
        "format": "mp4",
        "max_file_size_mb": 1000,
        "text_limit": 0,
        "headline_limit": 80,
        "description_limit": 0,
        "placement": "YouTube Pre-Roll Ad",
        "best_practices": "5-second hook before skip, branding in first 3s, clear CTA by second 5, captions required",
    },
    Channel.EMAIL_HEADER: {
        "dimensions": "600x200",
        "aspect_ratio": "3:1",
        "format": "jpg/png/gif",
        "max_file_size_mb": 1,
        "text_limit": 40,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "Email Header Banner",
        "best_practices": "Brand logo top-left, single message, retina-ready (1200x400 @2x), light background preferred",
    },
    Channel.EMAIL_INLINE: {
        "dimensions": "600x300",
        "aspect_ratio": "2:1",
        "format": "jpg/png/gif",
        "max_file_size_mb": 1,
        "text_limit": 60,
        "headline_limit": 0,
        "description_limit": 0,
        "placement": "Email Inline Banner",
        "best_practices": "Product-on-white, lifestyle context, CTA button in email HTML not image, alt-text required",
    },
    Channel.WEB_HERO: {
        "dimensions": "1920x600",
        "aspect_ratio": "16:5",
        "format": "jpg/png/webp",
        "max_file_size_mb": 2,
        "text_limit": 60,
        "headline_limit": 50,
        "description_limit": 120,
        "placement": "Website Hero Section",
        "best_practices": "Text-safe center 60%, mobile crop at 800px, WebP + fallback, lazy-load below fold",
    },
    Channel.WEB_SIDEBAR: {
        "dimensions": "300x250",
        "aspect_ratio": "1.2:1",
        "format": "jpg/png",
        "max_file_size_mb": 1,
        "text_limit": 20,
        "headline_limit": 15,
        "description_limit": 0,
        "placement": "Website Sidebar / Medium Rectangle",
        "best_practices": "Logo visible, single CTA, high contrast button, readable at small size",
    },
    Channel.GOOGLE_DISPLAY: {
        "dimensions": "300x250",
        "aspect_ratio": "1.2:1",
        "format": "jpg/png/gif",
        "max_file_size_mb": 0.15,
        "text_limit": 30,
        "headline_limit": 30,
        "description_limit": 90,
        "placement": "Google Display Network",
        "best_practices": "Clear brand, benefit-forward, button-like CTA zone, white background for ad inventory compatibility",
    },
}


# ── Asset Specification ───────────────────────────────────────────────────────


class AssetSpec(BaseModel):
    """One specific asset needed for the campaign."""

    asset_id: str = Field(default_factory=lambda: str(uuid4())[:8])
    channel: Channel
    dimensions: str
    aspect_ratio: str
    format: str
    max_file_size_mb: float
    placement: str
    quantity: int = Field(default=1, ge=1, le=20)
    rationale: str = Field(default="")


# ── Creative Brief ──────────────────────────────────────────────────────────


class CreativeBrief(BaseModel):
    """A complete creative brief for a single asset."""

    brief_id: str = Field(default_factory=lambda: str(uuid4())[:8])
    asset_spec: AssetSpec
    headline: str
    subheadline: str = ""
    body_copy: str = ""
    cta_text: str
    primary_hook: HookType
    secondary_hook: HookType | None = None
    visual_style: VisualStyle
    color_palette: list[str] = Field(default_factory=list, description="3-5 hex color codes")
    typography_suggestion: str = ""
    composition_notes: str = ""
    image_description: str = ""
    psychological_rationale: str = ""
    designer_notes: str = ""


# ── Mood Board ──────────────────────────────────────────────────────────────


class MoodBoardImage(BaseModel):
    """One generated mood-board concept image."""

    image_id: str = Field(default_factory=lambda: str(uuid4())[:8])
    concept_name: str
    style_description: str
    prompt_used: str
    image_url: str | None = None
    image_path: str | None = None
    palette: list[str] = Field(default_factory=list)
    suitable_for: list[Channel] = Field(default_factory=list)


# ── Channel Strategy ────────────────────────────────────────────────────────


class ChannelStrategy(BaseModel):
    """Which channels to activate and how many assets per channel."""

    strategy_id: str = Field(default_factory=lambda: str(uuid4())[:8])
    campaign_type: CampaignType
    industry: Industry
    budget_tier: str = "mid"
    channels: list[Channel] = Field(default_factory=list)
    asset_specs: list[AssetSpec] = Field(default_factory=list)
    total_asset_count: int = 0
    estimated_design_hours_saved: float = 0.0
    rationale_summary: str = ""


# ── Campaign Input ──────────────────────────────────────────────────────────


class CampaignInput(BaseModel):
    """What the marketing team submits to kick off the agent."""

    campaign_name: str = Field(min_length=3, max_length=200)
    campaign_type: CampaignType
    industry: Industry
    brand_name: str = Field(min_length=1, max_length=100)
    product_service: str = Field(min_length=3, max_length=300)
    core_message: str = Field(min_length=10, max_length=500)
    target_audience: str = Field(min_length=3, max_length=300)
    offer_details: str = Field(default="", max_length=500)
    brand_guidelines: str = ""
    competitor_references: str = ""
    budget_tier: str = "mid"
    generate_moodboards: bool = True
    moodboard_count: int = Field(default=3, ge=1, le=5)

    @field_validator("budget_tier")
    @classmethod
    def _validate_budget_tier(cls, v: str) -> str:
        if v not in ("lean", "mid", "full"):
            raise ValueError(f"budget_tier must be 'lean', 'mid', or 'full', got '{v}'")
        return v


# ── Campaign Package (Final Output) ─────────────────────────────────────────


class CampaignPackage(BaseModel):
    """The agent's final deliverable — complete creative blueprint."""

    package_id: str = Field(default_factory=lambda: str(uuid4())[:12])
    created_at: datetime = Field(default_factory=datetime.utcnow)
    campaign_input: CampaignInput | None = None
    channel_strategy: ChannelStrategy | None = None
    creative_briefs: list[CreativeBrief] = Field(default_factory=list)
    moodboards: list[MoodBoardImage] = Field(default_factory=list)
    summary_stats: dict = Field(default_factory=dict)
    generation_metadata: dict = Field(default_factory=dict)