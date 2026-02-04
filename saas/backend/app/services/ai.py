from typing import Optional, List, Dict, Any
from openai import AsyncOpenAI
import json

from app.config import get_settings

settings = get_settings()


class AIService:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """Generate text using GPT"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        
        return {
            "text": response.choices[0].message.content,
            "tokens_used": response.usage.total_tokens,
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
        }
    
    async def summarize(
        self,
        text: str,
        max_length: int = 200,
        style: str = "concise"
    ) -> Dict[str, Any]:
        """Summarize text"""
        system_prompt = f"You are a summarization expert. Provide {style} summaries."
        prompt = f"Summarize the following text in about {max_length} words:\n\n{text}"
        
        return await self.generate_text(prompt, system_prompt, max_tokens=max_length * 2)
    
    async def classify(
        self,
        text: str,
        categories: List[str],
        allow_multiple: bool = False
    ) -> Dict[str, Any]:
        """Classify text into categories"""
        system_prompt = "You are a classification expert. Respond only with JSON."
        
        if allow_multiple:
            prompt = f"""Classify the following text into one or more of these categories: {', '.join(categories)}.
            
Text: {text}

Respond with JSON: {{"categories": ["category1", "category2"], "confidence": [0.9, 0.7]}}"""
        else:
            prompt = f"""Classify the following text into exactly one of these categories: {', '.join(categories)}.
            
Text: {text}

Respond with JSON: {{"category": "chosen_category", "confidence": 0.9}}"""
        
        result = await self.generate_text(prompt, system_prompt, temperature=0.3)
        
        try:
            classification = json.loads(result["text"])
            result["classification"] = classification
        except json.JSONDecodeError:
            result["classification"] = {"error": "Failed to parse classification"}
        
        return result
    
    async def extract_entities(
        self,
        text: str,
        entity_types: List[str]
    ) -> Dict[str, Any]:
        """Extract entities from text"""
        system_prompt = "You are an entity extraction expert. Respond only with JSON."
        prompt = f"""Extract the following entity types from the text: {', '.join(entity_types)}.

Text: {text}

Respond with JSON: {{"entities": {{"entity_type": ["value1", "value2"]}}}}"""
        
        result = await self.generate_text(prompt, system_prompt, temperature=0.2)
        
        try:
            entities = json.loads(result["text"])
            result["entities"] = entities
        except json.JSONDecodeError:
            result["entities"] = {"error": "Failed to parse entities"}
        
        return result
    
    async def translate(
        self,
        text: str,
        target_language: str,
        source_language: Optional[str] = None
    ) -> Dict[str, Any]:
        """Translate text to target language"""
        system_prompt = f"You are a professional translator. Translate to {target_language}."
        
        if source_language:
            prompt = f"Translate the following {source_language} text to {target_language}:\n\n{text}"
        else:
            prompt = f"Translate the following text to {target_language}:\n\n{text}"
        
        return await self.generate_text(prompt, system_prompt, temperature=0.3)
    
    async def analyze_sentiment(
        self,
        text: str,
        granularity: str = "document"  # document, sentence, aspect
    ) -> Dict[str, Any]:
        """Analyze sentiment of text"""
        system_prompt = "You are a sentiment analysis expert. Respond only with JSON."
        
        if granularity == "document":
            prompt = f"""Analyze the overall sentiment of the following text.

Text: {text}

Respond with JSON: {{"sentiment": "positive|negative|neutral", "confidence": 0.9, "scores": {{"positive": 0.8, "negative": 0.1, "neutral": 0.1}}}}"""
        else:
            prompt = f"""Analyze the sentiment at {granularity} level for the following text.

Text: {text}

Respond with JSON containing detailed sentiment analysis."""
        
        result = await self.generate_text(prompt, system_prompt, temperature=0.2)
        
        try:
            sentiment = json.loads(result["text"])
            result["sentiment"] = sentiment
        except json.JSONDecodeError:
            result["sentiment"] = {"error": "Failed to parse sentiment"}
        
        return result
    
    async def generate_embeddings(
        self,
        texts: List[str],
        model: str = "text-embedding-3-small"
    ) -> Dict[str, Any]:
        """Generate embeddings for texts"""
        response = await self.client.embeddings.create(
            model=model,
            input=texts
        )
        
        embeddings = [item.embedding for item in response.data]
        
        return {
            "embeddings": embeddings,
            "tokens_used": response.usage.total_tokens,
        }
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        functions: Optional[List[Dict]] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """Full chat completion with optional function calling"""
        kwargs = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        
        if functions:
            kwargs["tools"] = [{"type": "function", "function": f} for f in functions]
        
        response = await self.client.chat.completions.create(**kwargs)
        
        result = {
            "message": response.choices[0].message,
            "tokens_used": response.usage.total_tokens,
            "finish_reason": response.choices[0].finish_reason,
        }
        
        if response.choices[0].message.tool_calls:
            result["tool_calls"] = [
                {
                    "name": tc.function.name,
                    "arguments": json.loads(tc.function.arguments)
                }
                for tc in response.choices[0].message.tool_calls
            ]
        
        return result


# Singleton instance
ai_service = AIService()
