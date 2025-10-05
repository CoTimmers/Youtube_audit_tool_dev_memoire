#!/usr/bin/env python3
"""Configuration validation script for the YouTube scraper."""

import sys
from config import get_config


def main():
    """Validate the current configuration."""
    print("🔧 YouTube Scraper Configuration Validator\n")

    try:
        # Load configuration
        config = get_config()
        print("✅ Configuration loaded successfully")

        # Display current configuration
        print("\n📋 Current Configuration:")
        print(f"  Profile ID: {config.profile_id}")
        db_url = config.database.url
        if len(db_url) > 50:
            print(f"  Database URL: {db_url[:50]}...")
        else:
            print(f"  Database URL: {db_url}")

        print("\n🤖 LLM Configuration:")
        llm_tasks = [
            ("Parse Recommendations", config.llm.parse_recommendations),
            ("Choose Video", config.llm.choose_video),
            ("Check Relevance", config.llm.check_relevance)
        ]

        for task_name, task_config in llm_tasks:
            if task_config:
                print(f"  {task_name}: {task_config.provider} "
                      f"({task_config.model})")
            else:
                print(f"  {task_name}: Not configured")

        print("\n⚙️ Scraping Configuration:")
        print(f"  Parser Method: {config.scraping.parser_method}")
        print(f"  Max Duration: {config.scraping.max_duration}s")
        print(f"  Max Depth: {config.scraping.max_depth}")
        print(f"  Browser: {config.scraping.browser_type}")

        persona_status = ("enabled" if config.scraping.persona_filter_enabled
                         else "disabled")
        print(f"  Persona Filter: {persona_status}")

        if config.scraping.persona_filter_enabled:
            print(f"    Filter Duration: "
                  f"{config.scraping.persona_filter_seconds}s")
            print(f"    Transcript Duration: "
                  f"{config.scraping.persona_filter_transcript_seconds}s")

        print("\n🔑 API Keys Configuration:")
        api_keys = [
            ("OpenAI", config.api_keys.openai),
            ("Azure OpenAI Key", config.api_keys.azure_openai_key),
            ("Azure OpenAI Endpoint", config.api_keys.azure_openai_endpoint),
            ("OpenRouter", config.api_keys.openrouter)
        ]

        for key_name, key_value in api_keys:
            status = "✅ Set" if key_value else "❌ Not set"
            print(f"  {key_name}: {status}")

        print("\n🌐 Network Configuration:")
        selenium_hub = config.selenium.hub_url or "local"
        print(f"  Selenium Hub: {selenium_hub}")

        print("\n📊 Logging Configuration:")
        print(f"  Log Level: {config.logging.level}")
        print(f"  Selenium Log Level: {config.logging.selenium_level}")

        # Validate configuration
        print("\n🔍 Validation Results:")
        issues = config.validate_configuration()

        if not issues:
            print("✅ All validation checks passed!")
            print("\n🎉 Configuration is ready for use!")
            return 0

        print("❌ Configuration issues found:")
        for issue in issues:
            print(f"  - {issue}")

        print("\n💡 To fix these issues:")
        print("  1. Set the required environment variables, or")
        print("  2. Create a config.yaml file with the missing values")
        print("  3. See config.example.yaml for reference")

        return 1

    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        print("\n💡 Troubleshooting:")
        print("  1. Check that all required environment variables are set")
        print("  2. Verify config file syntax if using YAML/JSON")
        print("  3. See config.example.yaml for reference")
        return 1


if __name__ == "__main__":
    sys.exit(main())