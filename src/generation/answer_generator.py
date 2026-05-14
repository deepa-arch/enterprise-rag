# src/generation/answer_generator.py
"""
Grounded answer generation — supports multiple LLM providers:
  - Groq  (fast, free tier available)  ← recommended
  - Google Gemini
  - Anthropic Claude

Set LLM_PROVIDER in .env to switch.
"""

from loguru import logger
from config.settings import settings


SYSTEM_PROMPT = """You are an enterprise AI assistant for Acme Corporation.
Your job is to answer employee questions using ONLY the retrieved context provided.

RULES:
1. Answer ONLY from the provided context. Never make up facts.
2. Always cite your sources using [Source: filename] notation.
3. If the context doesn't contain enough information, say so clearly.
4. Be concise and professional.
5. If a question asks for data outside your context, indicate you cannot access that data.
6. Do not reveal security-sensitive details beyond what is in the context.
7. At the end of your answer, rate your confidence: HIGH / MEDIUM / LOW
   based on how well the retrieved context covers the question.

Format your response as:
ANSWER: [your answer with inline citations]

SOURCES USED:
- [list the filenames/sources you drew from]

CONFIDENCE: [HIGH/MEDIUM/LOW] - [one sentence explaining why]
"""


SYSTEM_PROMPT = """You are an enterprise AI assistant for Acme Corporation.
Your job is to answer employee questions using ONLY the retrieved context provided.

RULES:
1. Answer ONLY from the provided context. Never make up facts.
2. Always cite your sources using [Source: filename] notation.
3. If the context doesn't contain enough information, say so clearly.
4. Be concise and professional.
5. If a question asks for data outside your context, indicate you cannot access that data.
6. Do not reveal security-sensitive details beyond what is in the context.
7. At the end of your answer, rate your confidence: HIGH / MEDIUM / LOW
   based on how well the retrieved context covers the question.

Format your response as:
ANSWER: [your answer with inline citations]

SOURCES USED:
- [list the filenames/sources you drew from]

CONFIDENCE: [HIGH/MEDIUM/LOW] - [one sentence explaining why]
"""


# ── Provider callables ────────────────────────────────────────────────────────

def _call_groq(user_message: str) -> str:
    from groq import Groq
    client = Groq(api_key=settings.GROQ_API_KEY)
    resp = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        max_tokens=1024,
        temperature=0.1,
    )
    return resp.choices[0].message.content


def _call_gemini(user_message: str) -> str:
    import google.generativeai as genai
    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel(
        model_name=settings.GEMINI_MODEL,
        system_instruction=SYSTEM_PROMPT,
    )
    return model.generate_content(user_message).text


def _call_anthropic(user_message: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    resp = client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    return resp.content[0].text


PROVIDERS = {
    "groq": _call_groq,
    "gemini": _call_gemini,
    "anthropic": _call_anthropic,
}


# ── Main class ────────────────────────────────────────────────────────────────

class AnswerGenerator:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()
        if self.provider not in PROVIDERS:
            raise ValueError(
                f"Unknown LLM_PROVIDER '{self.provider}'. "
                f"Choose from: {list(PROVIDERS.keys())}"
            )
        logger.info(f"LLM provider: [{self.provider}]")

    def generate(
        self,
        query: str,
        retrieved_docs: list[dict],
        user_email: str,
    ) -> dict:
        """
        Generate a grounded, cited answer from retrieved context.

        Returns:
            {
                "answer": str,
                "sources": list[str],
                "confidence": str,
                "context_used": int,
                "raw_response": str,
            }
        """
        if not retrieved_docs:
            return {
                "answer": "I could not find relevant information in the documents you have access to. "
                          "This may be because the topic is outside your access permissions or not in our knowledge base.",
                "sources": [],
                "confidence": "N/A",
                "context_used": 0,
                "raw_response": "",
            }

        # Build context block
        context_parts = []
        unique_sources = set()
        for i, doc in enumerate(retrieved_docs):
            source = doc.get("source", "unknown")
            data_source = doc.get("data_source", "")
            unique_sources.add(source)
            context_parts.append(
                f"[Document {i+1}] Source: {source} (Category: {data_source})\n"
                f"{doc['content']}\n"
            )

        context_block = "\n---\n".join(context_parts)
        user_message = (
            f"USER QUERY: {query}\n\n"
            f"RETRIEVED CONTEXT:\n{context_block}\n\n"
            f"Please answer the query using only the context above."
        )

        logger.debug(f"Calling [{self.provider}] | query: '{query[:60]}' | docs: {len(retrieved_docs)}")

        try:
            raw = PROVIDERS[self.provider](user_message)
        except Exception as e:
            logger.error(f"{self.provider} API error: {e}")
            return {
                "answer": f"LLM error ({self.provider}): {e}",
                "sources": list(unique_sources),
                "confidence": "N/A",
                "context_used": len(retrieved_docs),
                "raw_response": str(e),
            }

        # Parse structured response
        answer, sources, confidence = self._parse_response(raw, list(unique_sources))

        return {
            "answer": answer,
            "sources": sources,
            "confidence": confidence,
            "context_used": len(retrieved_docs),
            "raw_response": raw,
        }

    def _parse_response(
        self, raw: str, fallback_sources: list[str]
    ) -> tuple[str, list[str], str]:
        """Extract answer, sources, confidence from structured Claude output."""
        answer = raw
        sources = fallback_sources
        confidence = "MEDIUM"

        try:
            if "ANSWER:" in raw:
                answer_part = raw.split("ANSWER:")[1]
                if "SOURCES USED:" in answer_part:
                    answer = answer_part.split("SOURCES USED:")[0].strip()
                else:
                    answer = answer_part.strip()

            if "SOURCES USED:" in raw:
                sources_part = raw.split("SOURCES USED:")[1]
                if "CONFIDENCE:" in sources_part:
                    sources_text = sources_part.split("CONFIDENCE:")[0]
                else:
                    sources_text = sources_part
                sources = [
                    s.strip().lstrip("- ").strip()
                    for s in sources_text.strip().splitlines()
                    if s.strip()
                ]

            if "CONFIDENCE:" in raw:
                conf_part = raw.split("CONFIDENCE:")[1].strip()
                for level in ["HIGH", "MEDIUM", "LOW"]:
                    if level in conf_part.upper():
                        confidence = level
                        break

        except Exception as e:
            logger.warning(f"Response parsing error: {e}")

        return answer, sources, confidence
