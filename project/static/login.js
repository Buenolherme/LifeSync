const form = document.getElementById("loginForm");
const btn = document.getElementById("loginBtn");
const message = document.getElementById("message");

function showMessage(text, type = "error") {
    message.textContent = text;
    message.className = `form-message ${type}`;
}

function resetButton() {
    btn.disabled = false;
    btn.textContent = "Entrar";
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;

    message.textContent = "";
    message.className = "form-message";

    if (!username || !password) {
        showMessage("Preencha todos os campos");
        return;
    }

    btn.textContent = "Verificando...";
    btn.disabled = true;

    try {
        const response = await fetch("/api/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password }),
        });
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Nao foi possivel entrar");
        }

        showMessage("Login realizado com sucesso", "success");
        window.location.href = data.redirect || "/dashboard";
    } catch (error) {
        showMessage(error.message);
        resetButton();
    }
});
