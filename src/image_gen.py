"""Image generation abstraction layer.

Swappable backends — currently OpenAI DALL-E. To switch to Stable Diffusion
or Replicate, change the generator class. The agent doesn't care.
"""

from __future__ import annotations

import asyncio
import os
from io import BytesIO
from pathlib import Path
from typing import Protocol

import aiohttp
from openai import AsyncOpenAI
from pydantic import BaseModel, Field
from tenacity import retry, stop_after_attempt, wait_exponential


# ── Image Generation Result ──────────────────────────────────────────────────


class GeneratedImage(BaseModel):
    """One generated image result."""

    prompt: str
    revised_prompt: str | None = None
    url: str | None = None
    local_path: str | None = None
    width: int = 1024
    height: int = 1024
    model_used: str = "dall-e-3"


# ── Image Generator Protocol ─────────────────────────────────────────────────


class ImageGenerator(Protocol):
    """Protocol any image generation backend must satisfy."""

    async def generate(self, prompt: str, size: str) -> GeneratedImage: ...
    async def generate_batch(self, prompts: list[str], size: str) -> list[GeneratedImage]: ...


# ── OpenAI DALL-E Generator ──────────────────────────────────────────────────


class DALLEGenerator:
    """OpenAI DALL-E 3 image generation.

    Usage:
        gen = DALLEGenerator(api_key=os.getenv("OPENAI_API_KEY"))
        img = await gen.generate("A futuristic SaaS dashboard...", size="1024x1024")
    """

    MODEL = "dall-e-3"
    VALID_SIZES = {"1024x1024", "1792x1024", "1024x1792"}

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        output_dir: str = "./output/moodboards",
    ) -> None:
        self._client = AsyncOpenAI(
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url or os.getenv("OPENAI_BASE_URL"),
        )
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def generate(self, prompt: str, size: str = "1024x1024") -> GeneratedImage:
        """Generate a single image. Retries 3x with exponential backoff."""
        if size not in self.VALID_SIZES:
            size = "1024x1024"

        try:
            response = await self._client.images.generate(
                model=self.MODEL,
                prompt=prompt,
                size=size,
                quality="standard",
                n=1,
            )
        except Exception as exc:
            raise RuntimeError(f"DALL-E generation failed for prompt '{prompt[:80]}...': {exc}") from exc

        data = response.data[0]
        img = GeneratedImage(
            prompt=prompt,
            revised_prompt=data.revised_prompt,
            url=data.url,
            width=1024,
            height=1024,
            model_used=self.MODEL,
        )

        if data.url:
            img.local_path = await self._download_image(data.url, prompt)

        return img

    async def generate_batch(self, prompts: list[str], size: str = "1024x1024") -> list[GeneratedImage]:
        """Generate multiple images concurrently."""
        tasks = [self.generate(p, size) for p in prompts]
        return list(await asyncio.gather(*tasks, return_exceptions=False))

    async def _download_image(self, url: str, prompt: str) -> str:
        """Download generated image to local output directory."""
        slug = "_".join(prompt.lower().split()[:8])
        slug = "".join(c for c in slug if c.isalnum() or c == "_")[:60]
        filename = f"{slug}_{hash(prompt) & 0xFFFFFFFF:08x}.png"
        filepath = self._output_dir / filename

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                resp.raise_for_status()
                data = await resp.read()

        filepath.write_bytes(data)
        return str(filepath.resolve())


# ── No-Op Generator (for when image generation is disabled) ──────────────────


class NoOpGenerator:
    """No-op image generator — returns placeholder metadata without calling APIs."""

    async def generate(self, prompt: str, size: str = "1024x1024") -> GeneratedImage:
        return GeneratedImage(prompt=prompt, revised_prompt=None, url=None, local_path=None)

    async def generate_batch(self, prompts: list[str], size: str = "1024x1024") -> list[GeneratedImage]:
        return [GeneratedImage(prompt=p, url=None) for p in prompts]


# ── Factory ──────────────────────────────────────────────────────────────────


def create_image_generator(
    enabled: bool = True,
    api_key: str | None = None,
    output_dir: str = "./output/moodboards",
) -> ImageGenerator:
    """Factory: returns the appropriate image generator based on config."""
    if not enabled:
        return NoOpGenerator()
    return DALLEGenerator(api_key=api_key, output_dir=output_dir)