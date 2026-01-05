"""Confluence数据模型"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ConfluenceComment(BaseModel):
    """Confluence页面评论"""

    id: str
    author: str
    created: datetime
    content: str  # Markdown格式

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class ConfluencePage(BaseModel):
    """Confluence页面数据"""

    id: str
    title: str
    content: str  # Markdown格式
    space_key: str
    author: str
    created: datetime
    updated: datetime
    version: int
    url: Optional[str] = None
    comments: List[ConfluenceComment] = Field(default_factory=list)
    labels: List[str] = Field(default_factory=list)
    parent_id: Optional[str] = None
    children_ids: List[str] = Field(default_factory=list)

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class PageCollection(BaseModel):
    """页面集合（用于保存）"""

    collected_at: datetime = Field(default_factory=datetime.now)
    root_page_id: str
    total_pages: int
    pages: List[ConfluencePage]

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}
