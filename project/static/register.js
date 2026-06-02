const regForm = document.getElementById("registerForm");
const regBtn = document.getElementById("registerBtn");
const regMessage = document.getElementById("message");

function showRegMessage(text, type = "error") {
    regMessage.textContent = text;
    regMessage.className = `form-message ${type}`;
}

function resetRegButton() {
    regBtn.disabled = false;
    regBtn.textContent = "Criar conta";
}

regForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const username = document.getElementById("username").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    regMessage.textContent = "";
    regMessage.className = "form-message";

    if (!username || !password) {
        showRegMessage("Preencha username e senha");
        return;
    }

    regBtn.textContent = "Criando...";
    regBtn.disabled = true;

    try {
        const response = await fetch("/api/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, email, password }),
        });
        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Nao foi possivel criar a conta");
        }

        showRegMessage("Conta criada com sucesso", "success");
        setTimeout(() => {
            window.location.href = data.redirect || "/login";
        }, 700);
    } catch (error) {
        showRegMessage(error.message);
        resetRegButton();
    }
});
