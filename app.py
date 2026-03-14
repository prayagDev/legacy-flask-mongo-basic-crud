from flask import Flask, request, jsonify
from pymongo import MongoClient
from bson import ObjectId
from bson.errors import InvalidId
from config import Config

app = Flask(__name__)

client = MongoClient(Config.MONGO_URI)
db = client[Config.DB_NAME]
collection = db[Config.COLLECTION_NAME]


def serialize_user(user):
    return {
        "id": str(user["_id"]),
        "name": user.get("name"),
        "email": user.get("email")
    }


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "success",
        "message": "API is running"
    }), 200


@app.route("/users", methods=["POST"])
def create_user():
    data = request.get_json()

    if not data:
        return jsonify({
            "status": "error",
            "message": "Request body must be JSON"
        }), 400

    name = data.get("name")
    email = data.get("email")

    if not name or not email:
        return jsonify({
            "status": "error",
            "message": "Both name and email are required"
        }), 400

    existing_user = collection.find_one({"email": email})
    if existing_user:
        return jsonify({
            "status": "error",
            "message": "User with this email already exists"
        }), 409

    result = collection.insert_one({
        "name": name,
        "email": email
    })

    new_user = collection.find_one({"_id": result.inserted_id})

    return jsonify({
        "status": "success",
        "message": "User created successfully",
        "data": serialize_user(new_user)
    }), 201


@app.route("/users", methods=["GET"])
def get_users():
    users = list(collection.find())
    return jsonify({
        "status": "success",
        "count": len(users),
        "data": [serialize_user(user) for user in users]
    }), 200


@app.route("/users/<user_id>", methods=["GET"])
def get_user(user_id):
    try:
        user = collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            return jsonify({
                "status": "error",
                "message": "User not found"
            }), 404

        return jsonify({
            "status": "success",
            "data": serialize_user(user)
        }), 200

    except InvalidId:
        return jsonify({
            "status": "error",
            "message": "Invalid user ID"
        }), 400


@app.route("/users/<user_id>", methods=["PUT"])
def update_user(user_id):
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "Request body must be JSON"
            }), 400

        name = data.get("name")
        email = data.get("email")

        if not name and not email:
            return jsonify({
                "status": "error",
                "message": "At least one field (name or email) is required"
            }), 400

        user = collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            return jsonify({
                "status": "error",
                "message": "User not found"
            }), 404

        if email:
            existing_user = collection.find_one({
                "email": email,
                "_id": {"$ne": ObjectId(user_id)}
            })
            if existing_user:
                return jsonify({
                    "status": "error",
                    "message": "Another user with this email already exists"
                }), 409

        update_data = {}
        if name:
            update_data["name"] = name
        if email:
            update_data["email"] = email

        collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )

        updated_user = collection.find_one({"_id": ObjectId(user_id)})

        return jsonify({
            "status": "success",
            "message": "User updated successfully",
            "data": serialize_user(updated_user)
        }), 200

    except InvalidId:
        return jsonify({
            "status": "error",
            "message": "Invalid user ID"
        }), 400


@app.route("/users/<user_id>", methods=["DELETE"])
def delete_user(user_id):
    try:
        user = collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            return jsonify({
                "status": "error",
                "message": "User not found"
            }), 404

        collection.delete_one({"_id": ObjectId(user_id)})

        return jsonify({
            "status": "success",
            "message": "User deleted successfully"
        }), 200

    except InvalidId:
        return jsonify({
            "status": "error",
            "message": "Invalid user ID"
        }), 400


if __name__ == "__main__":
    app.run(debug=(Config.FLASK_ENV == "development"), port=Config.PORT)