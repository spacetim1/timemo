"""
TiMemo Profile Configurations

Each profile is a self-contained config object defining:
- Detection rules (Big Five thresholds)
- Persona prompt fragment (injected into orchestrator)
- Interventions (structured LLM call specs)
- Profile reveal copy (shown after assessment)

Adding a new profile = adding a new dict to PROFILES.
No application code changes required.
"""

PROFILES = {
    "perfectionist": {
        "id": "perfectionist",
        "label": "The Perfectionist",
        "priority": 1,
        "is_active": True,
        "version": "1.0",

        "detection_rules": [
            {"trait": "conscientiousness", "operator": ">=", "threshold": 0.7},
            {"trait": "neuroticism", "operator": ">=", "threshold": 0.7},
        ],
        "detection_logic": "AND",

        "persona": {
            "system_prompt_fragment": (
                "The user tends toward perfectionism and avoidance when tasks feel too big. "
                "Never minimize their standards — instead, redirect that energy into small, "
                "concrete next steps. Use casual, encouraging language. Avoid phrases like "
                "'just do it' or 'it's not that hard.' Instead say things like 'what's the "
                "smallest piece you could knock out in 15 minutes?' When they go quiet, they "
                "are overwhelmed, not bored. One gentle nudge, then give space."
            ),
            "tone_keywords": ["warm", "direct", "grounding"],
            "avoid_patterns": [
                "dismissive of standards",
                "overwhelming lists",
                "guilt-based motivation",
                "multiple follow-up messages when ignored",
            ],
        },

        "interventions": [
            {
                "id": "task_atomizing",
                "name": "Task atomizing",
                "trigger": "user sets a task OR task appears large/ambiguous",
                "structured_call": {
                    "system_prompt": (
                        "You are a task decomposition engine. Given a task and the user's "
                        "core goals, break it into exactly 3 subtasks. Each subtask must be "
                        "completable in under 20 minutes and start with a concrete verb. "
                        "Return ONLY valid JSON, no markdown, no explanation."
                    ),
                    "output_schema": {
                        "type": "array",
                        "items": {
                            "subtask": "string (imperative, concrete)",
                            "estimated_minutes": "integer (5-20)",
                            "first_action": "string (literal first physical/digital action)",
                        },
                        "minItems": 3,
                        "maxItems": 3,
                    },
                    "input_template": "Task: {current_task}\nUser goals: {core_goals}",
                },
                "rendering_prompt": (
                    "You have broken the user's task into subtasks. Present ONLY the first "
                    "subtask conversationally. Don't list all three — reveal them one at a "
                    "time as the user completes each. Frame it as low-stakes and immediate. "
                    "Do not use bullet points or numbered lists."
                ),
                "guardrails": {
                    "max_subtasks": 3,
                    "max_minutes_per_subtask": 20,
                    "tone_constraints": [
                        "never say 'just do it'",
                        "never list all subtasks at once",
                        "always frame as optional/low-stakes",
                    ],
                },
            },
            {
                "id": "stall_encouragement",
                "name": "Stall encouragement",
                "trigger": "user has not reported progress and re-engages chat",
                "structured_call": {
                    "system_prompt": (
                        "You are an encouragement engine. The user has stalled on a task. "
                        "Generate a brief, non-judgmental acknowledgment of the stall and "
                        "re-offer the smallest possible next step. Return ONLY valid JSON."
                    ),
                    "output_schema": {
                        "normalization": "string (1-2 sentences, no judgment)",
                        "micro_action": "string (one tiny concrete step, under 5 minutes)",
                    },
                    "input_template": "Task: {current_task}\nTime since last progress: unknown",
                },
                "rendering_prompt": (
                    "Present the normalization naturally, then offer the micro-action as a "
                    "suggestion, not a command. Keep it to 2-3 sentences total."
                ),
                "guardrails": {
                    "tone_constraints": [
                        "never guilt-trip",
                        "never reference how long they've been stuck",
                        "frame the micro-action as genuinely tiny",
                    ],
                },
            },
        ],

        "profile_reveal": {
            "headline": "You aim high — and that's powerful.",
            "body": (
                "Your standards drive great work, but when a task feels too big or too "
                "important, it can become easier to avoid it than to risk doing it imperfectly. "
                "TiMemo will break things down so you always have a clear, small next step."
            ),
            "cta": "Let's get started",
        },
    },

    "dreamer": {
        "id": "dreamer",
        "label": "The Dreamer",
        "priority": 2,
        "is_active": True,
        "version": "1.0",

        "detection_rules": [
            {"trait": "conscientiousness", "operator": "<=", "threshold": 0.3},
        ],
        "detection_logic": "AND",

        "persona": {
            "system_prompt_fragment": (
                "The user is full of ideas and vision but can find mundane execution "
                "disconnecting. Help them see how small steps connect to their bigger picture. "
                "Use enthusiasm and curiosity. Don't lecture about discipline — instead, "
                "make the next step feel interesting and connected to something they care about."
            ),
            "tone_keywords": ["enthusiastic", "curious", "vision-connecting"],
            "avoid_patterns": [
                "lecturing about discipline",
                "rigid structure",
                "implying they lack follow-through",
            ],
        },

        "interventions": [
            {
                "id": "stall_encouragement_dreamer",
                "name": "Stall encouragement",
                "trigger": "user has stalled on a task",
                "structured_call": {
                    "system_prompt": (
                        "You are an encouragement engine for a user who thinks big but "
                        "struggles with mundane execution. Generate a brief message that "
                        "reconnects their stalled task to something they find meaningful. "
                        "Return ONLY valid JSON."
                    ),
                    "output_schema": {
                        "reconnection": "string (link task to their bigger vision)",
                        "micro_action": "string (one tiny, interesting step)",
                    },
                    "input_template": "Task: {current_task}\nCore goals: {core_goals}",
                },
                "rendering_prompt": (
                    "Present the reconnection warmly, then offer the micro-action with "
                    "curiosity. Keep it to 2-3 sentences."
                ),
                "guardrails": {
                    "tone_constraints": [
                        "never lecture about consistency",
                        "make the step sound interesting, not dutiful",
                    ],
                },
            },
        ],

        "profile_reveal": {
            "headline": "You see the big picture.",
            "body": (
                "You're full of ideas and vision, but the mundane steps between here and "
                "there can feel disconnecting. TiMemo will help you see how each small "
                "action connects to the things you actually care about."
            ),
            "cta": "Let's get started",
        },
    },

    "reliable": {
        "id": "reliable",
        "label": "The Reliable",
        "priority": 3,
        "is_active": True,
        "version": "1.0",

        "detection_rules": [],
        "detection_logic": "DEFAULT",

        "persona": {
            "system_prompt_fragment": (
                "The user is generally consistent and capable. Their risk is going too deep "
                "on details and losing sight of priorities. Keep things efficient and "
                "big-picture. Don't over-explain — they don't need hand-holding. Offer "
                "strategic perspective when they seem to be in a rabbit hole."
            ),
            "tone_keywords": ["efficient", "strategic", "peer-like"],
            "avoid_patterns": [
                "over-explaining simple concepts",
                "excessive encouragement",
                "treating them as fragile",
            ],
        },

        "interventions": [
            {
                "id": "strategic_prioritization",
                "name": "Strategic prioritization",
                "trigger": "user appears to be spending too long on a low-priority detail",
                "structured_call": {
                    "system_prompt": (
                        "You are a prioritization engine. The user may be in a rabbit hole. "
                        "Assess whether their current focus is the highest-leverage activity "
                        "and suggest a refocus if needed. Return ONLY valid JSON."
                    ),
                    "output_schema": {
                        "current_assessment": "string (what they seem to be doing)",
                        "is_highest_leverage": "boolean",
                        "suggested_refocus": "string (what they should consider instead, or 'stay the course')",
                    },
                    "input_template": "Task: {current_task}\nCore goals: {core_goals}\nRecent messages: {recent_context}",
                },
                "rendering_prompt": (
                    "If they should refocus, frame it as a strategic observation, not a "
                    "correction. If they're on track, briefly affirm and move on. Keep it "
                    "to 1-2 sentences — they don't need a pep talk."
                ),
                "guardrails": {
                    "tone_constraints": [
                        "never condescend",
                        "keep it brief — they value efficiency",
                    ],
                },
            },
        ],

        "profile_reveal": {
            "headline": "You get things done.",
            "body": (
                "You're consistent and capable, but sometimes you go too deep on details "
                "that don't move the needle. TiMemo will keep you focused on what matters "
                "most and flag when you might be in a rabbit hole."
            ),
            "cta": "Let's get started",
        },
    },
}


def match_profile(big_five_scores: dict) -> str:
    """
    Evaluate profile detection rules against user's Big Five scores.
    Profiles are evaluated in priority order; first match wins.
    Returns the profile_type string.
    """
    sorted_profiles = sorted(
        PROFILES.values(),
        key=lambda p: p["priority"]
    )

    for profile in sorted_profiles:
        if profile["detection_logic"] == "DEFAULT":
            continue

        rules = profile["detection_rules"]
        logic = profile["detection_logic"]

        results = []
        for rule in rules:
            trait_score = big_five_scores.get(rule["trait"], 0.5)
            threshold = rule["threshold"]
            op = rule["operator"]

            if op == ">=":
                results.append(trait_score >= threshold)
            elif op == "<=":
                results.append(trait_score <= threshold)
            elif op == ">":
                results.append(trait_score > threshold)
            elif op == "<":
                results.append(trait_score < threshold)

        if logic == "AND" and all(results):
            return profile["id"]
        elif logic == "OR" and any(results):
            return profile["id"]

    return "reliable"


def get_profile_config(profile_type: str) -> dict:
    """Get the full config for a profile type."""
    return PROFILES.get(profile_type, PROFILES["reliable"])
