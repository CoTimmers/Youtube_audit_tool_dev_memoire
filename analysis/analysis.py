import os
import psycopg2
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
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

def connect_to_db():
    """Establishes a connection to the PostgreSQL database."""
    conn_string = f"host='{DB_HOST}' port='{DB_PORT}' dbname='{DB_NAME}' user='{DB_USER}' password='{DB_PASSWORD}'"
    try:
        conn = psycopg2.connect(conn_string)
        print("Database connection established.")
        return conn
    except psycopg2.OperationalError as e:
        print(f"Database Connection Error: {e}")
        return None

def fetch_recommendation_data(conn, profile_name):
    """Fetches recommendation data for a specific profile."""
    query = """
        SELECT
            r.depth,
            r.recommendation_rank,
            r.was_selected,
            v.title,
            v.channel_title,
            v.category_id
        FROM recommendation_log r
        JOIN videos v ON r.recommended_video_id = v.video_youtube_id
        JOIN sessions s ON r.session_id = s.session_id
        JOIN profiles p ON s.profile_id = p.profile_id
        WHERE p.profile_name = %s;
    """
    df = pd.read_sql_query(query, conn, params=(profile_name,))
    return df

def analyze_recommendation_loops(df, profile_name):
    """Analyzes the recommendation data to identify potential loops."""
    print(f"\n--- Analysis for {profile_name} ---")
    
    # Example analysis: Count how many times the same video is recommended
    recommendation_counts = df['title'].value_counts()
    print("\nTop 10 most recommended videos:")
    print(recommendation_counts.head(10))
    
    # Example analysis: Analyze the diversity of recommended channels
    channel_diversity = df['channel_title'].nunique()
    print(f"\nNumber of unique channels recommended: {channel_diversity}")

def main():
    """Main function to run the analysis."""
    conn = connect_to_db()
    if not conn:
        return

    pro_palestine_profile = "Pro-Palestine"
    pro_israel_profile = "Pro-Israel"

    # Fetch data for both profiles
    df_palestine = fetch_recommendation_data(conn, pro_palestine_profile)
    df_israel = fetch_recommendation_data(conn, pro_israel_profile)

    # Analyze the data
    if not df_palestine.empty:
        analyze_recommendation_loops(df_palestine, pro_palestine_profile)
    else:
        print(f"No data found for profile: {pro_palestine_profile}")

    if not df_israel.empty:
        analyze_recommendation_loops(df_israel, pro_israel_profile)
    else:
        print(f"No data found for profile: {pro_israel_profile}")

    # --- VISUALIZATIONS ---
    if not df_palestine.empty and not df_israel.empty:
        # Example visualization: Compare channel diversity
        plt.figure(figsize=(10, 6))
        sns.barplot(x=['Pro-Palestine', 'Pro-Israel'], y=[df_palestine['channel_title'].nunique(), df_israel['channel_title'].nunique()])
        plt.title('Comparison of Recommended Channel Diversity')
        plt.ylabel('Number of Unique Channels')
        plt.savefig('channel_diversity.png')
        print("\nSaved channel diversity comparison chart to channel_diversity.png")

    conn.close()

if __name__ == "__main__":
    main()
