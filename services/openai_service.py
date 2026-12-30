from services.privacy import mask
import os
from openai import OpenAI
from typing import Dict, Any, Optional
import logging
from datetime import datetime
import time

logger = logging.getLogger(__name__)

class OpenAIService:
    """Service for interacting with OpenAI API"""

    def __init__(self, api_key=None, http_client=None):
        api_key = api_key or os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
      
        self.client = OpenAI(api_key=api_key, http_client=http_client, timeout=45.0, max_retries=1)
        self.default_model = os.getenv("OPENAI_MODEL") or "gpt-3.5-turbo"

        logger.info(f"OpenAI client initialized with model: {self.default_model}")

    def test_connection(self) -> bool:
        try:
            response = self.client.chat.completions.create(
                model=self.default_model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5,
            )
            logger.info("OpenAI API connection test successful")
            return True
        except Exception as e:
            logger.error("AI check failed: %s", type(e).__name__)
            return False

    def analyze_financial_data(
        self,
        data_summary: Dict[str, Any],
        analysis_type: str,
        custom_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        start_time = time.time()
        try:
            logger.info(f"Attempting OpenAI API call for {analysis_type}")

            prompt = mask(custom_prompt or self._build_analysis_prompt(data_summary, analysis_type))
            max_prompt_length = 2000
            if len(prompt) > max_prompt_length:
                prompt = prompt[:max_prompt_length] + "...\n\nPlease provide analysis based on the above data."
                logger.warning("Prompt truncated due to length")

            response = self.client.chat.completions.create(
                model=self.default_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a financial data analyst expert. Provide concise, actionable insights based on the data provided.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=1000,
            )

            processing_time = time.time() - start_time
            tokens_used = response.usage.total_tokens
            cost_estimate = self._estimate_cost(tokens_used)

            return {
                "success": True,
                "analysis": response.choices[0].message.content,
                "prompt_used": (prompt[:500] + "...") if len(prompt) > 500 else prompt,
                "tokens_used": tokens_used,
                "cost_estimate": cost_estimate,
                "processing_time": processing_time,
                "model": self.default_model,
                "timestamp": datetime.utcnow().isoformat(),
            }

        except Exception as e:
            logger.error("AI request failed: %s", type(e).__name__)
            error_str = str(e)
            if "insufficient_quota" in error_str:
                return {
                    "success": False,
                    "error": "OpenAI API quota exceeded. Please check your OpenAI account billing.",
                    "suggestion": "Add payment method at https://platform.openai.com/account/billing",
                    "processing_time": time.time() - start_time,
                }
            elif "invalid_api_key" in error_str:
                return {
                    "success": False,
                    "error": "Invalid OpenAI API key. Please check your .env file.",
                    "processing_time": time.time() - start_time,
                }
            else:
                return {
                    "success": False,
                    "error": "Provider request failed. Check model configuration and connectivity.",
                    "processing_time": time.time() - start_time,
                }

    def _build_analysis_prompt(self, data_summary: Dict[str, Any], analysis_type: str) -> str:
        base_context = f"""
        Financial Data Analysis Request

        Dataset: {data_summary.get('total_records', 'N/A')} records, {len(data_summary.get('columns', []))} columns

        Key Metrics:
        - Numeric columns: {', '.join(data_summary.get('numeric_columns', [])[:5])}
        - Categories: {', '.join(data_summary.get('categorical_columns', [])[:5])}
        """

        if data_summary.get("statistics"):
            base_context += "\n\nSummary Statistics (first 3 columns):"
            for i, (col, stats) in enumerate(data_summary["statistics"].items()):
                if i >= 3:
                    break
                if isinstance(stats, dict):
                    base_context += f"\n- {col}: mean={stats.get('mean', 'N/A'):.2f}, std={stats.get('std', 'N/A'):.2f}"

        prompts = {
            "trend_analysis": f"""
            {base_context}

            Provide a concise trend analysis (max 300 words):
            1. Key trends observed
            2. Notable patterns
            3. Top 3 actionable recommendations
            """,
            "financial_health": f"""
            {base_context}

            Assess financial health (max 300 words):
            1. Overall assessment
            2. Strengths and weaknesses
            3. Top 3 improvement areas
            """,
            "comparative_analysis": f"""
            {base_context}

            Provide comparative insights (max 300 words):
            1. Key comparisons
            2. Performance indicators
            3. Strategic recommendations
            """,
            "risk_assessment": f"""
            {base_context}

            Identify key risks (max 300 words):
            1. Top 3 risk factors
            2. Impact assessment
            3. Mitigation strategies
            """,
            "forecast_analysis": f"""
            {base_context}

            Provide forecast insights (max 300 words):
            1. Likely scenarios
            2. Key assumptions
            3. Planning recommendations
            """,
        }

        return prompts.get(analysis_type, prompts["trend_analysis"])

    def _estimate_cost(self, tokens: int) -> float:
        input_cost_per_1k = 0.0005
        output_cost_per_1k = 0.0015
        return round(
            (tokens * 0.7 * input_cost_per_1k / 1000) + (tokens * 0.3 * output_cost_per_1k / 1000), 4
        )

    def generate_summary(self, text: str, max_length: int = 200) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.default_model,
                messages=[
                    {
                        "role": "system",
                        "content": f"Summarize in {max_length} characters or less. Be concise.",
                    },
                    {"role": "user", "content": mask(text)[:1000]},
                ],
                temperature=0.5,
                max_tokens=100,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Summary generation error: {str(e)}")
            return "Summary generation failed."

