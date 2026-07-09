import json
import os
import logging
from datetime import datetime
from services.supabase_service import get_supabase_client

logger = logging.getLogger(__name__)

# Fallback local file db path
LOCAL_DB_PATH = 'db.json'

def load_questions_seed():
    seed_path = '/home/arshad/questions.json'
    if os.path.exists(seed_path):
        with open(seed_path, 'r') as f:
            return json.load(f)
    return []

def _ensure_problem_boilerplates(problem_data):
    if "starterCode" not in problem_data or not isinstance(problem_data["starterCode"], dict):
        problem_data["starterCode"] = {}
        
    sc = problem_data["starterCode"]
    
    if "cpp" not in sc or not sc["cpp"]:
        sc["cpp"] = (
            "#include <iostream>\n"
            "#include <vector>\n"
            "#include <string>\n"
            "using namespace std;\n\n"
            "// Write C++ code here\n"
            "void solve() {\n"
            "    \n"
            "}\n\n"
            "int main() {\n"
            "    ios_base::sync_with_stdio(false);\n"
            "    cin.tie(NULL);\n"
            "    solve();\n"
            "    return 0;\n"
            "}"
        )
        
    if "java" not in sc or not sc["java"]:
        sc["java"] = (
            "import java.util.*;\n"
            "import java.io.*;\n\n"
            "public class Main {\n"
            "    public static void main(String[] args) throws IOException {\n"
            "        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));\n"
            "        // Write Java code here\n"
            "        \n"
            "    }\n"
            "}"
        )
        
    if "python" not in sc or not sc["python"]:
        sc["python"] = (
            "import sys\n\n"
            "def solve():\n"
            "    # Write Python code here\n"
            "    pass\n\n"
            "if __name__ == '__main__':\n"
            "    solve()"
        )
    return problem_data

# Helper to initialize local DB if not exists
def _init_local_db():
    if not os.path.exists(LOCAL_DB_PATH):
        questions = load_questions_seed()
        default_data = {
            "users": {},
            "contests": {},
            "problems": {p["id"]: _ensure_problem_boilerplates(p) for p in questions},
            "submissions": {}
        }
        with open(LOCAL_DB_PATH, 'w') as f:
            json.dump(default_data, f, indent=2)

_init_local_db()

def _read_local_db():
    _init_local_db()
    with open(LOCAL_DB_PATH, 'r') as f:
        return json.load(f)

def _write_local_db(data):
    with open(LOCAL_DB_PATH, 'w') as f:
        json.dump(data, f, indent=2)

# Seeding Supabase if it's connected and empty
def seed_supabase_if_empty():
    client = get_supabase_client()
    if client is None:
        return
        
    try:
        # Check if problems table is empty
        problems = client.table('problems').select("id")
        if problems is None or len(problems) == 0:
            logger.info("Supabase 'problems' table is empty. Seeding from questions.json...")
            questions = load_questions_seed()
            for p in questions:
                client.table('problems').upsert(_ensure_problem_boilerplates(p), "id")
                
        # Only seed contests and mock users in non-production environments
        if os.environ.get('FLASK_ENV') != 'production':
            # Check if contests table is empty
            contests = client.table('contests').select("id")
            if contests is None or len(contests) == 0:
                logger.info("Supabase 'contests' table is empty. Seeding default contests...")
                local_db = _read_local_db()
                for c_id, c_data in local_db["contests"].items():
                    client.table('contests').upsert(c_data, "id")

            # Check if users table is empty
            users = client.table('users').select("uid")
            if users is None or len(users) <= 1:
                logger.info("Supabase 'users' table is empty or has only one user. Seeding mock competitors...")
                local_db = _read_local_db()
                for u_id, u_data in local_db["users"].items():
                    if u_id.startswith("comp-"):
                        client.table('users').upsert(u_data, "uid")
    except Exception as e:
        logger.error(f"Failed to seed Supabase: {e}")

# Run seeding attempt
seed_supabase_if_empty()

# --- Unified Database Service Interface ---

def get_user(uid):
    client = get_supabase_client()
    user = None
    if client is not None:
        try:
            user = client.table('users').get_by_id(uid, 'uid')
        except Exception as e:
            logger.error(f"Supabase get_user error: {e}")
            
    # Fallback / merge with local DB
    local_data = _read_local_db()
    local_user = local_data["users"].get(uid)
    if not user:
        user = local_user
        if user:
            user["uid"] = uid
    else:
        # Merge local-only fields (like soft_banned_until) into the cloud user dict
        if local_user and "soft_banned_until" in local_user:
            user["soft_banned_until"] = local_user["soft_banned_until"]
    return user

def save_user(uid, user_data):
    # Merge payload with existing to avoid overwriting unrelated columns
    existing = get_user(uid)
    if existing:
        payload = existing.copy()
        payload.update(user_data)
    else:
        payload = {
            "uid": uid,
            "name": user_data.get("name", ""),
            "email": user_data.get("email", ""),
            "avatar_url": user_data.get("avatar_url", ""),
            "points": 0,
            "streak": 0,
            "registered_contests": [],
            "solved_problems": {},
            "onboarded": False,
            "is_admin": user_data.get("is_admin", False)
        }
        payload.update(user_data)

    client = get_supabase_client()
    if client is not None:
        try:
            client.table('users').upsert(payload, 'uid')
        except Exception as e:
            logger.error(f"Supabase save_user error: {e}")
            
    # Always write to local DB as fallback/sync (including the soft ban state)
    local_data = _read_local_db()
    local_data["users"][uid] = payload
    _write_local_db(local_data)
    return True

def get_all_users():
    client = get_supabase_client()
    users = None
    if client is not None:
        try:
            users = client.table('users').select()
        except Exception as e:
            logger.error(f"Supabase get_all_users error: {e}")
            
    local_data = _read_local_db()
    if users is None:
        return list(local_data["users"].values())
        
    # Merge local-only fields (like soft_banned_until) into the cloud users list
    for u in users:
        u_uid = u.get("uid")
        if u_uid and u_uid in local_data["users"]:
            local_user = local_data["users"][u_uid]
            if "soft_banned_until" in local_user:
                u["soft_banned_until"] = local_user["soft_banned_until"]
    return users

def get_problem(problem_id):
    client = get_supabase_client()
    if client is not None:
        try:
            prob = client.table('problems').get_by_id(problem_id, 'id')
            if prob:
                return prob
        except Exception as e:
            logger.error(f"Supabase get_problem error: {e}")
            
    local_data = _read_local_db()
    return local_data["problems"].get(problem_id)

def get_all_problems():
    client = get_supabase_client()
    if client is not None:
        try:
            problems = client.table('problems').select()
            if problems is not None:
                return problems
        except Exception as e:
            logger.error(f"Supabase get_all_problems error: {e}")
            
    local_data = _read_local_db()
    return list(local_data["problems"].values())

def get_contest(contest_id):
    client = get_supabase_client()
    if client is not None:
        try:
            contest = client.table('contests').get_by_id(contest_id, 'id')
            if contest:
                return contest
        except Exception as e:
            logger.error(f"Supabase get_contest error: {e}")
            
    local_data = _read_local_db()
    return local_data["contests"].get(contest_id)

def get_all_contests():
    client = get_supabase_client()
    if client is not None:
        try:
            contests = client.table('contests').select()
            if contests is not None:
                return contests
        except Exception as e:
            logger.error(f"Supabase get_all_contests error: {e}")
            
    local_data = _read_local_db()
    return list(local_data["contests"].values())

def save_submission(sub_id, submission_data):
    # Ensure ID is in submission data
    payload = submission_data.copy()
    payload["id"] = sub_id

    client = get_supabase_client()
    if client is not None:
        try:
            client.table('submissions').upsert(payload, 'id')
        except Exception as e:
            logger.error(f"Supabase save_submission error: {e}")
            
    local_data = _read_local_db()
    local_data["submissions"][sub_id] = payload
    _write_local_db(local_data)
    return True

def _submission_sort_key(sub):
    t_str = str(sub.get("timestamp", ""))
    if not t_str:
        return (0, "")
    try:
        # Check if it looks like a valid ISO timestamp format (e.g., YYYY-MM-DD...)
        if len(t_str) >= 10 and t_str[4] == '-' and t_str[7] == '-':
            from datetime import datetime
            clean_str = t_str.replace('Z', '+00:00')
            datetime.fromisoformat(clean_str)
            return (1, t_str)
    except Exception:
        pass
    return (0, t_str)

def get_submissions_by_user(uid):
    # Build a map of problem_id to maxScore to populate missing fields on old submissions
    try:
        problems = get_all_problems()
        problems_map = {p.get("id"): p.get("maxScore", 100) for p in problems if p.get("id")}
    except Exception as e:
        logger.error(f"Error getting problems for submissions map: {e}")
        problems_map = {}

    client = get_supabase_client()
    if client is not None:
        try:
            user_subs = client.table('submissions').get_by_filter(f"uid=eq.{uid}")
            if user_subs is not None:
                for s in user_subs:
                    if "maxScore" not in s or s["maxScore"] is None:
                        s["maxScore"] = problems_map.get(s.get("problemId"), 100)
                user_subs.sort(key=_submission_sort_key, reverse=True)
                return user_subs
        except Exception as e:
            logger.error(f"Supabase get_submissions_by_user error: {e}")
            
    local_data = _read_local_db()
    user_subs = [s for s in local_data["submissions"].values() if s.get("uid") == uid]
    for s in user_subs:
        if "maxScore" not in s or s["maxScore"] is None:
            s["maxScore"] = problems_map.get(s.get("problemId"), 100)
    user_subs.sort(key=_submission_sort_key, reverse=True)
    return user_subs

def save_contest(contest_id, contest_data):
    # Merge payload with existing to avoid overwriting unrelated columns
    existing = get_contest(contest_id)
    if existing:
        payload = existing.copy()
        payload.update(contest_data)
    else:
        payload = contest_data.copy()
    payload["id"] = contest_id

    client = get_supabase_client()
    if client is not None:
        try:
            client.table('contests').upsert(payload, 'id')
        except Exception as e:
            logger.error(f"Supabase save_contest error: {e}")
            
    # Always write to local DB as fallback/sync
    local_data = _read_local_db()
    if "contests" not in local_data:
        local_data["contests"] = {}
    local_data["contests"][contest_id] = payload
    _write_local_db(local_data)
    return True

def save_problem(problem_id, problem_data):
    # Ensure starterCode is present and complete for all three languages
    clean_data = _ensure_problem_boilerplates(problem_data)
    
    # Merge payload with existing to avoid overwriting
    existing = get_problem(problem_id)
    if existing:
        payload = existing.copy()
        payload.update(clean_data)
    else:
        payload = clean_data.copy()
    payload["id"] = problem_id

    client = get_supabase_client()
    if client is not None:
        try:
            supabase_payload = payload.copy()
            if "url" in supabase_payload:
                del supabase_payload["url"]
            client.table('problems').upsert(supabase_payload, 'id')
        except Exception as e:
            logger.error(f"Supabase save_problem error: {e}")
            
    # Always write to local DB as fallback/sync
    local_data = _read_local_db()
    if "problems" not in local_data:
        local_data["problems"] = {}
    local_data["problems"][problem_id] = payload
    _write_local_db(local_data)
    return True

def delete_contest(contest_id):
    client = get_supabase_client()
    if client is not None:
        try:
            client.table('contests').delete(contest_id, 'id')
        except Exception as e:
            logger.error(f"Supabase delete_contest error: {e}")
            
    local_data = _read_local_db()
    if "contests" in local_data and contest_id in local_data["contests"]:
        del local_data["contests"][contest_id]
        _write_local_db(local_data)
        return True
    return False

def delete_problem(problem_id):
    client = get_supabase_client()
    if client is not None:
        try:
            client.table('problems').delete(problem_id, 'id')
        except Exception as e:
            logger.error(f"Supabase delete_problem error: {e}")
            
    local_data = _read_local_db()
    if "problems" in local_data and problem_id in local_data["problems"]:
        del local_data["problems"][problem_id]
        _write_local_db(local_data)
        return True
    return False

def delete_user(uid):
    client = get_supabase_client()
    if client is not None:
        try:
            client.table('users').delete(uid, 'uid')
        except Exception as e:
            logger.error(f"Supabase delete_user error: {e}")
            
    local_data = _read_local_db()
    if "users" in local_data and uid in local_data["users"]:
        del local_data["users"][uid]
        _write_local_db(local_data)
        return True
    return False

def get_settings():
    local_data = _read_local_db()
    if "settings" not in local_data:
        local_data["settings"] = {
            "active_week": "2",
            "active_day": "8"
        }
        _write_local_db(local_data)
    return local_data["settings"]

def save_settings(settings_data):
    local_data = _read_local_db()
    if "settings" not in local_data:
        local_data["settings"] = {}
    local_data["settings"].update(settings_data)
    _write_local_db(local_data)
    return True

def get_db_roadmap_weeks():
    local_data = _read_local_db()
    return local_data.get("roadmap_weeks")

def save_db_roadmap_weeks(weeks_data):
    local_data = _read_local_db()
    local_data["roadmap_weeks"] = weeks_data
    _write_local_db(local_data)
    return True


