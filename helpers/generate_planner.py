import pandas as pd
from models.fitness_model import FitnessPlanner, ExercisePlan, DietPlan
from models import db
from datetime import datetime, timedelta

class FitnessPlan:
    def __init__(self, user_id, age, weight, target_muscle_gain_kg=2, days=30, body_part="full body", is_included=False):
        # Validate inputs
        if age < 12 or age > 60:
            raise ValueError("Age must be between 12 and 60.")
        if weight > 350:
            raise ValueError("Your weight exceeds the limit. Please consult a doctor.")
        if days < 12 or days > 30:
            raise ValueError("Number of days must be between 12 and 30.")

        self.user_id = user_id
        self.age = age
        self.weight = weight
        self.days = days
        self.body_part = body_part
        self.is_included = is_included

        # Determine Start Date & End Date
        self.creation_date = datetime.utcnow().date()
        self.start_date = self.creation_date if self.is_included else self.creation_date + timedelta(days=1)
        self.end_date = self.start_date + timedelta(days=self.days)

        self.plan = self.generate_plan(target_muscle_gain_kg, body_part)

    # def generate_plan(self, target_muscle_gain_kg, body_part):
    #     """Generate workout & diet plan based on input parameters."""
    #     calories_per_kg = 8000
    #     daily_calories_to_gain = (target_muscle_gain_kg * calories_per_kg / self.days) * (self.weight / 70) * (1 + (self.age - 25) / 100)

    #     # Exercise options
    #     self.exercises = {
    #         "full body": {"-- Squats": 15, "-- Pushups": 12, "-- Lunges": 12, "-- Plank": 19},
    #         "chest": {"-- Pushups": 15, "-- Wide Pushups": 12, "-- Decline Pushups": 10},
    #         "shoulder": {"-- Pike Pushups": 10, "-- Shoulder Taps": 15},
    #         "legs": {"-- Squats": 20, "-- Lunges": 15, "-- Calf Raises": 18},
    #         "abs": {"-- Plank": 20, "-- Crunches": 19, "-- Russian Twists": 17}
    #     }

    #     # Scale exercises based on age
    #     if self.age <= 40:
    #         for part in self.exercises.values():
    #             for exercise in part:
    #                 part[exercise] = int(part[exercise] * 0.6)
    #     elif 40 < self.age <= 60:
    #         for part in self.exercises.values():
    #             for exercise in part:
    #                 part[exercise] = int(part[exercise] * 0.7)

    #     meal_options = self.generate_meal_options(body_part)
    #     intensity_schedule = self.generate_intensity_schedule()
        
    #     # Generate plan as a DataFrame
    #     plan = pd.DataFrame([
    #         self.generate_day_plan(day, daily_calories_to_gain, intensity_schedule, meal_options, body_part)
    #         for day in range(self.days)
    #     ])
    #     return plan

    def generate_meal_options(self, body_part):
        """Generate meal options based on target body part."""
        return {
            "full body": [["Oatmeal", "Grilled Chicken", "Salmon"]],
            "chest": [["Protein Shake", "Grilled Chicken", "Brown Rice"]],
            "legs": [["Oatmeal", "Sweet Potato", "Turkey"]],
            "shoulder": [["Greek Yogurt", "Tuna Salad", "Steamed Broccoli"]],
            "abs": [["Boiled Eggs", "Vegetable Stew", "Grilled Tofu"]]
        }.get(body_part, [["Oatmeal", "Chicken Salad", "Fish"]])

    def generate_intensity_schedule(self):
        """Define workout intensity levels."""
        if self.age < 25:
            return ['low'] * (self.days // 3) + ['moderate'] * (self.days // 3) + ['high'] * (self.days - 2 * (self.days // 3))
        elif 25 <= self.age <= 40:
            return ['moderate'] * (self.days // 2) + ['high'] * (self.days - (self.days // 2))
        else:
            return ['low'] * (self.days // 2) + ['moderate'] * (self.days - (self.days // 2))

    def generate_day_plan(self, day, daily_calories_to_gain, intensity_schedule, meal_options, body_part):
        """Generate daily workout and meal plan."""
        intensity_factor = {"low": 0.6, "moderate": 0.8, "high": 1.0}[intensity_schedule[day]]
        daily_plan = {"Day": f"Day {day + 1}"}

        # Assign exercises
        for exercise, reps in self.exercises[body_part].items():
            daily_plan[exercise] = int(reps * (1 + (day / self.days) ** 2))

        # Assign meals
        daily_plan["Breakfast"], daily_plan["Lunch"], daily_plan["Dinner"] = meal_options[day % len(meal_options)]

        # Assign daily calorie intake
        daily_plan["Daily Calories (kcal)"] = round(daily_calories_to_gain * intensity_factor)
        return daily_plan

    # def save_to_db(self):
    #     """Save generated fitness plan to MySQL database."""
    #     new_planner = FitnessPlanner(
    #         user_id=self.user_id,
    #         target_muscle_gain_kg=2,
    #         body_part=self.body_part,
    #         total_days=self.days,
    #         start_date=datetime.utcnow().date(),
    #         end_date=datetime.utcnow().date(),
    #         status="active"
    #     )
    #     db.session.add(new_planner)
    #     db.session.commit()

    #     for index, row in self.plan.iterrows():
    #         day_number = index + 1

    #         # Save exercises
    #         for exercise, reps in row.items():
    #             if exercise.startswith("--"):
    #                 db.session.add(ExercisePlan(
    #                     planner_id=new_planner.planner_id,
    #                     day_number=day_number,
    #                     exercise_name=exercise.strip("-- "),
    #                     reps_or_duration=reps
    #                 ))

    #         # Save diet plan
    #         db.session.add(DietPlan(
    #             planner_id=new_planner.planner_id,
    #             day_number=day_number,
    #             meal_type="breakfast",
    #             meal_description=row["Breakfast"]
    #         ))
    #         db.session.add(DietPlan(
    #             planner_id=new_planner.planner_id,
    #             day_number=day_number,
    #             meal_type="lunch",
    #             meal_description=row["Lunch"]
    #         ))
    #         db.session.add(DietPlan(
    #             planner_id=new_planner.planner_id,
    #             day_number=day_number,
    #             meal_type="dinner",
    #             meal_description=row["Dinner"]
    #         ))

    #     db.session.commit()
    #     return new_planner.planner_id
    
    def generate_plan(self, target_muscle_gain_kg, body_part):
        """Generate workout & diet plan based on input parameters."""
        calories_per_kg = 8000
        daily_calories_to_gain = (target_muscle_gain_kg * calories_per_kg / self.days) * (self.weight / 70) * (1 + (self.age - 25) / 100)

        # Exercise options
        self.exercises = {
            "full body": {"-- Squats": 15, "-- Pushups": 12, "-- Lunges": 12, "-- Plank": 19},
            "chest": {"-- Pushups": 15, "-- Wide Pushups": 12, "-- Decline Pushups": 10},
            "shoulder": {"-- Pike Pushups": 10, "-- Shoulder Taps": 15},
            "legs": {"-- Squats": 20, "-- Lunges": 15, "-- Calf Raises": 18},
            "abs": {"-- Plank": 20, "-- Crunches": 19, "-- Russian Twists": 17}
        }

        meal_options = self.generate_meal_options(body_part)
        intensity_schedule = self.generate_intensity_schedule()
        
        # Generate plan as a DataFrame
        plan = pd.DataFrame([
            self.generate_day_plan(day, daily_calories_to_gain, intensity_schedule, meal_options, body_part)
            for day in range(self.days)
        ])
        return plan

    def save_to_db(self):
        """Check existing planner, deactivate if necessary, and save the new plan."""
        # Deactivate existing active planner
        existing_planner = FitnessPlanner.query.filter_by(user_id=self.user_id, status="active").first()
        if existing_planner:
            existing_planner.status = "deactive"
            db.session.commit()

        # Create new planner
        new_planner = FitnessPlanner(
            user_id=self.user_id,
            target_muscle_gain_kg=2,
            body_part=self.body_part,
            total_days=self.days,
            start_date=self.start_date,
            end_date=self.end_date,
            status="active"
        )
        db.session.add(new_planner)
        db.session.commit()

        # Store exercises & diet plans
        for index, row in self.plan.iterrows():
            day_number = index + 1

            # Save exercises
            for exercise, reps in row.items():
                if exercise.startswith("--"):
                    db.session.add(ExercisePlan(
                        planner_id=new_planner.planner_id,
                        day_number=day_number,
                        exercise_name=exercise.strip("-- "),
                        reps_or_duration=reps
                    ))

            # Save diet plan
            db.session.add(DietPlan(planner_id=new_planner.planner_id, day_number=day_number, meal_type="breakfast", meal_description=row["Breakfast"]))
            db.session.add(DietPlan(planner_id=new_planner.planner_id, day_number=day_number, meal_type="lunch", meal_description=row["Lunch"]))
            db.session.add(DietPlan(planner_id=new_planner.planner_id, day_number=day_number, meal_type="dinner", meal_description=row["Dinner"]))

        db.session.commit()
        return new_planner.planner_id

