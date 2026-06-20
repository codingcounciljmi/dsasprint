import os

# Helper to load .env file manually without external dotenv dependency
def _load_dotenv():
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' in line:
                    key, val = line.split('=', 1)
                    key = key.strip()
                    val = val.strip().strip("'").strip('"')
                    # Set in os.environ if not already set (retains system shell settings)
                    if key not in os.environ:
                        os.environ[key] = val

_load_dotenv()

class Config:
    PUBLIC_MODE = True
    SERVER_NAME = os.environ.get('SERVER_NAME')
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dsa-sprint-jmi-secret-key-13579')
    
    GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID', '220342930503-4fagmdod8vcr6e94i588p4b2e6500q1g.apps.googleusercontent.com')

    # Supabase Configuration
    SUPABASE_URL = os.environ.get('SUPABASE_URL', '')
    SUPABASE_ANON_KEY = os.environ.get('SUPABASE_ANON_KEY', '')

    # Judge0 compilation URL
    JUDGE0_BASE_URL = os.environ.get('JUDGE0_BASE_URL', 'http://127.0.0.1:2358')
