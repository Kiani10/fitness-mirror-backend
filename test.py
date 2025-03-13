import pandas as pd

class FitnessPlan:
    def __init__(self, age, weight, target_muscle_gain_kg=2, days=30, body_part="full body"):
        # Validate days input
        if days < 12 or days > 30:
            raise ValueError("Number of days must be between 12 and 30.")
        
        self.age = age
        self.weight = weight
        self.days = days
        self.body_part = body_part
        self.plan = self.generate_plan(target_muscle_gain_kg, body_part)

    def generate_plan(self, target_muscle_gain_kg, body_part):
        # Calorie calculation based on age, weight, and target muscle gain
        calories_per_kg = 8000  # Calories required to gain 1 kg of muscle
        total_calories_to_gain = target_muscle_gain_kg * calories_per_kg
        daily_calories_to_gain = (total_calories_to_gain / self.days) * (self.weight / 70) * (1 + (self.age - 25) / 100)

        # Exercise database (home exercises without equipment, simplified names)
        self.exercises = {
            "full body": {
                "-- Squats": 15, "-- Pushups": 12, "-- Jumping Jacks": 20, "-- Lunges": 12, "-- Plank": 30, "-- Burpees": 10,
                "-- Mountain Climbers": 20, "-- High Knees": 30, "-- Glute Bridges": 15, "-- Crunches": 20, "-- Leg Raises": 15, "-- Russian Twists": 20
            },
            "chest": {
                "-- Pushups": 15, "-- Wide Pushups": 12, "-- Incline Pushups": 12, "-- Decline Pushups": 10,
                "-- Pike Pushups": 10, "-- Superman Pushups": 8, "-- Archer Pushups": 8, "-- Plank to Pushup": 10
            },
            "shoulder": {
                "-- Pike Pushups": 10, "-- Arm Circles": 20, "-- Shoulder Taps": 15, "-- Wall Pushups": 12,
                "-- Handstand Hold": 30, "-- Plank to Downward Dog": 10, "-- Side Plank Dips": 12, "-- Reverse Plank": 20
            },
            "legs": {
                "-- Squats": 20, "-- Lunges": 15, "-- Calf Raises": 25, "-- Step-ups": 15,
                "-- Wall Sit": 30, "-- Glute Bridges": 15, "-- Single-leg Deadlifts": 12, "-- Side Lunges": 12
            },
            "abs": {
                "-- Plank": 30, "-- Crunches": 20, "-- Leg Raises": 15, "-- Russian Twists": 20,
                "-- Bicycle Crunches": 20, "-- Mountain Climbers": 20, "-- Flutter Kicks": 20, "-- Side Plank": 20
            }
        }

        # Meal options linked to body part
        meal_options = self.generate_meal_options(body_part)

        # Intensity levels based on age and weight
        intensity_levels = {'low': 0.6, 'moderate': 0.8, 'high': 1.0}
        intensity_schedule = self.generate_intensity_schedule()

        # Generate the plan as a DataFrame
        return pd.DataFrame([
            self.generate_day_plan(day, daily_calories_to_gain, intensity_levels, intensity_schedule, meal_options, body_part) 
            for day in range(self.days)
        ])

    def generate_meal_options(self, body_part):
        # Meals tailored to the body part being worked on
        if body_part == "chest":
            return [
                ["-- Protein shake", "-- Grilled chicken breast", "-- Brown rice with veggies"],
                ["-- Egg white omelette", "-- Turkey wrap", "-- Grilled salmon"],
                ["-- Cottage cheese with fruits", "-- Quinoa and beans", "-- Grilled fish"]
            ]
        elif body_part == "legs":
            return [
                ["-- Oatmeal with fruits", "-- Sweet potato mash", "-- Grilled chicken"],
                ["-- Whole grain toast with almond butter", "-- Quinoa bowl", "-- Grilled turkey"],
                ["-- Smoothie with spinach", "-- Brown rice and lentils", "-- Grilled shrimp"]
            ]
        elif body_part == "shoulder":
            return [
                ["-- Greek yogurt with nuts", "-- Grilled chicken salad", "-- Salmon with veggies"],
                ["-- Avocado toast", "-- Tuna salad", "-- Grilled fish"],
                ["-- Smoothie with oats", "-- Grilled shrimp", "-- Steamed broccoli"]
            ]
        elif body_part == "abs":
            return [
                ["-- Boiled eggs", "-- Grilled chicken soup", "-- Steamed veggies"],
                ["-- Yogurt with nuts", "-- Vegetable stew", "-- Grilled tofu"],
                ["-- Oatmeal with honey", "-- Grilled turkey", "-- Mashed sweet potatoes"]
            ]
        else:  # Full body
            return [
                ["-- Oatmeal with fruits", "-- Grilled chicken salad", "-- Salmon with veggies"],
                ["-- Boiled eggs and toast", "-- Turkey wrap", "-- Stir-fried tofu"],
                ["-- Greek yogurt and berries", "-- Quinoa bowl", "-- Grilled fish"]
            ]

    def generate_intensity_schedule(self):
        # Adjust intensity based on age and weight
        if self.age < 25:
            return ['low'] * (self.days // 3) + ['moderate'] * (self.days // 3) + ['high'] * (self.days - 2 * (self.days // 3))
        elif 25 <= self.age <= 40:
            return ['moderate'] * (self.days // 2) + ['high'] * (self.days - (self.days // 2))
        else:
            return ['low'] * (self.days // 2) + ['moderate'] * (self.days - (self.days // 2))

    def generate_day_plan(self, day, daily_calories_to_gain, intensity_levels, intensity_schedule, meal_options, body_part):
        # Determine intensity factor for the day
        intensity_factor = intensity_levels[intensity_schedule[day]]

        # Initialize daily plan
        daily_plan = {"Day": f"Day {day + 1}"}

        # Adjust exercises based on age, weight, and selected days (non-linear scaling)
        for exercise in self.exercises[body_part]:
            age_weight_factor = (self.weight / 70) * (1 + (25 - self.age) / 100)
            scaling_factor = 1 + (day / self.days) ** 2  # Quadratic scaling for faster increase
            daily_plan[exercise] = round(self.exercises[body_part][exercise] * age_weight_factor * scaling_factor)

        # Add meal plan (linked to body part)
        meal_plan = meal_options[day % len(meal_options)]
        daily_plan.update({
            "Breakfast": meal_plan[0],
            "Lunch": meal_plan[1],
            "Dinner": meal_plan[2]
        })

        # Add daily calories (adjusted for intensity)
        daily_plan["Daily Calories (kcal)"] = round(daily_calories_to_gain * intensity_factor)

        return daily_plan

    def show_plan(self):
        # Improved display of the entire plan with better formatting
        for index, row in self.plan.iterrows():
            # Header for the day
            day_header = row["Day"]
            print("=" * 60)
            print(day_header.center(60))
            print("=" * 60)
            
            # Print Exercises (keys starting with '--')
            print("\nExercises:")
            for key, value in row.items():
                if key.startswith("--"):
                    print(f"  {key:25} : {value}")
            
            # Print Meal Plan
            print("\nMeals:")
            print(f"  Breakfast : {row['Breakfast']}")
            print(f"  Lunch     : {row['Lunch']}")
            print(f"  Dinner    : {row['Dinner']}")
            
            # Print Daily Calories
            print(f"\nDaily Calories (kcal): {row['Daily Calories (kcal)']}")
            print("\n" + "=" * 60 + "\n")

if __name__ == "__main__":
    try:
        age = int(input("Enter your age: "))
        weight = float(input("Enter your current weight in kg: "))
        days = int(input("Enter the number of days for the plan (12-30): "))
        body_part = input("Choose body part (full body, chest, shoulder, legs, abs): ").lower()
        target_muscle_gain_kg = float(input("Enter your target muscle gain in kg (e.g., 2): "))
        plan = FitnessPlan(age, weight, target_muscle_gain_kg, days, body_part)
        plan.show_plan()
    except ValueError as e:
        print(f"Input error: {e}")
