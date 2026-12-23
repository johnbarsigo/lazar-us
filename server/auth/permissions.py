

from flask import request, g
from auth.jwt import decode_token
from models import User


def get_current_user():

    # Return current user if already authenticated
    if hasattr ( g, "current_user" ) :
        return g.current_user
    
    # Initialize current user to None
    g.current_user = None

    bearer = request.headers.get("Authorization")

    if not bearer or not bearer.startswith("Bearer "):
        return None

    token = bearer.split(" ", 1)[1]

    payload = decode_token(token)

    if not payload:
        return None

    auth_user_id = payload.get("sub")

    if not auth_user_id:
        return None

    user =  User.query.filter_by(
        auth_user_id=auth_user_id
    ).first()

    g.current_user = user

    return user


def require_admin():
    
    user = get_current_user()

    if not user or user.role != "admin":
        return None

    return user


def require_manager():
    user = get_current_user()

    if not user or user.role not in ["manager", "admin"]:
        return None

    return user