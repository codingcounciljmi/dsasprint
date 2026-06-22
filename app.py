from flask import Flask
import logging
from config import Config
from blueprints.auth import auth_bp
from blueprints.api import api_bp
from blueprints.home import home_bp
from blueprints.roadmap import roadmap_bp
from blueprints.contests import contests_bp
from blueprints.leaderboard import leaderboard_bp
from blueprints.profile import profile_bp
from blueprints.onboarding import onboarding_bp
from blueprints.admin import admin_bp

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s : %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(api_bp)
app.register_blueprint(home_bp)
app.register_blueprint(roadmap_bp)
app.register_blueprint(contests_bp)
app.register_blueprint(leaderboard_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(onboarding_bp)
app.register_blueprint(admin_bp)

from flask import Flask, request, redirect, url_for, session
from services.db_service import get_user

@app.before_request
def check_onboarding():
    # If PUBLIC_MODE is enabled, skip all onboarding redirects
    if getattr(Config, 'PUBLIC_MODE', False):
        return None
    # Allow assets, static files, login/logout actions, and onboarding route itself
    path = request.path
    if (path.startswith('/static/') or 
        path.startswith('/api/auth/') or 
        path == '/onboarding'):
        return None
        
    if 'uid' in session:
        user = get_user(session['uid'])
        if user and not user.get('onboarded'):
            # Only redirect if not already onboarded
            return redirect(url_for('onboarding.onboarding_index'))
    return None

@app.context_processor
def inject_global_vars():
    from services.user_service import is_user_soft_banned
    from services.db_service import get_user
    user_is_banned = False
    banned_until_str = ""
    logged_in_user = None
    
    if 'uid' in session:
        uid = session['uid']
        user_is_banned = is_user_soft_banned(uid)
        logged_in_user = get_user(uid)
        if user_is_banned and logged_in_user:
            banned_until_str = logged_in_user.get("soft_banned_until", "")
            
    return dict(
        google_client_id=Config.GOOGLE_CLIENT_ID,
        user_is_banned=user_is_banned,
        banned_until_str=banned_until_str,
        user=logged_in_user
    )

if __name__ == '__main__':
    import os
    logger.info("Starting Coding Council's DSA Sprint JMI Flask application...")
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
