import os
import psycopg2
import argparse
from dotenv import load_dotenv

# --- CONFIGURATION ---
# Load environment variables from the .env file in the parent directory
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path=dotenv_path)

# It's better to connect to the database on the host machine for management scripts
# Ensure your docker-compose port mapping ("5432:5432") is active.
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = os.getenv("POSTGRES_DB")
DB_USER = os.getenv("POSTGRES_USER")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")

def add_profile(profile_name, persona_description, video_ids):
    """
    Adds a new profile and its context videos to the database.
    """
    conn_string = f"host='{DB_HOST}' port='{DB_PORT}' dbname='{DB_NAME}' user='{DB_USER}' password='{DB_PASSWORD}'"
    
    try:
        with psycopg2.connect(conn_string) as conn:
            with conn.cursor() as cur:
                print(f"Adding profile: '{profile_name}'...")
                
                # --- Insert the new profile ---
                cur.execute(
                    "INSERT INTO profiles (profile_name, persona_description) VALUES (%s, %s) RETURNING profile_id;",
                    (profile_name, persona_description)
                )
                profile_id = cur.fetchone()[0]
                print(f"Successfully created profile with ID: {profile_id}")

                # --- Insert the context videos ---
                if video_ids:
                    print("Adding context videos...")
                    for i, video_id in enumerate(video_ids):
                        # Ensure the video exists in the 'videos' table for foreign key integrity
                        cur.execute(
                            "INSERT INTO videos (video_youtube_id, title) VALUES (%s, %s) ON CONFLICT (video_youtube_id) DO NOTHING;",
                            (video_id, 'Context Video - Title Pending Enrichment')
                        )
                        # Link the video to the profile
                        cur.execute(
                            "INSERT INTO profile_video_contexts (profile_id, video_id, watch_order) VALUES (%s, %s, %s);",
                            (profile_id, video_id, i + 1)
                        )
                    print(f"Successfully added {len(video_ids)} context videos.")
                
                conn.commit()
                print("\nOperation complete.")
                print(f"To run a scraper with this profile, add a new service to your docker-compose.yml with 'PROFILE_ID={profile_id}'")

    except psycopg2.OperationalError as e:
        print(f"\nDatabase Connection Error: Could not connect to the PostgreSQL container.")
        print(f"Please ensure the database service is running ('docker-compose up -d db').")
        print(f"Details: {e}")
    except Exception as e:
        print(f"\nAn error occurred: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Add a new user profile and its context videos to the YouTube Analysis database.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "--name",
        required=True,
        help="The name of the new profile (e.g., 'News Junkie')."
    )
    parser.add_argument(
        "--desc",
        required=True,
        help="A detailed description of the user persona."
    )
    parser.add_argument(
        "--videos",
        nargs='+',
        required=True,
        metavar="VIDEO_ID",
        help="A space-separated list of YouTube video IDs for the context-setting phase (e.g., dQw4w9WgXcQ G_y2p1a2iXQ)."
    )
    
    args = parser.parse_args()
    
    add_profile(args.name, args.desc, args.videos)

if __name__ == "__main__":
    main()
