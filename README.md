# Math Game

Math Game is a daily mental-maths competition built with Django and JavaScript. Once per day, every registered player receives a session of five questions, one for each of the five operations: addition, subtraction, multiplication, division and percentages. The numbers are randomly generated and different for every player, each question has a one-minute limit, and a correct answer scores one point. After the fifth question the player is sent to a live leaderboard that ranks everyone for today and across all days. The interface uses a light-blue theme in which the question "rains" in as individual characters, is sucked upwards when answered correctly, and falls away when answered wrongly or when time runs out.

## Distinctiveness and Complexity

**Why this is not Project 2 or Project 4.** Math Game is neither an e-commerce site nor a social network. There are no listings, bids, carts, payments, comments, follows, posts or feeds, and players never interact with each other's content. Users only share a ranking, which is computed by the server from game results and not created by users. The core problem is different in kind from the earlier projects: it is a timed, server-validated competition in which the content (the questions) is generated programmatically and the server, not the browser, is the authority on correctness and time.

**Rule-constrained question generation.** The generator (`game/generator.py`) produces five questions per game, exactly one per operation, in a shuffled order. Every operand and every answer must be a whole number from 0 to 99, with no negatives and no decimals. Each operation enforces this in its own way. Addition chooses the second number so the sum cannot exceed 99. Subtraction always makes the first number larger. Multiplication limits the first factor to 2-9 and then limits the second so the product stays at or below 99. Division is built backwards, by choosing the divisor (2-9) and the answer first and multiplying to get the dividend, so division by zero and remainders are impossible by construction. Percentage questions use friendly percentages (10, 20, 25, 50, 75), and each has a step size that the value must be a multiple of, so the result is always whole, for example 25% of 36. This is more than random number picking: each operation has its own invariants. The test suite generates 1,000 complete sets and re-checks every rule independently, recomputing every answer.

**The server is the authority.** Because each player's questions differ, they are stored in the database when the day's game is created. The correct answer is never sent to the browser, so it cannot be read from the network tab. The server records when each question was first shown (`shown_at`) and measures elapsed time itself, in milliseconds. The browser countdown is only a visual aid. A player who reloads the page keeps the same remaining time, and a player who leaves and returns after the minute has passed finds that question already recorded as a timeout. Submissions are accepted only for the current question, so replaying or resubmitting an answered question returns a "stale" status, and a late submission returns a "timeout" status that the front end treats as a wrong answer. Input is parsed defensively: only strings of one or two ASCII digits representing 0-99 are accepted, and anything else (blank, letters, decimals, negatives, or a 5,000-digit string) is recorded as a wrong answer instead of causing an error.

**Data integrity.** Three related models (`DailyGame`, `Question`, `Answer`) are protected by database constraints as well as application code: one game per user per date, one question per order slot per game, a maximum score of 5, all numbers capped at 99, and a check constraint that makes a division question with a divisor below 1 impossible to store. Game creation runs inside a transaction and a double click cannot create two games, because the unique constraint is caught and the existing game is returned. Answer submission uses a transaction with row locking.

**Ranking.** The daily leaderboard ranks finished games by score and breaks ties by lowest total time in milliseconds, and the all-time board ranks by total points with the same tie-break. The API returns the top 20 plus the requesting player's own row, so a player outside the top 20 still sees their rank. The dashboard refreshes itself every 15 seconds.

**Front end.** The JavaScript is a small state machine: load the question, start a timer from the server's remaining seconds, submit (automatically at zero), animate the result, and then load the next question or redirect to the leaderboard, all without page reloads. It communicates with Django through JSON endpoints using `fetch`, including the CSRF header. The animations split each question into per-character elements, animated with CSS. They are lighter on phones (fewer background symbols) and disabled for visitors who prefer reduced motion. The layout is responsive and built with Bootstrap.

## File descriptions

- `manage.py`: Django's command-line entry point.
- `requirements.txt`: Python packages needed to run the project.
- `.gitignore`: keeps the virtual environment, the local SQLite database and Python cache folders out of version control.
- `config/settings.py`: project settings (the `game` app, login/logout redirects, and the UTC time zone, so the day resets at midnight UTC).
- `config/urls.py`: root URL configuration, which includes `game.urls` and the admin.
- `config/asgi.py`, `config/wsgi.py`: standard deployment entry points.
- `game/__init__.py`, `game/migrations/__init__.py`: empty files that make `game` and its migrations folder Python packages.
- `game/apps.py`: the app configuration that Django generated for the `game` app.
- `game/models.py`: the `DailyGame`, `Question` and `Answer` models, with constraints and a `text` property that builds the displayed question (for example "12 + 7 = ?").
- `game/generator.py`: the question generator described above.
- `game/services.py`: the game logic. It creates or resumes the day's game, serves the current question and records timeouts, validates and scores submissions, and builds the daily and all-time leaderboards.
- `game/views.py`: registration, home, play and dashboard pages, plus the JSON endpoints `/api/question/`, `/api/answer/` and `/api/leaderboard/`. The API views return a JSON 401 for anonymous users.
- `game/urls.py`: URL routes for the app, including login and logout.
- `game/admin.py`: registers the models in Django admin.
- `game/tests.py`: 20 automated tests covering the generator, game creation, answer submission, the API and the leaderboards.
- `game/migrations/0001_initial.py`: the database schema.
- `game/templates/game/base.html`: the shared layout, with the Bootstrap navbar and the floating-symbol background.
- `game/templates/game/home.html`, `play.html`, `dashboard.html`: the home, game and leaderboard pages.
- `game/templates/registration/login.html`, `register.html`: authentication pages.
- `game/static/game/style.css`: theme, animations and Bootstrap overrides.
- `game/static/game/play.js`: the game loop, timer, API calls and question animations.
- `game/static/game/dashboard.js`: loads and renders the leaderboards, with tabs and automatic refresh.
- `game/static/game/background.js`: creates the floating math symbols in the background.

## How to run

1. Install Python 3 and create a virtual environment: `python -m venv venv`, then activate it (`venv\Scripts\activate` on Windows, `source venv/bin/activate` on macOS/Linux).
2. Install the requirements: `python -m pip install -r requirements.txt`.
3. Create the database: `python manage.py migrate` (the `db.sqlite3` file is not part of the repository, so this step builds it from the committed migration).
4. Optionally create an admin account: `python manage.py createsuperuser`.
5. Start the server: `python manage.py runserver`, then open http://127.0.0.1:8000/.
6. Register an account, press **Play Today**, and answer the five questions. Register a second account in a private window to see two players ranked against each other.
7. Run the tests with `python manage.py test` (20 tests).

To replay while testing, delete today's `DailyGame` for your user in `/admin`, since the game allows one session per user per day.

## Additional information

- Bootstrap 5 is loaded from a CDN, so the page layout needs an internet connection. No other front-end packages are required.
- The daily reset happens at midnight UTC for every player, so everybody shares the same "today".
- The server allows one second of grace on the one-minute limit to account for network delay. Time is stored in milliseconds to make leaderboard ties rare.
- On SQLite, `select_for_update()` is ignored because SQLite serialises writes. On a database such as PostgreSQL the same code would take real row locks.
- Players who finish their game see their score and rank on the leaderboard, and unfinished games are excluded from the rankings.