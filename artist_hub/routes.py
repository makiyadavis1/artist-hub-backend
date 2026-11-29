import math

from datetime import datetime, timedelta, timezone, date
from artist_hub.models import User, Task

import jwt

from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash, check_password_hash

from artist_hub.extensions import db
from artist_hub.models import User

from functools import wraps
from flask import g

main = Blueprint("main", __name__)

def admin_required(view_function):
    @wraps(view_function)
    def decorated(*args, **kwargs):
        user = db.session.get(User, g.user_id)

        if user is None or user.role != "admin":
            return jsonify({
                "code": "FORBIDDEN",
                "message": "Admin access required"
            }), 403

        return view_function(*args, **kwargs)

    return token_required(decorated)

def token_required(view_function):
    @wraps(view_function)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({
                "code": "AUTHENTICATION_REQUIRED",
                "message": "A valid Bearer token is required"
            }), 401

        token = parts[1]

        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]}
            )

            user_id = int(payload["sub"])

        except jwt.ExpiredSignatureError:
            return jsonify({
            "code": "EXPIRED_TOKEN",
            "message": "Token has expired"
    }), 401

        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
            return jsonify({
            "code": "INVALID_TOKEN",
            "message": "Invalid token"
    }), 401

        user = db.session.get(User, user_id)

        if user is None:
            return jsonify({
                "code": "INVALID_TOKEN",
                "message": "Invalid or expired token"
            }), 401

        g.user_id = user.id

        return view_function(*args, **kwargs)

    return decorated

@main.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)

    email = data.get("email") if isinstance(data, dict) else None
    password = data.get("password") if isinstance(data, dict) else None

    if not email or not password:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "email and password are required"
        }), 400

    if not isinstance(password, str) or len(password) < 8:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "password must be at least 8 characters long"
        }), 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "email is already registered"
        }), 409

    password_hash = generate_password_hash(password)

    new_user = User(
        email=email,
        password_hash=password_hash
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        "id": new_user.id,
        "email": new_user.email,
        "created_at": new_user.created_at.isoformat()
    }), 201


@main.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)

    email = data.get("email") if isinstance(data, dict) else None
    password = data.get("password") if isinstance(data, dict) else None

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "code": "INVALID_CREDENTIALS",
            "message": "Invalid email or password"
        }), 401

    user = User.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({
            "code": "INVALID_CREDENTIALS",
            "message": "Invalid email or password"
        }), 401

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": now + timedelta(
            seconds=current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]
        )
    }

    access_token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256"
    )

    return jsonify({
        "access_token": access_token,
        "token_type": "Bearer"
}), 200

@main.route("/users/me", methods=["GET"])
@token_required
def get_profile():
    user = db.session.get(User, g.user_id)

    return jsonify({
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "created_at": user.created_at.isoformat()
    }), 200

@main.route("/users/me", methods=["PATCH"])
@token_required
def update_profile():
    user = db.session.get(User, g.user_id)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "A JSON object is required"
        }), 400

    if set(data.keys()) != {"email"}:
        return jsonify({
            "code": "INVALID_FIELDS",
            "message": "Only email can be updated"
        }), 400

    email = data.get("email")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "A valid email is required"
        }), 400

    email = email.strip()

    existing_user = User.query.filter(
        User.email == email,
        User.id != g.user_id
    ).first()

    if existing_user:
        return jsonify({
            "code": "EMAIL_TAKEN",
            "message": "Email is already registered"
        }), 409

    user.email = email
    db.session.commit()

    return jsonify({
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "created_at": user.created_at.isoformat()
    }), 200
    
@main.route("/admin/dashboard", methods=["GET"])
@admin_required
def admin_dashboard():
    return jsonify({
        "message": "Welcome to the admin dashboard",
        "access": "admin"
    }), 200



@main.route("/tasks", methods=["POST"])
@token_required
def create_task():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "A JSON object is required"
        }), 400

    # Required fields
    title = data.get("title")
    category = data.get("category")

    if not isinstance(title, str) or not title.strip():
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "A valid title is required"
        }), 400

    if not isinstance(category, str) or not category.strip():
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "A valid category is required"
        }), 400

    # Optional fields and defaults
    description = data.get("description")
    status = data.get("status", "pending")
    priority = data.get("priority", "medium")
    due_date = data.get("due_date")

    if description is not None and not isinstance(description, str):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Description must be text"
        }), 400

    if status not in ["pending", "in_progress", "completed"]:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid task status"
        }), 400

    if priority not in ["low", "medium", "high"]:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid task priority"
        }), 400

    if due_date is not None:
        try:
            due_date = date.fromisoformat(due_date)
        except (ValueError, TypeError):
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Due date must use YYYY-MM-DD format"
            }), 400

    # Determine task owner
    requested_user_id = data.get("user_id", g.user_id)

    user = db.session.get(User, g.user_id)

    if user is None:
        return jsonify({
            "code": "INVALID_TOKEN",
            "message": "Authenticated user not found"
        }), 401

    if user.role != "admin" and requested_user_id != g.user_id:
        return jsonify({
            "code": "FORBIDDEN",
            "message": "You cannot create tasks for another user"
        }), 403

    # Check whether the requested task owner exists
    task_owner = db.session.get(User, requested_user_id)

    if task_owner is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Task owner not found"
        }), 404

    # Create task
    task = Task(
        title=title.strip(),
        description=description,
        category=category.strip(),
        status=status,
        priority=priority,
        due_date=due_date,
        user_id=requested_user_id
    )

    db.session.add(task)
    db.session.commit()

    return jsonify({
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "category": task.category,
        "status": task.status,
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
        "user_id": task.user_id
    }), 201




@main.route("/tasks/<int:task_id>", methods=["GET"])
@token_required
def get_task(task_id):
    task = Task.query.filter_by(
        id=task_id,
        user_id=g.user_id
    ).first()

    if task is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Task not found"
        }), 404

    return jsonify({
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "category": task.category,
        "status": task.status,
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
        "user_id": task.user_id
    }), 200


@main.route("/tasks", methods=["GET"])
@token_required
def get_tasks():
    # Read pagination parameters
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=10, type=int)

    # Validate pagination parameters
    if page < 1:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Page must be at least 1"
        }), 400

    if per_page < 1 or per_page > 50:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Per page must be between 1 and 50"
        }), 400

    # Retrieve only the authenticated user's tasks
    base_query = Task.query.filter_by(
        user_id=g.user_id
    ).order_by(Task.id.asc())

    total = base_query.count()

    tasks = base_query.offset(
        (page - 1) * per_page
    ).limit(per_page).all()

    # Calculate total pages
    pages = math.ceil(total / per_page) if total > 0 else 0

    # Return tasks and pagination metadata
    return jsonify({
        "success": True,
        "data": {
            "items": [
                {
                    "id": task.id,
                    "title": task.title,
                    "description": task.description,
                    "category": task.category,
                    "status": task.status,
                    "priority": task.priority,
                    "due_date": task.due_date.isoformat() if task.due_date else None,
                    "created_at": task.created_at.isoformat(),
                    "updated_at": task.updated_at.isoformat(),
                    "user_id": task.user_id
                }
                for task in tasks
            ],
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": pages
        }
    }), 200


@main.route("/tasks/<int:task_id>", methods=["PUT"])
@token_required
def update_task(task_id):
    task = Task.query.filter_by(
        id=task_id,
        user_id=g.user_id
    ).first()

    if task is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Task not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "INVALID_REQUEST",
            "message": "A valid JSON object is required"
        }), 400

    title = data.get("title", task.title)
    category = data.get("category", task.category)
    description = data.get("description", task.description)
    status = data.get("status", task.status)
    priority = data.get("priority", task.priority)

    if not isinstance(title, str) or not title.strip():
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "A valid title is required"
        }), 400

    if not isinstance(category, str) or not category.strip():
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "A valid category is required"
        }), 400

    if description is not None and not isinstance(description, str):
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Description must be text"
        }), 400

    if not isinstance(status, str) or status not in [
        "pending", "in_progress", "completed"
    ]:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid task status"
        }), 400

    if not isinstance(priority, str) or priority not in [
        "low", "medium", "high"
    ]:
        return jsonify({
            "code": "VALIDATION_ERROR",
            "message": "Invalid task priority"
        }), 400

    due_date = task.due_date

    if "due_date" in data:
        if data["due_date"] is None or data["due_date"] == "":
            due_date = None
        elif not isinstance(data["due_date"], str):
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Due date must use YYYY-MM-DD format"
            }), 400
        else:
            try:
                due_date = date.fromisoformat(data["due_date"])
            except ValueError:
                return jsonify({
                    "code": "VALIDATION_ERROR",
                    "message": "Due date must use YYYY-MM-DD format"
                }), 400

    task.title = title.strip()
    task.category = category.strip()
    task.description = description
    task.status = status
    task.priority = priority
    task.due_date = due_date

    db.session.commit()

    return jsonify({
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "category": task.category,
        "status": task.status,
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
        "user_id": task.user_id
    }), 200



@main.route("/tasks/<int:task_id>", methods=["PATCH"])
@token_required
def patch_task(task_id):
    task = Task.query.filter_by(
        id=task_id,
        user_id=g.user_id
    ).first()

    if task is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Task not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "INVALID_REQUEST",
            "message": "A valid JSON object is required"
        }), 400

    if "title" in data:
        if not isinstance(data["title"], str) or not data["title"].strip():
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "A valid title is required"
            }), 400
        task.title = data["title"].strip()

    if "category" in data:
        if not isinstance(data["category"], str) or not data["category"].strip():
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "A valid category is required"
            }), 400
        task.category = data["category"].strip()

    if "description" in data:
        if data["description"] is not None and not isinstance(data["description"], str):
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Description must be text"
            }), 400
        task.description = data["description"]

    if "status" in data:
        if not isinstance(data["status"], str) or data["status"] not in [
            "pending", "in_progress", "completed"
        ]:
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Invalid task status"
            }), 400
        task.status = data["status"]

    if "priority" in data:
        if not isinstance(data["priority"], str) or data["priority"] not in [
            "low", "medium", "high"
        ]:
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Invalid task priority"
            }), 400
        task.priority = data["priority"]

    if "due_date" in data:
        if data["due_date"] is None or data["due_date"] == "":
            task.due_date = None
        elif not isinstance(data["due_date"], str):
            return jsonify({
                "code": "VALIDATION_ERROR",
                "message": "Due date must use YYYY-MM-DD format"
            }), 400
        else:
            try:
                task.due_date = date.fromisoformat(data["due_date"])
            except ValueError:
                return jsonify({
                    "code": "VALIDATION_ERROR",
                    "message": "Due date must use YYYY-MM-DD format"
                }), 400

    db.session.commit()

    return jsonify({
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "category": task.category,
        "status": task.status,
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
        "user_id": task.user_id
    }), 200


@main.route("/tasks/<int:task_id>", methods=["DELETE"])
@token_required
def delete_task(task_id):
    task = Task.query.filter_by(
    id=task_id,
    user_id=g.user_id
).first()

    if task is None:
        return jsonify({
            "code": "NOT_FOUND",
            "message": "Task not found"
        }), 404

    db.session.delete(task)
    db.session.commit()

    return "", 204