# Multi-Agent Email Unsubscriber - Architecture Documentation

## System Overview

The Multi-Agent Email Unsubscriber is a sophisticated AI-powered system that autonomously manages email subscriptions using multiple specialized agents coordinated through LangGraph. The system learns user preferences over time and can automate the unsubscribe process using computer-use models.

## Design Principles

1. **Modularity**: Each agent is independent with clear responsibilities
2. **Flexibility**: Easy model swapping via LiteLLM
3. **Observability**: Comprehensive logging and state tracking
4. **Safety**: Human-in-the-loop for critical decisions
5. **Learning**: Persistent memory with vector database

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    LangGraph Orchestrator                    │
│                  (Workflow State Machine)                    │
└───┬─────────┬──────────┬─────────┬──────────┬───────────┬──┘
    │         │          │         │          │           │
    ▼         ▼          ▼         ▼          ▼           ▼
┌────────┐┌──────┐┌────────────┐┌─────────┐┌────────┐┌────────┐
│ Email  ││Class-││  Sender    ││Decision ││Unsub-  ││Conver- │
│ Reader ││ifier ││  Profile   ││  Agent  ││scribe  ││sational│
│ Agent  ││Agent ││  Agent     ││         ││Agent   ││Agent   │
└───┬────┘└───┬──┘└─────┬──────┘└────┬────┘└───┬────┘└───┬────┘
    │         │         │             │         │         │
    ▼         ▼         ▼             ▼         ▼         ▼
┌─────────────────────────────────────────────────────────────┐
│                      Shared Resources                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │LiteLLM   │  │ChromaDB  │  │Gmail MCP │  │Computer  │  │
│  │Provider  │  │Vector DB │  │Client    │  │Use Tools │  │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Agent Responsibilities

### 1. Email Reader Agent
**Purpose**: Retrieve and parse emails from Gmail

**Responsibilities**:
- Connect to Gmail via MCP protocol
- Fetch emails based on filters (unread, labels, date ranges)
- Parse email metadata, headers, and content
- Identify unsubscribe mechanisms
- Extract links and structured data

**Design Pattern**: Strategy Pattern (different fetching strategies)

**Key Files**:
- `src/agents/email_reader.py`
- `src/tools/mcp_client.py`
- `src/utils/email_parser.py`

### 2. Classifier Agent
**Purpose**: Categorize emails accurately

**Responsibilities**:
- Determine email category (newsletter, promotional, transactional, etc.)
- Identify marketing vs. non-marketing content
- Detect automated emails
- Classify sender type

**Design Pattern**: Strategy Pattern (LLM-based vs rule-based classification)

**Key Files**:
- `src/agents/classifier.py`
- `src/prompts/classifier.py`
- `src/schemas/classification.py`

### 3. Sender Profile Agent
**Purpose**: Analyze sender behavior patterns

**Responsibilities**:
- Track sender history across emails
- Calculate engagement metrics (read rate, star rate)
- Identify sending frequency patterns
- Build behavioral profiles
- Provide recommendations based on patterns

**Design Pattern**: Repository Pattern (persistent sender profiles)

**Key Files**:
- `src/agents/sender_profile.py`
- `src/memory/sender_repository.py`

### 4. Decision Agent (ShouldUnsubscribeAgent)
**Purpose**: Decide whether to unsubscribe from a sender

**Responsibilities**:
- Query vector memory for similar past decisions
- Consider classification, sender profile, and user preferences
- Make informed decision with confidence score
- Learn from user feedback
- Update preferences based on corrections

**Design Pattern**: ReAct Loop + Repository Pattern

**Key Files**:
- `src/agents/should_unsubscribe.py`
- `src/memory/vector_store.py`
- `src/memory/preference_repository.py`
- `src/prompts/decision.py`

### 5. Unsubscribe Agent
**Purpose**: Automate the unsubscribe process

**Responsibilities**:
- Determine unsubscribe strategy (mailto, link, form, etc.)
- Execute computer-use actions to navigate web pages
- Click buttons, fill forms, handle confirmation
- Detect CAPTCHAs and request human intervention
- Take screenshots for verification
- Report success/failure status

**Design Pattern**: Strategy Pattern (different unsubscribe strategies)

**Key Files**:
- `src/agents/unsubscribe.py`
- `src/agents/unsubscribe_strategies.py`
- `src/tools/computer_use.py`
- `src/models/anthropic_provider.py`

### 6. Conversational Agent
**Purpose**: User interface and feedback collection

**Responsibilities**:
- Present decisions to user in natural language
- Collect feedback on agent decisions
- Handle human-in-the-loop checkpoints
- Format reports and summaries

**Status**: Designed but not fully implemented (extensibility point)

## Design Patterns Implementation

### Factory Pattern
**Location**: `src/models/registry.py`, `src/tools/factory.py`

**Purpose**: Create model and tool instances dynamically

**Usage**:
```python
model = get_model_for_agent("classifier")
tool = ToolFactory.create("mcp_client")
```

### Adapter Pattern
**Location**: `src/tools/mcp_client.py`, `src/models/litellm_provider.py`

**Purpose**: Normalize interfaces for external services

**Example**: MCP Client adapts Gmail MCP Server protocol to our Email schema

### Strategy Pattern
**Location**: All agents, `src/agents/unsubscribe_strategies.py`

**Purpose**: Encapsulate different algorithms (classification, unsubscribe methods)

**Example**: Different unsubscribe strategies (mailto, one-click, form)

### Command Pattern
**Location**: `src/agents/base.py` (AgentAction)

**Purpose**: Encapsulate agent actions as objects

**Example**: Actions in ReAct loop are command objects

### Repository Pattern
**Location**: `src/memory/sender_repository.py`, `src/memory/preference_repository.py`

**Purpose**: Abstract data persistence and retrieval

**Example**: Sender profiles and preferences stored/queried via repositories

### Mediator Pattern
**Location**: `src/orchestration/workflow.py`

**Purpose**: Coordinate communication between agents

**Example**: LangGraph workflow mediates all agent interactions

### Observer Pattern
**Location**: Logging decorators, LangGraph state transitions

**Purpose**: Monitor and react to system events

**Example**: Logging decorators observe function execution

### Decorator Pattern
**Location**: `src/utils/logging.py`

**Purpose**: Add cross-cutting concerns (logging, performance tracking)

**Example**: `@log_execution`, `@track_performance`, `@log_errors`

## Data Flow

### Full Workflow Sequence

1. **Email Fetching**:
   - EmailReaderAgent → Gmail MCP → Raw emails
   - Parse emails → Extract metadata → Identify unsubscribe links

2. **Classification**:
   - ClassifierAgent → LLM/Rules → EmailCategory
   - Store classification result in workflow state

3. **Sender Profiling**:
   - SenderProfileAgent → SenderRepository → Sender history
   - Calculate metrics → Update profile → Recommendation

4. **Decision Making**:
   - DecisionAgent → Vector memory query → Similar decisions
   - Consider all factors → Make decision → Store in vector DB

5. **Unsubscribe Execution** (if decision = unsubscribe):
   - UnsubscribeAgent → Determine strategy
   - Execute strategy → Computer-use actions
   - Verify result → Report status

6. **Feedback Loop**:
   - User reviews decision → Provides feedback
   - DecisionAgent → Update vector memory
   - Learn new preference patterns

## State Management

### WorkflowState Structure
```python
{
    "emails": [...],                    # List of email dictionaries
    "current_email_index": 0,           # Current processing position
    "classifications": {...},           # email_id → classification
    "sender_analyses": {...},           # email_id → sender analysis
    "decisions": {...},                 # email_id → decision
    "unsubscribe_results": {...},       # email_id → unsubscribe result
    "errors": [...],                    # List of error objects
    "human_feedback_required": [...],   # email_ids needing review
    "completed_email_ids": [...],       # Successfully processed
    "workflow_metadata": {...}          # Configuration and metadata
}
```

### State Persistence
- LangGraph checkpointer enables workflow resumption
- Vector database stores long-term preferences
- Sender repository persists profiles across runs

## Model Configuration

### LiteLLM Integration
Models configured per agent via environment variables:

```bash
EMAIL_READER_MODEL=openrouter/anthropic/claude-3.5-sonnet
CLASSIFIER_MODEL=openrouter/meta-llama/llama-3.1-8b-instruct
DECISION_MODEL=openrouter/anthropic/claude-3.5-sonnet
```

### Model Swapping
Change models by updating config - no code changes required:

```bash
# Switch to local Ollama
CLASSIFIER_MODEL=ollama/llama3

# Mix providers
EMAIL_READER_MODEL=openrouter/anthropic/claude-3.5-sonnet
CLASSIFIER_MODEL=ollama/llama3
DECISION_MODEL=openai/gpt-4o
```

## Testing Strategy

### Unit Tests
- Each component tested in isolation
- Mock external dependencies (LLM, MCP, database)
- Located in `tests/phase{N}/test_{component}.py`

### Integration Tests
- Test agent coordination
- Use test data and mocked services
- Verify data flows between components

### End-to-End Tests
- Full workflow execution
- Can use dry-run mode for safety
- Located in `tests/phase6/`

### Running Tests
```bash
# All tests
pytest

# Specific phase
pytest tests/phase1/

# With coverage
pytest --cov=src --cov-report=html
```

## Error Handling

### Retry Logic
- LiteLLM: Automatic retries with exponential backoff
- Agents: Max iterations prevent infinite loops
- Workflow: Checkpoint states for resumption

### Human-in-the-Loop
- Uncertain decisions flagged for review
- CAPTCHAs pause automation
- Error threshold triggers human notification

### Graceful Degradation
- LLM failure → Rule-based fallback
- MCP connection failure → Queue for retry
- Unsubscribe failure → Mark for manual handling

## Performance Considerations

### Optimization Strategies
1. **Parallel Processing**: Process multiple emails concurrently (future)
2. **Caching**: LiteLLM prompt caching for repeated patterns
3. **Lazy Loading**: Load agent models only when needed
4. **Batch Processing**: Group similar operations

### Resource Management
- ChromaDB: Local persistence, low memory footprint
- LiteLLM: Connection pooling and retry management
- MCP: Subprocess lifecycle management

## Security Considerations

1. **API Keys**: Stored in .env, never committed
2. **MCP Isolation**: Gmail operations in separate process
3. **Dry Run Mode**: Test without actual unsubscribes
4. **Confirmation**: Human approval for critical actions
5. **Logging**: No sensitive data in logs (email content truncated)

## Extensibility

### Adding New Agents
1. Inherit from `BaseAgent`
2. Implement ReAct loop methods
3. Register in workflow
4. Add to orchestration edges

### Adding New Tools
1. Implement `BaseTool` protocol
2. Register in `ToolFactory`
3. Use in agent actions

### Adding New Models
1. Configure in `settings`
2. LiteLLM handles provider differences automatically
3. No code changes required

## Future Enhancements

1. **Bulk Operations**: Process hundreds of emails efficiently
2. **Advanced Computer Use**: Handle complex unsubscribe flows
3. **Conversational Agent**: Full interactive feedback system
4. **Analytics Dashboard**: Visualize decisions and patterns
5. **Multi-user Support**: Separate preferences per user
6. **Email Composition**: Auto-reply to newsletters
7. **Smart Filtering**: Predictive inbox management

## Troubleshooting Guide

### Common Issues

**Gmail MCP Connection Failed**
- Verify Gmail MCP server is running
- Check OAuth credentials
- Ensure correct scopes in configuration

**LiteLLM API Errors**
- Verify API keys in .env
- Check rate limits for provider
- Try fallback model

**ChromaDB Errors**
- Clear database: `rm -rf ./data/chroma`
- Check disk space
- Verify write permissions

**Type Errors**
- Run `mypy src/` to check types
- Ensure all imports are correct
- Update type hints as needed

## Development Workflow

1. **Setup**: `bash scripts/setup.sh`
2. **Configure**: Edit `.env` with API keys
3. **Test Phase**: `pytest tests/phase{N}/`
4. **Run**: `python src/main.py run --dry-run`
5. **Review Logs**: Check structured logs
6. **Iterate**: Make changes, re-test

## Monitoring and Observability

### Logging
- Structured logs via structlog
- JSON format for parsing
- Performance metrics tracked
- Error tracking with context

### Metrics to Track
- Emails processed per run
- Decision accuracy (via feedback)
- Unsubscribe success rate
- Agent execution times
- API costs per model

## Contributing

When extending this system:
1. Follow existing design patterns
2. Write comprehensive tests
3. Add type hints
4. Document new components
5. Update ARCHITECTURE.md

## License

MIT

