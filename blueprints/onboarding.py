from flask import Blueprint, render_template, session, redirect, url_for, request
from services.db_service import get_user, save_user

onboarding_bp = Blueprint('onboarding', __name__)

@onboarding_bp.route('/onboarding', methods=['GET', 'POST'])
def onboarding_index():
    if 'uid' not in session:
        return redirect(url_for('contests.contests_index') + "?auth=required")
        
    uid = session['uid']
    user = get_user(uid)
    
    if request.method == 'POST':
        # Retrieve form data
        name = request.form.get('name', '').strip()
        gender = request.form.get('gender', '')
        course = request.form.get('course', '')
        branch = request.form.get('branch', '')
        year = request.form.get('year', '')
        goals = request.form.getlist('goals')
        
        # Construct updated user dictionary
        updated_data = {
            "name": name,
            "gender": gender,
            "course": course,
            "branch": branch,
            "year": year,
            "goals": goals,
            "onboarded": True
        }
        
        # Save to DB (Firestore / db.json)
        save_user(uid, updated_data)
        
        # Update flask session
        session['name'] = name
        
        return redirect(url_for('home.home_index'))
        
    return render_template('onboarding.html', user=user)
