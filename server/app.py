
import os
from pathlib import Path

from dotenv import load_dotenv

# Route modules initialize Supabase clients at import time, so load project env first.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env.development.local", override=False)
load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
load_dotenv(PROJECT_ROOT / ".env", override=False)

from flask import Flask, request
from flask_restful import Api
from flask_cors import CORS
from flask_migrate import Migrate
from models import db

from routes.users import UsersList, CreateUser, UserDetails, CurrentUser
from routes.rooms import RoomsList, RoomDetails
from routes.tenants import CreateTenantOccupancy, TenantsList, TenantDetails, TenantLedger, TenantOccupancies
from routes.billings import GenerateMonthlyBillings, BillingsList, BillingDetails
from routes.payments import PaymentsList, RecordPayment, PaymentDetails
from routes.reports import GenerateArrearsReport, GenerateIncomeReport
from routes.occupancies import Occupancies, OccupancyDetails, EndOccupancy


def create_app ( ):
    app = Flask ( __name__ )

    # Use the standard non-pooling URL for SQLAlchemy rather than Prisma's pgbouncer URL.
    database_url = (
        os.getenv ( "POSTGRES_URL_NON_POOLING" )
        or os.getenv ( "POSTGRES_URL" )
        or os.getenv ( "POSTGRES_PRISMA_URL" )
        or os.getenv ( "DATABASE_URL" )
    )
    if not database_url:
        raise RuntimeError ( "A PostgreSQL connection URL must be configured." )
    if database_url.startswith ( "postgres://" ):
        database_url = "postgresql://" + database_url.removeprefix ( "postgres://" )

    supabase_url = os.getenv ( "SUPABASE_URL" )
    service_role_key = os.getenv ( "SUPABASE_SERVICE_ROLE_KEY" )
    if not supabase_url or not service_role_key:
        raise RuntimeError ( "Supabase server credentials must be configured." )

    cors_origins = [
        origin.strip()
        for origin in os.getenv ( "CORS_ORIGINS", "" ).split ( "," )
        if origin.strip()
    ]
    if not cors_origins:
        if os.getenv ( "RENDER", "" ).lower() == "true":
            raise RuntimeError ( "CORS_ORIGINS must contain the exact frontend origin on Render." )
        cors_origins = [ "http://localhost:3000" ]

    app.config [ "SQLALCHEMY_DATABASE_URI" ] = database_url
    app.config [ "SUPABASE_URL" ] = supabase_url
    app.config [ "SUPABASE_SERVICE_ROLE_KEY" ] = service_role_key
    app.config [ "SQLALCHEMY_TRACK_MODIFICATIONS" ] = False
    app.config [ "MAX_CONTENT_LENGTH" ] = 1024 * 1024

    CORS (
        app,
        resources = { r"/api/*": { "origins": cors_origins } },
        supports_credentials = False,
        allow_headers = [ "Content-Type", "Authorization" ],
        methods = [ "GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS" ],
        max_age = 600
    )
    db.init_app ( app )
    Migrate ( app, db )

    @app.after_request
    def add_security_headers ( response ):
        response.headers [ "Cache-Control" ] = "no-store"
        response.headers [ "X-Content-Type-Options" ] = "nosniff"
        response.headers [ "Referrer-Policy" ] = "strict-origin-when-cross-origin"
        response.headers [ "Permissions-Policy" ] = "camera=(), microphone=(), geolocation=()"
        if request.is_secure or request.headers.get ( "X-Forwarded-Proto", "" ).split ( ",", 1 )[0].strip().lower() == "https":
            response.headers [ "Strict-Transport-Security" ] = "max-age=63072000"
        return response

    api = Api ( app )


    # Register API resources
    # USERS
    api.add_resource ( UsersList, "/api/users" )
    api.add_resource ( CreateUser, "/api/users/create" )
    api.add_resource ( UserDetails, "/api/users/<int:user_id>" )
    api.add_resource ( CurrentUser, "/api/auth/me" )

    # ROOMS
    api.add_resource ( RoomsList, "/api/rooms" )
    api.add_resource ( RoomDetails, "/api/rooms/<int:room_id>" )

    # TENANTS
    api.add_resource ( TenantsList, "/api/tenants" )
    api.add_resource ( TenantDetails, "/api/tenants/<int:tenant_id>")
    api.add_resource ( CreateTenantOccupancy, "/api/tenants/check-in" ) # Handles both new tenant-occupancy instances (NEW TENANT) and new occupancies for existing tenants (ROOM SWITCH).
    api.add_resource ( TenantOccupancies, "/api/tenants/<int:tenant_id>/occupancies" )
    api.add_resource ( TenantLedger, "/api/tenants/<int:tenant_id>/ledger" )

    # OCCUPANCIES
    api.add_resource ( Occupancies, "/api/occupancies" )
    api.add_resource ( OccupancyDetails, "/api/occupancies/<int:occupancy_id>" )
    api.add_resource ( EndOccupancy, "/api/occupancies/<int:occupancy_id>/end")

    # BILLINGS
    api.add_resource ( GenerateMonthlyBillings, "/api/billings/generate" )
    api.add_resource ( BillingsList, "/api/billings" )
    api.add_resource ( BillingDetails, "/api/billings/<int:billing_id>" )

    # PAYMENTS
    api.add_resource ( PaymentsList, "/api/payments" )
    api.add_resource ( RecordPayment, "/api/payments/record" )
    api.add_resource ( PaymentDetails, "/api/payments/<int:payment_id>" )

    # REPORTS
    api.add_resource ( GenerateArrearsReport, "/api/reports/arrears" )
    api.add_resource ( GenerateIncomeReport, "/api/reports/income" )

    return app


app = create_app ()

if __name__ == "__main__" :
    app.run (
        debug = os.getenv ( "FLASK_DEBUG" ) == "1",
        host = "0.0.0.0",
        port = int ( os.getenv ( "PORT", "5555" ) )
    )


# ===============TO-DO/THINKPAD===============
# Separate all tenants with active tenants, where room_id is NOT NULL
# Delete Occupancy does not delete the associated tenant, good
# Delete Tenant should end occupancy; set end_date, set Room as available
# Keep DEL tenant ( commented out ) but find a way to keep occupancy records when deleting the tenant, which can only be done after deleting occupancy ( conundrum )
# month in MonthlyCharge -Validate entering month number between 1 and 12 Can convert to month name in frontend if needed.
# FIX DOUBLE BILLING IF USER SWITCHED ROOMS WITHIN THE SAME MONTH, which creates 2 occupancies in the same month, and thus 2 billings. Can add a check in the GenerateMonthlyBillings endpoint to check if there are existing billings for the same month and year before creating a new one. We can also add a unique constraint on the MonthlyCharge model to prevent duplicate billings for the same occupancy and month. =================billings.py line 44
