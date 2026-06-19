// Application State
let appState = {
    currentStep: 1,
    config: {},
    weeks: [], // Parsed and improved week data
    activeWeekIndex: 0
};

// DOM Elements
const loader = document.getElementById('loader');
const loaderText = document.getElementById('loader-text');
const notification = document.getElementById('notification');
const notificationMessage = document.getElementById('notification-message');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadConfig();
    setupEventListeners();
});

// Event Listeners Setup
function setupEventListeners() {
    // Config Form Submit
    document.getElementById('config-form').addEventListener('submit', (e) => {
        e.preventDefault();
        saveConfig();
    });

    // Parse History Button
    document.getElementById('btn-parse').addEventListener('click', parseHistory);

    // Generate Reports Button
    document.getElementById('btn-generate').addEventListener('click', generateReports);

    // Restart Button
    document.getElementById('btn-restart').addEventListener('click', restartWizard);
}

// Show/Hide Loading Overlay
function showLoader(text = "Loading...") {
    loaderText.innerText = text;
    loader.classList.remove('hidden');
}

function hideLoader() {
    loader.classList.add('hidden');
}

// Notifications
function showNotification(message, type = "info") {
    notificationMessage.innerText = message;
    notification.classList.remove('hidden');
    // Auto-scroll to top to show notification
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function closeNotification() {
    notification.classList.add('hidden');
}

// Load Student/Faculty Config
async function loadConfig() {
    showLoader("Loading configuration...");
    try {
        const response = await fetch('/api/config');
        if (response.ok) {
            const data = await response.json();
            appState.config = data;
            
            // Populate form fields
            for (const key in data) {
                const el = document.getElementById(key);
                if (el) el.value = data[key];
            }
        }
    } catch (err) {
        showNotification("Failed to load configuration details: " + err.message, "danger");
    } finally {
        hideLoader();
    }
}

// Save Student/Faculty Config
async function saveConfig() {
    showLoader("Saving profile...");
    
    // Gather values
    const keys = [
        'student_name', 'branch', 'section', 'uid', 'year', 'term',
        'faculty_name', 'designation', 'department', 'start_date', 'gemini_api_key', 'template_file'
    ];
    const newConfig = {};
    keys.forEach(k => {
        const el = document.getElementById(k);
        if (el) newConfig[k] = el.value;
    });

    try {
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(newConfig)
        });

        if (response.ok) {
            appState.config = newConfig;
            goToStep(2);
        } else {
            const err = await response.json();
            showNotification("Failed to save credentials: " + err.detail, "danger");
        }
    } catch (err) {
        showNotification("Error saving profile: " + err.message, "danger");
    } finally {
        hideLoader();
    }
}

// Parse Raw History Input
async function parseHistory() {
    const rawText = document.getElementById('history-text').value.strip ? 
                    document.getElementById('history-text').value.strip() : 
                    document.getElementById('history-text').value;

    if (!rawText || rawText.trim() === "") {
        showNotification("Please paste some internship history content first.", "warning");
        return;
    }

    showLoader("Parsing weekly history & improving contents using AI/Rules engine...");

    try {
        const response = await fetch('/api/parse', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ history_text: rawText })
        });

        if (response.ok) {
            const data = await response.json();
            appState.weeks = data.weeks;
            
            if (appState.weeks.length === 0) {
                showNotification("No weekly data was detected. Ensure you mention 'Week 1', 'Week 2' etc.", "warning");
                return;
            }

            appState.activeWeekIndex = 0;
            renderWeekTabs();
            renderActiveWeekDetails();
            goToStep(3);
        } else {
            const err = await response.json();
            showNotification("Parsing failed: " + err.detail, "danger");
        }
    } catch (err) {
        showNotification("Error parsing: " + err.message, "danger");
    } finally {
        hideLoader();
    }
}

// Render Week Selection Tabs (Step 3)
function renderWeekTabs() {
    const container = document.getElementById('week-tabs-list');
    container.innerHTML = '';

    appState.weeks.forEach((w, idx) => {
        const tab = document.createElement('div');
        tab.className = `week-tab ${idx === appState.activeWeekIndex ? 'active' : ''}`;
        tab.innerText = `Week ${w.week_num}`;
        tab.addEventListener('click', () => {
            saveCurrentWeekData(); // Save changes of active week before switching
            appState.activeWeekIndex = idx;
            renderWeekTabs();
            renderActiveWeekDetails();
        });
        container.appendChild(tab);
    });
}

// Render Selected Week's Form (Step 3)
function renderActiveWeekDetails() {
    const container = document.getElementById('review-box-content');
    const week = appState.weeks[appState.activeWeekIndex];
    if (!week) return;

    let html = `
        <div class="review-week-header">
            <h3>Editing Details for Week ${week.week_num}</h3>
            <button type="button" class="btn btn-secondary btn-icon-add" onclick="addTaskRow()"><i class="fa-solid fa-plus"></i> Add Task Row</button>
        </div>
        <div class="review-table-container">
            <table class="review-table">
                <thead>
                    <tr>
                        <th style="width: 12%;">Date (auto)</th>
                        <th style="width: 40%;">Task Description</th>
                        <th style="width: 18%;">Tools/Technologies</th>
                        <th style="width: 25%;">Outcome/Remarks</th>
                        <th style="width: 5%;">Action</th>
                    </tr>
                </thead>
                <tbody id="tasks-table-body">
    `;

    week.improved_tasks.forEach((t, rowIdx) => {
        html += `
            <tr data-row-index="${rowIdx}">
                <td><span class="text-muted">Distributed</span></td>
                <td><textarea class="edit-task-desc" required>${t.task}</textarea></td>
                <td><input type="text" class="edit-tools" value="${t.tools}" required></td>
                <td><textarea class="edit-outcome" required>${t.outcome}</textarea></td>
                <td>
                    <button type="button" class="btn-icon btn-icon-danger" onclick="deleteTaskRow(${rowIdx})"><i class="fa-solid fa-trash-can"></i></button>
                </td>
            </tr>
        `;
    });

    html += `
                </tbody>
            </table>
        </div>
    `;

    container.innerHTML = html;
}

// Save table details back to state
function saveCurrentWeekData() {
    const week = appState.weeks[appState.activeWeekIndex];
    if (!week) return;

    const rows = document.querySelectorAll('#tasks-table-body tr');
    const updatedTasks = [];

    rows.forEach(row => {
        const desc = row.querySelector('.edit-task-desc').value;
        const tools = row.querySelector('.edit-tools').value;
        const outcome = row.querySelector('.edit-outcome').value;

        updatedTasks.push({
            task: desc,
            tools: tools,
            outcome: outcome
        });
    });

    week.improved_tasks = updatedTasks;
}

// Add row to active week tasks
window.addTaskRow = function() {
    saveCurrentWeekData();
    const week = appState.weeks[appState.activeWeekIndex];
    week.improved_tasks.push({
        task: "New Task Description",
        tools: "Python",
        outcome: "Acquired results."
    });
    renderActiveWeekDetails();
};

// Delete row from active week tasks
window.deleteTaskRow = function(rowIdx) {
    saveCurrentWeekData();
    const week = appState.weeks[appState.activeWeekIndex];
    week.improved_tasks.splice(rowIdx, 1);
    renderActiveWeekDetails();
};

// Submit and Generate documents (Step 3 -> 4)
async function generateReports() {
    saveCurrentWeekData(); // Save the final edited tab details

    showLoader("Generating weekly report documents, applying auto-alignment fixes, and running quality checks...");

    const payload = {
        config: appState.config,
        weeks: appState.weeks
    };

    try {
        const response = await fetch('/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (response.ok) {
            const data = await response.json();
            
            // Set download button URL
            document.getElementById('download-zip-btn').href = data.zip_url;
            
            // Render Quality Check reports
            renderQCOutput(data.qc_reports);
            
            goToStep(4);
        } else {
            const err = await response.json();
            showNotification("Generation failed: " + err.detail, "danger");
        }
    } catch (err) {
        showNotification("Generation error: " + err.message, "danger");
    } finally {
        hideLoader();
    }
}

// Render Validation QC Reports
function renderQCOutput(qcReports) {
    const container = document.getElementById('qc-reports-container');
    container.innerHTML = '';

    for (const filename in qcReports) {
        const report = qcReports[filename];
        const card = document.createElement('div');
        card.className = 'qc-report-card';

        let badgeClass = report.passed ? 'qc-badge-overall-pass' : 'qc-badge-overall-warn';
        let statusText = report.passed ? '<i class="fa-solid fa-square-check"></i> Passed All' : '<i class="fa-solid fa-triangle-exclamation"></i> Issues Found';

        let html = `
            <div class="qc-report-header">
                <span>${filename}</span>
                <span class="${badgeClass}">${statusText}</span>
            </div>
            <div class="qc-item-list">
        `;

        report.checks.forEach(check => {
            html += `
                <div class="qc-item">
                    <span class="qc-check-name">${check.check}</span>
                    <div style="display: flex; align-items: center; gap: 0.75rem;">
                        <span class="text-muted" style="font-size: 0.8rem;">${check.message}</span>
                        <span class="qc-status-badge status-${check.status}">${check.status}</span>
                    </div>
                </div>
            `;
        });

        html += `</div>`;
        card.innerHTML = html;
        container.appendChild(card);
    }
}

// Stepper Navigation Helpers
function goToStep(stepNum) {
    // Hide active panel
    document.querySelector(`.panel.active`).classList.remove('active');
    
    // Show new panel
    document.getElementById(`panel-${stepNum}`).classList.add('active');

    // Update stepper styling
    appState.currentStep = stepNum;
    for (let i = 1; i <= 4; i++) {
        const node = document.getElementById(`step-node-${i}`);
        const line = document.getElementById(`step-line-${i - 1}`);
        
        if (i <= stepNum) {
            node.classList.add('active');
            if (line) line.classList.add('active');
        } else {
            node.classList.remove('active');
            if (line) line.classList.remove('active');
        }
    }
}

window.prevStep = function(prevNum) {
    goToStep(prevNum);
};

// Restart session
function restartWizard() {
    document.getElementById('history-text').value = '';
    goToStep(1);
}
