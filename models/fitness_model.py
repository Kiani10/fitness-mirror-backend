from models import db
from datetime import datetime

class FitnessPlanner(db.Model):
    __tablename__ = "fitness_planners"

    planner_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user_profiles.id"), nullable=False)
    target_muscle_gain_kg = db.Column(db.Float, default=2)
    body_part = db.Column(db.Enum("full body", "chest", "shoulder", "legs", "abs"), nullable=False)
    total_days = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum("active", "deactive"), default="active")

    user = db.relationship("UserProfile", backref="fitness_planners")

class ExercisePlan(db.Model):
    __tablename__ = "exercise_plans"

    exercise_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    planner_id = db.Column(db.Integer, db.ForeignKey("fitness_planners.planner_id"), nullable=False)
    day_number = db.Column(db.Integer, nullable=False)
    exercise_name = db.Column(db.String(100), nullable=False)
    reps_or_duration = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)

    planner = db.relationship("FitnessPlanner", backref="exercise_plans")

class DietPlan(db.Model):
    __tablename__ = "diet_plans"

    diet_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    planner_id = db.Column(db.Integer, db.ForeignKey("fitness_planners.planner_id"), nullable=False)
    day_number = db.Column(db.Integer, nullable=False)
    meal_type = db.Column(db.Enum("breakfast", "lunch", "dinner"), nullable=False)
    meal_description = db.Column(db.Text, nullable=False)
    status = db.Column(db.Boolean, default=False)  # 0 = not done, 1 = done
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)

    planner = db.relationship("FitnessPlanner", backref="diet_plans")


from models import db
from datetime import datetime

class ExerciseLog(db.Model):
    __tablename__ = "exercise_logs"
    __table_args__ = (
        db.Index("idx_user_date", "user_id", "performed_at"),
        db.Index("idx_exercise_only", "exercise_id"),
    )

    log_id              = db.Column(db.Integer, primary_key=True, autoincrement=True)
    exercise_id         = db.Column(db.Integer,
                                    db.ForeignKey("exercise_plans.exercise_id", ondelete="CASCADE"),
                                    nullable=False)
    user_id             = db.Column(db.Integer,
                                    db.ForeignKey("user_profiles.id", ondelete="CASCADE"),
                                    nullable=False)
    performed_at        = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # either reps-based or time-based; leave the other NULL
    actual_reps         = db.Column(db.Integer)
    actual_duration_sec = db.Column(db.Integer)

    note                = db.Column(db.String(255))

    # relationships (handy for joins / back-refs)
    exercise            = db.relationship("ExercisePlan", backref="exercise_logs")
    user                = db.relationship("UserProfile", backref="exercise_logs")
