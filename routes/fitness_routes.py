from flask import Blueprint, request, jsonify
from models import db
from models.fitness_model import ExerciseLog, FitnessPlanner, ExercisePlan, DietPlan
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
        # ---------- NEW query ----------
        exercises = (
            db.session.query(
                ExercisePlan.exercise_id,
                ExercisePlan.exercise_name,
                ExercisePlan.reps_or_duration,
                ExerciseLog.log_id.label("has_log")   # will be NULL or not
            )
            .outerjoin(
                ExerciseLog,
                db.and_(
                    ExerciseLog.exercise_id == ExercisePlan.exercise_id,
                    ExerciseLog.user_id == user.id
                )
            )
            .filter(
                ExercisePlan.planner_id == planner.planner_id,
                ExercisePlan.day_number == day_number
            )
            .all()
        )
        meals = DietPlan.query.filter_by(planner_id=planner.planner_id, day_number=day_number).all()

        # Format response
        response_data = {
            "planner_id": planner.planner_id,
            "day_number": day_number,
            "exercises": [
                {
                    "exercise_id":   e.exercise_id,           # ← NEW
                    "name":          e.exercise_name,
                    "reps_or_duration": e.reps_or_duration,
                    "logged":         e.has_log is not None   # True if a log row exists
                }
                for e in exercises
            ],
            "diet": [
                {
                    "diet_id":     m.diet_id,                # ← optional, useful later
                    "meal_type":   m.meal_type,
                    "description": m.meal_description,
                    "status":      m.status
                }
                for m in meals
            ]
        }

        return jsonify(standard_response("success", "Fitness plan details retrieved successfully", response_data)), 200

    except Exception as e:
        return jsonify(standard_response("error", str(e))), 500


@fitness_bp.route("/update-meal-status", methods=["POST"])
@swag_from("docs/swagger.yml", endpoint="/fitness/update-meal-status")
def update_meal_status():
    """
    Updates status of a specific meal (breakfast/lunch/dinner) using planner_id and day_number.
    """
    data = request.json
    planner_id = data.get("planner_id")
    day_number = data.get("day_number")
    meal_type = data.get("meal_type")  # breakfast / lunch / dinner
    value = data.get("value")

    if not planner_id or not day_number or not meal_type or value is None:
        return jsonify(standard_response("error", "planner_id, day_number, meal_type, and value are required")), 400

    try:
        meal = DietPlan.query.filter_by(
            planner_id=planner_id,
            day_number=day_number,
            meal_type=meal_type
        ).first()

        if not meal:
            return jsonify(standard_response("error", "Meal not found")), 404

        meal.status = value
        db.session.commit()

        return jsonify(standard_response("success", f"{meal_type.capitalize()} status updated successfully.")), 200

    except Exception as e:
        return jsonify(standard_response("error", str(e))), 500

@fitness_bp.route("/exercise/log", methods=["POST"])
@swag_from("docs/swagger.yml", endpoint="/fitness/exercise/log")
def add_exercise_log():
    """
    Records that the user has completed an exercise.
    Expected JSON
    {
      "firebase_uid": "UID123",
      "exercise_id": 1068,
      "actual_reps": 12,               # OR "actual_duration_sec": 60
      "note": "Completed in 2 sets"    # (optional)
    }
    """
    data = request.get_json(silent=True) or {}

    firebase_uid = data.get("firebase_uid")
    exercise_id  = data.get("exercise_id")
    reps         = data.get("actual_reps")
    duration     = data.get("actual_duration_sec")
    note         = data.get("note")
    total_reps   =data.get("total_reps")
    correct_rep =data.get("correct_reps")
    incorrect_rep=data.get("incorrect_reps")


    # ---------------- basic validation ----------------
    if not (firebase_uid and exercise_id):
        return jsonify(standard_response("error",
                          "firebase_uid and exercise_id are required")), 400

    if reps is None or duration is None:
        return jsonify(standard_response(
            "error",
            "Both actual_reps and actual_duration_sec are required")), 400

    # ---------------- fetch user ----------------
    user = UserProfile.query.filter_by(firebase_uid=firebase_uid).first()
    if not user:
        return jsonify(standard_response("error", "User not found")), 404

    # ---------------- fetch exercise & ownership check ----------------
    exercise = ExercisePlan.query.get(exercise_id)
    if not exercise:
        return jsonify(standard_response("error", "Exercise not found")), 404

    if exercise.planner.user_id != user.id:
        return jsonify(standard_response(
            "error", "Exercise does not belong to this user")), 403

    # ---------------- insert log ----------------
    try:
        log = ExerciseLog(
            exercise_id=exercise_id,
            user_id=user.id,
            performed_at=datetime.utcnow(),
            actual_reps=reps,
            actual_duration_sec=duration,
            note=note,
            done_reps=total_reps,
            correct_reps=correct_rep,
            incorrect_reps=incorrect_rep
            
        )
        db.session.add(log)
        db.session.commit()

        return jsonify(standard_response(
            "success",
            "Exercise logged successfully",
            {"log_id": log.log_id})), 201

    except Exception as e:
        db.session.rollback()
        return jsonify(standard_response("error", str(e))), 500