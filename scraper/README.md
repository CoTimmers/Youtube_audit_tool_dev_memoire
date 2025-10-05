# YouTube Scraper - Refactored Architecture

This scraper has been refactored from a single monolithic file into a clean, modular architecture for better maintainability and readability.

## Architecture Overview

The scraper is now organized into focused modules:

### Core Modules

- **`config.py`** - Configuration and environment variables
- **`database.py`** - Database operations and connection management
- **`browser_manager.py`** - Browser setup, cookie handling, and DOM interactions
- **`video_parser.py`** - Video duration parsing and watching functionality
- **`recommendation_parser.py`** - HTML parsing for recommendations (both LLM and BeautifulSoup)
- **`llm_services.py`** - LLM service integrations and API calls
- **`scraper_main.py`** - Main orchestration logic

## Key Benefits

1. **Separation of Concerns** - Each module has a single, well-defined responsibility
2. **Improved Testability** - Individual components can be tested in isolation
3. **Better Maintainability** - Changes to specific functionality are localized
4. **Code Reusability** - Modules can be imported and used independently
5. **Cleaner Dependencies** - Clear import structure shows module relationships
6. **🎯 Simple Configuration** - Clean YAML/JSON config files instead of dozens of environment variables
7. **🔒 Type Safety** - Pydantic validation ensures configuration correctness
8. **🚀 Modern LLM Integration** - Structured output with JSON schema validation

## Module Dependencies

```
scraper_main.py
├── config.py
├── database.py
├── browser_manager.py
├── video_parser.py
├── recommendation_parser.py
└── llm_services.py
```

## Configuration

The scraper now uses a **much cleaner configuration system** with support for both config files and environment variables.

### 🎯 **Simple Config File (Recommended)**

Create a `config.yaml` file (see `config.example.yaml`):

```yaml
# Clean, readable configuration!
profile_id: "your_profile_id"

database:
  url: "postgresql://user:password@localhost:5432/youtube_scraper"

llm:
  parse_recommendations:
    provider: "openai"
    model: "gpt-4o-mini"
  choose_video:
    provider: "openai" 
    model: "gpt-4o"
  check_relevance:
    provider: "openai"
    model: "gpt-4o-mini"

api_keys:
  openai: "your_openai_api_key"

scraping:
  parser_method: "llm"
  max_duration: 300
  max_depth: 5
  browser_type: "chrome"
```

### 🔧 **Environment Variables (Legacy)**

Still supported for backward compatibility:
```bash
PROFILE_ID=your_profile_id
DATABASE_URL=postgresql://user:password@localhost:5432/youtube_scraper
OPENAI_API_KEY=your_openai_key
```

### ✅ **Configuration Validation**

Validate your configuration:
```bash
python validate_config.py
```

## Database Operations

Database operations are now organized into logical functions in `database.py`:
- Connection management with retry logic
- Session creation and management
- Profile data retrieval
- Video and recommendation logging
- Status updates

## LLM Services

LLM interactions now use structured output with Pydantic models and JSON schema validation:

### Supported Providers
- **OpenAI** - Direct API with JSON schema support
- **Azure OpenAI** - Enterprise OpenAI with JSON schema support  
- **OpenRouter** - Access to multiple models via OpenAI-compatible API
- **Mistral** - Mistral AI models with structured output

### Key Features
- **Structured Output**: All responses validated with Pydantic models
- **JSON Schema**: Strict schema enforcement for reliable parsing
- **Type Safety**: Full type hints and validation
- **Error Handling**: Comprehensive error handling with custom exceptions
- **Fallback Support**: Automatic fallback to BeautifulSoup if LLM fails

### Pydantic Models
- `VideoRecommendation`: Individual video data structure
- `RecommendationsList`: List of video recommendations
- `VideoChoice`: Video selection with justification
- `RelevanceCheck`: Content relevance assessment

## Browser Management

Browser setup, and DOM interactions are cleanly separated into `browser_manager.py`, making it easier to add new browser types or modify interaction patterns.