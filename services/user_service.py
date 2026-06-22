from datetime import datetime, date
import logging
from services.db_service import get_user, save_user, get_all_users

logger = logging.getLogger(__name__)

def update_user_streak(uid):
    user = get_user(uid)
    if not user:
        return False
        
    last_active_str = user.get("last_active")
    today = date.today()
    
    streak = user.get("streak", 0)
    
    if last_active_str:
        try:
            # Parse ISO timestamp or string date
            last_active = datetime.fromisoformat(last_active_str.replace('Z', '+00:00')).date()
            delta = (today - last_active).days
            if delta == 1:
                streak += 1
            elif delta > 1:
                streak = 1
        except Exception as e:
            logger.error(f"Error parsing last active date: {e}")
            streak = 1
    else:
        streak = 1
        
    save_user(uid, {
        "streak": streak,
        "last_active": datetime.utcnow().isoformat() + 'Z'
    })
    return streak

def register_user_for_contest(uid, contest_id):
    user = get_user(uid)
    if not user:
        return False
        
    registered = user.get("registered_contests", [])
    if contest_id not in registered:
        registered.append(contest_id)
        save_user(uid, {
            "registered_contests": registered
        })
        return True
    return False

def record_problem_solve(uid, problem_id, score, status):
    user = get_user(uid)
    if not user:
        return False
        
    solved_problems = user.get("solved_problems", {})
    prev_solve = solved_problems.get(problem_id, {})
    prev_score = prev_solve.get("score", 0)
    
    # Only update points if the new score is higher
    is_higher_score = score > prev_score
    
    solved_problems[problem_id] = {
        "score": max(score, prev_score),
        "status": status,
        "solved_at": datetime.utcnow().isoformat() + 'Z'
    }
    
    updated_fields = {
        "solved_problems": solved_problems
    }
    
    if is_higher_score:
        additional_points = score - prev_score
        updated_fields["points"] = user.get("points", 0) + additional_points
        
    save_user(uid, updated_fields)
    update_user_streak(uid)
    return True

def get_global_rankings():
    users = get_all_users()
    # Sort users by points desc, then streak desc, then name
    users.sort(key=lambda x: (x.get("points", 0), x.get("streak", 0)), reverse=True)
    
    # Append Rank number
    for idx, u in enumerate(users):
        u["rank"] = idx + 1
    return users

def get_user_rank_and_stats(uid):
    rankings = get_global_rankings()
    for u in rankings:
        if u.get("uid") == uid:
            return u
    return None

def get_contest_rankings(contest_id):
    from services.db_service import get_contest
    contest = get_contest(contest_id)
    if not contest:
        return []
        
    contest_problems = set(contest.get("problems", []))
    contest_start_time = contest.get("start_time", 0)
    users = get_all_users()
    
    def format_duration(seconds):
        if seconds is None:
            return "-"
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        else:
            return f"{m:02d}:{s:02d}"
            
    rankings = []
    for u in users:
        user_contest_score = 0
        solved_count = 0
        solved_problems = u.get("solved_problems", {})
        
        last_solve_elapsed = None
        for p_id, solve_data in solved_problems.items():
            if p_id in contest_problems and solve_data.get("status") == "Accepted":
                user_contest_score += solve_data.get("score", 0)
                solved_count += 1
                solved_at_str = solve_data.get("solved_at")
                if solved_at_str and contest_start_time:
                    try:
                        solved_at_ts = datetime.fromisoformat(solved_at_str.replace('Z', '+00:00')).timestamp()
                        elapsed = int(solved_at_ts - contest_start_time)
                        if elapsed < 0:
                            elapsed = 0
                        if last_solve_elapsed is None or elapsed > last_solve_elapsed:
                            last_solve_elapsed = elapsed
                    except Exception as e:
                        logger.error(f"Error parsing solve time: {e}")
                        
        # Include user if they are registered or scored in this contest
        registered = contest_id in u.get("registered_contests", [])
        if registered or user_contest_score > 0:
            u_rank = {
                "uid": u.get("uid"),
                "name": u.get("name"),
                "email": u.get("email"),
                "avatar_url": u.get("avatar_url"),
                "points": user_contest_score,
                "solved_count": solved_count,
                "streak": u.get("streak", 0),
                "course": u.get("course"),
                "branch": u.get("branch"),
                "time_taken_seconds": last_solve_elapsed,
                "time_taken_display": format_duration(last_solve_elapsed)
            }
            rankings.append(u_rank)
            
    # Sort rankings by points descending, then solved_count descending, then time_taken_seconds ascending, then streak descending
    def ranking_key(x):
        time_val = x["time_taken_seconds"] if x.get("time_taken_seconds") is not None else 999999999
        return (-x["points"], -x["solved_count"], time_val, -x["streak"])
        
    rankings.sort(key=ranking_key)
    
    for idx, r in enumerate(rankings):
        r["rank"] = idx + 1
        
    return rankings

def submit_contest_early(uid, contest_id):
    user = get_user(uid)
    if not user:
        return False
        
    submitted = user.get("submitted_contests", [])
    if contest_id not in submitted:
        submitted.append(contest_id)
        save_user(uid, {
            "submitted_contests": submitted
        })
        return True
    return False

def is_user_soft_banned(uid):
    user = get_user(uid)
    if not user or not user.get("soft_banned_until"):
        return False
    try:
        banned_until_str = user["soft_banned_until"]
        if banned_until_str.endswith('Z'):
            banned_until_str = banned_until_str[:-1]
        banned_until = datetime.fromisoformat(banned_until_str)
        return datetime.utcnow() < banned_until
    except Exception as e:
        logger.error(f"Error parsing soft ban date: {e}")
        return False


