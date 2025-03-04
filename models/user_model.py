from models import db

class UserProfile(db.Model):
    __tablename__ = "user_profiles"  # Must match MySQL table name

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    firebase_uid = db.Column(db.String(50), unique=True, nullable=False)
    gender = db.Column(db.String(10))
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    weight = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "firebase_uid": self.firebase_uid,
            "gender": self.gender,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "age": self.age,
            "weight": self.weight,
            "created_at": str(self.created_at),
        }
