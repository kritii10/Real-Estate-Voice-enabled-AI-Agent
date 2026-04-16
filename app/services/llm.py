import os


class LLMService:
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip() or os.getenv(
            "GOOGLE_API_KEY", ""
        ).strip()
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
        self.provider = self._detect_provider()
        self.enabled = bool(self.provider)

    def _detect_provider(self) -> str | None:
        if self.gemini_api_key:
            return "gemini"
        if self.openai_api_key:
            return "openai"
        return None

    def generate_response(
        self,
        user_message: str,
        lead_snapshot: dict,
        retrieved_context: str,
        handoff: bool,
    ) -> str | None:
        if not self.enabled:
            return None

        system_prompt = (
            "You are a real estate voice assistant for a property company. "
            "Answer only using the provided business context and listing context. "
            "Do not invent listings, prices, possession dates, or policies. "
            "If information is uncertain or the user asks for negotiation or legal guidance, "
            "recommend a human callback. Keep the reply concise, helpful, and sales-oriented. "
            "If enough lead information is missing, ask for the next most important missing detail."
        )
        user_prompt = f"""
User message:
{user_message}

Lead snapshot:
{lead_snapshot}

Handoff required:
{handoff}

Retrieved context:
{retrieved_context}
""".strip()

        if self.provider == "gemini":
            return self._generate_with_gemini(system_prompt, user_prompt)
        if self.provider == "openai":
            return self._generate_with_openai(system_prompt, user_prompt)
        return None

    def _generate_with_gemini(self, system_prompt: str, user_prompt: str) -> str | None:
        try:
            from google import genai
            from google.genai import types
        except ImportError:
            return None

        try:
            client = genai.Client(api_key=self.gemini_api_key)
            response = client.models.generate_content(
                model=self.gemini_model,
                contents=user_prompt,
                config=types.GenerateContentConfig(system_instruction=system_prompt),
            )
        except Exception:
            return None

        return (getattr(response, "text", None) or "").strip() or None

    def _generate_with_openai(self, system_prompt: str, user_prompt: str) -> str | None:
        try:
            from openai import OpenAI
        except ImportError:
            return None

        try:
            client = OpenAI(api_key=self.openai_api_key)
            response = client.responses.create(
                model=self.openai_model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception:
            return None

        return response.output_text.strip()
