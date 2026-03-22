"""
PRIZM Orchestrator — Runs the 7-agent pipeline with WebSocket broadcasting.
"""

import asyncio
import json
import time
from typing import Any, Callable, Optional

from .cartographer import Cartographer
from .architect import Architect
from .optimist import Optimist
from .pessimist import Pessimist
from .statistician import Statistician
from .devils_advocate import DevilsAdvocate
from .storyteller import Storyteller
from .base_agent import AgentError


class PipelineResult:
    """Holds all outputs from a complete PRIZM pipeline run."""

    def __init__(self):
        self.profile = None
        self.cartographer = None
        self.architect = None
        self.visualizations = None
        self.optimist = None
        self.pessimist = None
        self.statistician = None
        self.devils_advocate = None
        self.storyteller = None
        self.total_cost = 0.0
        self.total_time = 0.0
        self.errors = []

    def to_dict(self) -> dict:
        return {
            "profile": self.profile,
            "cartographer": self.cartographer,
            "architect": self.architect,
            "visualizations": self.visualizations,
            "optimist": self.optimist,
            "pessimist": self.pessimist,
            "statistician": self.statistician,
            "devils_advocate": self.devils_advocate,
            "storyteller": self.storyteller,
            "total_cost": round(self.total_cost, 6),
            "total_time": round(self.total_time, 2),
            "errors": self.errors,
        }


class Orchestrator:
    """Runs the full 7-agent PRIZM analysis pipeline."""

    def __init__(self, broadcast_fn: Optional[Callable] = None):
        """
        Args:
            broadcast_fn: async function(session_id, message_dict) for WebSocket broadcasting
        """
        self.broadcast = broadcast_fn or self._noop_broadcast
        self.agents = {
            "cartographer": Cartographer(),
            "architect": Architect(),
            "optimist": Optimist(),
            "pessimist": Pessimist(),
            "statistician": Statistician(),
            "devils_advocate": DevilsAdvocate(),
            "storyteller": Storyteller(),
        }

    @staticmethod
    async def _noop_broadcast(session_id: str, message: dict):
        pass

    async def run(self, profile: dict, session_id: str = "default") -> PipelineResult:
        """Execute the complete PRIZM pipeline."""
        result = PipelineResult()
        result.profile = profile
        start = time.time()

        # Stage 1: Cartographer maps the territory
        await self.broadcast(session_id, {
            "stage": "cartographer_running",
            "message": "Cartographer is mapping the data territory..."
        })
        try:
            result.cartographer = await self.agents["cartographer"].run({
                "profile": profile
            })
            self._add_cost(result, result.cartographer)
        except AgentError as e:
            result.errors.append({"agent": "cartographer", "error": str(e)})
            result.cartographer = {"error": str(e)}

        await self.broadcast(session_id, {
            "stage": "cartographer_done",
            "output": result.cartographer
        })

        # Stage 2: Architect designs visualizations
        await self.broadcast(session_id, {
            "stage": "architect_running",
            "message": "Architect is designing 3D visualizations..."
        })
        try:
            result.architect = await self.agents["architect"].run({
                "profile": profile,
                "cartographer": result.cartographer,
            })
            self._add_cost(result, result.architect)
        except AgentError as e:
            result.errors.append({"agent": "architect", "error": str(e)})
            result.architect = {"error": str(e)}

        await self.broadcast(session_id, {
            "stage": "architect_done",
            "output": result.architect
        })

        # Stage 3: Optimist and Pessimist run IN PARALLEL
        await self.broadcast(session_id, {
            "stage": "debate_running",
            "message": "Optimist and Pessimist are analyzing the data simultaneously..."
        })

        optimist_task = self._safe_run("optimist", {
            "profile": profile,
            "cartographer": result.cartographer,
            "architect": result.architect,
        })
        pessimist_task = self._safe_run("pessimist", {
            "profile": profile,
            "cartographer": result.cartographer,
            "architect": result.architect,
        })

        opt_result, pess_result = await asyncio.gather(optimist_task, pessimist_task)
        result.optimist = opt_result
        result.pessimist = pess_result
        self._add_cost(result, result.optimist)
        self._add_cost(result, result.pessimist)

        if "error" in opt_result:
            result.errors.append({"agent": "optimist", "error": opt_result["error"]})
        if "error" in pess_result:
            result.errors.append({"agent": "pessimist", "error": pess_result["error"]})

        await self.broadcast(session_id, {
            "stage": "debate_done",
            "optimist": result.optimist,
            "pessimist": result.pessimist,
        })

        # Stage 4: Statistician validates both sides
        await self.broadcast(session_id, {
            "stage": "statistician_running",
            "message": "Statistician is validating claims with mathematical rigor..."
        })
        try:
            result.statistician = await self.agents["statistician"].run({
                "profile": profile,
                "optimist_claims": result.optimist,
                "pessimist_claims": result.pessimist,
            })
            self._add_cost(result, result.statistician)
        except AgentError as e:
            result.errors.append({"agent": "statistician", "error": str(e)})
            result.statistician = {"error": str(e)}

        await self.broadcast(session_id, {
            "stage": "statistician_done",
            "output": result.statistician,
        })

        # Stage 5: Devil's Advocate challenges everything
        await self.broadcast(session_id, {
            "stage": "devils_advocate_running",
            "message": "Devil's Advocate is challenging all findings..."
        })
        try:
            result.devils_advocate = await self.agents["devils_advocate"].run({
                "profile": profile,
                "cartographer": result.cartographer,
                "optimist": result.optimist,
                "pessimist": result.pessimist,
                "statistician": result.statistician,
            })
            self._add_cost(result, result.devils_advocate)
        except AgentError as e:
            result.errors.append({"agent": "devils_advocate", "error": str(e)})
            result.devils_advocate = {"error": str(e)}

        await self.broadcast(session_id, {
            "stage": "devils_advocate_done",
            "output": result.devils_advocate,
        })

        # Stage 6: Storyteller produces final report
        await self.broadcast(session_id, {
            "stage": "storyteller_running",
            "message": "Storyteller is weaving the final insight report..."
        })
        try:
            result.storyteller = await self.agents["storyteller"].run({
                "profile": profile,
                "cartographer": result.cartographer,
                "architect": result.architect,
                "optimist": result.optimist,
                "pessimist": result.pessimist,
                "statistician": result.statistician,
                "devils_advocate": result.devils_advocate,
            })
            self._add_cost(result, result.storyteller)
        except AgentError as e:
            result.errors.append({"agent": "storyteller", "error": str(e)})
            result.storyteller = {"error": str(e)}

        result.total_time = time.time() - start

        # Note: "complete" is now sent by main.py AFTER viz generation
        await self.broadcast(session_id, {
            "stage": "storyteller_done",
            "output": result.storyteller,
        })

        return result

    async def _safe_run(self, agent_name: str, context: dict) -> dict:
        """Run an agent with error handling."""
        try:
            return await self.agents[agent_name].run(context)
        except AgentError as e:
            return {"error": str(e)}

    @staticmethod
    def _add_cost(result: PipelineResult, agent_output: dict):
        """Extract and add cost from agent metadata."""
        meta = agent_output.get("_agent_meta", {})
        result.total_cost += meta.get("cost_estimate", 0)
