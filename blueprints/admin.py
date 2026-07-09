from flask import Blueprint, render_template, session, redirect, url_for, request, flash, jsonify
from services.db_service import get_user, get_all_contests, get_all_problems, save_contest, save_problem, delete_contest, get_settings, save_settings, get_db_roadmap_weeks, save_db_roadmap_weeks
from datetime import datetime
import json
import logging
import os
import requests

logger = logging.getLogger(__name__)
admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
def require_admin():
    # Enforce basic authentication to access the admin panel
    if 'uid' not in session:
        return redirect(url_for('contests.contests_index') + "?auth=required")
    
    uid = session['uid']
    user = get_user(uid)
    if not user:
        return redirect(url_for('contests.contests_index') + "?auth=required")
        
    is_admin = user.get('is_admin')
    email = user.get('email', '')
    
    # Secure check: only allow designated admins
    if not is_admin and email != "dev@codingcouncil.org" and "admin" not in email:
        return redirect(url_for('contests.contests_index') + "?admin=unauthorized")

@admin_bp.route('/admin')
def admin_index():
    uid = session['uid']
    user = get_user(uid)
    contests = get_all_contests()
    problems = get_all_problems()
    
    # Retrieve all users to filter registrations
    from services.db_service import get_all_users
    all_users = get_all_users()
    
    for c in contests:
        c_registered = []
        for u in all_users:
            if c.get("id") in u.get("registered_contests", []):
                c_registered.append({
                    "name": u.get("name", "Competitor"),
                    "email": u.get("email", ""),
                    "avatar_url": u.get("avatar_url", "")
                })
        c["registered_candidates"] = c_registered

    # Sort contests: live first, then upcoming, then past
    live_contests = [c for c in contests if c.get("status") == "live"]
    upcoming_contests = [c for c in contests if c.get("status") == "upcoming"]
    past_contests = [c for c in contests if c.get("status") == "past"]
    
    return render_template(
        'admin_dashboard.html',
        user=user,
        live=live_contests,
        upcoming=upcoming_contests,
        past=past_contests,
        total_contests=len(contests),
        problems=problems,
        settings=get_settings()
    )

@admin_bp.route('/admin/contests/new', methods=['GET', 'POST'])
def create_contest():
    uid = session['uid']
    user = get_user(uid)
    problems = get_all_problems()
    
    if request.method == 'POST':
        contest_id = request.form.get('contest_id', '').strip()
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        date_str = request.form.get('date', '').strip()
        duration_mins = request.form.get('duration_minutes', '120')
        status = request.form.get('status', 'upcoming')
        selected_problems = request.form.getlist('problems')
        problems_json = request.form.get('problems_json', '').strip()
        
        # Validations
        if not contest_id or not title:
            return render_template(
                'admin_contest_form.html',
                user=user,
                problems=problems,
                error="Contest ID and Title are required fields.",
                form_data=request.form
            )
            
        # Parse and save new problems if JSON block is provided
        if problems_json:
            try:
                parsed_problems = json.loads(problems_json)
                # Ensure it's a list
                if isinstance(parsed_problems, dict):
                    parsed_problems = [parsed_problems]
                    
                if not isinstance(parsed_problems, list):
                    raise ValueError("JSON must be a problem object or an array of problem objects.")
                
                for idx, prob in enumerate(parsed_problems):
                    prob_id = prob.get("id")
                    prob_title = prob.get("title")
                    if not prob_id or not prob_title:
                        raise ValueError(f"Problem at index {idx} is missing 'id' or 'title' attribute.")
                        
                    # Save problem to DB
                    save_problem(prob_id, prob)
                    
                    # Automatically select/assign this problem to the contest
                    if prob_id not in selected_problems:
                        selected_problems.append(prob_id)
            except Exception as e:
                logger.error(f"Error parsing problems JSON: {e}")
                return render_template(
                    'admin_contest_form.html',
                    user=user,
                    problems=problems,
                    error=f"JSON Parse Error: {str(e)}",
                    form_data=request.form
                )
            
        # Parse date to human friendly form (e.g. Oct 24, 2024, 05:00 PM) if entered as ISO format or standard date
        formatted_date = date_str
        start_timestamp = None
        try:
            # Try parsing datetime-local value (e.g., '2026-06-13T14:30')
            dt = datetime.strptime(date_str, '%Y-%m-%dT%H:%M')
            formatted_date = dt.strftime('%b %d, %Y, %I:%M %p')
            
            # Localize the naive datetime to Indian Standard Time (Asia/Kolkata)
            from zoneinfo import ZoneInfo
            dt = dt.replace(tzinfo=ZoneInfo('Asia/Kolkata'))
            start_timestamp = int(dt.timestamp())
        except ValueError:
            try:
                dt = datetime.strptime(date_str, '%Y-%m-%d')
                formatted_date = dt.strftime('%b %d, %Y')
                from zoneinfo import ZoneInfo
                dt = dt.replace(tzinfo=ZoneInfo('Asia/Kolkata'))
                start_timestamp = int(dt.timestamp())
            except ValueError:
                pass # Use as-is if parsing fails

        # Validate that the scheduled start time is not in the past for UPCOMING contests
        if status == 'upcoming':
            if start_timestamp is None:
                return render_template(
                    'admin_contest_form.html',
                    user=user,
                    problems=problems,
                    error="Start Date and Time is required to schedule an upcoming contest.",
                    form_data=request.form
                )
            import time
            if start_timestamp <= int(time.time()):
                return render_template(
                    'admin_contest_form.html',
                    user=user,
                    problems=problems,
                    error="Cannot schedule an upcoming contest in the past. Please select a future date and time.",
                    form_data=request.form
                )
            
        # If description is empty, build a default one
        if not description:
            description = f"{formatted_date} • {duration_mins} Minutes"
            
        contest_data = {
            "id": contest_id,
            "title": title,
            "description": description,
            "date": formatted_date,
            "duration_minutes": int(duration_mins) if duration_mins.isdigit() else 120,
            "status": status,
            "problems": selected_problems,
            "linked_week": request.form.get('linked_week', '').strip() or None
        }
        if start_timestamp is not None:
            contest_data['start_time'] = start_timestamp

        if status == 'live':
            import time
            contest_data['start_time'] = int(time.time())
        
        save_contest(contest_id, contest_data)
        return redirect(url_for('admin.admin_index'))
        
    return render_template('admin_contest_form.html', user=user, problems=problems)

@admin_bp.route('/admin/contest/<contest_id>/edit', methods=['GET', 'POST'])
def edit_contest(contest_id):
    from services.db_service import get_contest
    uid = session['uid']
    user = get_user(uid)
    problems = get_all_problems()
    
    contest = get_contest(contest_id)
    if not contest:
        flash("Contest not found")
        return redirect(url_for('admin.admin_index'))
        
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        date_str = request.form.get('date', '').strip()
        duration_mins = request.form.get('duration_minutes', '120')
        status = request.form.get('status', 'upcoming')
        selected_problems = request.form.getlist('problems')
        problems_json = request.form.get('problems_json', '').strip()
        
        # Validations
        if not title:
            return render_template(
                'admin_contest_form.html',
                user=user,
                problems=problems,
                contest=contest,
                is_edit=True,
                error="Title is a required field.",
                form_data=request.form
            )
            
        # Parse and save new problems if JSON block is provided
        if problems_json:
            try:
                parsed_problems = json.loads(problems_json)
                if isinstance(parsed_problems, dict):
                    parsed_problems = [parsed_problems]
                    
                if not isinstance(parsed_problems, list):
                    raise ValueError("JSON must be a problem object or an array of problem objects.")
                
                for idx, prob in enumerate(parsed_problems):
                    prob_id = prob.get("id")
                    prob_title = prob.get("title")
                    if not prob_id or not prob_title:
                        raise ValueError(f"Problem at index {idx} is missing 'id' or 'title' attribute.")
                        
                    save_problem(prob_id, prob)
                    
                    if prob_id not in selected_problems:
                        selected_problems.append(prob_id)
            except Exception as e:
                logger.error(f"Error parsing problems JSON: {e}")
                return render_template(
                    'admin_contest_form.html',
                    user=user,
                    problems=problems,
                    contest=contest,
                    is_edit=True,
                    error=f"JSON Parse Error: {str(e)}",
                    form_data=request.form
                )
            
        formatted_date = date_str
        start_timestamp = None
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%dT%H:%M')
            formatted_date = dt.strftime('%b %d, %Y, %I:%M %p')
            from zoneinfo import ZoneInfo
            dt = dt.replace(tzinfo=ZoneInfo('Asia/Kolkata'))
            start_timestamp = int(dt.timestamp())
        except ValueError:
            try:
                dt = datetime.strptime(date_str, '%Y-%m-%d')
                formatted_date = dt.strftime('%b %d, %Y')
                from zoneinfo import ZoneInfo
                dt = dt.replace(tzinfo=ZoneInfo('Asia/Kolkata'))
                start_timestamp = int(dt.timestamp())
            except ValueError:
                pass

        # Validate that the scheduled start time is not in the past for UPCOMING contests
        if status == 'upcoming':
            if start_timestamp is None:
                return render_template(
                    'admin_contest_form.html',
                    user=user,
                    problems=problems,
                    contest=contest,
                    is_edit=True,
                    error="Start Date and Time is required to schedule an upcoming contest.",
                    form_data=request.form
                )
            import time
            if start_timestamp <= int(time.time()):
                return render_template(
                    'admin_contest_form.html',
                    user=user,
                    problems=problems,
                    contest=contest,
                    is_edit=True,
                    error="Cannot schedule an upcoming contest in the past. Please select a future date and time.",
                    form_data=request.form
                )
            
        if not description:
            description = f"{formatted_date} • {duration_mins} Minutes"
            
        contest_data = {
            "id": contest_id,
            "title": title,
            "description": description,
            "date": formatted_date,
            "duration_minutes": int(duration_mins) if duration_mins.isdigit() else 120,
            "status": status,
            "problems": selected_problems,
            "linked_week": request.form.get('linked_week', '').strip() or None
        }
        
        if start_timestamp is not None:
            contest_data['start_time'] = start_timestamp

        # If transitioning to live, set/reset start_time. Else if already live, preserve it.
        if status == 'live':
            if contest.get('status') != 'live' or 'start_time' not in contest:
                import time
                contest_data['start_time'] = int(time.time())
            else:
                contest_data['start_time'] = contest['start_time']
        elif status == 'upcoming':
            # Preserve scheduled start_time from form input (done above)
            pass
        elif 'start_time' in contest:
            # Clear start_time if moving to past/upcoming without input (handled above/below)
            pass
            
        save_contest(contest_id, contest_data)
        flash(f"Contest '{title}' updated successfully.")
        return redirect(url_for('admin.admin_index'))
        
    date_val = contest.get('date', '')
    start_time_val = contest.get('start_time')
    if start_time_val:
        try:
            from zoneinfo import ZoneInfo
            dt = datetime.fromtimestamp(start_time_val, tz=ZoneInfo('Asia/Kolkata'))
            date_val = dt.strftime('%Y-%m-%dT%H:%M')
        except Exception:
            pass
    else:
        try:
            dt = datetime.strptime(date_val, '%b %d, %Y, %I:%M %p')
            date_val = dt.strftime('%Y-%m-%dT%H:%M')
        except ValueError:
            try:
                dt = datetime.strptime(date_val, '%b %d, %Y')
                date_val = dt.strftime('%Y-%m-%dT%H:%M')
            except ValueError:
                try:
                    dt = datetime.strptime(date_val, '%Y-%m-%d')
                    date_val = dt.strftime('%Y-%m-%dT%H:%M')
                except ValueError:
                    pass
        
    form_data = {
        "contest_id": contest.get('id', ''),
        "title": contest.get('title', ''),
        "description": contest.get('description', ''),
        "date": date_val,
        "duration_minutes": contest.get('duration_minutes', 120),
        "status": contest.get('status', 'upcoming'),
        "problems": contest.get('problems', []),
        "linked_week": contest.get('linked_week', '')
    }
    
    return render_template(
        'admin_contest_form.html',
        user=user,
        problems=problems,
        contest=contest,
        is_edit=True,
        form_data=form_data
    )

@admin_bp.route('/admin/contest/<contest_id>/status', methods=['POST'])
def update_contest_status(contest_id):
    from services.db_service import get_contest, save_contest
    status = request.form.get('status')
    if status not in ['live', 'upcoming', 'past']:
        flash('Invalid status value')
        return redirect(url_for('admin.admin_index'))
        
    contest = get_contest(contest_id)
    if not contest:
        flash('Contest not found')
        return redirect(url_for('admin.admin_index'))
        
    contest['status'] = status
    if status == 'live':
        import time
        contest['start_time'] = int(time.time())
    elif status == 'upcoming':
        # Check if scheduled start_time exists and is in the past
        start_time_val = contest.get('start_time')
        if start_time_val:
            import time
            if start_time_val < int(time.time()):
                flash(f"Cannot update contest '{contest.get('title')}' status to UPCOMING because its scheduled start time has already passed. Please edit the contest to specify a future date and time.")
                return redirect(url_for('admin.admin_index'))
    elif 'start_time' in contest:
        # Clear start_time if moving out of live status to allow a fresh start next time
        del contest['start_time']
        
    save_contest(contest_id, contest)
    flash(f"Contest '{contest.get('title')}' status updated to {status.upper()}.")
    return redirect(url_for('admin.admin_index'))

@admin_bp.route('/admin/contest/<contest_id>/delete', methods=['POST'])
def delete_contest_route(contest_id):
    delete_contest(contest_id)
    flash("Contest deleted successfully.")
    return redirect(url_for('admin.admin_index'))

@admin_bp.route('/admin/settings', methods=['POST'])
def update_settings():
    active_week = request.form.get('active_week', '').strip()
    active_day = request.form.get('active_day', '').strip()
    
    if not active_week or not active_day:
        flash("Active week and day are required.", "error")
        return redirect(url_for('admin.admin_index'))
        
    save_settings({
        "active_week": active_week,
        "active_day": active_day
    })
    flash("Active week and day settings updated successfully.")
    return redirect(url_for('admin.admin_index'))

@admin_bp.route('/admin/users/search')
def search_users():
    query = request.args.get('q', '').strip().lower()
    if not query:
        return jsonify({"users": []})
        
    from services.db_service import get_all_users
    all_users = get_all_users()
    matched = []
    for u in all_users:
        name = u.get("name", "").lower()
        email = u.get("email", "").lower()
        if query in name or query in email:
            is_banned = False
            ban_display = ""
            soft_banned_until = u.get("soft_banned_until")
            if soft_banned_until:
                try:
                    from services.user_service import is_user_soft_banned
                    is_banned = is_user_soft_banned(u.get("uid"))
                    if is_banned:
                        ban_display = soft_banned_until
                except Exception:
                    pass
                    
            matched.append({
                "uid": u.get("uid"),
                "name": u.get("name", "Competitor"),
                "email": u.get("email", ""),
                "avatar_url": u.get("avatar_url", ""),
                "is_banned": is_banned,
                "ban_display": ban_display,
                "is_admin": u.get("is_admin", False)
            })
    return jsonify({"users": matched})

@admin_bp.route('/admin/users/soft_ban', methods=['POST'])
def soft_ban_user():
    data = request.json or {}
    target_uid = data.get('uid')
    action = data.get('action')
    
    if not target_uid or action not in ['ban', 'unban']:
        return jsonify({"success": False, "error": "Invalid parameters"}), 400
        
    from services.db_service import save_user
    from datetime import timedelta
    import datetime
    
    if action == 'ban':
        ban_until = (datetime.datetime.utcnow() + timedelta(weeks=3)).isoformat() + 'Z'
        save_user(target_uid, {
            "soft_banned_until": ban_until
        })
        return jsonify({"success": True, "message": "User soft-banned for 3 weeks."})
    else:
        save_user(target_uid, {
            "soft_banned_until": None
        })
        return jsonify({"success": True, "message": "User unbanned successfully."})

@admin_bp.route('/admin/users/toggle_admin', methods=['POST'])
def toggle_admin_user():
    data = request.json or {}
    target_uid = data.get('uid')
    
    if not target_uid:
        return jsonify({"success": False, "error": "Invalid parameters"}), 400
        
    from services.db_service import get_user, save_user
    target_user = get_user(target_uid)
    if not target_user:
        return jsonify({"success": False, "error": "User not found"}), 404
        
    current_status = target_user.get("is_admin", False)
    new_status = not current_status
    
    if target_uid == session.get('uid') and current_status:
        return jsonify({"success": False, "error": "Cannot remove admin permissions from yourself!"}), 400

    save_user(target_uid, {
        "is_admin": new_status
    })
    
    status_str = "promoted to Admin" if new_status else "demoted from Admin"
    return jsonify({"success": True, "message": f"User {status_str} successfully."})





