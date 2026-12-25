import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .generator import generate_questions
from .models import DailyGame, Question, Answer
from .services import (
    get_or_create_daily_game,
    get_current_question,
    submit_answer,
    get_daily_leaderboard,
)


User = get_user_model()


class QuestionGeneratorTests(SimpleTestCase):

    def test_generate_1000_question_sets(self):

        expected_operations = {
            "add",
            "subtract",
            "multiply",
            "divide",
            "percent",
        }

        friendly_percentages = {10, 20, 25, 50, 75}
        different_orders = set()

        for _ in range(1000):

            questions = generate_questions()

            self.assertEqual(len(questions), 5)

            operations = {q["operation"] for q in questions}
            self.assertEqual(operations, expected_operations)

            orders = {q["order"] for q in questions}
            self.assertEqual(orders, {1, 2, 3, 4, 5})

            for question in questions:

                number_one = question["number_one"]
                number_two = question["number_two"]
                answer = question["correct_answer"]
                operation = question["operation"]

                self.assertGreaterEqual(number_one, 0)
                self.assertLessEqual(number_one, 99)

                self.assertGreaterEqual(number_two, 0)
                self.assertLessEqual(number_two, 99)

                self.assertGreaterEqual(answer, 0)
                self.assertLessEqual(answer, 99)

                if operation == "add":

                    self.assertGreaterEqual(number_one, 1)
                    self.assertGreaterEqual(number_two, 1)
                    self.assertEqual(answer, number_one + number_two)

                elif operation == "subtract":

                    self.assertGreater(number_one, number_two)
                    self.assertEqual(answer, number_one - number_two)
                    self.assertGreater(answer, 0)

                elif operation == "multiply":

                    self.assertGreaterEqual(number_one, 2)
                    self.assertGreaterEqual(number_two, 2)
                    self.assertEqual(answer, number_one * number_two)

                elif operation == "divide":

                    self.assertGreaterEqual(number_two, 2)
                    self.assertLessEqual(number_two, 9)
                    self.assertGreaterEqual(answer, 2)
                    self.assertEqual(number_one % number_two, 0)
                    self.assertEqual(answer, number_one // number_two)

                elif operation == "percent":

                    self.assertIn(number_one, friendly_percentages)
                    self.assertEqual((number_one * number_two) % 100, 0)
                    self.assertEqual(
                        answer,
                        (number_one * number_two) // 100
                    )

            different_orders.add(
                tuple(q["operation"] for q in questions)
            )

        self.assertGreater(len(different_orders), 1)


class DailyGameServiceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="player1",
            password="testpassword123"
        )

    def test_new_game_has_exactly_five_questions(self):

        game = get_or_create_daily_game(self.user)

        self.assertEqual(game.questions.count(), 5)

    def test_calling_twice_returns_same_game_and_questions(self):

        first_game = get_or_create_daily_game(self.user)

        first_questions = list(
            first_game.questions.values_list(
                "order",
                "operation",
                "number_one",
                "number_two",
                "correct_answer"
            )
        )

        second_game = get_or_create_daily_game(self.user)

        second_questions = list(
            second_game.questions.values_list(
                "order",
                "operation",
                "number_one",
                "number_two",
                "correct_answer"
            )
        )

        self.assertEqual(first_game.pk, second_game.pk)
        self.assertEqual(first_questions, second_questions)
        self.assertEqual(DailyGame.objects.count(), 1)

        self.assertEqual(
            Question.objects.filter(game=first_game).count(),
            5
        )

    def test_two_users_get_separate_games_on_same_day(self):

        second_user = User.objects.create_user(
            username="player2",
            password="testpassword123"
        )

        first_game = get_or_create_daily_game(self.user)
        second_game = get_or_create_daily_game(second_user)

        self.assertNotEqual(first_game.pk, second_game.pk)
        self.assertEqual(first_game.date, second_game.date)
        self.assertEqual(first_game.questions.count(), 5)
        self.assertEqual(second_game.questions.count(), 5)
        self.assertEqual(DailyGame.objects.count(), 2)


class QuestionSubmissionServiceTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="player3",
            password="testpassword123"
        )

        self.game = get_or_create_daily_game(self.user)

    def test_correct_answer_adds_one_point(self):

        current = get_current_question(self.game)

        question = Question.objects.get(pk=current["question_id"])

        result = submit_answer(
            self.game,
            question.pk,
            str(question.correct_answer)
        )

        self.game.refresh_from_db()

        self.assertEqual(result["status"], "correct")
        self.assertTrue(result["is_correct"])
        self.assertEqual(self.game.score, 1)

        self.assertEqual(
            Answer.objects.filter(question=question).count(),
            1
        )

    def test_wrong_blank_and_non_numeric_answers(self):

        invalid_values = [
            "",
            "hello",
            "12.5",
            "-5",
            "100",
            "150",
            "9" * 5000,
        ]

        # Each value gets its own player, because a game has 5 questions.
        for index, value in enumerate(invalid_values):

            user = User.objects.create_user(
                username=f"invalid{index}",
                password="testpassword123"
            )

            game = get_or_create_daily_game(user)

            current = get_current_question(game)

            result = submit_answer(
                game,
                current["question_id"],
                value
            )

            self.assertEqual(result["status"], "wrong")
            self.assertFalse(result["is_correct"])
            self.assertIsNone(result["submitted_value"])

            game.refresh_from_db()

            self.assertEqual(game.score, 0)

    def test_same_question_cannot_be_answered_twice(self):

        current = get_current_question(self.game)

        question_id = current["question_id"]

        question = Question.objects.get(pk=question_id)

        first_result = submit_answer(
            self.game,
            question_id,
            str(question.correct_answer)
        )

        second_result = submit_answer(
            self.game,
            question_id,
            str(question.correct_answer)
        )

        self.assertEqual(first_result["status"], "correct")
        self.assertEqual(second_result["status"], "stale")

        self.assertEqual(
            Answer.objects.filter(question=question).count(),
            1
        )

    def test_expired_question_counts_as_wrong(self):

        current = get_current_question(self.game)

        question = Question.objects.get(pk=current["question_id"])

        question.shown_at = timezone.now() - timedelta(seconds=62)
        question.save(update_fields=["shown_at"])

        next_question = get_current_question(self.game)

        answer = Answer.objects.get(question=question)

        self.assertFalse(answer.is_correct)
        self.assertIsNone(answer.submitted_value)
        self.assertEqual(answer.time_taken, 60000)

        self.assertNotEqual(
            next_question["question_id"],
            question.pk
        )

        self.game.refresh_from_db()

        self.assertEqual(self.game.total_time, 60000)

    def test_late_submission_returns_timeout_status(self):

        current = get_current_question(self.game)

        question = Question.objects.get(pk=current["question_id"])

        question.shown_at = timezone.now() - timedelta(seconds=62)
        question.save(update_fields=["shown_at"])

        result = submit_answer(
            self.game,
            question.pk,
            str(question.correct_answer)
        )

        self.game.refresh_from_db()

        self.assertEqual(result["status"], "timeout")
        self.assertFalse(result["is_correct"])
        self.assertEqual(result["score"], 0)
        self.assertEqual(self.game.score, 0)

        self.assertEqual(
            Answer.objects.filter(question=question).count(),
            1
        )

    def test_five_answers_finish_the_game(self):

        for _ in range(5):

            current = get_current_question(self.game)

            question = Question.objects.get(pk=current["question_id"])

            question.shown_at = timezone.now() - timedelta(seconds=1)
            question.save(update_fields=["shown_at"])

            result = submit_answer(
                self.game,
                question.pk,
                str(question.correct_answer)
            )

        self.game.refresh_from_db()

        self.assertEqual(self.game.status, DailyGame.Status.FINISHED)
        self.assertEqual(self.game.score, 5)

        self.assertEqual(
            Answer.objects.filter(question__game=self.game).count(),
            5
        )

        self.assertGreater(self.game.total_time, 0)
        self.assertLessEqual(self.game.total_time, 300000)

        self.assertTrue(result["finished"])

    def test_returning_player_resumes_on_correct_question(self):

        for _ in range(2):

            current = get_current_question(self.game)

            question = Question.objects.get(pk=current["question_id"])

            submit_answer(
                self.game,
                question.pk,
                str(question.correct_answer)
            )

        current = get_current_question(self.game)

        self.assertEqual(current["order"], 3)

        self.assertEqual(
            self.game.questions.filter(answer__isnull=False).count(),
            2
        )


class GameApiTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="apiplayer",
            password="testpassword123"
        )

        self.client.login(
            username="apiplayer",
            password="testpassword123"
        )

    def post_answer(self, payload):

        return self.client.post(
            reverse("api_answer"),
            data=json.dumps(payload),
            content_type="application/json"
        )

    def test_anonymous_requests_get_401(self):

        self.client.logout()

        response = self.client.get(reverse("api_question"))
        self.assertEqual(response.status_code, 401)

        response = self.post_answer({"question_id": 1, "value": "5"})
        self.assertEqual(response.status_code, 401)

    def test_question_response_hides_the_answer(self):

        response = self.client.get(reverse("api_question"))

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["status"], "in_progress")
        self.assertIn("text", data)
        self.assertNotIn("correct_answer", data)

    def test_correct_post_scores_a_point(self):

        data = self.client.get(reverse("api_question")).json()

        question = Question.objects.get(pk=data["question_id"])

        response = self.post_answer({
            "question_id": question.pk,
            "value": str(question.correct_answer),
        })

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["status"], "correct")
        self.assertEqual(result["score"], 1)

    def test_bad_json_returns_400(self):

        response = self.client.post(
            reverse("api_answer"),
            data="not json",
            content_type="application/json"
        )

        self.assertEqual(response.status_code, 400)

        response = self.post_answer({"value": "5"})

        self.assertEqual(response.status_code, 400)

    def test_other_users_question_is_stale(self):

        other = User.objects.create_user(
            username="otherplayer",
            password="testpassword123"
        )

        other_game = get_or_create_daily_game(other)

        other_question = other_game.questions.first()

        response = self.post_answer({
            "question_id": other_question.pk,
            "value": "5",
        })

        self.assertEqual(response.json()["status"], "stale")

        self.assertEqual(
            Answer.objects.filter(question__game=other_game).count(),
            0
        )

        own_game = DailyGame.objects.get(user=self.user)

        self.assertEqual(
            Answer.objects.filter(question__game=own_game).count(),
            0
        )

    def test_get_to_answer_url_returns_405(self):

        response = self.client.get(reverse("api_answer"))

        self.assertEqual(response.status_code, 405)


class LeaderboardTests(TestCase):

    def finish_game(self, username, score, total_time):

        user = User.objects.create_user(
            username=username,
            password="testpassword123"
        )

        game = get_or_create_daily_game(user)
        game.score = score
        game.total_time = total_time
        game.status = DailyGame.Status.FINISHED
        game.save()

        return user

    def test_ranking_uses_score_then_time(self):

        self.finish_game("slow", 4, 90000)
        fast = self.finish_game("fast", 4, 40000)
        self.finish_game("best", 5, 200000)

        board = get_daily_leaderboard(fast)

        names = [row["username"] for row in board["top"]]

        self.assertEqual(names, ["best", "fast", "slow"])
        self.assertEqual(board["me"]["rank"], 2)

    def test_unfinished_games_are_excluded(self):

        user = User.objects.create_user(
            username="unfinished",
            password="testpassword123"
        )

        get_or_create_daily_game(user)

        board = get_daily_leaderboard(user)

        self.assertEqual(board["top"], [])
        self.assertIsNone(board["me"])

    def test_leaderboard_api_requires_login(self):

        response = self.client.get(reverse("api_leaderboard"))

        self.assertEqual(response.status_code, 401)