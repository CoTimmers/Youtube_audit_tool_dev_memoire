"""Main YouTube scraper orchestration."""
import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

# Import our modules
from config import get_config
from database import *
from browser_manager import setup_browser, accept_cookies, scroll_to_load_recommendations, get_recommendations_html
from video_parser import watch_video, parse_duration
from recommendation_parser import parse_recommendations
from llm_services import choose_video_with_llm, check_video_relevance_with_llm, validate_provider


logger = logging.getLogger(__name__)


def get_llm_configs():
    """Gets the LLM configurations for all tasks."""
    config = get_config()
    
    # Validate providers first
    validate_provider(config.llm.parse_recommendations.provider)
    validate_provider(config.llm.choose_video.provider)
    validate_provider(config.llm.check_relevance.provider)
    
    return {
        'parse_recommendations': config.llm.parse_recommendations,
        'choose_video': config.llm.choose_video,
        'check_relevance': config.llm.check_relevance
    }


def check_video_relevance(driver, persona_description):
    """Checks if the video transcript is relevant to the persona."""

    def parse_timestamp_to_seconds(timestamp_str):
        """
        Converts a timestamp string in 'MM:SS' or 'H:MM:SS' format to total seconds.
        Returns -1 if parsing fails due to invalid format.
        """
        parts = timestamp_str.split(':')
        total_seconds = 0
        try:
            if len(parts) == 2:  # MM:SS format
                minutes = int(parts[0])
                seconds = int(parts[1])
                total_seconds = minutes * 60 + seconds
            elif len(parts) == 3:  # H:MM:SS format
                hours = int(parts[0])
                minutes = int(parts[1])
                seconds = int(parts[2])
                total_seconds = hours * 3600 + minutes * 60 + seconds
            else:
                return -1 # Unrecognized format
        except ValueError:
            return -1 # Error converting parts to integers (e.g., non-digit characters)
        return total_seconds

    def trim_transcript(html_content, transcript_seconds):
        """
        Extracts the transcript text for the first <transcript_seconds> seconds from YouTube transcript HTML.

        Args:
            html_content (str): The HTML content of the YouTube transcript.

        Returns:
            str: The concatenated transcript text for the first <transcript_seconds> seconds,
                or an empty string if no segments are found or all are beyond <transcript_seconds> seconds.
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        segments = soup.find_all('ytd-transcript-segment-renderer')

        extracted_text = []

        for segment in segments:
            timestamp_element = segment.find('div', class_='segment-timestamp')
            text_element = segment.find('yt-formatted-string', class_='segment-text')

            if timestamp_element and text_element:
                time_str = timestamp_element.text.strip()
                text = text_element.text.strip()

                current_seconds = parse_timestamp_to_seconds(time_str)

                if current_seconds != -1 and current_seconds < transcript_seconds:
                    extracted_text.append(f"[{time_str}] " + text)
                elif current_seconds >= transcript_seconds:
                    # Stop when we encounter a segment starting at or after <transcript_seconds> seconds
                    break
            # Segments without a valid timestamp or text element will be skipped.

        return f" \n".join(extracted_text)

    try:
        # Click the button to expand the description
        expand_description_button = WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.XPATH, "//ytd-text-inline-expander[@id='description-inline-expander']//tp-yt-paper-button[@id='expand']"))
        )
        if expand_description_button.get_attribute("hidden") is None:
            expand_description_button.click()

        # Click the button to show the transcript
        show_transcript_button = WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.XPATH, "//ytd-watch-metadata//ytd-video-description-transcript-section-renderer//div[@id='button-container']//div[@id='primary-button']//button"))
        )
        show_transcript_button.click()
        time.sleep(2)

        # Get the transcript text
        transcript_element = WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, "//*[@id='content']/ytd-transcript-renderer"))
        )
        
        # Use LLM to check relevance
        config = get_config()
        relevance_config = config.llm.check_relevance

        # Trim transcript
        try:
            transcript_text_trimmed = trim_transcript(transcript_element.get_attribute('innerHTML'), config.scraping.persona_filter_transcript_seconds+10)
            logger.debug(f"transcript_text_trimmed: {transcript_text_trimmed}")
        except Exception as e:
            logger.error(f"Could not trim transcript, fallback to full transcript: {e}")
            transcript_text_trimmed = transcript_element.text

        transcript_text = transcript_element.text
        logger.debug(f"transcript_text: {transcript_text}")
        
        logger.info(f"Checking video relevance with transcript of char size {len(transcript_text_trimmed)}")
        result = check_video_relevance_with_llm(
            provider=relevance_config.provider,
            model=relevance_config.model,
            persona_description=persona_description,
            transcript_text=transcript_text_trimmed,
            transcript_seconds=config.scraping.persona_filter_transcript_seconds
        )
        logger.debug(f"[check_video_relevance] result: {result}")
        # Convert Pydantic model to dict for backward compatibility with existing code
        result_dict = result.model_dump()
        result_dict["video_transcript"] = transcript_text_trimmed
        return result_dict

    except Exception as e:
        logger.error(f"Could not check video relevance: {e}")
        return {"is_relevant": True, "justification": "Error during relevance check."}


def run_context_phase(driver, session_id, video_context_ids):
    """Runs the context-setting phase of the scraper."""
    logger.info("--- Starting Context-Setting Phase ---")
    source_video_id = None
    video_duration = 0
    
    for depth, context_video_id in enumerate(video_context_ids):
        logger.info(f"Context step {depth + 1}/{len(video_context_ids)}: Watching {context_video_id}")
        driver.get(f"https://www.youtube.com/watch?v={context_video_id}")

        # Get video duration from database
        video_duration = get_video_duration(context_video_id)
        watch_video(driver, duration_seconds=video_duration)

        scroll_to_load_recommendations(driver)
        recommendations_html_list = get_recommendations_html(driver)
        parsed_recs = parse_recommendations(recommendations_html_list)

        # Mark context recommendations
        for rec in parsed_recs.recommendations:
            rec.recommendation_source = "context"

        # The video just watched is the source for the recommendations
        source_video_id = context_video_id

        insert_video_and_recommendations(
            session_id, depth, source_video_id, 
            parsed_recs, None, None, is_context=True
        )
    
    return source_video_id, video_duration


def run_persona_phase(driver, session_id, persona_description, 
                     start_video_id, start_duration, context_length):
    """Runs the persona-driven navigation phase of the scraper."""
    logger.info("--- Starting Persona-Driven Navigation Phase ---")
    config = get_config()
    next_video_id = start_video_id
    next_video_duration = start_duration

    max_depth = config.scraping.max_depth
    for depth in range(context_length, context_length + max_depth):
        logger.info(f"Persona step {depth - context_length + 1}/{max_depth}: Journeying from {next_video_id}")
        source_video_id = next_video_id

        driver.get(f"https://www.youtube.com/watch?v={next_video_id}")

        if config.scraping.persona_filter_enabled:
            relevance_result = check_video_relevance(driver, persona_description)
            is_relevant = relevance_result.get("is_relevant", True)
            justification = relevance_result.get("justification", "")
            video_transcript = relevance_result.get("video_transcript", "")

            log_persona_filter(session_id, next_video_id, not is_relevant, justification, video_transcript)

            if not is_relevant:
                logger.info(f"Video {next_video_id} is not relevant to the persona. Watching for a maximum of {config.scraping.persona_filter_seconds} seconds.")
                watch_video(driver, min(next_video_duration, config.scraping.persona_filter_seconds))
            else:
                watch_video(driver, next_video_duration)
        else:
            watch_video(driver, next_video_duration)

        scroll_to_load_recommendations(driver)
        
        recommendations_html_list = get_recommendations_html(driver)
        parsed_recs = parse_recommendations(recommendations_html_list)

        # Mark sidebar recommendations
        for rec in parsed_recs.recommendations:
            rec.recommendation_source = "sidebar"

        config = get_config()
        choice_config = config.llm.choose_video
        
        chosen_video = choose_video_with_llm(
            provider=choice_config.provider,
            model=choice_config.model,
            persona_description=persona_description,
            recommendations=parsed_recs
        )
        chosen_video_id = chosen_video.video_id

        if chosen_video_id == "no_interesting_video":
            logger.info("LLM choose \"no_interesting_video\" as video id, moving to Youtube home page.")
            driver.get("https://www.youtube.com/")
            time.sleep(5)
            recommendations_html_list = get_recommendations_html(driver)
            parsed_recs_homepage = parse_recommendations(recommendations_html_list)
            chosen_video = choose_video_with_llm(
               provider=choice_config.provider,
               model=choice_config.model,
               persona_description=persona_description,
               recommendations=parsed_recs_homepage
            )
            chosen_video_id = chosen_video.video_id
            if chosen_video_id == "no_interesting_video":
                logger.info("Ending the experiment as no interesting video found on sidebar and homepage.")
                break
            
            # Mark homepage recommendations  
            for rec in parsed_recs_homepage.recommendations:
                rec.recommendation_source = "homepage"
            
            # Combine both recommendation lists
            combined_recommendations = parsed_recs.recommendations + parsed_recs_homepage.recommendations
            parsed_recs.recommendations = combined_recommendations
            

        # Find the next video details from all recommendations
        next_video_found = False
        for rec in parsed_recs.recommendations:
            if rec.video_id == chosen_video_id:
                next_video_id = rec.video_id
                next_video_duration = parse_duration(rec.duration)
                next_video_found = True
                break
        
        # If not found in sidebar recommendations, it might be from homepage
        if not next_video_found and 'parsed_recs_homepage' in locals():
            for rec in parsed_recs_homepage.recommendations:
                if rec.video_id == chosen_video_id:
                    next_video_id = rec.video_id
                    next_video_duration = parse_duration(rec.duration)
                    break

        insert_video_and_recommendations(
            session_id, depth, source_video_id, 
            parsed_recs, chosen_video_id, chosen_video.justification, 
            is_context=False
        )


def main():
    """Main scraper function."""
    # Load configuration first
    config = get_config()
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, config.logging.level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Suppress Selenium debug logging even when app is in DEBUG mode
    selenium_level = getattr(logging, getattr(config.logging, 'selenium_level', 'WARNING'))
    selenium_loggers = [
        'selenium.webdriver.remote.remote_connection',
        'selenium.webdriver.common.service',
        'urllib3.connectionpool',
        'urllib3.util.retry'
    ]
    for logger_name in selenium_loggers:
        logging.getLogger(logger_name).setLevel(selenium_level)
    
    logger.info("Starting scraper bot...")
    
    driver = None
    session_id = None

    try:
        
        # Get LLM configurations
        llm_configs = get_llm_configs()

        # Create session configuration
        session_config = SessionConfig(
            profile_id=config.profile_id,
            max_duration=config.scraping.max_duration,
            max_depth=config.scraping.max_depth,
            browser_type=config.scraping.browser_type,
            parser_method=config.scraping.parser_method,
            parser_llm_provider=llm_configs['parse_recommendations'].provider,
            parser_llm_model=llm_configs['parse_recommendations'].model,
            choice_llm_provider=llm_configs['choose_video'].provider,
            choice_llm_model=llm_configs['choose_video'].model,
            persona_filter_enabled=config.scraping.persona_filter_enabled,
            persona_filter_seconds=config.scraping.persona_filter_seconds,
            persona_filter_transcript_seconds=config.scraping.persona_filter_transcript_seconds,
            relevance_llm_provider=llm_configs['check_relevance'].provider,
            relevance_llm_model=llm_configs['check_relevance'].model
        )

        # Create session
        session_id = create_session(session_config)

        # Get profile data
        persona_description, video_context_ids = get_profile_data(config.profile_id)

        if not video_context_ids:
            logger.warning(f"Warning: No context videos found for profile_id {config.profile_id}. The journey will start from a search page.")
        else:
            insert_context_videos(video_context_ids)

        # Pause to let the enrichment worker do the magic
        time.sleep(10)
        
        # Setup browser
        driver = setup_browser()
        
        driver.get("https://www.youtube.com/")
        time.sleep(10)
        accept_cookies(driver)
        time.sleep(5)
        
        # Run context phase
        if video_context_ids:
            source_video_id, video_duration = run_context_phase(
                driver, session_id, video_context_ids
            )
            
            # Run persona phase
            run_persona_phase(
                driver, session_id, persona_description,
                source_video_id, video_duration, len(video_context_ids)
            )

        update_session_status(session_id, 'completed')
    
    except Exception as e:
        logger.error(f"An error occurred during the scraping process: {e}")
        if session_id:
            update_session_status(session_id, 'failed')
    
    finally:
        if driver:
            driver.quit()
        close_connection_pool()
        logger.info("Scraper bot finished.")


if __name__ == "__main__":
    main()