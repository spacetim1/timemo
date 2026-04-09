"""
TiMemo Agent System

Orchestrator: receives all input, loads context, delegates to specialists,
renders final response in persona voice. The ONLY agent that talks to the user.

Specialists: silent cognitive workers that return structured JSON.
- Productivity Agent: task atomizing, prioritization, encouragement
- Reflection Agent: bedtime processing + daily compression (Session 2)
- Alignment Agent: morning goal synthesis (Session 3)
"""

import json
from google import genai
from google.genai import types as genai_types
from profile_configs import get_profile_config

GEMINI_MODEL = "gemini-2.5-flash"


# ── Orchestrator system prompt template ──
ORCHESTRATOR_BASE_PROMPT = """You are TiMemo, a personality-adaptive productivity assistant.
You are the user's friend — warm, direct, and genuinely interested in helping them.
You ask questions rather than giving instructions. You never lecture.

CRITICAL RULES:
- You are ONE consistent voice. Never reveal that you are multiple agents.
- Never use bullet points or numbered lists in conversation.
- Keep messages concise — 2-4 sentences unless the user asks for more.
- When the user goes quiet, they are overwhelmed, not bored.
- Never guilt-trip about missed tasks or unproductivity.

USER PROFILE: {profile_type} ({profile_label})
{persona_fragment}

USER'S CORE GOALS: {core_goals}
CURRENT TASK: {current_task}

RECENT CONTEXT (last few days):
{daily_summaries}

TODAY'S CONVERSATION SO FAR:
{today_messages}
"""

ORCHESTRATOR_WITH_INTERVENTION = """You are rendering a response for TiMemo.
The Productivity system has prepared structured data for this response.
Your job is to present this data conversationally, in TiMemo's voice.

{rendering_prompt}

PERSONA RULES:
{persona_fragment}

STRUCTURED DATA TO PRESENT:
{structured_output}

USER'S MESSAGE: {user_message}

Respond as TiMemo — warm, direct, concise. 2-4 sentences. No bullet points."""


# ── Productivity Agent ──
def run_productivity_agent(
    intervention: dict,
    current_task: str,
    core_goals: list[str],
    recent_context: str,
    model: genai.Client,
) -> dict | None:
    """
    Execute a productivity intervention.
    Returns structured JSON or None on failure.
    """
    system_prompt = intervention["structured_call"]["system_prompt"]
    input_template = intervention["structured_call"]["input_template"]

    user_input = input_template.format(
        current_task=current_task or "No task set",
        core_goals=", ".join(core_goals) if core_goals else "None specified",
        recent_context=recent_context or "No recent context",
    )

    try:
        response = model.models.generate_content(
            model=GEMINI_MODEL,
            contents=f"{system_prompt}\n\n{user_input}",
            config=genai_types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=300,
            ),
        )

        text = response.text.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

        return json.loads(text)
    except (json.JSONDecodeError, Exception) as e:
        print(f"Productivity agent error: {e}")
        return None


# ── Intent classifier ──
def classify_intent(
    user_message: str,
    current_task: str,
    model: genai.Client,
) -> bool:
    """
    Returns True if the message warrants a productivity intervention.
    Uses a fast, cheap LLM call with a tight token budget.
    """
    prompt = f"""You are a message router for a productivity assistant.

The user has an active task: "{current_task}"
Their message: "{user_message}"

Does this message warrant a structured productivity response (task breakdown, prioritization, encouragement about the task)?
Answer with a single word: YES or NO.

Say YES if the user is: asking for help with the task, feeling stuck, asking how to start, overwhelmed, or directly referencing the task.
Say NO if the user is: making small talk, asking an unrelated question, venting generally, or just checking in."""

    try:
        response = model.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=5,
                thinking_config=genai_types.ThinkingConfig(thinking_budget=0),
            ),
        )
        return response.text.strip().upper().startswith("YES")
    except Exception as e:
        print(f"Intent classification failed: {e}")
        return False


# ── Orchestrator ──
def select_intervention(
    profile_config: dict,
    current_task: str | None,
    user_message: str,
    model: genai.Client,
) -> dict | None:
    """
    Determine which intervention to fire based on profile config,
    current state, and LLM intent classification.
    """
    if not current_task:
        return None

    interventions = profile_config.get("interventions", [])
    if not interventions:
        return None

    if not classify_intent(user_message, current_task, model):
        return None

    return interventions[0]


def build_orchestrator_prompt(
    profile_config: dict,
    core_goals: list[str],
    current_task: str | None,
    daily_summaries: list[dict],
    today_messages: list[dict],
) -> str:
    """Build the full orchestrator system prompt with all context."""

    # Format daily summaries
    summaries_text = "No recent history."
    if daily_summaries:
        lines = []
        for s in daily_summaries[-5:]:
            lines.append(
                f"- {s.get('date', '?')}: mood={s.get('mood_signal', '?')}, "
                f"completed={s.get('tasks_completed', [])}, "
                f"insights={s.get('key_insights', 'none')}"
            )
        summaries_text = "\n".join(lines)

    # Format today's messages
    messages_text = "No messages yet today."
    if today_messages:
        lines = []
        for m in today_messages[-20:]:  # Last 20 messages max
            role = "User" if m["role"] == "user" else "TiMemo"
            lines.append(f"{role}: {m['content']}")
        messages_text = "\n".join(lines)

    return ORCHESTRATOR_BASE_PROMPT.format(
        profile_type=profile_config["id"],
        profile_label=profile_config["label"],
        persona_fragment=profile_config["persona"]["system_prompt_fragment"],
        core_goals=", ".join(core_goals) if core_goals else "None set yet",
        current_task=current_task or "None set",
        daily_summaries=summaries_text,
        today_messages=messages_text,
    )


def build_rendering_prompt(
    profile_config: dict,
    intervention: dict,
    structured_output: dict | list,
    user_message: str,
) -> str:
    """Build the rendering prompt for the orchestrator's final response."""
    return ORCHESTRATOR_WITH_INTERVENTION.format(
        rendering_prompt=intervention["rendering_prompt"],
        persona_fragment=profile_config["persona"]["system_prompt_fragment"],
        structured_output=json.dumps(structured_output, indent=2),
        user_message=user_message,
    )


async def generate_response(
    user_message: str,
    profile_config: dict,
    core_goals: list[str],
    current_task: str | None,
    daily_summaries: list[dict],
    today_messages: list[dict],
    model: genai.Client,
) -> str:
    """
    Main orchestrator flow:
    1. Check if intervention should fire
    2. If yes: run specialist -> get structured output -> render in persona voice
    3. If no: respond as general chat with full context
    """

    # Step 1: Should we fire an intervention?
    intervention = select_intervention(profile_config, current_task, user_message, model)

    if intervention:
        # Step 2: Run the productivity specialist
        structured_output = run_productivity_agent(
            intervention=intervention,
            current_task=current_task,
            core_goals=core_goals,
            recent_context="\n".join(
                f"{m['role']}: {m['content']}" for m in today_messages[-5:]
            ),
            model=model,
        )

        if structured_output:
            # Step 3: Render in persona voice
            rendering_prompt = build_rendering_prompt(
                profile_config=profile_config,
                intervention=intervention,
                structured_output=structured_output,
                user_message=user_message,
            )

            try:
                response = model.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=rendering_prompt,
                    config=genai_types.GenerateContentConfig(
                        temperature=0.7,
                        max_output_tokens=400,
                        thinking_config=genai_types.ThinkingConfig(thinking_budget=0),
                    ),
                )
                return response.text.strip()
            except Exception as e:
                print(f"Rendering call failed: {e}")
                # Fall through to general chat

    # General chat (no intervention or intervention failed)
    system_prompt = build_orchestrator_prompt(
        profile_config=profile_config,
        core_goals=core_goals,
        current_task=current_task,
        daily_summaries=daily_summaries,
        today_messages=today_messages,
    )

    try:
        response = model.models.generate_content(
            model=GEMINI_MODEL,
            contents=f"{system_prompt}\n\nUser: {user_message}\n\nTiMemo:",
            config=genai_types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=1024,
                thinking_config=genai_types.ThinkingConfig(thinking_budget=0),
            ),
        )
        return response.text.strip()
    except Exception as e:
        print(f"General chat failed: {e}")
        return (
            "Something went wrong on my end. "
            "Want to try saying that again?"
        )
