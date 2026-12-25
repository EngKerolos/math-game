from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class DailyGame(models.Model):

    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In Progress"
        FINISHED = "finished", "Finished"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="daily_games"
    )

    date = models.DateField(default=timezone.localdate)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.IN_PROGRESS
    )

    score = models.PositiveSmallIntegerField(
        default=0,
        validators=[MaxValueValidator(5)]
    )

    # Total time for all five questions, stored in milliseconds.
    total_time = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "date"],
                name="unique_user_daily_game"
            ),
            models.CheckConstraint(
                condition=Q(score__lte=5),
                name="daily_game_score_max_5"
            ),
        ]

    def __str__(self):
        return f"{self.user} - {self.date}"


class Question(models.Model):

    class Operation(models.TextChoices):
        ADD = "add", "Addition"
        SUBTRACT = "subtract", "Subtraction"
        MULTIPLY = "multiply", "Multiplication"
        DIVIDE = "divide", "Division"
        PERCENT = "percent", "Percentage"

    game = models.ForeignKey(
        DailyGame,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    order = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )

    operation = models.CharField(
        max_length=10,
        choices=Operation.choices
    )

    # Addition, subtraction, multiplication:
    # number_one and number_two are the operands.
    #
    # Division:
    # number_one = dividend
    # number_two = divisor
    #
    # Percentage:
    # number_one = percentage
    # number_two = value

    number_one = models.PositiveSmallIntegerField(
        validators=[MaxValueValidator(99)]
    )

    number_two = models.PositiveSmallIntegerField(
        validators=[MaxValueValidator(99)]
    )

    correct_answer = models.PositiveSmallIntegerField(
        validators=[MaxValueValidator(99)]
    )

    shown_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        ordering = ["order"]

        constraints = [
            models.UniqueConstraint(
                fields=["game", "order"],
                name="unique_question_order_per_game"
            ),
            models.CheckConstraint(
                condition=Q(order__gte=1) & Q(order__lte=5),
                name="question_order_between_1_and_5"
            ),
            models.CheckConstraint(
                condition=(
                    Q(number_one__lte=99) &
                    Q(number_two__lte=99) &
                    Q(correct_answer__lte=99)
                ),
                name="question_numbers_max_99"
            ),
            models.CheckConstraint(
                condition=(
                    ~Q(operation="divide") |
                    Q(number_two__gte=1)
                ),
                name="division_divisor_not_zero"
            ),
        ]

    @property
    def text(self):
        if self.operation == self.Operation.ADD:
            return f"{self.number_one} + {self.number_two} = ?"

        if self.operation == self.Operation.SUBTRACT:
            return f"{self.number_one} - {self.number_two} = ?"

        if self.operation == self.Operation.MULTIPLY:
            return f"{self.number_one} × {self.number_two} = ?"

        if self.operation == self.Operation.DIVIDE:
            return f"{self.number_one} ÷ {self.number_two} = ?"

        if self.operation == self.Operation.PERCENT:
            return f"What is {self.number_one}% of {self.number_two}?"

        return ""

    def __str__(self):
        return f"{self.game} - Question {self.order}"


class Answer(models.Model):

    question = models.OneToOneField(
        Question,
        on_delete=models.CASCADE,
        related_name="answer"
    )

    submitted_value = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(99)]
    )

    is_correct = models.BooleanField(default=False)

    # Time taken to answer, stored in milliseconds.
    time_taken = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(submitted_value__isnull=True) |
                    Q(submitted_value__lte=99)
                ),
                name="answer_value_max_99"
            ),
        ]

    def __str__(self):
        return f"Answer to {self.question}"