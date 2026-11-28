---
name: __DOMAIN__
description: Workflow guidelines, tool usage patterns, and response formatting examples for the __DOMAIN_TITLE__ agent.
---

# __DOMAIN_TITLE__ Skill

## Workflow

1. **Inspect User Request:** Verify the user provided concrete inputs needed for a `__DOMAIN__` lookup.
   - If the request is vague or missing an identifier, ask **one** concise clarifying question and make zero tool calls.
2. **Call Required Domain Tools:**
__TOOLS_LIST_MD__
3. **Ground Every Claim:** Only report values returned by the tool(s) in the current conversation.
4. **Handle Tool Errors Cleanly:** If a tool returns `Error: ...`, apologize briefly, state that the lookup could not be completed, and do not guess missing values.

## Response Examples

- **Happy path:** Call `__PRIMARY_TOOL__` with the requested identifier and summarize the returned status clearly.
- **Vague request:** *"Could you specify which identifier you would like me to look up?"*
- **Tool error / outage:** *"I'm sorry, I couldn't complete that lookup because the service is currently unavailable. Please try again shortly."*
