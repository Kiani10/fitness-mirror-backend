from flask import Blueprint, request, jsonify
from models import db
from models.fitness_model import FitnessPlanner, ExercisePlan, DietPlan
from models.user_model import UserProfile
from helpers.generate_planner import FitnessPlan
from datetime import datetime
from helpers.functions import standard_response
from flasgger import swag_from

fitness_bp = Blueprint("fitness", __name__)

@fitness_bp.route("/generate", methods=["POST"])
@swag_from("docs/swagger.yml", endpoint="/fitness/generate")
def generate_fitness_plan():
    """Generates a fitness plan for the user and saves it in the database."""
    data = request.json
    firebase_uid = data.get("firebase_uid")

    if not firebase_uid:
        return jsonify(standard_response("error", "firebase_uid is required")), 400

    # Fetch user
    user = UserProfile.query.filter_by(firebase_uid=firebase_uid).first()
    if not user:
        return jsonify(standard_response("error", "User not found")), 404

    try:
        # Generate fitness plan using helper function
        fitness_plan = FitnessPlan(
            user_id=user.id,
            age=data.get("age"),
            weight=data.get("weight"),
            target_muscle_gain_kg=data.get("target_muscle_gain_kg", 2),
            days=data.get("days", 30),
            body_part=data.get("body_part", "full body"),
            is_included=data.get("isIncluded", False)  # NEW FIELD ADDED
        )

        planner_id = fitness_plan.save_to_db()
        return jsonify(standard_response("success", "Fitness planner generated successfully", {"planner_id": planner_id})), 201

    except Exception as e:
        return jsonify(standard_response("error", str(e))), 500


@fitness_bp.route("/details", methods=["GET"])
@swag_from("docs/swagger.yml", endpoint="/fitness/details")
def get_fitness_details():
    """Fetches exercise or diet plan for a user based on a date."""
    firebase_uid = request.args.get("firebase_uid")
    date_str = request.args.get("date")

    if not firebase_uid or not date_str:
        return jsonify(standard_response("error", "firebase_uid and date are required")), 400

    try:
        # Parse date
        request_date = datetime.strptime(date_str, "%Y-%m-%d").date()

        # Get user
        user = UserProfile.query.filter_by(firebase_uid=firebase_uid).first()
        if not user:
            return jsonify(standard_response("error", "User not found")), 404

        # Fetch active planner for the user
        planner = FitnessPlanner.query.filter(
            FitnessPlanner.user_id == user.id,
            FitnessPlanner.status == "active",
            FitnessPlanner.start_date <= request_date,
            FitnessPlanner.end_date >= request_date
        ).first()

        if not planner:
            return jsonify(standard_response("error", "No active fitness planner found for this date")), 404

        # Calculate day number
        day_number = (request_date - planner.start_date).days + 1

        # Fetch exercise and diet plans
        exercises = ExercisePlan.query.filter_by(planner_id=planner.planner_id, day_number=day_number).all()
        meals = DietPlan.query.filter_by(planner_id=planner.planner_id, day_number=day_number).all()

        # Format response
        response_data = {
            "planner_id": planner.planner_id,
            "day_number": day_number,
            "exercises": [{"name": e.exercise_name, "reps_or_duration": e.reps_or_duration} for e in exercises],
            "diet": [{"meal_type": m.meal_type, "description": m.meal_description} for m in meals]
        }

        return jsonify(standard_response("success", "Fitness plan details retrieved successfully", response_data)), 200

    except Exception as e:
        return jsonify(standard_response("error", str(e))), 500
