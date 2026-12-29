import os
from flask import request, jsonify, g, current_app
from models import db, User
from flask_restful import Resource
from auth.permissions import require_admin, require_manager, get_current_user

from supabase import create_client, Client

# Initialize Supabase client
SUPABASE_URL = os.environ.get("SUPABASE_URL")

SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

supabase: Client = create_client (
    SUPABASE_URL,
    SUPABASE_SERVICE_KEY
)



# List all users in the system. Admin required.
class UsersList ( Resource ) :
    # /api/users

    # Admin required.
    # @jwt_required
    # @admin_required
    # @token_required
    
    def get ( self ) :

        admin = require_admin ()

        if not admin :
            return { "error" : "Admin access required." }, 403
        
        try :
            users = User.query.all ()

            return jsonify ( [ {
                "id" : user.id,
                "username" : user.username,
                "email" : user.email,
                "role" : user.role,
                "created_at" : str( user.created_at.isoformat() ) if user.created_at else None,
                "updated_at" : str( user.updated_at.isoformat() ) if user.updated_at else None
            } for user in users ] )

        except Exception as e :
            return { "error" : "The requested operation failed." }, 500



class CreateUser ( Resource ) :

    # POST /api/users/create

    # Create new user
    # Admin required

    def post ( self ) :

        admin = require_admin ()

        if not admin :
            return { "error" : "Admin access required." }, 403

        try :

            data = request.get_json ()

            if not data :
                return { "error" : "Invalid request" }, 400

            # Validate input

            username = data.get ( "username" )
            email = data.get ( "email" )
            role = data.get ( "role" )

            if not username or not email or not role :
                return { "error" : "Username, email, and role are required." }, 400
            
            if role not in [ "admin", "manager" ] :
                return { "error" : "Invalid role. Valid roles are: admin, manager." }, 400

            # Check if the username or email already exists
            if User.query.filter_by ( username = data [ "username" ] ).first () :
                return { "error" : "Username already exists." }, 400
            
            # Check if the email already exists
            if User.query.filter_by ( email = data [ "email" ] ).first () :
                return { "error" : "Email already exists." }, 400
            
            # Initialize auth_user_id to None
            auth_user_id = None

            # Create user in Supabase Auth

            try:

                auth_response = (
                    supabase.auth.admin.invite_user_by_email(
                        email
                    )
                )

                auth_user = auth_response.user

                if not auth_user :
                    return { "error" : "Failed to create user in Supabase Auth." }, 500
                
                auth_user_id = str(auth_user.id)

                # Create user in Boardwalk profile

                user = User (

                    username = data [ "username" ],
                    email = data [ "email" ],
                    role = data [ "role" ],
                    auth_user_id = auth_user_id

                )

                db.session.add ( user )
                db.session.commit ()

                return {

                    "message" : f"User ID: {user.id}, name {user.username} registered successfully.",
                    "user" : {
                        "id" : user.id,
                        "username" : user.username,
                        "email" : user.email,
                        "role" : user.role,
                        "created_at" : str( user.created_at.isoformat() ) if user.created_at else None,
                        "updated_at" : str( user.updated_at.isoformat() ) if user.updated_at else None
                    }
                }, 201
            
            except Exception:
                db.session.rollback ()

                # If Supabase user creation fails, remove the Auth account.
                if auth_user_id:
                    try:
                        supabase.auth.admin.delete_user(auth_user_id)
                    except Exception:
                        current_app.logger.exception("Failed to clean up the invited Supabase user.")

                current_app.logger.exception("User creation failed.")
                return { "error" : "The requested operation failed." }, 500

        except Exception:
            current_app.logger.exception("User registration request failed.")
            return { "error" : "The requested operation failed." }, 500

# UserLogin no longer needed since Supabase handles authentication and login.



class UserDetails ( Resource ) :
    # /api/users/<int:user_id>

    # Show logged in User details.
    def get ( self, user_id ) :

        try :

            # Authorization to allow admin or logged in user to view their own details.

            manager = require_manager ()

            if not manager :
                return { "error" : "Unauthorized. Manager access required." }, 403

            if manager.id != user_id and manager.role != "admin" :
                return { "error" : "Unauthorized access." }, 403
            
            user = User.query.get ( user_id )
            
            if not user :
                return { "error" : "User not found." }, 404
            
            return {
                "id" : user.id,
                "username" : user.username,
                "email" : user.email,
                "role" : user.role,
                "created_at" : str( user.created_at.isoformat() ) if user.created_at else None,
                "updated_at" : str( user.updated_at.isoformat() ) if user.updated_at else None
            }
        
        except Exception as e :
            return { "error" : "The requested operation failed." }, 500
    

    # Update user details (username, email, password).
    # Admin required
    # @token_required
    # @admin_required
    def put ( self, user_id ) :

        admin = require_admin ()

        if not admin :
            return { "error" : "Admin access required." }, 403
        
        user = db.session.get ( User, user_id )

        if not user :
            return { "error" : "User not found." }, 404

        data = request.get_json () or {}

        valid_roles = [ "admin", "manager" ]


        try :

            # Update Username

            if data.get ( "username" ) :
                # Check whether username is already taken

                existing = User.query.filter(
                    User.username == data["username"],
                    User.id != user_id
                ).first()

                if existing :
                    return { "error" : "Username already exists." }, 400
                
                user.username = data [ "username" ]
            
            # Update role
            if data.get ( "role" ) :

                if data [ "role" ] not in valid_roles :
                    return { "error" : "Invalid user role. Either admin or manager." }, 400

                user.role = data [ "role" ]
            

            # Update email through Supabase Auth

            if data.get ( "email" ) :

                existing = User.query.filter(
                    User.email == data["email"],
                    User.id != user_id
                ).first()

                if existing :
                    return { "error" : "Email already exists." }, 400

                supabase.auth.admin.update_user_by_id (
                    user.auth_user_id,
                    {
                        "email" : data [ "email" ]
                    }
                )

                user.email = data [ "email" ]
            
            # Update password through Supabase Auth

            if data.get ( "password" ) :

                supabase.auth.admin.update_user_by_id (
                    user.auth_user_id,
                    {
                        "password" : data [ "password" ]
                    }
                )
            
            user.updated_at = db.func.now ()

            db.session.commit()


            new_user = User.query.get ( user_id )

            return { "message" : f"User { new_user.username } details updated successfully." }
        
        except Exception as e :
            db.session.rollback ()
            return { "error" : "The requested operation failed." }, 500
    

    # Delete user account.
    # Admin required.
    # @token_required
    # @admin_required
    def delete ( self, user_id ) :

        admin = require_admin ()

        if not admin :
            return { "error" : "Admin access required." }, 403



        user = User.query.get ( user_id )

        if not user :
            return { "error" : "User not found." }, 404
            
        if user.id == admin.id :
            return { "error" : "Cannot delete your own account." }, 400
            
        try :

            # Delete user from Supabase Auth
            supabase.auth.admin.delete_user ( user.auth_user_id )

            # Delete user from Boardwalk profile
            db.session.delete ( user )
            db.session.commit ()

            return { "message" : f"User account deleted successfully." }, 200
        
        except Exception as e :

            db.session.rollback ()

            return { "error" : "The requested operation failed." }, 500

        



class CurrentUser(Resource):

    # GET /api/auth/me

    def get(self):
        user = get_current_user()

        if not user:
            return {
                "error": "Unauthorized"
            }, 401

        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role
        }, 200
