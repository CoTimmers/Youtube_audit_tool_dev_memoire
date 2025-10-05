# YouTube Algorithm Analysis Engine

This project provides a scalable and automated framework for studying the YouTube recommendation algorithm. It uses persona-driven bots to simulate user journeys, log recommendation data, and enrich it with detailed video metadata for in-depth analysis.

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Step 1: Start Core Infrastructure](#step-1-start-core-infrastructure)
  - [Step 2: Manually Launch Scrapers](#step-2-manually-launch-scrapers)
  - [Adding New Scraper Profiles](#adding-new-scraper-profiles)
  - [Stopping the Application](#stopping-the-application)
- [Database Schema](#database-schema)
- [How It Works](#how-it-works)

## Features

- **Persona-Driven Exploration:** Simulates different user types (e.g., "Tech Enthusiast") using LLMs to make human-like viewing choices.
- **Scalable Scraping:** Run multiple, isolated scraper instances simultaneously, each with its own profile and proxy.
- **Automated Data Enrichment:** A background worker fetches detailed video metadata, transcripts, and statistics using the YouTube Data API.
- **Robust Data Logging:** Captures every recommendation, user choice, and relevant metadata in a structured PostgreSQL database.
- **Dockerized Environment:** Fully containerized for easy setup, consistent execution, and scalability.
- **Flexible Parsing:** Choose between a fast, robust BeautifulSoup-based parser (default) or a more powerful LLM-based parser for extracting video recommendations.

## Architecture

The system is composed of several services orchestrated by Docker Compose:

1.  **`db` (PostgreSQL):** The central database that stores all collected data, including user profiles, session logs, videos, and recommendations.
2.  **`selenium-hub` and `selenium-node-*`:** A Selenium Grid setup that allows multiple scrapers to run in parallel. The `hub` routes commands to one or more `node` containers, each providing an isolated Chrome browser instance.
3.  **`enrichment_worker`:** A background service that continuously polls the database for new videos and enriches them with metadata (title, description, transcript, etc.) from the YouTube API.
4.  **`scraper-*` Services:** Individual scraper bots. Each service runs an independent scraping session for a specific user profile, connecting to the `selenium-hub` to perform its tasks.

```
+--------------------------+      +--------------------------+
|   Scraper (Profile 1)    |----->|                          |
+--------------------------+      |      Selenium Hub        |      +--------------------------+
                                  |                          |----->|      YouTube.com         |
+--------------------------+      +--------------------------+      +--------------------------+
|   Scraper (Profile 2)    |----->|                          |
+--------------------------+      |    (Routes to Nodes)     |
                                  +-------------+------------+
                                                |
                                                | (DB Operations)
                                                v
+--------------------------+      +--------------------------+      +--------------------------+
|    Enrichment Worker     |----->|      PostgreSQL DB       |<---->|      YouTube API         |
+--------------------------+      +--------------------------+      +--------------------------+
```

## Prerequisites

- [Docker](https://www.docker.com/get-started) and `docker-compose` must be installed on your system.

## Configuration

Before launching, you must configure the necessary credentials and settings.

1.  Create a file named `.env` in the root of the project directory.
2.  Add the following environment variables to the `.env` file, replacing the placeholder values with your actual credentials:

    ```env
    # PostgreSQL Credentials
    POSTGRES_USER=your_db_user
    POSTGRES_PASSWORD=your_db_password
    POSTGRES_DB=youtube_research

    # --- Parser Configuration ---
    # Choose between 'bs' (BeautifulSoup) and 'llm' (Large Language Model)
    # 'bs' is faster and more reliable for known page structures.
    # 'llm' is more adaptable to new or unexpected page layouts but is slower and requires an API key.
    PARSER_METHOD=bs # Default is 'bs'

    # --- LLM Configuration ---
    # Supported providers: azure_openai, openai, google, ollama, anthropic

    # Parse Recommendations
    PARSE_RECOMMENDATIONS_LLM_PROVIDER=azure_openai
    PARSE_RECOMMENDATIONS_AZURE_OPENAI_MODEL=gpt-4.1-mini
    PARSE_RECOMMENDATIONS_OPENAI_MODEL=gpt-4-turbo
    PARSE_RECOMMENDATIONS_GOOGLE_MODEL=gemini-pro
    PARSE_RECOMMENDATIONS_OLLAMA_MODEL=llama3
    PARSE_RECOMMENDATIONS_ANTHROPIC_MODEL=claude-3-sonnet-20240229

    # Choose Video
    CHOOSE_VIDEO_LLM_PROVIDER=azure_openai
    CHOOSE_VIDEO_AZURE_OPENAI_MODEL=gpt-4.1
    CHOOSE_VIDEO_OPENAI_MODEL=gpt-4-turbo
    CHOOSE_VIDEO_GOOGLE_MODEL=gemini-pro
    CHOOSE_VIDEO_OLLAMA_MODEL=llama3
    CHOOSE_VIDEO_ANTHROPIC_MODEL=claude-3-sonnet-20240229

    # Check Video Relevance
    CHECK_VIDEO_RELEVANCE_LLM_PROVIDER=azure_openai
    CHECK_VIDEO_RELEVANCE_AZURE_OPENAI_MODEL=gpt-4.1-mini
    CHECK_VIDEO_RELEVANCE_OPENAI_MODEL=gpt-4-turbo
    CHECK_VIDEO_RELEVANCE_GOOGLE_MODEL=gemini-pro
    CHECK_VIDEO_RELEVANCE_OLLAMA_MODEL=llama3
    CHECK_VIDEO_RELEVANCE_ANTHROPIC_MODEL=claude-3-sonnet-20240229

    # --- API KEYS ---

    # Azure OpenAI API Credentials
    AZURE_OPENAI_KEY=your_azure_openai_key
    AZURE_OPENAI_ENDPOINT=your_azure_openai_endpoint

    # OpenAI API Key
    OPENAI_API_KEY=your_openai_api_key

    # Google API Key
    GOOGLE_API_KEY=your_google_api_key

    # Ollama Host (if using a local Ollama instance)
    OLLAMA_HOST=http://localhost:11434

    # Anthropic API Key
    ANTHROPIC_API_KEY=your_anthropic_api_key

    # YouTube Data API Key
    YOUTUBE_API_KEY=your_youtube_api_key

    # Residential Proxy List (optional, comma-separated)
    # Example: user:pass@host1:port,user:pass@host2:port
    PROXY_LIST=

    # Scraper Settings
    MAX_DEPTH=50 # How many videos the scraper will watch in a session
    MAX_DURATION=300 # The maximum watch time in seconds for a single video
	
	BROWSER_TYPE=chrome

    # Persona Filter Settings
    PERSONA_FILTER_ENABLED=true # Enable or disable the persona filter
    PERSONA_FILTER_SECONDS=30 # The time in seconds to watch a video before checking if it is relevant to the persona
    PERSONA_FILTER_TRANSCRIPT_SECONDS=60 # The number of seconds of the transcript to send to the LLM for analysis
    ```

## Usage

The application is designed to be run in two stages: starting the core services and then manually launching individual scrapers.

### Step 1: Start Core Infrastructure

First, launch the essential background services (`db`, `selenium-hub`, `selenium-node-*`, `enrichment_worker`). The `--build` flag ensures the images are up-to-date, and `-d` runs them in detached mode.

Open a terminal in the project root and run:

```bash
docker-compose up -d --build db selenium-hub selenium-node-1 selenium-node-2 enrichment_worker
```

### Step 2: Manually Launch Scrapers

With the core services running, you can launch one or more scrapers. Each scraper runs in its own terminal, allowing you to monitor its progress individually.

To launch the pre-configured **"Tech Enthusiast"** scraper (Profile ID 1), open a **new terminal** and run:

```bash
docker-compose up --build scraper-tech-enthusiast
```

The scraper will start, connect to the Selenium hub, and begin its user journey.

### Adding New Scraper Profiles

To run a scraper for a different user profile, first ensure the profile exists in the `profiles` table (you can add one using the `scripts/add_profile.py` script). Then, add a new service to your `docker-compose.yml` file. The recommended approach is to leverage the existing `scraper-defaults` and `scraper-env` anchors.

**Example:**

To add a "News Junkie" scraper for a profile with ID 2, you would add the following to `docker-compose.yml`:

```yaml
# In docker-compose.yml

  scraper-news-junkie:
    <<: *scraper-defaults
    container_name: scraper_news_junkie
    environment:
      <<: *scraper-env
      PROFILE_ID: 2
```

You can then launch this new scraper in its own terminal:

```bash
docker-compose up --build scraper-news-junkie
```

### Stopping the Application

To stop all running services (including the core infrastructure and all scrapers), run the following command from any of the terminals:

```bash
docker-compose down
```

This will gracefully stop and remove all containers associated with the project.

## Managing Profiles

To add a new user profile and its associated context videos to the database, use the provided helper script. This script connects to the running database container and safely inserts the required data.

**Prerequisites:**

1.  The core infrastructure (specifically the `db` service) must be running:
    ```bash
    docker-compose up -d db
    ```
2.  You need to install the script's dependencies:
    ```bash
    pip install -r scripts/requirements.txt
    ```

**Usage:**

Run the `add_profile.py` script with the following command-line arguments:

```bash
python scripts/add_profile.py --name "Profile Name" --desc "Persona description." --videos video_id_1 video_id_2
```

**Example:**

To create a "Car Enthusiast" profile, you would run:

```bash
python scripts/add_profile.py --name "Car Enthusiast" --desc "A user passionate about high-performance cars, classic restorations, and automotive news. They frequently watch reviews, track day footage, and documentary-style content about cars." --videos 8p3NdHcceLw ZtgXI5h6nJ0
```

After running the script, it will output the new `PROFILE_ID`. You can then use this ID to add a new scraper service in your `docker-compose.yml` file.

## Database Schema


The PostgreSQL database (`init.sql`) defines the core structure for data storage:

-   **`profiles`**: Stores the different user personas the bots can assume.
-   **`profile_video_contexts`**: Defines the initial set of videos a persona "watches" to establish a baseline viewing history.
-   **`sessions`**: Tracks each individual scraping journey from start to finish.
-   **`videos`**: A central repository for every unique video encountered, enriched with metadata.
-   **`recommendation_log`**: The most critical table, logging every recommended video, its rank, and whether the bot selected it.
-   **`proxies`**: Manages the list of available proxies to ensure unique assignment to scrapers.

## How It Works

1.  **Context Phase:** When a scraper starts, it first "watches" a series of pre-defined videos from the `profile_video_contexts` table. This seeds YouTube's algorithm with an initial user profile.
2.  **Persona-Driven Navigation:** After the context phase, the scraper uses its assigned LLM-based persona to choose which recommended video to click next. It analyzes the top 20 recommendations and makes a choice based on the persona's interests.
3.  **Data Logging:** Every recommendation shown on the page is logged to the `recommendation_log` table, along with the video that was chosen.
4.  **Enrichment:** As new video IDs are logged, the `enrichment_worker` picks them up, calls the YouTube Data API to get full metadata (details, statistics, transcript), and updates the `videos` table.