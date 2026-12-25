const API_QUESTION = "/api/question/";
const API_ANSWER = "/api/answer/";

const questionEl = document.getElementById("question");
const answerEl = document.getElementById("answer");
const timerEl = document.getElementById("timer");
const scoreEl = document.getElementById("score");
const orderEl = document.getElementById("order");
const feedbackEl = document.getElementById("feedback");

const EXIT_MS = 1000;   // how long the exit animation is allowed to run

let currentQuestionId = null;
let deadline = 0;
let timerId = null;
let busy = false;

function getCookie(name) {
    const match = document.cookie
        .split("; ")
        .find(row => row.startsWith(name + "="));
    return match ? decodeURIComponent(match.split("=")[1]) : null;
}

function goToDashboard(url) {
    window.location.href = url || "/dashboard/";
}

/* ---------- symbol animations ---------- */

function buildChars(text, className) {
    questionEl.innerHTML = "";
    questionEl.classList.remove("shake");

    [...text].forEach((char, index) => {
        const span = document.createElement("span");
        span.className = "ch " + className;
        span.textContent = char === " " ? "\u00A0" : char;
        span.style.setProperty("--d", index * 60 + "ms");
        span.style.setProperty("--r", (Math.random() * 120 - 60) + "deg");
        span.style.setProperty("--vx", (Math.random() * 160 - 80) + "px");
        questionEl.appendChild(span);
    });
}

function rainIn(text) {
    buildChars(text, "rain-in");
}

// kind is "vacuum" (correct) or "fall" (wrong / timeout).
function exitQuestion(kind) {
    questionEl.querySelectorAll(".ch").forEach((span, index) => {
        span.classList.remove("rain-in");
        span.style.setProperty("--d", index * 40 + "ms");
        span.classList.add(kind);
    });

    if (kind === "fall") {
        questionEl.classList.add("shake");
    }
}

/* ---------- timer ---------- */

function stopTimer() {
    clearInterval(timerId);
    timerId = null;
}

function startTimer(secondsLeft) {
    stopTimer();
    deadline = Date.now() + secondsLeft * 1000;

    const tick = () => {
        const left = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
        timerEl.textContent = left;

        if (left <= 0) {
            stopTimer();
            submitAnswer();   // auto-submit whatever is typed
        }
    };

    tick();
    timerId = setInterval(tick, 250);
}

/* ---------- game flow ---------- */

async function loadQuestion() {
    busy = true;
    feedbackEl.textContent = "";
    feedbackEl.className = "";

    try {
        const response = await fetch(API_QUESTION);

        if (response.status === 401) {
            window.location.href = "/login/";
            return;
        }

        const data = await response.json();

        if (data.status === "finished") {
            goToDashboard(data.dashboard_url);
            return;
        }

        currentQuestionId = data.question_id;
        rainIn(data.text);
        orderEl.textContent = data.order;
        answerEl.value = "";
        answerEl.disabled = false;
        answerEl.focus();

        startTimer(data.seconds_left);
        busy = false;

    } catch (error) {
        feedbackEl.textContent = "Connection problem. Retrying...";
        setTimeout(loadQuestion, 2000);
    }
}

async function submitAnswer() {
    if (busy || currentQuestionId === null) return;

    busy = true;
    stopTimer();
    answerEl.disabled = true;

    try {
        const response = await fetch(API_ANSWER, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": getCookie("csrftoken"),
            },
            body: JSON.stringify({
                question_id: currentQuestionId,
                value: answerEl.value,
            }),
        });

        if (response.status === 401) {
            window.location.href = "/login/";
            return;
        }

        const result = await response.json();

        if (result.score !== undefined) {
            scoreEl.textContent = result.score;
        }

        feedbackEl.className = "";

        if (result.status === "correct") {
            feedbackEl.textContent = "Correct!";
            feedbackEl.classList.add("good");
            exitQuestion("vacuum");
        } else if (result.status === "wrong") {
            feedbackEl.textContent = "Wrong";
            feedbackEl.classList.add("bad");
            exitQuestion("fall");
        } else if (result.status === "timeout") {
            feedbackEl.textContent = "Time's up";
            feedbackEl.classList.add("bad");
            exitQuestion("fall");
        }

        // Stale or any other state: just fetch the real current question.

        if (result.finished) {
            setTimeout(
                () => goToDashboard(result.dashboard_url),
                EXIT_MS + 400
            );
            return;
        }

        setTimeout(loadQuestion, EXIT_MS);

    } catch (error) {
        feedbackEl.textContent = "Connection problem. Retrying...";
        busy = false;
        answerEl.disabled = false;
        startTimer(Math.max(1, Math.ceil((deadline - Date.now()) / 1000)));
    }
}

answerEl.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        event.preventDefault();
        submitAnswer();
    }
});

// Only allow digits while typing.
answerEl.addEventListener("input", () => {
    answerEl.value = answerEl.value.replace(/\D/g, "");
});

loadQuestion();