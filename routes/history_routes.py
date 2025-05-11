# routes/fitness_history.py
from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from sqlalchemy import case, func, literal, literal_column, text
from models import db
from models.user_model import UserProfile
from models.fitness_model import (
    ExercisePlan, DietPlan, ExerciseLog, FitnessPlanner       # ← meal_logs model
)
from helpers.functions import standard_response

history_bp = Blueprint("history", __name__)

@history_bp.route("/fitness/history", methods=["GET"])
def fitness_history():
    """
    GET /fitness/history?firebase_uid=...&days=7
    - days (optional) → how many days back from today (default 7)
    Returns: [{date, exercises:[], diet:[]}, ...]
    """
    uid_str = request.args.get("firebase_uid")
    days    = int(request.args.get("days", 7))

    if not uid_str:
        return jsonify(standard_response(
            "error", "firebase_uid is required")), 400

    user = UserProfile.query.filter_by(firebase_uid=uid_str).first()
    if not user:
        return jsonify(standard_response("error", "User not found")), 404

    start_date = datetime.utcnow().date() - timedelta(days=days - 1)

    # ---------------- pull exercise logs JOIN plan ----------------
    ex_rows = (
        db.session.query(
            func.DATE(ExerciseLog.performed_at).label("day"),
            ExercisePlan.exercise_name,
            ExercisePlan.reps_or_duration,
            ExerciseLog.actual_reps,
            ExerciseLog.actual_duration_sec
        )
        .join(ExercisePlan,
              ExercisePlan.exercise_id == ExerciseLog.exercise_id)
        .filter(
            ExerciseLog.user_id == user.id,
            ExerciseLog.performed_at >= start_date
        )
        .all()
    )

    # hard-coded kcal per meal description
    calories_expr = case(
        (DietPlan.meal_description == 'Oatmeal',         150),
        (DietPlan.meal_description == 'Grilled Chicken', 250),
        (DietPlan.meal_description == 'Salmon',          300),
        # add more if you ever introduce new meals
        else_=0
    ).label("calories")

    meal_rows = (
        db.session.query(
            # ――― date the meal belongs to ―――
            func.DATE(
                func.DATE_ADD(
                    FitnessPlanner.start_date,
                    literal_column('INTERVAL (diet_plans.day_number - 1) DAY')
                )
            ).label("day"),

            # original columns you still need
            DietPlan.meal_type,
            DietPlan.meal_description,
            DietPlan.status,

            # NEW: computed kcal
            calories_expr
        )
        .filter(
            DietPlan.planner_id == FitnessPlanner.planner_id,
            DietPlan.day_number <= days
        )
        .order_by("day")
    )



    # ---------------- shape into {date: {...}} --------------------
    history = {}
    for r in ex_rows:
        d = r.day.isoformat()
        history.setdefault(d, {"date": d, "exercises": [], "diet": []})
        history[d]["exercises"].append({
            "name":           r.exercise_name,
            "reps_or_duration": r.reps_or_duration,
            "actual_reps":      r.actual_reps,
            "actual_duration_sec": r.actual_duration_sec
        })

    for r in meal_rows:
        d = r.day.isoformat()
        history.setdefault(d, {"date": d, "exercises": [], "diet": []})
        history[d]["diet"].append({
            "meal_type":    r.meal_type,
            "description":  r.meal_description,
            "calories":     r.calories
        })

    # Return list sorted newest→oldest
    day_list = sorted(history.values(),
                      key=lambda x: x["date"], reverse=True)

    return jsonify(standard_response(
        "success", "History retrieved", day_list)), 200
