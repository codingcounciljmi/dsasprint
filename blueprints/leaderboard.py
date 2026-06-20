from flask import Blueprint, render_template, request, session
from services.db_service import get_user
from services.user_service import get_global_rankings, get_user_rank_and_stats

leaderboard_bp = Blueprint('leaderboard', __name__)

@leaderboard_bp.route('/leaderboard')
def leaderboard_index():
    user = None
    if 'uid' in session:
        user = get_user(session['uid'])
        
    course = request.args.get('course', '')
    branch = request.args.get('branch', '')
    search = request.args.get('search', '').lower()
    
    all_rankings = get_global_rankings()
    
    # Filter by course, branch, and search
    filtered_rankings = []
    for u in all_rankings:
        # Mock course and branch on user if missing so the filters are fully operational
        if not u.get("course"):
            # Semi-randomly assign for mock/real display consistency
            email = u.get("email", "")
            if "ce" in email or "comp" in email or "dev" in email:
                u["course"] = "btech"
                u["branch"] = "computer"
            elif "mech" in email:
                u["course"] = "btech"
                u["branch"] = "mechanical"
            elif "elec" in email:
                u["course"] = "diploma"
                u["branch"] = "dip_electrical"
            else:
                u["course"] = "bsc"
                u["branch"] = "bsc_cs"
                
        # Matching filters
        if course and u.get("course") != course:
            continue
        if branch and u.get("branch") != branch:
            continue
        if search and search not in u.get("name", "").lower() and search not in u.get("email", "").lower():
            continue
            
        filtered_rankings.append(u)
        
    # Get current user's rank details if logged in
    user_stats = None
    if user:
        user_stats = get_user_rank_and_stats(user["uid"])
        
    return render_template(
        'leaderboard.html',
        user=user,
        rankings=filtered_rankings,
        user_stats=user_stats,
        selected_course=course,
        selected_branch=branch,
        search_query=search
    )
