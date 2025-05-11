# routes/analytics_routes.py
from flask import Blueprint, request, jsonify
from sqlalchemy import text
from models import db
from models.user_model import UserProfile
from helpers.functions import standard_response

analytics_bp = Blueprint("analytics", __name__)

# ---------------- helpers ----------------------------------------------------
def _exercise_sql(span: str):
    if span == "daily":
        return text("""
            SELECT  DATE(performed_at)            AS label,
                    SUM(actual_duration_sec)      AS duration_sec,
                    SUM(actual_reps * 0.4)        AS kcal_burn
            FROM    exercise_logs
            WHERE   user_id = :uid
              AND   performed_at >= CURDATE() - INTERVAL 6 DAY
            GROUP   BY DATE(performed_at)
            ORDER   BY label
        """)
    # weekly
    return text("""
        SELECT  YEARWEEK(performed_at,1)          AS label,
                MIN(DATE(performed_at))           AS week_start,
                SUM(actual_duration_sec)          AS duration_sec,
                SUM(actual_reps * 0.4)            AS kcal_burn
        FROM    exercise_logs
        WHERE   user_id = :uid
          AND   performed_at >= CURDATE() - INTERVAL 6 WEEK
        GROUP   BY YEARWEEK(performed_at,1)
        ORDER   BY label
    """)

def _diet_sql(span: str):
    if span == "daily":
        return text("""
            SELECT  DATE(eaten_at)                AS label,
                    SUM(calories)                 AS kcal_intake
            FROM    meal_logs
            WHERE   user_id = :uid
              AND   status = 'completed'
              AND   eaten_at >= CURDATE() - INTERVAL 6 DAY
            GROUP   BY DATE(eaten_at)
            ORDER   BY label
        """)
    # weekly
    return text("""
        SELECT  YEARWEEK(eaten_at,1)              AS label,
                MIN(DATE(eaten_at))               AS week_start,
                SUM(calories)                     AS kcal_intake
        FROM    meal_logs
        WHERE   user_id = :uid
          AND   status = 'completed'
          AND   eaten_at >= CURDATE() - INTERVAL 6 WEEK
        GROUP   BY YEARWEEK(eaten_at,1)
        ORDER   BY label
    """)

def _fetch_rows(sql, uid):
    rows = db.session.execute(sql, {"uid": uid}).fetchall()
    return [dict(row._mapping) for row in rows]

# ---------------- endpoints --------------------------------------------------
@analytics_bp.route("/analytics/exercise", methods=["GET"])
def exercise_analytics():
    uid_param = request.args.get("firebase_uid")
    span      = request.args.get("range", "weekly").lower()   # daily / weekly

    user = UserProfile.query.filter_by(firebase_uid=uid_param).first()
    if not user:
        return jsonify(standard_response("error", "User not found")), 404

    sql   = _exercise_sql("daily" if span == "daily" else "weekly")
    data  = _fetch_rows(sql, user.id)

    return jsonify(standard_response("success", "Exercise analytics", data)), 200


@analytics_bp.route("/analytics/diet", methods=["GET"])
def diet_analytics():
    uid_param = request.args.get("firebase_uid")
    span      = request.args.get("range", "weekly").lower()

    user = UserProfile.query.filter_by(firebase_uid=uid_param).first()
    if not user:
        return jsonify(standard_response("error", "User not found")), 404

    sql   = _diet_sql("daily" if span == "daily" else "weekly")
    data  = _fetch_rows(sql, user.id)

    return jsonify(standard_response("success", "Diet analytics", data)), 200
