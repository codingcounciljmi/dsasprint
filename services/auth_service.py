import logging
import requests

logger = logging.getLogger(__name__)

def verify_google_id_token(id_token):
    try:
        # Use Google's oauth2 tokeninfo endpoint to verify token
        resp = requests.get(f"https://oauth2.googleapis.com/tokeninfo?id_token={id_token}")
        if resp.status_code == 200:
            payload = resp.json()
            # Verify the issuer is accounts.google.com
            iss = payload.get("iss", "")
            if iss not in ["accounts.google.com", "https://accounts.google.com"]:
                logger.error(f"Invalid issuer: {iss}")
                return None
            return {
                "uid": payload.get("sub"), # Unique Google account ID
                "name": payload.get("name", "User"),
                "email": payload.get("email", ""),
                "picture": payload.get("picture", "")
            }
        logger.error(f"Google token verification returned status {resp.status_code}: {resp.text}")
    except Exception as e:
        logger.error(f"Exception verifying Google token: {e}")
    return None
