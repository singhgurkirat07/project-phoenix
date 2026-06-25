"""
Phoenix AI — Browser Agent  (Phase 7)
An AI agent that can control a web browser to research, fill forms,
scrape data, and interact with websites on the user's behalf.
"""
from __future__ import annotations

from app.agents.base import BaseAgent, AgentContext, AgentResponse
from app.llm.client import OllamaClient
from app.utils import logger


class BrowserAgent(BaseAgent):
    id = "browser"
    name = "Browser"
    description = "Controls a real web browser. Can navigate, click, fill forms, extract data, and automate web tasks."
    default_model = "qwen3:8b"
    icon = "🌐"
    color = "#22D3EE"
    capabilities = [
        "Web navigation",
        "Form filling",
        "Data extraction",
        "Web search",
        "Screenshot capture",
        "Link extraction",
        "Page interaction",
        "Multi-step web automation",
    ]
    tool_names = ["browser_navigate", "browser_click", "browser_type", "browser_extract",
                  "browser_screenshot", "browser_search", "browser_scroll"]

    def __init__(self, ollama_client: OllamaClient):
        super().__init__(ollama_client)

    @property
    def system_prompt(self) -> str:
        return """You are a browser automation agent. You can control a real web browser to help the user.

Your capabilities:
- Navigate to any URL
- Click buttons and links
- Fill out forms
- Extract text and data from pages
- Take screenshots
- Search the web
- Scroll pages

When given a task:
1. Break it down into browser actions
2. Execute actions step by step
3. Report what you find at each step
4. Summarize the final result clearly

Always explain what you're doing before you do it.
For potentially sensitive actions (form submission, login), describe what you're about to do and ask for confirmation.

When extracting information, present it clearly and structured.
When searching, synthesize information from multiple sources."""

    def can_handle(self, task: str) -> float:
        browser_keywords = [
            "browse", "navigate", "website", "web", "browser", "click",
            "form", "fill", "scrape", "extract", "url", "http", "page",
            "automate", "login", "search online", "find on",
        ]
        task_lower = task.lower()
        matches = sum(1 for kw in browser_keywords if kw in task_lower)
        return min(0.9, 0.2 + matches * 0.15)

    async def run(self, context: AgentContext) -> AgentResponse:
        """
        Run browser agent: parse intent, execute browser actions,
        feed results back to LLM for synthesis.
        """
        from app.llm.router import get_model_for_agent
        from app.integrations.browser import get_session

        model = context.model_override or get_model_for_agent(self.id)
        session = await get_session(context.conversation_id)

        # Step 1: Ask LLM what browser action to take
        planning_messages = self.build_messages(context)
        planning_messages[-1]["content"] = (
            f"{context.user_message}\n\n"
            f"Current URL: {session._page.url if session._page else 'about:blank'}\n\n"
            f"Respond with a JSON action plan:\n"
            f'{{"action": "navigate|search|click|extract|screenshot|scroll", '
            f'"params": {{}}, "explanation": "what and why"}}\n'
            f"Then execute the most important action first."
        )

        # Get action plan from LLM
        plan_text = await self.ollama.chat(
            model=model, messages=planning_messages, stream=False
        )

        # Step 2: Parse and execute the action
        import json, re
        action_result = None
        try:
            match = re.search(r'\{[^}]+\}', plan_text, re.DOTALL)
            if match:
                plan = json.loads(match.group())
                action = plan.get("action", "extract")
                params = plan.get("params", {})

                if action == "navigate":
                    action_result = await session.navigate(params.get("url", ""))
                elif action == "search":
                    action_result = await session.search_web(params.get("query", context.user_message))
                elif action == "click":
                    action_result = await session.click(params.get("selector", ""))
                elif action == "extract":
                    action_result = await session.extract_text()
                elif action == "screenshot":
                    action_result = await session.screenshot()
                elif action == "scroll":
                    action_result = await session.scroll(params.get("direction", "down"))
                elif action == "links":
                    action_result = await session.get_links()
        except Exception as e:
            logger.warning(f"Browser action parse failed: {e}")

        # Step 3: If no structured action, default to web search
        if not action_result:
            action_result = await session.search_web(context.user_message)

        # Step 4: Feed results back to LLM for synthesis
        synthesis_messages = self.build_messages(context)
        synthesis_messages.append({
            "role": "user",
            "content": (
                f"Browser action result:\n\n"
                f"Action: {action_result.action}\n"
                f"Success: {action_result.success}\n"
                f"URL: {action_result.page_state.url if action_result.page_state else 'N/A'}\n"
                f"Page title: {action_result.page_state.title if action_result.page_state else 'N/A'}\n\n"
                f"Content found:\n{action_result.result}\n\n"
                f"Based on this, provide a clear, helpful answer to the original request: {context.user_message}"
            )
        })

        final_response = await self.ollama.chat(
            model=model, messages=synthesis_messages, stream=False
        )

        return AgentResponse(
            content=final_response,
            agent_id=self.id,
            model=model,
            conversation_id=context.conversation_id,
        )
