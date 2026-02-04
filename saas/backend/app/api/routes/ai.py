from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User, Organization
from app.api.deps import get_current_user, get_organization
from app.services.ai import ai_service

router = APIRouter(prefix="/organizations/{org_id}/ai", tags=["AI"])


class TextGenerationRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    system_prompt: Optional[str] = None
    max_tokens: int = Field(1000, ge=1, le=4000)
    temperature: float = Field(0.7, ge=0, le=2)


class TextGenerationResponse(BaseModel):
    text: str
    tokens_used: int
    prompt_tokens: int
    completion_tokens: int


class SummarizationRequest(BaseModel):
    text: str = Field(..., min_length=1)
    max_length: int = Field(200, ge=50, le=1000)
    style: str = Field("concise", pattern="^(concise|detailed|bullet_points)$")


class ClassificationRequest(BaseModel):
    text: str = Field(..., min_length=1)
    categories: List[str] = Field(..., min_length=2)
    allow_multiple: bool = False


class ExtractionRequest(BaseModel):
    text: str = Field(..., min_length=1)
    entity_types: List[str] = Field(..., min_length=1)


class TranslationRequest(BaseModel):
    text: str = Field(..., min_length=1)
    target_language: str
    source_language: Optional[str] = None


class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=1)
    granularity: str = Field("document", pattern="^(document|sentence|aspect)$")


class EmbeddingRequest(BaseModel):
    texts: List[str] = Field(..., min_length=1, max_length=100)


class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(system|user|assistant)$")
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessage] = Field(..., min_length=1)
    max_tokens: int = Field(1000, ge=1, le=4000)
    temperature: float = Field(0.7, ge=0, le=2)


@router.post("/generate", response_model=TextGenerationResponse)
async def generate_text(
    org_id: UUID,
    request: TextGenerationRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Generate text using AI"""
    result = await ai_service.generate_text(
        prompt=request.prompt,
        system_prompt=request.system_prompt,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
    )
    return TextGenerationResponse(**result)


@router.post("/summarize")
async def summarize_text(
    org_id: UUID,
    request: SummarizationRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Summarize text using AI"""
    result = await ai_service.summarize(
        text=request.text,
        max_length=request.max_length,
        style=request.style,
    )
    return result


@router.post("/classify")
async def classify_text(
    org_id: UUID,
    request: ClassificationRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Classify text into categories"""
    result = await ai_service.classify(
        text=request.text,
        categories=request.categories,
        allow_multiple=request.allow_multiple,
    )
    return result


@router.post("/extract")
async def extract_entities(
    org_id: UUID,
    request: ExtractionRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Extract entities from text"""
    result = await ai_service.extract_entities(
        text=request.text,
        entity_types=request.entity_types,
    )
    return result


@router.post("/translate")
async def translate_text(
    org_id: UUID,
    request: TranslationRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Translate text to another language"""
    result = await ai_service.translate(
        text=request.text,
        target_language=request.target_language,
        source_language=request.source_language,
    )
    return result


@router.post("/sentiment")
async def analyze_sentiment(
    org_id: UUID,
    request: SentimentRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Analyze sentiment of text"""
    result = await ai_service.analyze_sentiment(
        text=request.text,
        granularity=request.granularity,
    )
    return result


@router.post("/embeddings")
async def generate_embeddings(
    org_id: UUID,
    request: EmbeddingRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Generate embeddings for texts"""
    result = await ai_service.generate_embeddings(texts=request.texts)
    return result


@router.post("/chat")
async def chat_completion(
    org_id: UUID,
    request: ChatRequest,
    org: Organization = Depends(get_organization),
    current_user: User = Depends(get_current_user),
):
    """Chat completion with AI"""
    messages = [{"role": m.role, "content": m.content} for m in request.messages]
    result = await ai_service.chat_completion(
        messages=messages,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
    )
    return {
        "content": result["message"].content,
        "tokens_used": result["tokens_used"],
        "finish_reason": result["finish_reason"],
    }
