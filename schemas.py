"""Data models for the content production pipeline.

All subagents produce JSON output conforming to these schemas.
The orchestrator assembles them into a FinalPackage.
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class Brief(BaseModel):
    """Output of topic_planner: a structured content brief."""

    topic: str = Field(description="核心主题")
    angle: str = Field(description="切入角度")
    target_audience: str = Field(description="目标受众")
    platform: str = Field(default="wechat", description="主要发布平台")
    tone: str = Field(default="professional", description="语气风格")
    outline: List[str] = Field(description="文章大纲要点")
    research_questions: List[str] = Field(description="需要进一步调研的问题")


class ResearchNotes(BaseModel):
    """Output of researcher: structured research material."""

    key_facts: List[str] = Field(description="关键事实/数据点")
    examples: List[str] = Field(description="案例/故事")
    supporting_points: List[str] = Field(description="论据/支撑材料")
    risk_flags: List[str] = Field(default_factory=list, description="需要核实的点")


class Draft(BaseModel):
    """Output of writer: article draft with variants."""

    title: str = Field(description="主标题")
    titles: List[str] = Field(description="备选标题")
    body: str = Field(description="正文初稿")
    xiaohongshu_version: str = Field(default="", description="小红书版本")
    wechat_version: str = Field(default="", description="公众号版本")
    image_prompts: List[str] = Field(default_factory=list, description="配图生成 prompt")


class ReviewResult(BaseModel):
    """Output of editor: review and final polish."""

    review_notes: List[str] = Field(description="审校意见")
    revised_draft: str = Field(description="润色后的终稿")
    publishable: bool = Field(description="是否可发布")


class FinalPackage(BaseModel):
    """Aggregated output of the full pipeline."""

    brief: Brief
    research: ResearchNotes
    draft: Draft
    review: ReviewResult
