

# import jwt
# from datetime import datetime, timedelta
# from flask import current_app
# from models import User, TokenBlacklist

# DEFAULT_SECRET_KEY = "e7ba32d2feaa467398beb846112494c5"

# def generate_token(user_id, role):

#     user_id_string = str(user_id) if not isinstance(user_id, str) else user_id
    

#     payload = {
#         "id": user_id_string,
#         "role": role,
#         "exp": datetime.utcnow() + timedelta(hours=24)
#     }

#     token = jwt.encode(
#         payload,
#         current_app.config["JWT_SECRET_KEY"],
#         algorithm="HS256"
#     )

#     return token


# def decode_token (token) :
#     try:

#         payload = jwt.decode ( 
#             token,
#             current_app.config["JWT_SECRET_KEY"],
#             algorithms = [ "HS256" ]
#         )
    
#     except jwt.ExpiredSignatureError :
#         return None
    
#     except jwt.InvalidTokenError :
#         return None
    
#     # Logout functionality: Check if token is blacklisted (i.e. user logged out before token expiration)
#     blacklisted = TokenBlacklist.query.filter_by(token=token).first()
    
#     if blacklisted:
#         return None
    

#     if payload ["role"] == "admin" :
#         return User.query.get ( payload ["id"] )

#     elif payload ["role"] == "manager" :
#         return User.query.get ( payload ["id"] )
    
#     return None

import os
import jwt

from functools import lru_cache
from jwt import PyJWKClient
from flask import current_app


@lru_cache(maxsize=5)
def get_jwks_client( supabase_url ):
    supabase_url = current_app.config["SUPABASE_URL"].rstrip("/")

    jwks_url = (
        f"{supabase_url}/auth/v1/.well-known/jwks.json"
    )

    return PyJWKClient(jwks_url)


def decode_token(token):

    try:

        supabase_url = current_app.config[
            "SUPABASE_URL"
        ].rstrip("/")

        issuer = f"{supabase_url}/auth/v1"

        # Retrieve appropriate JWKS client for the Supabase URL
        jwks_client = get_jwks_client( supabase_url )

        # Identify the signing key used by JWT
        signing_key = (
            jwks_client.get_signing_key_from_jwt( token )
        )

        # Verify token signature and claims
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=[signing_key.algorithm_name],
            audience="authenticated",
            issuer=issuer
        )

        # Ensure the token identifies as a Supabase Auth User
        if not payload.get ( "sub" ) :
            return None

        return payload

    except jwt.InvalidTokenError:
        return None

    except Exception:
        current_app.logger.exception(
            "Supabase token verification failed"
        )
        return None