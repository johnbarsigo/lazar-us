
from flask import request, jsonify
from flask_restful import Resource
# from auth.permissions import admin_required, manager_required
# from auth.jwt import token_required
from auth.permissions import require_admin, require_manager
from models import db, MonthlyCharge, Occupancy
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from sqlalchemy.exc import IntegrityError


def _parse_currency_amount(value):
    if isinstance(value, bool):
        raise ValueError("Amounts must be valid non-negative currency values.")

    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
            raise ValueError("Amounts must be valid non-negative currency values with at most two decimal places.")
        if amount > Decimal("99999999.99"):
            raise ValueError("Amount exceeds the maximum supported value.")
    except (InvalidOperation, ValueError):
        raise ValueError("Amounts must be valid non-negative currency values with at most two decimal places.")

    return amount


def _split_amount_evenly(amount, recipient_count):
    if recipient_count <= 0:
        raise ValueError("A room must have at least one active tenant to split a water bill.")

    amount_cents = int(amount * 100)
    base_share_cents, remainder_cents = divmod(amount_cents, recipient_count)
    return [
        Decimal(base_share_cents + (1 if index < remainder_cents else 0)) / Decimal(100)
        for index in range(recipient_count)
    ]


class GenerateMonthlyBillings ( Resource ) :
    # /api/billings/generate

    # Admin/ Manager required.
    # @token_required
    # @manager_required
    def post ( self ) :

        manager = require_manager ()

        if not manager :
            return { "error" : "Unauthorized. Manager access required." }, 403

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return { "error" : "A JSON request body is required." }, 400

        month = data.get("month")
        year = data.get("year")
        if isinstance(month, bool) or not isinstance(month, int) or month < 1 or month > 12:
            return { "error" : "Month must be a number from 1 to 12." }, 422
        if isinstance(year, bool) or not isinstance(year, int) or year < 2000 or year > 9999:
            return { "error" : "Year must be a valid four-digit year." }, 422

        active_occupancies = Occupancy.query.filter(
            Occupancy.end_date == None
        ).order_by(Occupancy.room_id.asc(), Occupancy.id.asc()).all()
        active_room_ids = {occupancy.room_id for occupancy in active_occupancies}

        if "water_bills_by_room" in data:
            raw_water_bills = data["water_bills_by_room"]
            if not isinstance(raw_water_bills, dict):
                return { "error" : "Water bills must be provided as amounts keyed by room." }, 422

            water_bills_by_room = {}
            try:
                for raw_room_id, raw_amount in raw_water_bills.items():
                    room_id = int(raw_room_id)
                    if str(room_id) != str(raw_room_id) or room_id <= 0:
                        raise ValueError("Invalid room ID.")
                    water_bills_by_room[room_id] = _parse_currency_amount(raw_amount)
            except (TypeError, ValueError):
                return { "error" : "Each room must have a valid non-negative water amount with at most two decimal places." }, 422

            if set(water_bills_by_room) != active_room_ids:
                return { "error" : "The occupied rooms have changed. Refresh the page and try again." }, 409
        else:
            try:
                water_bill = _parse_currency_amount(data.get("water_bill", 0))
            except (TypeError, ValueError):
                return { "error" : "Water bill must be a valid non-negative amount." }, 422
            water_bills_by_room = {room_id: water_bill for room_id in active_room_ids}

        occupancies_by_room = {}
        for occupancy in active_occupancies:
            occupancies_by_room.setdefault(occupancy.room_id, []).append(occupancy)

        created = 0

        try:
            for room_id, room_occupancies in occupancies_by_room.items():
                water_shares = _split_amount_evenly(
                    water_bills_by_room[room_id], len(room_occupancies)
                )

                for occupancy, water_share in zip(room_occupancies, water_shares):
                    existing = MonthlyCharge.query.filter_by(
                        occupancy_id=occupancy.id,
                        month=month,
                        year=year
                    ).first()
                    if existing:
                        continue

                    rent_amount = Decimal(str(occupancy.agreed_rent))
                    charge = MonthlyCharge(
                        occupancy_id=occupancy.id,
                        month=month,
                        year=year,
                        rent_amount=rent_amount,
                        water_bill=water_share,
                        charge_date=date.today(),
                        total_amount=rent_amount + water_share,
                        created_at=date.today()
                    )
                    db.session.add(charge)
                    created += 1

            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return { "error" : "Integrity error. Possible duplicate billing record." }, 400

        return { "message" : f" {created} monthly charges created. " }, 201




class BillingsList ( Resource ) :
    # /api/billings

    # Admin/ Manager required.
    # @token_required
    # @manager_required
    def get ( self ) :

        manager = require_manager ()

        if not manager :
            return { "error" : "Unauthorized. Manager access required." }, 403

        billings = MonthlyCharge.query.all()

        return [ {
            "id" : b.id,
            "tenant_id" : b.occupancy.tenant_id,
            "tenant_name" : b.occupancy.tenant.name,
            "occupancy_id" : b.occupancy_id,
            "room_id" : b.occupancy.room_id,
            "room_number" : b.occupancy.room.room_number,
            "month" : b.month,
            "year" : b.year,
            "rent_amount" : float (b.rent_amount),
            "water_bill" : float (b.water_bill) if b.water_bill is not None else 0,
            "total_amount" : float (b.total_amount) if b.total_amount is not None else 0,
            "charge_date" : str (b.charge_date.isoformat()),
            "created_at" : str (b.created_at.isoformat()),
            "updated_at" : str (b.updated_at.isoformat()) if b.updated_at else None
        } for b in billings ], 200



class BillingDetails ( Resource ) :
    # /api/billings/<int:billing_id>

    # Admin/ Manager required.
    # @token_required
    # @manager_required
    def get ( self, billing_id ) :

        manager = require_manager ()

        if not manager :
            return { "error" : "Unauthorized. Manager access required." }, 403

        billing = MonthlyCharge.query.get ( billing_id )

        if not billing :
            return { "error" : "Billing record not found." }, 404
        
        return {
            "id" : billing.id,
            "occupancy_id" : billing.occupancy_id,
            "month" : billing.month,
            "year" : billing.year,
            "rent_amount" : float (billing.rent_amount),
            "water_bill" : float (billing.water_bill) if billing.water_bill is not None else 0,
            "total_amount" : float (billing.total_amount) if billing.total_amount is not None else 0,
            # "other_charges" : billing.other_charges,
            "charge_date" : str (billing.charge_date.isoformat()),
            "created_at" : str (billing.created_at.isoformat()),
            "updated_at" : str (billing.updated_at.isoformat()) if billing.updated_at else None
        }, 200
    

    def put ( self, billing_id ) :

        manager = require_manager ()

        if not manager :
            return { "error" : "Unauthorized. Manager access required." }, 403

        billing = MonthlyCharge.query.get ( billing_id )

        if not billing :
            return { "error" : "Billing record not found." }, 404
        
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return { "error" : "A JSON request body is required." }, 400

        try:
            rent_amount = _parse_currency_amount(data.get("rent_amount", billing.rent_amount))
            water_bill = _parse_currency_amount(data.get("water_bill", billing.water_bill or 0))
        except (TypeError, ValueError) as error:
            return { "error" : str(error) }, 422

        billing.rent_amount = rent_amount
        billing.water_bill = water_bill
        billing.total_amount = rent_amount + water_bill
        billing.updated_at = datetime.utcnow()

        db.session.commit ()

        return { "message" : f"Billing record updated at { str(billing.updated_at) } successfully." }, 200
    

    def delete ( self, billing_id ) :

        admin = require_admin ()

        if not admin :
            return { "error" : "Admin access required." }, 403
        
        billing = MonthlyCharge.query.get ( billing_id )

        if not billing :
            return { "error" : "Billing record not found." }, 404

        db.session.delete ( billing )
        db.session.commit ()

        return { "message" : "Billing record deleted successfully." }, 200
