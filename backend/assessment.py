"""
BFI-10 Assessment

The BFI-10 (Rammstedt & John, 2007) uses 10 items to measure
the Big Five personality traits. Two items per trait, some reverse-scored.
Raw scores (2-10) are normalized to 0.0-1.0.
"""

# Each question: (text, trait, is_reversed)
BFI_10_QUESTIONS = [
    ("I see myself as someone who is reserved.",
     "extraversion", True),                          # Q1 (R)
    ("I see myself as someone who is generally trusting.",
     "agreeableness", False),                        # Q2 — NOTE: not reversed in BFI-10
    ("I see myself as someone who tends to be lazy.",
     "conscientiousness", True),                     # Q3 (R)
    ("I see myself as someone who is relaxed, handles stress well.",
     "neuroticism", True),                           # Q4 (R)
    ("I see myself as someone who has few artistic interests.",
     "openness", True),                              # Q5 (R)
    ("I see myself as someone who is outgoing, sociable.",
     "extraversion", False),                         # Q6
    ("I see myself as someone who tends to find fault with others.",
     "agreeableness", True),                         # Q7 (R)
    ("I see myself as someone who does a thorough job.",
     "conscientiousness", False),                    # Q8
    ("I see myself as someone who gets nervous easily.",
     "neuroticism", False),                          # Q9
    ("I see myself as someone who has an active imagination.",
     "openness", False),                             # Q10
]


def get_questions() -> list[dict]:
    """Return the BFI-10 questions for the frontend."""
    return [
        {"index": i, "text": q[0]}
        for i, q in enumerate(BFI_10_QUESTIONS)
    ]


def score_assessment(answers: list[int]) -> dict:
    """
    Score the BFI-10 assessment.

    Args:
        answers: List of 10 integers (1-5 Likert scale)

    Returns:
        Dict with normalized scores (0.0-1.0) for each trait
    """
    if len(answers) != 10:
        raise ValueError(f"Expected 10 answers, got {len(answers)}")

    for a in answers:
        if not (1 <= a <= 5):
            raise ValueError(f"Answer must be 1-5, got {a}")

    # Calculate raw scores per trait (each trait has 2 items)
    trait_scores = {
        "extraversion": 0,
        "agreeableness": 0,
        "conscientiousness": 0,
        "neuroticism": 0,
        "openness": 0,
    }

    for i, (text, trait, is_reversed) in enumerate(BFI_10_QUESTIONS):
        score = answers[i]
        if is_reversed:
            score = 6 - score  # Reverse: 1->5, 2->4, 3->3, 4->2, 5->1
        trait_scores[trait] += score

    # Normalize: raw range is 2-10, map to 0.0-1.0
    normalized = {}
    for trait, raw in trait_scores.items():
        normalized[trait] = round((raw - 2) / 8, 2)

    return normalized
