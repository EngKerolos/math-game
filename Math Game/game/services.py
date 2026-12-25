from django.db import IntegrityError, transaction
from django.db.models import F, Sum, Count
from django.utils import timezone

from .models import DailyGame, Question, Answer
from .generator import generate_questions


def get_or_create_daily_game(user):
    today = timezone.localdate()

    existing_game = DailyGame.objects.filter(
        user=user,
        date=today
    ).first()

    if existing_game:
        return existing_game

    try:
        with transaction.atomic():

            game = DailyGame.objects.create(
                user=user,
                date=today
            )

            generated_questions = generate_questions()

            questions = [
                Question(
                    game=game,
                    order=question["order"],
                    operation=question["operation"],
                    number_one=question["number_one"],
                    number_two=question["number_two"],
                    correct_answer=question["correct_answer"],
                )
                for question in generated_questions
            ]

            Question.objects.bulk_create(questions)

            return game

    except IntegrityError:
        return DailyGame.objects.get(
            user=user,
            date=today
        )


def get_current_question(game):

    while True:

        with transaction.atomic():

            question = (
                Question.objects.select_for_update()
                .filter(
                    game=game,
                    answer__isnull=True
                )
                .order_by("order")
                .first()
            )

            # No unanswered questions remain.
            if question is None:

                if game.status != DailyGame.Status.FINISHED:
                    game.status = DailyGame.Status.FINISHED
                    game.save(update_fields=["status"])

                return {
                    "status": "finished",
                    "question_id": None,
                    "text": None,
                    "order": None,
                    "seconds_left": 0,
                }

            # Start the timer only the first time this question appears.
            if question.shown_at is None:

                Question.objects.filter(
                    pk=question.pk,
                    shown_at__isnull=True
                ).update(
                    shown_at=timezone.now()
                )

                question.refresh_from_db()

            now = timezone.now()

            elapsed = (
                now - question.shown_at
            ).total_seconds()

            # Allow one second of grace after the 60-second limit.
            if elapsed > 61:

                Answer.objects.create(
                    question=question,
                    submitted_value=None,
                    is_correct=False,
                    time_taken=60000
                )

                # Include the expired question in the total time.
                DailyGame.objects.filter(
                    pk=game.pk
                ).update(
                    total_time=F("total_time") + 60000
                )

                # Move to the next unanswered question.
                continue

            seconds_left = max(
                0,
                60 - int(elapsed)
            )

            return {
                "status": "in_progress",
                "question_id": question.pk,
                "text": question.text,
                "order": question.order,
                "seconds_left": seconds_left,
            }


def submit_answer(game, question_id, raw_value):

    # Start the timer if needed and process expired questions.
    get_current_question(game)

    with transaction.atomic():

        locked_game = (
            DailyGame.objects.select_for_update()
            .get(pk=game.pk)
        )

        # The submitted question was already timed out by the server.
        timed_out = Answer.objects.filter(
            question__game=locked_game,
            question_id=question_id,
            submitted_value__isnull=True,
            is_correct=False,
            time_taken=60000,
        ).exists()

        if timed_out:

            return {
                "status": "timeout",
                "is_correct": False,
                "finished": (
                    locked_game.status == DailyGame.Status.FINISHED
                ),
                "score": locked_game.score,
                "time_taken": 60000,
                "submitted_value": None,
            }

        question = (
            Question.objects.select_for_update()
            .filter(
                game=locked_game,
                answer__isnull=True
            )
            .order_by("order")
            .first()
        )

        if question is None:

            locked_game.status = DailyGame.Status.FINISHED
            locked_game.save(update_fields=["status"])

            return {
                "status": "finished",
                "is_correct": False,
                "finished": True,
            }

        if question.pk != question_id:

            return {
                "status": "stale",
                "is_correct": False,
                "finished": False,
            }

        # Accept only whole numbers from 0 to 99.
        value = str(raw_value).strip()

        submitted_value = None

        # Length check first, so a huge string never reaches int().
        if len(value) <= 2 and value.isascii() and value.isdigit():

            parsed_value = int(value)

            if 0 <= parsed_value <= 99:
                submitted_value = parsed_value

        now = timezone.now()

        elapsed_ms = int(
            (now - question.shown_at).total_seconds() * 1000
        )

        time_taken = min(max(elapsed_ms, 0), 60000)

        expired = elapsed_ms > 61000

        if expired:
            submitted_value = None

        is_correct = (
            submitted_value is not None
            and submitted_value == question.correct_answer
            and not expired
        )

        Answer.objects.create(
            question=question,
            submitted_value=submitted_value,
            is_correct=is_correct,
            time_taken=time_taken
        )

        if is_correct:
            locked_game.score += 1

        locked_game.total_time += time_taken

        answered_count = Answer.objects.filter(
            question__game=locked_game
        ).count()

        if answered_count == 5:
            locked_game.status = DailyGame.Status.FINISHED

        locked_game.save(
            update_fields=["score", "total_time", "status"]
        )

        return {
            "status": "correct" if is_correct else "wrong",
            "is_correct": is_correct,
            "finished": (
                locked_game.status == DailyGame.Status.FINISHED
            ),
            "score": locked_game.score,
            "time_taken": time_taken,
            "submitted_value": submitted_value,
        }


def _top_and_me(rows, limit=20):

    top = rows[:limit]

    me = next((row for row in rows if row["is_me"]), None)

    return {"top": top, "me": me, "total_players": len(rows)}


def get_daily_leaderboard(user, limit=20):

    today = timezone.localdate()

    games = (
        DailyGame.objects
        .filter(date=today, status=DailyGame.Status.FINISHED)
        .select_related("user")
        .order_by("-score", "total_time", "pk")
    )

    rows = [
        {
            "rank": index,
            "username": game.user.username,
            "score": game.score,
            "time": game.total_time,
            "is_me": game.user_id == user.id,
        }
        for index, game in enumerate(games, start=1)
    ]

    return _top_and_me(rows, limit)


def get_alltime_leaderboard(user, limit=20):

    stats = (
        DailyGame.objects
        .filter(status=DailyGame.Status.FINISHED)
        .values("user_id", "user__username")
        .annotate(
            points=Sum("score"),
            time=Sum("total_time"),
            games=Count("id"),
        )
        .order_by("-points", "time", "user_id")
    )

    rows = [
        {
            "rank": index,
            "username": row["user__username"],
            "score": row["points"],
            "time": row["time"],
            "games": row["games"],
            "is_me": row["user_id"] == user.id,
        }
        for index, row in enumerate(stats, start=1)
    ]

    return _top_and_me(rows, limit)