"""
PRIZM Agent Base — Shared Claude API call logic for all agents.
"""

import json
import os
import time
import asyncio
from typing import Any
import anthropic


class AgentError(Exception):
    """Raised when an agent fails to produce valid output."""
    pass


class BaseAgent:
    """Base class for all PRIZM agents."""

    def __init__(self, name: str, model: str, role_prompt: str):
        self.name = name
        self.model = model
        self.role_prompt = role_prompt
        self.client = anthropic.AsyncAnthropic(
            api_key=os.environ.get("ANTHROPIC_API_KEY", "")
        )

    async def run(self, context: dict) -> dict:
        """Execute agent with given context. Returns parsed JSON output."""
        context_str = json.dumps(context, indent=2, default=str)

        # Truncate context if too large
        if len(context_str) > 80000:
            context_str = context_str[:80000] + "\n... [truncated]"

        start_time = time.time()

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=[
                    {
                        "role": "user",
                        "content": f"Analyze this data and respond with ONLY valid JSON (no markdown, no explanation outside JSON).\n\nContext:\n{context_str}"
                    }
                ],
                system=self.role_prompt,
            )

            raw_text = response.content[0].text
            elapsed = time.time() - start_time

            # Parse JSON from response
            output = self._parse_json(raw_text)

            # Add metadata
            output["_agent_meta"] = {
                "agent": self.name,
                "model": self.model,
                "elapsed_seconds": round(elapsed, 2),
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "cost_estimate": self._estimate_cost(
                    response.usage.input_tokens,
                    response.usage.output_tokens
                ),
            }

            return output

        except anthropic.APIError as e:
            raise AgentError(f"Agent {self.name} API error: {e}")
        except Exception as e:
            raise AgentError(f"Agent {self.name} failed: {e}")

    def _parse_json(self, text: str) -> dict:
        """Extract and parse JSON from agent response."""
        text = text.strip()

        # Try direct parse first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code block
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            try:
                return json.loads(text[start:end].strip())
            except (json.JSONDecodeError, ValueError):
                pass

        if "```" in text:
            start = text.index("```") + 3
            end = text.index("```", start)
            try:
                return json.loads(text[start:end].strip())
            except (json.JSONDecodeError, ValueError):
                pass

        # Try finding JSON object in text
        brace_start = text.find("{")
        if brace_start >= 0:
            depth = 0
            for i in range(brace_start, len(text)):
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[brace_start:i+1])
                    except json.JSONDecodeError:
                        break

        raise AgentError(f"Could not parse JSON from agent response: {text[:200]}")

    def _estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Estimate API cost in USD."""
        costs = {
            "claude-haiku-4-5-20251001": {"input": 0.80 / 1_000_000, "output": 4.00 / 1_000_000},
            "claude-sonnet-4-20250514": {"input": 3.00 / 1_000_000, "output": 15.00 / 1_000_000},
        }
        rate = costs.get(self.model, costs["claude-haiku-4-5-20251001"])
        return round(input_tokens * rate["input"] + output_tokens * rate["output"], 6)
