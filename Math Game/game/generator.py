import random


def generate_addition():
    """Generate addition with a positive result below 100."""

    number_one = random.randint(1, 98)
    number_two = random.randint(1, 99 - number_one)

    answer = number_one + number_two

    return {
        "operation": "add",
        "number_one": number_one,
        "number_two": number_two,
        "correct_answer": answer,
    }


def generate_subtraction():
    """Generate subtraction with a positive result."""

    number_one = random.randint(2, 99)
    number_two = random.randint(1, number_one - 1)

    answer = number_one - number_two

    return {
        "operation": "subtract",
        "number_one": number_one,
        "number_two": number_two,
        "correct_answer": answer,
    }


def generate_multiplication():
    """Generate multiplication with a result below 100."""

    number_one = random.randint(2, 9)
    number_two = random.randint(2, 99 // number_one)

    answer = number_one * number_two

    # Randomize operand order.
    if random.choice([True, False]):
        number_one, number_two = number_two, number_one

    return {
        "operation": "multiply",
        "number_one": number_one,
        "number_two": number_two,
        "correct_answer": answer,
    }


def generate_division():
    """Generate division with a whole-number answer of at least 2."""

    number_two = random.randint(2, 9)
    answer = random.randint(2, 99 // number_two)

    number_one = number_two * answer

    return {
        "operation": "divide",
        "number_one": number_one,
        "number_two": number_two,
        "correct_answer": answer,
    }


def generate_percentage():
    """Generate percentage questions with friendly percentages."""

    percentage_steps = {
        10: 10,
        20: 5,
        25: 4,
        50: 2,
        75: 4,
    }

    percentage = random.choice(list(percentage_steps.keys()))
    step = percentage_steps[percentage]

    valid_values = list(range(step, 100, step))
    value = random.choice(valid_values)

    answer = (percentage * value) // 100

    return {
        "operation": "percent",
        "number_one": percentage,
        "number_two": value,
        "correct_answer": answer,
    }


def generate_questions():
    """Generate five questions in random order."""

    generators = [
        generate_addition,
        generate_subtraction,
        generate_multiplication,
        generate_division,
        generate_percentage,
    ]

    questions = [generator() for generator in generators]

    random.shuffle(questions)

    for order, question in enumerate(questions, start=1):
        question["order"] = order

    return questions
