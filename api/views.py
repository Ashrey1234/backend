import json
from functools import wraps

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from .models import UserDetail


User = get_user_model()


def api_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Authentication required."}, status=401)
        return view_func(request, *args, **kwargs)

    return wrapper


def _json_body(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return None


def _detail_payload(detail):
    return {
        "id": detail.id,
        "title": detail.title,
        "description": detail.description,
        "created_at": detail.created_at.isoformat(),
    }


def _user_payload(user):
    return {
        "id": user.id,
        "full_name": user.first_name,
        "email": user.email,
        "date_joined": user.date_joined.isoformat(),
    }


@csrf_exempt
@require_POST
def register_view(request):
    data = _json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    errors = {}
    if not full_name:
        errors["full_name"] = "Full name is required."
    if not email:
        errors["email"] = "Email is required."
    else:
        try:
            validate_email(email)
        except ValidationError:
            errors["email"] = "Enter a valid email address."
    if not password:
        errors["password"] = "Password is required."
    elif len(password) < 8:
        errors["password"] = "Password must be at least 8 characters."

    if email and User.objects.filter(email__iexact=email).exists():
        errors["email"] = "Email is already registered."

    if errors:
        return JsonResponse({"errors": errors}, status=400)

    user = User.objects.create_user(
        username=email,
        email=email,
        password=password,
        first_name=full_name,
    )

    return JsonResponse(
        {
            "message": "User registered successfully.",
            "user": _user_payload(user),
        },
        status=201,
    )


@csrf_exempt
@require_POST
def login_view(request):
    data = _json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return JsonResponse({"error": "Email and password are required."}, status=400)

    user = authenticate(request, username=email, password=password)
    if user is None:
        return JsonResponse({"error": "Invalid email or password."}, status=400)

    login(request, user)
    return JsonResponse(
        {
            "message": "Login successful.",
            "user": {
                "id": user.id,
                "full_name": user.first_name,
                "email": user.email,
            },
        }
    )


@csrf_exempt
@require_POST
def logout_view(request):
    logout(request)
    return JsonResponse({"message": "Logout successful."})


@csrf_exempt
@api_login_required
@require_http_methods(["GET"])
def users_view(request):
    users = User.objects.all().order_by("-date_joined")
    return JsonResponse({"users": [_user_payload(user) for user in users]})


@csrf_exempt
@api_login_required
@require_http_methods(["GET", "POST"])
def details_view(request):
    if request.method == "GET":
        details = UserDetail.objects.filter(user=request.user)
        return JsonResponse({"details": [_detail_payload(detail) for detail in details]})

    data = _json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()

    errors = {}
    if not title:
        errors["title"] = "Title is required."
    if not description:
        errors["description"] = "Description is required."

    if errors:
        return JsonResponse({"errors": errors}, status=400)

    detail = UserDetail.objects.create(
        user=request.user,
        title=title,
        description=description,
    )

    return JsonResponse(
        {
            "message": "Details submitted successfully.",
            "detail": _detail_payload(detail),
        },
        status=201,
    )


@csrf_exempt
@api_login_required
@require_http_methods(["DELETE"])
def detail_delete_view(request, detail_id):
    deleted_count, _ = UserDetail.objects.filter(id=detail_id, user=request.user).delete()
    if deleted_count == 0:
        return JsonResponse(
            {"error": "Record not found or you are not allowed to delete it."},
            status=404,
        )

    return JsonResponse({"message": "Record deleted successfully."})
