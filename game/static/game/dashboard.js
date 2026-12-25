const boardEl = document.getElementById("board");
const summaryEl = document.getElementById("summary");
const scoreHeadEl = document.getElementById("score-head");
const tabDaily = document.getElementById("tab-daily");
const tabAlltime = document.getElementById("tab-alltime");

let data = null;
let view = "daily";

function formatTime(ms) {
    return (ms / 1000).toFixed(1) + "s";
}

function makeRow(row) {
    const tr = document.createElement("tr");

    if (row.is_me) tr.className = "me";

    [row.rank, row.username, row.score, formatTime(row.time)].forEach(value => {
        const td = document.createElement("td");
        td.textContent = value;   // textContent keeps usernames safe from HTML injection
        tr.appendChild(td);
    });

    return tr;
}

function render() {
    if (!data) return;

    const board = data[view];

    boardEl.innerHTML = "";
    scoreHeadEl.textContent = view === "daily" ? "Score" : "Points";

    if (board.top.length === 0) {
        const tr = document.createElement("tr");
        tr.className = "gap";
        const td = document.createElement("td");
        td.colSpan = 4;
        td.textContent = "No finished games yet.";
        tr.appendChild(td);
        boardEl.appendChild(tr);
    }

    board.top.forEach(row => boardEl.appendChild(makeRow(row)));

    // Show my row if I'm outside the top list.
    if (board.me && board.me.rank > board.top.length) {
        const gap = document.createElement("tr");
        gap.className = "gap";
        const td = document.createElement("td");
        td.colSpan = 4;
        td.textContent = "...";
        gap.appendChild(td);
        boardEl.appendChild(gap);

        boardEl.appendChild(makeRow(board.me));
    }

    const daily = data.daily;

    if (daily.me) {
        summaryEl.textContent =
            "Today: rank " + daily.me.rank + " of " + daily.total_players +
            " with " + daily.me.score + "/5";
    } else {
        summaryEl.textContent = "You haven't finished today's game yet.";
    }
}

function setView(name) {
    view = name;
    tabDaily.classList.toggle("active", name === "daily");
    tabAlltime.classList.toggle("active", name === "alltime");
    render();
}

async function load() {
    try {
        const response = await fetch("/api/leaderboard/");

        if (response.status === 401) {
            window.location.href = "/login/";
            return;
        }

        data = await response.json();
        render();

    } catch (error) {
        summaryEl.textContent = "Could not load the leaderboard.";
    }
}

tabDaily.addEventListener("click", () => setView("daily"));
tabAlltime.addEventListener("click", () => setView("alltime"));

load();
setInterval(load, 15000);   // refresh every 15 seconds