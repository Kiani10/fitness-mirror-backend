from flask import Blueprint, request, jsonify
from models import db
from models.user_model import UserProfile
from flasgger.utils import swag_from
from helpers.functions import standard_response  # Import helper function


user_bp = Blueprint("user", __name__)


@user_bp.route("/all", methods=["GET"])
def get_all_users():
    users = UserProfile.query.all()
    user_list = [user.to_dict() for user in users]

    return jsonify(standard_response("success", "All users retrieved.", user_list)), 20

@user_bp.route("/get", methods=["GET"])
@swag_from("docs/swagger.yml", endpoint="/user/get")
def get_user():
    """Fetch user details based on firebase_uid (query parameter)."""
    firebase_uid = request.args.get("firebase_uid")
    
    if not firebase_uid:
        return jsonify(standard_response("error", "firebase_uid is required")), 400

    user = UserProfile.query.filter_by(firebase_uid=firebase_uid).first()
    if not user:
        return jsonify(standard_response("error", "User not found")), 404

    return jsonify(standard_response("success", "User details retrieved successfully.", user.to_dict())), 200

@user_bp.route("/upsert", methods=["POST"])
@swag_from("docs/swagger.yml", endpoint="/user/upsert")
def upsert_user():
    """Create or update user profile based on firebase_uid (JSON request)."""
    data = request.json
    firebase_uid = data.get("firebase_uid")

    if not firebase_uid:
        return jsonify(standard_response("error", "firebase_uid is required")), 400

    # Check if the user already exists
    user = UserProfile.query.filter_by(firebase_uid=firebase_uid).first()

    if user:
        # Update only provided attributes
        if "gender" in data:
            user.gender = data["gender"]
        if "first_name" in data:
            user.first_name = data["first_name"]
        if "last_name" in data:
            user.last_name = data["last_name"]
        if "age" in data:
            user.age = data["age"]
        if "weight" in data:
            user.weight = data["weight"]

        db.session.commit()
        return jsonify(standard_response("success", "User updated successfully.", user.to_dict())), 200

    # Create a new user with default values
    new_user = UserProfile(
        firebase_uid=firebase_uid,
        gender=data.get("gender", "Other"),
        first_name=data.get("first_name", "Unknown"),
        last_name=data.get("last_name", "User"),
        age=data.get("age", 18),
        weight=data.get("weight", 70.0),
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify(standard_response("success", "User created successfully.", new_user.to_dict())), 201


@user_bp.route("/exists", methods=["GET"])
@swag_from("docs/swagger.yml", endpoint="/user/exists")
def check_user_exists():
    """Check if user profile exists based on firebase_uid (query parameter)."""
    firebase_uid = request.args.get("firebase_uid")

    if not firebase_uid:
        return jsonify(standard_response("error", "firebase_uid is required")), 400

    user_exists = UserProfile.query.filter_by(firebase_uid=firebase_uid).first() is not None

    return jsonify(standard_response(
        "success",
        "User exists." if user_exists else "User does not exist.",
        {"exists": user_exists}
    )), 200