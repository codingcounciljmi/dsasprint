from flask import Blueprint, render_template, session, redirect, url_for, abort
from services.db_service import get_user, get_submissions_by_user

profile_bp = Blueprint('profile', __name__)

@profile_bp.route('/profile')
def profile_index():
    if 'uid' not in session:
        return redirect(url_for('contests.contests_index') + "?auth=required")
        
    uid = session['uid']
    user = get_user(uid)
    submissions = get_submissions_by_user(uid)
    
    # Calculate stats
    solved_count = len(user.get("solved_problems", {}))
    
    return render_template(
        'profile.html',
        user=user,
        profile_user=user,
        submissions=submissions,
        solved_count=solved_count,
        is_own_profile=True
    )

@profile_bp.route('/profile/<uid>')
def profile_view(uid):
    profile_user = get_user(uid)
    if not profile_user:
        abort(404)
    
    submissions = get_submissions_by_user(uid)
    
    # Calculate stats
    solved_count = len(profile_user.get("solved_problems", {}))
    
    # Check if viewing own profile
    is_own = ('uid' in session and session['uid'] == uid)
    
    # Load logged in user for base.html navbar
    logged_in_user = None
    if 'uid' in session:
        logged_in_user = get_user(session['uid'])
        
    return render_template(
        'profile.html',
        user=logged_in_user,
        profile_user=profile_user,
        submissions=submissions,
        solved_count=solved_count,
        is_own_profile=is_own
    )
