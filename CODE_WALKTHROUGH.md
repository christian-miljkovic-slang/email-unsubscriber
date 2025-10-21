# 🗺️ Code Walkthrough - Multi-Agent Email Unsubscriber

A guided tour through the codebase in logical reading order.

## 📋 Foundation & Configuration

### 1. `src/utils/config.py` - Configuration Management
- **Purpose**: Centralized configuration using Pydantic Settings
- **Key Features**:
  - Environment-based configuration (`.env` file)
  - Separate config classes: `ModelConfig`, `LiteLLMConfig`, `MCPConfig`, `AppConfig`
  - Each agent can use a different model via environment variables
- **Important**: `EMAIL_READER_MODEL`, `CLASSIFIER_MODEL`, `DECISION_MODEL`, etc.

### 2. `src/utils/logging.py` - Structured Logging
- **Purpose**: Observability through structured logging
- **Key Features**:
  - Uses `structlog` for structured JSON logs
  - Decorators: `@log_execution`, `@log_errors`, `@track_performance`
  - Automatic function call tracking
- **Pattern**: Decorator Pattern for cross-cutting concerns

---

## 📦 Data Models (Schemas)

### 3. `src/schemas/base.py` - Core Data Types
- **Purpose**: Foundation types used across the system
- **Key Models**:
  - `Email` - Basic email representation
  - `AgentMessage` - Messages between agents
  - `ToolResult` - Tool execution results
  - `WorkflowState` - Orchestration state
- **Note**: All data passing between components uses these types

### 4. `src/schemas/email.py` - Email Models
- **Purpose**: Detailed email representation
- **Key Models**:
  - `Email` - Full email with metadata
  - `EmailAddress` - Structured email addresses
  - `UnsubscribeInfo` - Detected unsubscribe mechanisms
  - `EmailFilter` - Query parameters for fetching
  - `EmailBatch` - Collection of emails
- **Important**: Includes unsubscribe method detection (mailto, link, List-Unsubscribe header)

### 5. `src/schemas/classification.py` - Classification & Profiles
- **Purpose**: Email categorization and sender analysis
- **Key Models**:
  - `ClassificationResult` - Email category, confidence, reasoning
  - `SenderProfile` - Sender history and patterns
  - `SenderPattern` - Behavioral patterns (frequency, topics)
  - `SenderAnalysis` - Analysis with recommendations
- **Key Metrics**: Read rate, engagement score, frequency per week

### 6. `src/schemas/decision.py` - Decision Models
- **Purpose**: Unsubscribe decision tracking
- **Key Models**:
  - `UnsubscribeDecision` - Decision with confidence and reasoning
  - `DecisionType` - Enum: UNSUBSCRIBE, KEEP, REVIEW, DEFER
  - `UserPreference` - Learned preferences
  - `UserFeedback` - User corrections for learning
- **Important**: Vector embeddings for similarity search

### 7. `src/schemas/unsubscribe.py` - Unsubscribe Results
- **Purpose**: Track automation execution
- **Key Models**:
  - `UnsubscribeResult` - Full execution result
  - `UnsubscribeStep` - Individual action in workflow
  - `UnsubscribeStrategy` - Method used (mailto, link, form)
  - `UnsubscribeStatus` - SUCCESS, FAILED, REQUIRES_HUMAN
- **Important**: Audit trail for all automated actions

---

## 🤖 LLM Providers (Models)

### 8. `src/models/base.py` - Provider Interface
- **Purpose**: Protocol defining LLM provider contract
- **Key Methods**:
  - `chat()` - Synchronous completion
  - `chat_with_response()` - With full metadata
  - `achat()` - Async completion
- **Pattern**: Protocol (structural subtyping) for flexibility

### 9. `src/models/litellm_provider.py` - LiteLLM Integration
- **Purpose**: Unified access to 100+ LLM providers
- **Key Features**:
  - Automatic retries with exponential backoff
  - Fallback model support
  - Cost tracking per request
  - OpenRouter, Anthropic, Ollama, OpenAI support
- **Important**: Single interface for any OpenAI-compatible API

### 10. `src/models/registry.py` - Model Registry
- **Purpose**: Map agent roles to configured models
- **Key Features**:
  - `get_model_for_agent("classifier")` - Returns configured model
  - Model aliases: "fast", "smart", "reasoning", "local"
  - Per-agent model configuration
- **Usage**: `model = get_model_for_agent("email_reader")`

### 11. `src/models/anthropic_provider.py` - Anthropic Computer-Use
- **Purpose**: Direct Anthropic integration for browser automation
- **Key Features**:
  - Computer-use tools (screen, mouse, keyboard)
  - Tool call handling
  - Screenshot analysis
- **Important**: Powers the unsubscribe automation

---

## 🔧 Tools & External Integrations

### 12. `src/tools/base.py` - Tool Protocol
- **Purpose**: Standard interface for all tools
- **Key Methods**:
  - `execute()` - Synchronous execution
  - `aexecute()` - Async execution
- **Pattern**: Protocol for tool abstraction

### 13. `src/tools/factory.py` - Tool Factory
- **Purpose**: Dynamic tool instantiation
- **Key Methods**:
  - `ToolFactory.register()` - Register new tool
  - `ToolFactory.create()` - Create tool instance
- **Pattern**: Factory Pattern for extensibility

### 14. `src/tools/mcp_client.py` - Gmail MCP Adapter ⭐
- **Purpose**: Communicate with Gmail MCP server
- **Key Features**:
  - Manages subprocess communication (stdio)
  - Sends JSON-RPC requests
  - Parses Gmail API responses
  - Converts to Email objects
- **Pattern**: Adapter Pattern (external protocol → internal schema)
- **Methods**: `list_emails()`, `get_email()`, `mark_as_read()`

### 15. `src/tools/computer_use.py` - Computer Control
- **Purpose**: Execute physical computer actions
- **Key Features**:
  - Screenshot capture
  - Mouse movement and clicks
  - Keyboard input
  - Scrolling
- **Important**: Used by unsubscribe agent for automation

### 16. `src/utils/email_parser.py` - Email Parsing
- **Purpose**: Extract structured data from email content
- **Key Features**:
  - HTML to text conversion
  - Link extraction
  - Unsubscribe link detection (multiple patterns)
  - List-Unsubscribe header parsing
- **Important**: Identifies unsubscribe mechanisms automatically

---

## 💾 Memory & Persistence

### 17. `src/memory/vector_store.py` - Vector Database
- **Purpose**: ChromaDB wrapper for similarity search
- **Key Methods**:
  - `add_document()` - Store with embeddings
  - `query()` - Similarity search
  - `update_document()`, `delete_document()`
- **Pattern**: Repository Pattern
- **Important**: Enables preference learning through similarity

### 18. `src/memory/preference_repository.py` - Preference Management
- **Purpose**: Manage user preferences and learn from feedback
- **Key Features**:
  - Store preferences with vector embeddings
  - Find similar past decisions
  - Learn from user corrections
  - Update preferences based on feedback
- **Methods**: `add_preference()`, `find_similar_preferences()`, `learn_from_feedback()`

### 19. `src/memory/sender_repository.py` - Sender Profiles
- **Purpose**: Track sender history and patterns
- **Key Features**:
  - Persistent JSON storage
  - Engagement metrics calculation
  - Frequency tracking
  - Behavior pattern analysis
- **Methods**: `create_profile()`, `update_profile()`, `get_high_frequency_senders()`

---

## 🤖 Agents (Core Intelligence)

### 20. `src/agents/base.py` - Base Agent ⭐
- **Purpose**: Abstract base class for all agents
- **Key Features**:
  - **ReAct Loop**: Thought → Action → Observation → repeat
  - Abstract methods to override
  - Conversation history tracking
  - Max iteration limits
- **Pattern**: Strategy + Command patterns
- **Methods to Override**:
  - `_generate_thought()` - Decide what to do
  - `_select_action()` - Choose action
  - `_execute_action()` - Execute action
  - `_observe()` - Interpret results
  - `_should_continue()` - Continue or stop

### 21. `src/agents/email_reader.py` - Email Reader Agent ⭐
- **Purpose**: Fetch emails from Gmail via MCP
- **Key Features**:
  - Uses MCPClient to communicate with Gmail
  - Implements ReAct loop for fetching
  - Handles retries on failure
  - Returns EmailBatch
- **Public Method**: `fetch_emails(unread_only, max_results, label_ids)`
- **Note**: Entry point for email ingestion

### 22. `src/agents/classifier.py` - Classifier Agent
- **Purpose**: Categorize emails into types
- **Key Features**:
  - LLM-based classification with prompts
  - Rule-based fallback if LLM fails
  - Categories: newsletter, promotional, transactional, personal
  - Identifies marketing vs. non-marketing
- **Public Method**: `classify(email) -> ClassificationResult`
- **Uses**: `src/prompts/classifier.py` for prompts

### 23. `src/agents/sender_profile.py` - Sender Profile Agent
- **Purpose**: Analyze sender behavior and history
- **Key Features**:
  - Updates sender repository with each email
  - Calculates engagement metrics
  - Identifies patterns (frequency, send times)
  - Provides recommendations
- **Public Method**: `analyze(email, classification) -> SenderAnalysis`
- **Metrics**: Read rate, engagement score, frequency per week

### 24. `src/agents/should_unsubscribe.py` - Decision Agent ⭐⭐
- **Purpose**: Decide whether to unsubscribe (THE BRAIN)
- **Key Features**:
  - Queries vector memory for similar decisions
  - Considers classification + sender profile + preferences
  - Makes decision with confidence score
  - Learns from user feedback
  - LLM-based with rule-based fallback
- **Public Methods**:
  - `decide(email, classification, sender_analysis) -> UnsubscribeDecision`
  - `provide_feedback()` - Learn from corrections
- **Important**: This is where AI learning happens

### 25. `src/agents/unsubscribe.py` - Unsubscribe Agent
- **Purpose**: Orchestrate unsubscribe execution
- **Key Features**:
  - Determines unsubscribe strategy
  - Delegates to strategy executor
  - Handles dry-run mode
  - Uses computer-use model for complex flows
- **Public Method**: `unsubscribe(email, dry_run) -> UnsubscribeResult`
- **Safety**: Dry-run mode, human-in-loop for uncertain cases

### 26. `src/agents/unsubscribe_strategies.py` - Unsubscribe Strategies
- **Purpose**: Different unsubscribe flow implementations
- **Key Strategies**:
  - **mailto**: Open email client
  - **one-click**: Open link and confirm
  - **form**: Navigate form (requires computer-use)
  - **preference_center**: Complex multi-step
- **Pattern**: Strategy Pattern
- **Safety**: CAPTCHA detection, screenshot verification

---

## 📝 Prompts (LLM Guidance)

### 27. `src/prompts/classifier.py` - Classification Prompts
- **Purpose**: Guide LLM for email classification
- **Contents**:
  - System prompt defining task
  - Prompt template with variables
  - Few-shot examples
- **Important**: Examples teach the LLM expected behavior

### 28. `src/prompts/decision.py` - Decision Prompts
- **Purpose**: Guide LLM for unsubscribe decisions
- **Contents**:
  - System prompt with decision criteria
  - Template incorporating all context
  - Few-shot examples of good decisions
- **Important**: Teaches thoughtful decision-making

---

## 🎭 Orchestration (The Conductor)

### 29. `src/orchestration/state.py` - Workflow State
- **Purpose**: Define state structure for LangGraph
- **Key Fields**:
  - `emails` - List of emails to process
  - `classifications` - Results per email
  - `sender_analyses` - Profiles per email
  - `decisions` - Decisions per email
  - `unsubscribe_results` - Execution results
  - `errors` - Error tracking
  - `human_feedback_required` - Emails needing review
- **Pattern**: TypedDict for LangGraph state

### 30. `src/orchestration/workflow.py` - LangGraph Orchestration ⭐⭐⭐
- **Purpose**: Coordinate all agents in workflow
- **Key Features**:
  - LangGraph StateGraph with nodes and edges
  - Conditional routing based on decisions
  - Error handling and retry logic
  - State checkpointing for resumption
- **Pattern**: Mediator Pattern (coordinates agents)
- **Workflow**:
  ```
  fetch_emails → classify_email → profile_sender → 
  make_decision → [if UNSUBSCRIBE] → execute_unsubscribe → 
  complete_workflow
  ```
- **Methods**:
  - `_fetch_emails_node()` - Fetch emails
  - `_classify_email_node()` - Classify current email
  - `_profile_sender_node()` - Profile sender
  - `_make_decision_node()` - Decide action
  - `_execute_unsubscribe_node()` - Execute if needed
  - `_route_after_decision()` - Route based on decision
- **Public Method**: `run(max_emails, dry_run) -> Dict`

---

## 🚀 Application Entry Point

### 31. `src/main.py` - CLI Application ⭐⭐⭐
- **Purpose**: Command-line interface to run the system
- **Commands**:
  - `run` - Execute workflow
  - `review` - Review decisions (coming soon)
  - `status` - Show configuration
- **Key Functions**:
  - `run_workflow()` - Instantiate workflow and execute
  - `show_status()` - Display config
- **Usage**:
  ```bash
  python src/main.py run --max-emails 10 --dry-run
  python src/main.py run --output results.json
  python src/main.py status
  ```
- **Note**: START HERE to run the system

---

## 🧪 Testing Structure

### 32. Test Organization
```
tests/
├── phase1/  # Foundation (17 tests)
│   ├── test_config.py
│   ├── test_logging.py
│   ├── test_tool_factory.py
│   ├── test_litellm_provider.py
│   ├── test_model_registry.py
│   └── test_schemas.py
├── phase2/  # Gmail MCP (19 tests)
│   ├── test_email_parser.py
│   ├── test_mcp_client.py
│   ├── test_email_reader_agent.py
│   └── test_email_schemas.py
├── phase3/  # Classification (15 tests)
│   ├── test_classifier.py
│   ├── test_sender_repository.py
│   └── test_sender_profile_agent.py
├── phase4/  # Decision Engine (18 tests)
│   ├── test_vector_store.py
│   ├── test_preference_repository.py
│   └── test_should_unsubscribe_agent.py
├── phase5/  # Unsubscribe (14 tests)
│   ├── test_computer_use.py
│   ├── test_unsubscribe_strategies.py
│   └── test_unsubscribe_agent.py
└── phase6/  # Orchestration (8 tests)
    ├── test_workflow.py
    └── test_main.py
```

**Total: 91+ tests** organized by implementation phase

---

## 📊 Data Flow Diagram

```
User runs main.py
    ↓
workflow.py (LangGraph StateGraph)
    ↓
┌─────────────────────────────────┐
│  FOR EACH EMAIL IN BATCH:      │
│                                 │
│  1. email_reader.py             │
│     └→ mcp_client.py            │
│        └→ Gmail MCP Server      │
│           └→ Gmail API          │
│                                 │
│  2. classifier.py               │
│     └→ litellm_provider.py      │
│        └→ OpenRouter/LLM        │
│                                 │
│  3. sender_profile.py           │
│     └→ sender_repository.py     │
│        └→ JSON file             │
│                                 │
│  4. should_unsubscribe.py       │
│     ├→ vector_store.py          │
│     │  └→ ChromaDB              │
│     └→ litellm_provider.py      │
│        └→ LLM for decision      │
│                                 │
│  5. IF decision = UNSUBSCRIBE:  │
│     unsubscribe.py              │
│     └→ unsubscribe_strategies.py│
│        └→ computer_use.py       │
│           └→ Browser/Screen     │
│                                 │
└─────────────────────────────────┘
    ↓
Results returned to user
```

---

## 🎯 Design Patterns Map

| Pattern | Location | Purpose |
|---------|----------|---------|
| **Factory** | `models/registry.py`<br>`tools/factory.py` | Create instances dynamically |
| **Adapter** | `tools/mcp_client.py`<br>`models/litellm_provider.py` | Convert external interfaces |
| **Strategy** | All agents<br>`unsubscribe_strategies.py` | Interchangeable algorithms |
| **Command** | `agents/base.py` (AgentAction) | Encapsulate actions |
| **Repository** | `memory/*_repository.py` | Abstract data persistence |
| **Mediator** | `orchestration/workflow.py` | Coordinate agents |
| **Observer** | Logging decorators<br>LangGraph state | Monitor events |
| **Decorator** | `utils/logging.py` | Add cross-cutting concerns |

---

## 🚀 Quick Navigation Guide

### Starting Points
- **Run the system**: `src/main.py`
- **Understand orchestration**: `src/orchestration/workflow.py`
- **See simplest agent**: `src/agents/email_reader.py`
- **See complex agent**: `src/agents/should_unsubscribe.py`
- **Configure everything**: `src/utils/config.py` + `.env`

### Common Paths
- **Add new agent**: Inherit from `src/agents/base.py`
- **Add new tool**: Implement `src/tools/base.py` protocol
- **Change models**: Update `.env` variables
- **Add unsubscribe strategy**: Extend `src/agents/unsubscribe_strategies.py`
- **Adjust prompts**: Edit files in `src/prompts/`

### Debugging
- **Check logs**: Structured JSON logs show execution flow
- **Test specific phase**: `pytest tests/phase{N}/ -v`
- **Dry-run mode**: Add `--dry-run` flag to avoid real unsubscribes
- **Status check**: `python src/main.py status`

---

## 📚 Reading Order for Deep Dive

**Beginner Path** (understand basics):
1. `src/main.py` - See how it all starts
2. `src/orchestration/workflow.py` - See agent coordination
3. `src/agents/email_reader.py` - Simplest agent example
4. `src/schemas/email.py` - Understand data structures

**Intermediate Path** (understand architecture):
1. `src/agents/base.py` - Learn ReAct pattern
2. `src/agents/classifier.py` - See LLM integration
3. `src/memory/vector_store.py` - Understand learning
4. `src/tools/mcp_client.py` - See external integration

**Advanced Path** (understand implementation):
1. `src/agents/should_unsubscribe.py` - Complex decision logic
2. `src/agents/unsubscribe_strategies.py` - Strategy pattern
3. `src/models/litellm_provider.py` - Model flexibility
4. All design patterns in action

---

## 💡 Key Insights

1. **Modularity**: Each agent is independent, testable, and replaceable
2. **Flexibility**: Swap models without touching code (LiteLLM)
3. **Learning**: Vector memory enables preference evolution
4. **Safety**: Multiple checkpoints prevent unwanted actions
5. **Observability**: Structured logs track everything
6. **Extensibility**: Clear patterns make additions easy

---

## 🔗 Related Documentation

- **README.md** - Setup and usage guide
- **ARCHITECTURE.md** - Detailed system design
- **QUICKSTART.md** - 5-minute quick start
- **PROJECT_SUMMARY.md** - Implementation summary
- **.env.example** - Configuration template

---

**Last Updated**: Created during Phase 7 (Documentation)
**Total Lines of Code**: ~8,000+ across all modules
**Test Coverage**: 91+ tests across 6 phases
**Status**: Production-ready ✅

