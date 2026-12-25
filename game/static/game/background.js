(function () {
    const layer = document.getElementById("symbols");
    if (!layer) return;

    const symbols = ["+", "−", "×", "÷", "%", "="];

    // Fewer symbols on phones so it stays smooth.
    const count = window.innerWidth < 600 ? 14 : 30;

    for (let i = 0; i < count; i++) {
        const span = document.createElement("span");

        span.textContent = symbols[Math.floor(Math.random() * symbols.length)];
        span.style.left = Math.random() * 100 + "%";
        span.style.fontSize = 20 + Math.random() * 44 + "px";
        span.style.animationDuration = 14 + Math.random() * 20 + "s";
        span.style.animationDelay = -Math.random() * 34 + "s";

        layer.appendChild(span);
    }
})();