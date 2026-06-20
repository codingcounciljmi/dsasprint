from flask import Blueprint, render_template, session
from services.db_service import get_user
from services.contest_service import get_contests_dashboard_data

home_bp = Blueprint('home', __name__)

@home_bp.route('/')
def home_index():
    user = None
    if 'uid' in session:
        user = get_user(session['uid'])
        
    contests_data = get_contests_dashboard_data()
    
    import time
    now_epoch = int(time.time())

    # Sprint is at Week 2, Day 2 (Day 8 of 50)
    current_day = 8
    total_days = 50
    syllabus_progress = int((current_day / total_days) * 100)

    return render_template(
        'home.html',
        user=user,
        live_contests=contests_data["live"],
        upcoming_contests=contests_data["upcoming"],
        now_epoch=now_epoch,
        syllabus_progress=syllabus_progress
    )
