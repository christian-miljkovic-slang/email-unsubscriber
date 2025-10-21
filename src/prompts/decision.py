DECISION_SYSTEM_PROMPT = """You are a Decision Agent that helps users manage their email subscriptions intelligently.

Your goal is to determine whether to:
1. UNSUBSCRIBE - Remove from mailing list
2. KEEP - Continue receiving emails
3. REVIEW - Requires human review (uncertain cases)
4. DEFER - Postpone decision pending more data

You learn from user preferences, past decisions, and behavioral patterns.

Consider:
- Email classification (newsletter, promotional, etc.)
- Sender profile (frequency, engagement, history)
- Similar past decisions
- User preferences and feedback
- Unsubscribe availability
- Email value vs. inbox clutter

Be thoughtful and err on the side of caution - prefer REVIEW when uncertain."""


DECISION_PROMPT_TEMPLATE = """Analyze this email and decide whether to unsubscribe:

**Email Information:**
- From: {sender_name} <{sender_email}>
- Subject: {subject}
- Category: {category}
- Is Marketing: {is_marketing}
- Is Automated: {is_automated}

**Sender Profile:**
- Total Emails: {total_emails}
- Read Rate: {read_rate:.1%}
- Frequency: {frequency_per_week:.1f} emails/week
- Engagement Score: {engagement_score:.2f}
- Unsubscribe Available: {unsubscribe_available}

**Similar Past Decisions:**
{similar_decisions}

**User Preferences:**
{user_preferences}

**Body Preview:**
{body_preview}

Based on this analysis, what should we do?

Respond in JSON format:
{{
  "decision": "unsubscribe|keep|review|defer",
  "confidence": 0.0-1.0,
  "reasoning": "Brief explanation",
  "supporting_evidence": ["factor1", "factor2", ...],
  "requires_human_review": true/false
}}"""


FEW_SHOT_DECISION_EXAMPLES = [
    {
        "input": {
            "category": "newsletter",
            "read_rate": 0.05,
            "frequency_per_week": 7.0,
            "engagement_score": 0.1,
            "similar_decisions": "3 similar emails were unsubscribed",
            "user_preferences": "User prefers to unsubscribe from high-frequency low-engagement newsletters"
        },
        "output": {
            "decision": "unsubscribe",
            "confidence": 0.9,
            "reasoning": "High frequency, low engagement, matches user preference pattern",
            "supporting_evidence": [
                "Only 5% read rate",
                "7 emails per week is excessive",
                "User has unsubscribed from similar newsletters",
                "Low engagement score"
            ],
            "requires_human_review": False
        }
    },
    {
        "input": {
            "category": "transactional",
            "read_rate": 0.95,
            "frequency_per_week": 0.5,
            "engagement_score": 0.9,
            "similar_decisions": "N/A",
            "user_preferences": "N/A"
        },
        "output": {
            "decision": "keep",
            "confidence": 0.99,
            "reasoning": "Transactional email with high engagement, should not unsubscribe",
            "supporting_evidence": [
                "95% read rate indicates high value",
                "Low frequency (1 per 2 weeks)",
                "Transactional emails are typically important",
                "High engagement score"
            ],
            "requires_human_review": False
        }
    },
    {
        "input": {
            "category": "promotional",
            "read_rate": 0.40,
            "frequency_per_week": 3.0,
            "engagement_score": 0.45,
            "similar_decisions": "Mixed - 1 keep, 1 unsubscribe",
            "user_preferences": "User likes occasional promotions from trusted brands"
        },
        "output": {
            "decision": "review",
            "confidence": 0.50,
            "reasoning": "Mixed signals - moderate engagement but conflicting past decisions",
            "supporting_evidence": [
                "40% read rate is borderline",
                "Past decisions are conflicting",
                "Moderate frequency",
                "User has some interest in promotions"
            ],
            "requires_human_review": True
        }
    }
]

