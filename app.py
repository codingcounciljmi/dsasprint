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
def inject_auth_config():
    return dict(
        google_client_id=Config.GOOGLE_CLIENT_ID
    )

if __name__ == '__main__':
    import os
    logger.info("Starting Coding Council's DSA Sprint JMI Flask application...")
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
