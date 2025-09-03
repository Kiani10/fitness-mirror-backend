from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from models import db
from models.user_model import UserProfile
from models.fitness_model import ExercisePlan
from models.fitness_model import ExerciseLog
from models.fitness_model import DietPlan
from models.fitness_model import FitnessPlanner
from helpers.functions import standard_response

analytics_bp = Blueprint("analytics", __name__)

# Hardcoded calories mapping for meals
CALORIES_MAP = {
    "Oatmeal": 250,
    "Grilled Chicken": 350,
    "Salmon": 300,
}

@analytics_bp.route("/analytics/summary", methods=["GET"])
def analytics_summary():
    firebase_uid = request.args.get("firebase_uid")
    if not firebase_uid:
        return jsonify(standard_response("error", "firebase_uid is required")), 400

    user = UserProfile.query.filter_by(firebase_uid=firebase_uid).first()
    if not user:
        return jsonify(standard_response("error", "User not found")), 404

    # Fetch active planner
    planner = FitnessPlanner.query.filter_by(user_id=user.id, status="active").first()
    if not planner:
        return jsonify(standard_response("error", "Active planner not found")), 404

    today = datetime.today().date()
    start_date = planner.start_date
    days_passed = (today - start_date).days + 1

    data = []

    for day_number in range(1, days_passed + 1):
        target_date = start_date + timedelta(days=day_number - 1)

        # --- EXERCISES ---
        exercises = []
        plans = ExercisePlan.query.filter_by(planner_id=planner.planner_id, day_number=day_number).all()

        for plan in plans:
            log = ExerciseLog.query.filter_by(exercise_id=plan.exercise_id, user_id=user.id).first()
            exercises.append({
                "name": plan.exercise_name,
                "actualReps": str(plan.reps_or_duration),
                "doneReps": str(log.done_reps if log else 0),
                "correct": str(log.correct_reps if log else 0),
                "incorrect": str(log.incorrect_reps if log else 0),
            })

        # --- DIET ---
        diet_items = []
        meals = DietPlan.query.filter_by(planner_id=planner.planner_id, day_number=day_number).all()

        for meal in meals:
            calories = CALORIES_MAP.get(meal.meal_description, 0) if meal.status == 1 else 0
            diet_items.append({
                "name": meal.meal_description,
                "calories": str(calories),
            })

        # Append the day's summary
        data.append({
            "date": target_date.strftime("%B %d, %Y"),
            "exercises": exercises,
            "dietItems": diet_items,
        })

    return jsonify(standard_response("success", "Summary analytics", data)), 200
