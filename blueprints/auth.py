from flask import Blueprint, request, jsonify, session
import logging
from services.auth_service import verify_google_id_token
from services.db_service import get_user, save_user, get_all_users

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json or {}
    id_token = data.get('idToken')
    
    if not id_token:
        return jsonify({"success": False, "error": "Missing ID Token"}), 400
        
    decoded_token = verify_google_id_token(id_token)
    if not decoded_token:
        return jsonify({"success": False, "error": "Invalid or expired token"}), 401
        
    uid = decoded_token.get('uid')
    email = decoded_token.get('email', '')
    name = decoded_token.get('name', 'Developer')
    picture = decoded_token.get('picture', '')
    
    # Check if user exists in DB by UID first
    existing_user = get_user(uid)
    
    # If not found by UID, lookup by email to link native Google login to old Firebase account
    if not existing_user and email:
        all_users = get_all_users()
        for u in all_users:
            if u.get('email') == email:
                existing_user = u
                uid = u.get('uid') # Use original Firebase UID
                break

    # Store in Flask session
    session['uid'] = uid
    session['name'] = name
    session['email'] = email
    session['avatar_url'] = picture
    
    needs_onboarding = True
    is_admin_user = email == "dev@codingcouncil.org" or "admin" in email
    if not existing_user:
        save_user(uid, {
            "name": name,
            "email": email,
            "avatar_url": picture,
            "points": 0,
            "streak": 0,
            "registered_contests": [],
            "solved_problems": {},
            "onboarded": False,
            "is_admin": is_admin_user
        })
    else:
        # Update user profile properties from Google Auth if they changed
        save_data = {
            "name": name,
            "email": email,
            "avatar_url": picture
        }
        if is_admin_user:
            save_data["is_admin"] = True
        save_user(uid, save_data)
        needs_onboarding = not existing_user.get("onboarded", False)
        
    return jsonify({"success": True, "needsOnboarding": needs_onboarding, "user": {
        "uid": uid,
        "name": name,
        "email": email,
        "avatar_url": picture
    }})

@auth_bp.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"success": True})

@auth_bp.route('/api/auth/session', methods=['GET'])
def get_session():
    if 'uid' in session:
        return jsonify({
            "authenticated": True,
            "user": {
                "uid": session['uid'],
                "name": session['name'],
                "email": session['email'],
                "avatar_url": session['avatar_url']
            }
        })
    return jsonify({"authenticated": False})
