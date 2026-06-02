document.addEventListener("DOMContentLoaded", () => {
    const taskState = {
        filter: "all",
        editingId: null,
    };
    const charts = {};

    const $ = (selector) => document.querySelector(selector);

    function escapeHTML(value) {
        return String(value || "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }

    function setText(selector, value) {
        const element = $(selector);
        if (element) {
            element.textContent = value;
        }
    }

    function formatDate(value) {
        if (!value) return "";
        return new Date(`${value}T00:00:00`).toLocaleDateString("pt-BR", {
            day: "2-digit",
            month: "2-digit",
        });
    }

    function showToast(message) {
        const toast = document.createElement("div");
        toast.className = "toast";
        toast.textContent = message;
        document.body.appendChild(toast);
        requestAnimationFrame(() => toast.classList.add("show"));
        setTimeout(() => {
            toast.classList.remove("show");
            setTimeout(() => toast.remove(), 220);
        }, 2400);
    }

    async function api(url, options = {}) {
        const config = {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {}),
            },
        };

        const response = await fetch(url, config);
        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(data.message || data.error || "Erro na requisicao");
        }

        return data;
    }

    function setupTheme() {
        const toggle = $("#theme-toggle");
        if (!toggle) return;

        if (localStorage.getItem("lifesync-theme") === "deep") {
            document.body.classList.add("deep-theme");
            toggle.textContent = "Dusk";
        } else {
            toggle.textContent = "Deep";
        }

        toggle.addEventListener("click", () => {
            document.body.classList.toggle("deep-theme");
            const theme = document.body.classList.contains("deep-theme") ? "deep" : "dusk";
            localStorage.setItem(
                "lifesync-theme",
                theme,
            );
            toggle.textContent = theme === "deep" ? "Dusk" : "Deep";
        });
    }

    function chartColors() {
        return {
            text: "#f7f8ff",
            grid: "rgba(167, 139, 250, 0.16)",
            primary: "#8b5cf6",
            teal: "#2dd4bf",
            orange: "#fb923c",
            muted: "rgba(255, 255, 255, 0.10)",
        };
    }

    function renderChart(canvasId, config) {
        const canvas = document.getElementById(canvasId);
        if (!canvas || typeof Chart === "undefined") return;

        if (charts[canvasId]) {
            charts[canvasId].destroy();
        }

        charts[canvasId] = new Chart(canvas, config);
    }

    async function loadStats() {
        const needsStats = document.querySelector(
            "#dashboardMetrics, .analytics-metrics, #profileForm, #dashboardChart, #weeklyProgressChart",
        );
        if (!needsStats) return null;

        const data = await api("/api/stats");

        setText("#metricPending", data.pending_tasks);
        setText("#metricCompleted", data.completed_tasks);
        setText("#metricHabits", data.active_habits);
        setText("#metricStreak", data.current_streak);

        setText("#analyticsPercent", data.completion_percent);
        setText("#analyticsHabitsWeek", data.habits_completed_week);
        setText("#analyticsTasksWeek", data.tasks_completed_week);
        setText("#analyticsBestStreak", data.best_streak);

        setText("#profileTotalTasks", data.total_tasks);
        setText("#profileCompletedTasks", data.completed_tasks);
        setText("#profileActiveHabits", data.active_habits);
        setText("#profileBestStreak", data.best_streak);

        renderDashboardChart(data);
        renderAnalyticsCharts(data);
    }

    function renderDashboardChart(data) {
        const colors = chartColors();
        renderChart("dashboardChart", {
            type: "bar",
            data: {
                labels: data.weekly.labels,
                datasets: [
                    {
                        label: "Tarefas",
                        data: data.weekly.tasks,
                        backgroundColor: colors.primary,
                        borderRadius: 6,
                    },
                    {
                        label: "Habitos",
                        data: data.weekly.habits,
                        backgroundColor: colors.teal,
                        borderRadius: 6,
                    },
                ],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        labels: { color: colors.text },
                    },
                },
                scales: {
                    x: {
                        ticks: { color: colors.text },
                        grid: { color: colors.grid },
                    },
                    y: {
                        beginAtZero: true,
                        ticks: { color: colors.text, precision: 0 },
                        grid: { color: colors.grid },
                    },
                },
            },
        });
    }

    function renderAnalyticsCharts(data) {
        const colors = chartColors();

        renderChart("weeklyProgressChart", {
            type: "bar",
            data: {
                labels: data.weekly.labels,
                datasets: [
                    {
                        label: "Tarefas concluidas",
                        data: data.weekly.tasks,
                        backgroundColor: colors.primary,
                        borderRadius: 6,
                    },
                    {
                        label: "Habitos concluidos",
                        data: data.weekly.habits,
                        backgroundColor: colors.teal,
                        borderRadius: 6,
                    },
                ],
            },
            options: {
                responsive: true,
                plugins: { legend: { labels: { color: colors.text } } },
                scales: {
                    x: { ticks: { color: colors.text }, grid: { color: colors.grid } },
                    y: { beginAtZero: true, ticks: { color: colors.text, precision: 0 }, grid: { color: colors.grid } },
                },
            },
        });

        renderChart("completionChart", {
            type: "doughnut",
            data: {
                labels: ["Concluidas", "Pendentes"],
                datasets: [
                    {
                        data: [data.completed_tasks, data.pending_tasks],
                        backgroundColor: [colors.teal, colors.muted],
                        borderColor: "transparent",
                    },
                ],
            },
            options: {
                responsive: true,
                cutout: "68%",
                plugins: { legend: { labels: { color: colors.text } } },
            },
        });
    }

    async function loadTasks() {
        const tasksList = $("#tasksList");
        if (!tasksList) return;

        const tasks = await api(`/api/tasks?filter=${taskState.filter}`);
        renderTasks(tasks);
    }

    function renderTasks(tasks) {
        const list = $("#tasksList");
        const empty = $("#tasksEmpty");
        if (!list || !empty) return;

        list.innerHTML = "";
        empty.classList.toggle("hidden", tasks.length > 0);

        tasks.forEach((task) => {
            const priorityClass = `priority-${task.priority}`;
            const due = task.due_date ? `<span class="pill">Limite ${formatDate(task.due_date)}</span>` : "";
            const overdue = task.is_overdue ? `<span class="pill danger">Atrasada</span>` : "";
            const completedClass = task.status === "completed" ? "completed" : "";
            const overdueClass = task.is_overdue ? "overdue" : "";

            const item = document.createElement("article");
            item.className = `list-row ${completedClass} ${overdueClass}`;
            item.dataset.taskId = task.id;
            item.innerHTML = `
                <button class="check-button" type="button" data-action="toggle-task" title="Alternar status">OK</button>
                <div>
                    <span class="task-title">${escapeHTML(task.title)}</span>
                    <div class="meta-line">
                        <span class="priority-pill ${priorityClass}">${escapeHTML(task.priority)}</span>
                        ${due}
                        ${overdue}
                    </div>
                </div>
                <div class="row-actions">
                    <button class="icon-action" type="button" data-action="edit-task" title="Editar tarefa">Edit</button>
                    <button class="icon-action danger" type="button" data-action="delete-task" title="Excluir tarefa">x</button>
                </div>
            `;
            list.appendChild(item);
        });
    }

    function resetTaskForm() {
        const form = $("#taskForm");
        if (!form) return;

        taskState.editingId = null;
        $("#taskId").value = "";
        $("#taskTitle").value = "";
        $("#taskPriority").value = "media";
        $("#taskDueDate").value = "";
        $("#taskSubmit").textContent = "Adicionar tarefa";
        $("#taskCancel").classList.add("hidden");
    }

    function setupTasks() {
        const form = $("#taskForm");
        const list = $("#tasksList");
        if (!form || !list) return;

        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const payload = {
                title: $("#taskTitle").value.trim(),
                priority: $("#taskPriority").value,
                due_date: $("#taskDueDate").value,
            };

            try {
                if (taskState.editingId) {
                    await api(`/api/tasks/${taskState.editingId}`, {
                        method: "PATCH",
                        body: JSON.stringify(payload),
                    });
                    showToast("Tarefa atualizada");
                } else {
                    await api("/api/tasks", {
                        method: "POST",
                        body: JSON.stringify(payload),
                    });
                    showToast("Tarefa criada");
                }

                resetTaskForm();
                await Promise.all([loadTasks(), loadStats()]);
            } catch (error) {
                showToast(error.message);
            }
        });

        $("#taskCancel").addEventListener("click", resetTaskForm);

        document.querySelectorAll("[data-task-filter]").forEach((button) => {
            button.addEventListener("click", async () => {
                taskState.filter = button.dataset.taskFilter;
                document.querySelectorAll("[data-task-filter]").forEach((item) => item.classList.remove("active"));
                button.classList.add("active");
                await loadTasks();
            });
        });

        list.addEventListener("click", async (event) => {
            const button = event.target.closest("[data-action]");
            if (!button) return;

            const row = button.closest("[data-task-id]");
            const taskId = row.dataset.taskId;
            const action = button.dataset.action;

            try {
                if (action === "toggle-task") {
                    await api(`/api/tasks/${taskId}/toggle`, { method: "POST" });
                    showToast("Status atualizado");
                }

                if (action === "delete-task") {
                    await api(`/api/tasks/${taskId}`, { method: "DELETE" });
                    showToast("Tarefa excluida");
                    if (taskState.editingId === taskId) resetTaskForm();
                }

                if (action === "edit-task") {
                    const task = await api(`/api/tasks/${taskId}`);
                    taskState.editingId = task.id;
                    $("#taskId").value = task.id;
                    $("#taskTitle").value = task.title;
                    $("#taskPriority").value = task.priority;
                    $("#taskDueDate").value = task.due_date || "";
                    $("#taskSubmit").textContent = "Salvar tarefa";
                    $("#taskCancel").classList.remove("hidden");
                    $("#taskTitle").focus();
                    return;
                }

                await Promise.all([loadTasks(), loadStats()]);
            } catch (error) {
                showToast(error.message);
            }
        });
    }

    async function loadHabits() {
        const habitsList = $("#habitsList");
        if (!habitsList) return;

        const habits = await api("/api/habits");
        renderHabits(habits);
    }

    function renderHabits(habits) {
        const list = $("#habitsList");
        const empty = $("#habitsEmpty");
        if (!list || !empty) return;

        list.innerHTML = "";
        empty.classList.toggle("hidden", habits.length > 0);

        habits.forEach((habit) => {
            const item = document.createElement("article");
            item.className = `list-row habit-card ${habit.completed_today ? "done-today" : ""}`;
            item.dataset.habitId = habit.id;
            item.innerHTML = `
                <div>
                    <span class="habit-title">${escapeHTML(habit.name)}</span>
                    <div class="habit-stats">
                        <span class="pill">Streak ${habit.current_streak}</span>
                        <span class="pill">Melhor ${habit.best_streak}</span>
                    </div>
                    <div class="habit-week">
                        ${habit.week.map((day) => `
                            <span class="habit-day ${day.completed ? "done" : ""} ${day.is_today ? "today" : ""}" title="${day.date}">
                                ${day.label}
                            </span>
                        `).join("")}
                    </div>
                </div>
                <div class="row-actions">
                    <button class="check-button" type="button" data-action="toggle-habit" title="Marcar hoje">OK</button>
                    <button class="icon-action danger" type="button" data-action="delete-habit" title="Excluir habito">x</button>
                </div>
            `;
            list.appendChild(item);
        });
    }

    function setupHabits() {
        const form = $("#habitForm");
        const list = $("#habitsList");
        if (!form || !list) return;

        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const name = $("#habitName").value.trim();

            try {
                await api("/api/habits", {
                    method: "POST",
                    body: JSON.stringify({ name }),
                });
                $("#habitName").value = "";
                showToast("Habito criado");
                await Promise.all([loadHabits(), loadStats()]);
            } catch (error) {
                showToast(error.message);
            }
        });

        list.addEventListener("click", async (event) => {
            const button = event.target.closest("[data-action]");
            if (!button) return;

            const row = button.closest("[data-habit-id]");
            const habitId = row.dataset.habitId;

            try {
                if (button.dataset.action === "toggle-habit") {
                    await api(`/api/habits/${habitId}/toggle`, { method: "POST" });
                    showToast("Habito atualizado");
                }

                if (button.dataset.action === "delete-habit") {
                    await api(`/api/habits/${habitId}`, { method: "DELETE" });
                    showToast("Habito excluido");
                }

                await Promise.all([loadHabits(), loadStats()]);
            } catch (error) {
                showToast(error.message);
            }
        });
    }

    async function loadProfile() {
        const form = $("#profileForm");
        if (!form) return;

        const data = await api("/api/profile");
        $("#profileUsername").value = data.user.username || "";
        $("#profileEmail").value = data.user.email || "";
        await loadStats();
    }

    function setupProfile() {
        const form = $("#profileForm");
        if (!form) return;

        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const message = $("#profileMessage");
            message.textContent = "";
            message.className = "form-message";

            try {
                await api("/api/profile", {
                    method: "PATCH",
                    body: JSON.stringify({
                        username: $("#profileUsername").value.trim(),
                        email: $("#profileEmail").value.trim(),
                    }),
                });
                message.textContent = "Perfil atualizado com sucesso";
                message.classList.add("success");
            } catch (error) {
                message.textContent = error.message;
                message.classList.add("error");
            }
        });
    }

    async function boot() {
        setupTheme();
        setupTasks();
        setupHabits();
        setupProfile();

        try {
            await Promise.all([loadStats(), loadTasks(), loadHabits(), loadProfile()]);
        } catch (error) {
            if (document.querySelector(".dashboard-grid, .analytics-grid, .profile-grid")) {
                showToast(error.message);
            }
        }
    }

    boot();
});
