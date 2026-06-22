from flask import Blueprint, render_template, session, redirect, url_for, request, jsonify
from config import Config
from services.db_service import get_user, get_problem, get_all_problems
from services.contest_service import get_contests_dashboard_data, get_contest_details
from services.user_service import register_user_for_contest, get_contest_rankings, submit_contest_early, is_user_soft_banned

contests_bp = Blueprint('contests', __name__)

@contests_bp.route('/contests')
def contests_index():
    user = None
    if 'uid' in session:
        user = get_user(session['uid'])
        
    import time
    now_epoch = int(time.time())
    dashboard_data = get_contests_dashboard_data()
    return render_template(
        'contests.html',
        user=user,
        live=dashboard_data["live"],
        upcoming=dashboard_data["upcoming"],
        past=dashboard_data["past"],
        now_epoch=now_epoch
    )

@contests_bp.route('/contests/register/<contest_id>', methods=['GET', 'POST'])
def register(contest_id):
    if 'uid' not in session:
        # Redirect to contests page with modal login instruction
        return redirect(url_for('contests.contests_index') + "?auth=required")
        
    uid = session['uid']
    if is_user_soft_banned(uid):
        return redirect(url_for('contests.contests_index') + "?banned=true")
    user = get_user(uid)
    contest = get_contest_details(contest_id)
    if not contest:
        return "Contest not found", 404
        
    # Registration timing check
    import time
    now = int(time.time())
    start_time = contest.get("start_time")
    status = contest.get("status")
    
    # Allow registration ONLY if MORE than 30 minutes are left before start_time.
    # Close registration once 30 minutes or less are left (i.e. now >= start_time - 30 mins).
    if status == "upcoming" and start_time:
        if now >= (start_time - 30 * 60):
            return redirect(url_for('contests.contests_index') + "?registration=closed")
            
    if request.method == 'POST':
        register_user_for_contest(uid, contest_id)
        return redirect(url_for('contests.live_contest', contest_id=contest_id))
        
    # Check if already registered
    is_registered = contest_id in user.get("registered_contests", [])
    if is_registered:
        return redirect(url_for('contests.live_contest', contest_id=contest_id))
        
    return render_template(
        'registration.html',
        user=user,
        contest=contest
    )

@contests_bp.route('/contests/submit/<contest_id>', methods=['POST'])
def submit_contest(contest_id):
    if 'uid' not in session:
        return redirect(url_for('contests.contests_index') + "?auth=required")
    uid = session['uid']
    submit_contest_early(uid, contest_id)
    return redirect(url_for('contests.contests_index') + "?contest=submitted")

@contests_bp.route('/contests/live/<contest_id>')
def live_contest(contest_id):
    if 'uid' not in session:
        return redirect(url_for('contests.contests_index') + "?auth=required")
        
    uid = session['uid']
    if is_user_soft_banned(uid):
        return redirect(url_for('contests.contests_index') + "?banned=true")
    user = get_user(uid)
    
    contest = get_contest_details(contest_id)
    if not contest:
        return "Contest not found", 404
        
    if contest.get("status") != "past" and user and contest_id in user.get("submitted_contests", []):
        return redirect(url_for('contests.contests_index') + "?contest=submitted")
        
    # Check registration
    is_registered = contest_id in user.get("registered_contests", []) if user else False
    if not is_registered and contest.get("status") == "live" and uid:
        # Force register
        register_user_for_contest(uid, contest_id)
        
    if contest and contest.get("status") == "upcoming":
        return redirect(url_for('contests.contests_index') + "?contest=upcoming")
        
    if contest and contest.get("status") == "past":
        return redirect(url_for('contests.contests_index') + "?contest=finished")
        
    # Calculate remaining seconds
    import time
    remaining_seconds = 0
    if contest.get("status") == "live" and "start_time" in contest:
        elapsed = int(time.time()) - contest["start_time"]
        duration_seconds = contest.get("duration_minutes", 120) * 60
        remaining_seconds = max(0, duration_seconds - elapsed)
        
    return render_template(
        'live_main.html',
        user=user,
        contest=contest,
        remaining_seconds=remaining_seconds
    )

@contests_bp.route('/contests/live/<contest_id>/problem/<problem_id>')
def coding_workspace(contest_id, problem_id):
    if 'uid' not in session:
        return redirect(url_for('contests.contests_index') + "?auth=required")
        
    uid = session['uid']
    if is_user_soft_banned(uid):
        return redirect(url_for('contests.contests_index') + "?banned=true")
    user = get_user(uid)
    
    contest = get_contest_details(contest_id)
    problem = get_problem(problem_id)
    
    if not problem:
        return "Problem not found", 404
        
    if contest.get("status") != "past" and user and contest_id in user.get("submitted_contests", []):
        return redirect(url_for('contests.contests_index') + "?contest=submitted")
        
    if contest and contest.get("status") == "upcoming":
        return redirect(url_for('contests.contests_index') + "?contest=upcoming")
        
    # Calculate remaining seconds
    import time
    remaining_seconds = 0
    if contest.get("status") == "live" and "start_time" in contest:
        elapsed = int(time.time()) - contest["start_time"]
        duration_seconds = contest.get("duration_minutes", 120) * 60
        remaining_seconds = max(0, duration_seconds - elapsed)
        
    return render_template(
        'question.html',
        user=user,
        contest=contest,
        problem=problem,
        remaining_seconds=remaining_seconds
    )

@contests_bp.route('/contests/past/<contest_id>')
def past_contest_detail(contest_id):
    user = None
    if 'uid' in session:
        user = get_user(session['uid'])
        
    contest = get_contest_details(contest_id)
    if not contest:
        return "Contest not found", 404
        
    standings = get_contest_rankings(contest_id)
    
    # Calculate user's personal stats for this contest
    user_stats = {
        "rank": "N/A",
        "score": 0,
        "solved_count": 0,
        "total_count": len(contest.get("problems", []))
    }
    
    if user:
        # Find user in standings
        for rank_entry in standings:
            if rank_entry.get("uid") == user.get("uid"):
                user_stats["rank"] = f"#{rank_entry.get('rank')}"
                user_stats["score"] = rank_entry.get("points", 0)
                user_stats["solved_count"] = rank_entry.get("solved_count", 0)
                break
                
    return render_template(
        'past_contest_detail.html',
        user=user,
        contest=contest,
        problems=contest.get("problems_detailed", []),
        standings=standings,
        user_stats=user_stats
    )
