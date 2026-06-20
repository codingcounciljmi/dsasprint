import logging
from services.db_service import get_contest, get_problem, get_all_contests

logger = logging.getLogger(__name__)

def get_contest_details(contest_id):
    contest = get_contest(contest_id)
    if not contest:
        return None
        
    import time
    now = int(time.time())

    # Check and update state based on scheduled start_time
    status = contest.get("status")
    start_time = contest.get("start_time")
    duration_mins = contest.get("duration_minutes")
    duration_seconds = (duration_mins if duration_mins is not None else 120) * 60

    if status == "upcoming" and start_time and now >= start_time:
        contest["status"] = "live"
        status = "live"
        from services.db_service import save_contest
        save_contest(contest_id, contest)

    # Check if a live contest has expired
    if status == "live":
        if not start_time:
            contest["start_time"] = now
            from services.db_service import save_contest
            save_contest(contest_id, contest)
            start_time = now
            
        elapsed = now - start_time
        if elapsed >= duration_seconds:
            contest["status"] = "past"
            from services.db_service import save_contest
            save_contest(contest_id, contest)
        
    # Get details of all problems in the contest
    problem_list = []
    for p_id in contest.get("problems", []):
        problem = get_problem(p_id)
        if problem:
            problem_list.append(problem)
            
    contest["problems_detailed"] = problem_list

    # Attach registered candidates
    from services.db_service import get_all_users
    all_users = get_all_users()
    c_registered = []
    for u in all_users:
        if contest.get("id") in u.get("registered_contests", []):
            c_registered.append({
                "uid": u.get("uid"),
                "name": u.get("name", "Competitor"),
                "email": u.get("email", ""),
                "avatar_url": u.get("avatar_url", "")
            })
    contest["registered_candidates"] = c_registered

    return contest

def get_contests_dashboard_data():
    contests = get_all_contests()
    import time
    now = int(time.time())
    
    updated_any = False
    for c in contests:
        status = c.get("status")
        start_time = c.get("start_time")
        duration_mins = c.get("duration_minutes")
        duration_seconds = (duration_mins if duration_mins is not None else 120) * 60

        if status == "upcoming" and start_time and now >= start_time:
            c["status"] = "live"
            from services.db_service import save_contest
            save_contest(c["id"], c)
            updated_any = True
            status = "live"

        if status == "live":
            if not start_time:
                c["start_time"] = now
                from services.db_service import save_contest
                save_contest(c["id"], c)
                updated_any = True
                start_time = now
                
            elapsed = now - start_time
            if elapsed >= duration_seconds:
                c["status"] = "past"
                from services.db_service import save_contest
                save_contest(c["id"], c)
                updated_any = True
                
    if updated_any:
        contests = get_all_contests()
        
    # Populate registered candidates for all contests
    from services.db_service import get_all_users
    all_users = get_all_users()
    for c in contests:
        c_registered = []
        for u in all_users:
            if c.get("id") in u.get("registered_contests", []):
                c_registered.append({
                    "uid": u.get("uid"),
                    "name": u.get("name", "Competitor"),
                    "email": u.get("email", ""),
                    "avatar_url": u.get("avatar_url", "")
                })
        c["registered_candidates"] = c_registered

    live_contests = [c for c in contests if c.get("status") == "live"]
    upcoming_contests = [c for c in contests if c.get("status") == "upcoming"]
    past_contests = [c for c in contests if c.get("status") == "past"]
    
    return {
        "live": live_contests,
        "upcoming": upcoming_contests,
        "past": past_contests
    }
