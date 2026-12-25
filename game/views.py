import json

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .services import (
    get_or_create_daily_game,
    get_current_question,
    submit_answer,
    get_daily_leaderboard,
    get_alltime_leaderboard,
)


def register_view(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        form = UserCreationForm(request.POST)

        if form.is_valid():

            user = form.save()
            login(request, user)

            return redirect("home")

    else:
        form = UserCreationForm()

    return render(
        request,
        "registration/register.html",
        {"form": form}
    )


@login_required
def home_view(request):

    return render(request, "game/home.html")


@login_required
@ensure_csrf_cookie
def play_view(request):

    get_or_create_daily_game(request.user)

    return render(request, "game/play.html")


@login_required
def dashboard_view(request):

    return render(request, "game/dashboard.html")


def unauthorized_response():

    return JsonResponse(
        {"error": "Authentication required."},
        status=401
    )


@require_GET
def api_question(request):

    if not request.user.is_authenticated:
        return unauthorized_response()

    game = get_or_create_daily_game(request.user)

    data = get_current_question(game)

    if data["status"] == "finished":
        data["dashboard_url"] = reverse("dashboard")

    return JsonResponse(data)


@require_POST
def api_answer(request):

    if not request.user.is_authenticated:
        return unauthorized_response()

    try:
        body = json.loads(request.body)
    except ValueError:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    if not isinstance(body, dict):
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    question_id = body.get("question_id")

    # bool is a subclass of int in Python, so reject it explicitly.
    if (
        not isinstance(question_id, int)
        or isinstance(question_id, bool)
        or not 0 < question_id < 2**31
    ):
        return JsonResponse(
            {"error": "question_id is required."},
            status=400
        )

    value = body.get("value", "")

    game = get_or_create_daily_game(request.user)

    result = submit_answer(game, question_id, value)

    if result.get("finished"):
        result["dashboard_url"] = reverse("dashboard")

    return JsonResponse(result)


@require_GET
def api_leaderboard(request):

    if not request.user.is_authenticated:
        return unauthorized_response()

    return JsonResponse({
        "daily": get_daily_leaderboard(request.user),
        "alltime": get_alltime_leaderboard(request.user),
    })