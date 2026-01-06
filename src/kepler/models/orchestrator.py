"""Orchestrator output data model."""

from typing import Optional

from pydantic import BaseModel, Field


class ScoutPrompts(BaseModel):
    """Generated prompts for each scout agent."""

    x_scout: str = Field(..., min_length=1, description="Prompt for X/Twitter scout")
    deepresearch_openai: str = Field(
        ..., min_length=1, description="Prompt for OpenAI deep research scout"
    )
    deepresearch_gemini: str = Field(
        ..., min_length=1, description="Prompt for Gemini deep research scout"
    )


class OrchestratorOutput(BaseModel):
    """Output schema for orchestrator agent."""

    run_id: str = Field(..., description="Discovery run identifier (ISO 8601 timestamp)")
    time_window: str = Field(
        default="7d",
        description="Time window for search",
        pattern=r"^\d+d$",
    )
    custom_prompt: Optional[str] = Field(
        None, description="User's custom prompt if provided"
    )
    prompts: ScoutPrompts = Field(..., description="Generated prompts for each scout")

    @property
    def has_custom_prompt(self) -> bool:
        """Check if a custom prompt was provided."""
        return self.custom_prompt is not None and len(self.custom_prompt.strip()) > 0
