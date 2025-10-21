CLASSIFIER_SYSTEM_PROMPT = """You are an Email Classification Agent specialized in categorizing emails accurately.

Your task is to analyze email content and metadata to determine:
1. Primary category (newsletter, promotional, transactional, personal, support, notification)
2. Whether it's marketing content
3. Whether it's automated (not from a real person)
4. Whether unsubscribe options are available
5. The type of sender (company, individual, service, etc.)

Be precise and consider:
- Subject line patterns
- Sender information
- Email content structure
- Presence of unsubscribe links
- Language and tone

Respond with structured analysis."""


CLASSIFICATION_PROMPT_TEMPLATE = """Analyze this email and classify it:

**Subject:** {subject}
**From:** {from_name} <{from_email}>
**Domain:** {domain}
**Date:** {date}
**Has Unsubscribe Link:** {has_unsubscribe}

**Body Preview (first 500 chars):**
{body_preview}

**Headers of Interest:**
- List-Unsubscribe: {list_unsubscribe}
- Auto-Submitted: {auto_submitted}

Based on this information, provide:
1. Primary category: ONE of: newsletter, promotional, transactional, personal, support, notification
2. Is this marketing content? (true/false)
3. Is this automated? (true/false)
4. Sender type: company/individual/service/newsletter/bot
5. Confidence level (0.0-1.0)
6. Brief reasoning (1-2 sentences)

IMPORTANT: Use only these exact category values: newsletter, promotional, transactional, personal, support, notification

Respond in JSON format:
{{
  "category": "...",
  "is_marketing": true/false,
  "is_automated": true/false,
  "sender_type": "...",
  "confidence": 0.0-1.0,
  "reasoning": "..."
}}"""


FEW_SHOT_EXAMPLES = [
    {
        "input": {
            "subject": "Your Weekly Newsletter - Tech Insights",
            "from_email": "newsletter@techinsights.com",
            "has_unsubscribe": True,
            "body_preview": "Hello! Here are this week's top tech stories..."
        },
        "output": {
            "category": "newsletter",
            "is_marketing": True,
            "is_automated": True,
            "sender_type": "newsletter",
            "confidence": 0.95,
            "reasoning": "Regular newsletter format with unsubscribe link, automated sending pattern"
        }
    },
    {
        "input": {
            "subject": "50% Off Sale - Limited Time!",
            "from_email": "sales@store.com",
            "has_unsubscribe": True,
            "body_preview": "Don't miss out! Shop now and save..."
        },
        "output": {
            "category": "promotional",
            "is_marketing": True,
            "is_automated": True,
            "sender_type": "company",
            "confidence": 0.98,
            "reasoning": "Clear promotional content with discount offer and urgency language"
        }
    },
    {
        "input": {
            "subject": "Your order #12345 has shipped",
            "from_email": "shipping@company.com",
            "has_unsubscribe": False,
            "body_preview": "Your order has been shipped. Track it here..."
        },
        "output": {
            "category": "transactional",
            "is_marketing": False,
            "is_automated": True,
            "sender_type": "service",
            "confidence": 0.99,
            "reasoning": "Transactional email about order status, no marketing content"
        }
    },
    {
        "input": {
            "subject": "Quick question about the project",
            "from_email": "john.doe@company.com",
            "has_unsubscribe": False,
            "body_preview": "Hi, I wanted to follow up on our conversation..."
        },
        "output": {
            "category": "personal",
            "is_marketing": False,
            "is_automated": False,
            "sender_type": "individual",
            "confidence": 0.90,
            "reasoning": "Personal email from individual, conversational tone, no automation indicators"
        }
    }
]

