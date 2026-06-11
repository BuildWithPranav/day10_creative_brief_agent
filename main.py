"""Creative Brief Agent — Entry Point.

Usage:
    python main.py                     # Start FastAPI server
    python main.py --run "Campaign..." # Run once from CLI, print + save JSON
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


async def run_cli(campaign_text: str) -> None:
    from src.agent import run_agent

    print(f"\n{'='*70}")
    print(f"  Creative Brief Generator Agent v1.0.0")
    print(f"  Campaign: {campaign_text[:80]}{'...' if len(campaign_text) > 80 else ''}")
    print(f"{'='*70}\n")
    print("Pipeline: Intake → Channel Strategy → Creative Briefs → Moodboards → Assembly\n")

    try:
        package = await run_agent(campaign_text)
    except Exception as exc:
        print(f"\n❌ Agent failed: {exc}")
        sys.exit(1)

    print(f"✅ Package generated!")
    print(f"   ID: {package.package_id}")
    print(f"   Assets: {package.summary_stats.get('total_assets', 0)}")
    print(f"   Briefs: {package.summary_stats.get('total_briefs', 0)}")
    print(f"   Moodboards: {package.summary_stats.get('total_moodboards', 0)}")
    print(f"   Channels: {package.summary_stats.get('channels_activated', 0)}")
    print(f"   Design hours saved: {package.summary_stats.get('design_hours_saved', 0)}")

    # Save JSON
    output_path = Path(f"creative_package_{package.package_id}.json")
    output_path.write_text(package.model_dump_json(indent=2))
    print(f"\n📦 Saved to: {output_path.resolve()}\n")

    # Print briefs summary
    if package.creative_briefs:
        print(f"{'─'*70}")
        print(f"  CREATIVE BRIEFS")
        print(f"{'─'*70}")
        for b in package.creative_briefs:
            print(f"\n  [{b.asset_spec.channel.value}] {b.asset_spec.dimensions}")
            print(f"  Headline: {b.headline}")
            print(f"  CTA: {b.cta_text}")
            print(f"  Hook: {b.primary_hook.value}")
            print(f"  Style: {b.visual_style.value}")

    if package.moodboards:
        print(f"\n{'─'*70}")
        print(f"  MOODBOARD CONCEPTS")
        print(f"{'─'*70}")
        for mb in package.moodboards:
            print(f"\n  🎨 {mb.concept_name}: {mb.style_description}")
            print(f"     Image: {mb.image_url or 'Not generated'}")

    print(f"\n{'='*70}")
    print(f"  Done. Ship this to your design team.")
    print(f"{'='*70}\n")


def main() -> None:
    setup_logging()

    parser = argparse.ArgumentParser(description="Creative Brief Generator Agent")
    parser.add_argument("--run", type=str, default=None, help="Run with campaign text")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")), help="Server port")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Server host")
    args = parser.parse_args()

    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  WARNING: OPENAI_API_KEY not set. LLM and image calls will fail.\n")

    if args.run:
        asyncio.run(run_cli(args.run))
        return

    import uvicorn
    print(f"""
{'='*70}
  Creative Brief Generator Agent v1.0.0
  API: http://{args.host}:{args.port}
  Docs: http://{args.host}:{args.port}/docs
{'='*70}
""")
    uvicorn.run("src.api:app", host=args.host, port=args.port, reload=False, log_level="info")


if __name__ == "__main__":
    main()