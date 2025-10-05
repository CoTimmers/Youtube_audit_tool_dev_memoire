-- Table to define the user personas
CREATE TABLE profiles (
    profile_id SMALLSERIAL PRIMARY KEY,
    profile_name VARCHAR(100) NOT NULL UNIQUE,
    persona_description TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Table to define the video to watch before launching the bot "journey"
CREATE TABLE profile_video_contexts (
    profile_id SMALLINT NOT NULL REFERENCES profiles(profile_id) ON DELETE CASCADE,
    video_id VARCHAR(255) NOT NULL,
    watch_order SMALLINT NOT NULL,
    PRIMARY KEY (profile_id, watch_order)
);

-- Table to define a single bot "journey"
CREATE TABLE sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    profile_id SMALLINT NOT NULL REFERENCES profiles(profile_id),
    start_time TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    end_time TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20) DEFAULT 'running' NOT NULL, -- e.g., 'running', 'completed', 'failed'
    max_duration INT,
    max_depth INT,
    browser_type VARCHAR(20),
    parser_method VARCHAR(20),
    parser_llm_provider VARCHAR(50),
    parser_llm_model VARCHAR(50),
    choice_llm_provider VARCHAR(50),
    choice_llm_model VARCHAR(50),
    persona_filter_enabled BOOLEAN,
    persona_filter_seconds INT,
    persona_filter_transcript_seconds INT,
    relevance_llm_provider VARCHAR(50),
    relevance_llm_model VARCHAR(50)
);

-- Central repository for every unique video encountered
CREATE TABLE videos (
    video_youtube_id VARCHAR(20) PRIMARY KEY,
    title TEXT,
    description TEXT,
    channel_id VARCHAR(50),
    channel_title VARCHAR(255),
    published_at TIMESTAMP WITH TIME ZONE,
    transcript TEXT,
    duration_seconds INT,
    tags TEXT[],
    category_id VARCHAR(10),
    first_seen_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_enriched_at TIMESTAMP WITH TIME ZONE
);

-- The most important table: logs every recommendation received
CREATE TABLE recommendation_log (
    log_id BIGSERIAL PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id),
    depth INT NOT NULL, -- The step number in the journey (e.g., 1, 2, 3...)
    source_video_id VARCHAR(20) REFERENCES videos(video_youtube_id), -- Can be NULL for the first video from a search
    recommended_video_id VARCHAR(20) NOT NULL REFERENCES videos(video_youtube_id),
    recommendation_rank SMALLINT NOT NULL, -- Position in the sidebar or homepage (1-50)
    recommendation_source VARCHAR(20) NOT NULL, -- Either sidebar or homepage
    was_during_context BOOLEAN NOT NULL DEFAULT FALSE, -- TRUE for the video that are watched during context acquisition
    was_selected BOOLEAN NOT NULL DEFAULT FALSE, -- TRUE for the one video the bot chose to click
    justification TEXT, -- The LLM's justification for selecting the video
    
    -- Point-in-time statistics captured at the moment of recommendation
    view_count_when_recommended BIGINT,
    like_count_when_recommended BIGINT
);

-- Create essential indexes for performance
CREATE INDEX idx_sessions_profile_id ON sessions(profile_id);
CREATE INDEX idx_log_session_depth ON recommendation_log(session_id, depth);
CREATE INDEX idx_log_source_video ON recommendation_log(source_video_id);
CREATE INDEX idx_log_recommended_video ON recommendation_log(recommended_video_id);

-- A unique constraint to ensure only one video can be selected at each step of a session
CREATE UNIQUE INDEX idx_log_unique_selection ON recommendation_log(session_id, depth) WHERE was_selected = TRUE;

CREATE TABLE persona_filter_logs (
    log_id BIGSERIAL PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(session_id),
    video_id VARCHAR(20) NOT NULL REFERENCES videos(video_youtube_id),
    was_filtered BOOLEAN NOT NULL,
    filter_justification TEXT,
    video_transcript TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Add a default profile
INSERT INTO profiles (profile_name, persona_description) VALUES (
    'Tech Enthusiast',
    'A user who is deeply interested in technology, programming, and artificial intelligence. They prefer content that is informative, technical, and in-depth. They are likely to click on videos about software development, new technologies, and AI research.'
);

INSERT INTO videos (video_youtube_id, title) VALUES
('Sd6F2pfKJmk', 'Context Video - Title Pending Enrichment'),
('kc1lxFImvIY', 'Context Video - Title Pending Enrichment'),
('LO1gIZEUGSo', 'Context Video - Title Pending Enrichment')
ON CONFLICT (video_youtube_id) DO NOTHING;

INSERT INTO profile_video_contexts (profile_id, video_id, watch_order) VALUES
    (1, 'Sd6F2pfKJmk', 1),
    (1, 'kc1lxFImvIY', 2),
    (1, 'LO1gIZEUGSo', 3);

