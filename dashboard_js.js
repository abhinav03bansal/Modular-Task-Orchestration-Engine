// dashboard/app.js
// Frontend JavaScript for the Task Orchestration Engine Dashboard

const API_BASE = '/api';
let autoRefresh = null;

// Initialize dashboard on page load
document.addEventListener('DOMContentLoaded', () => {
    loadData();
    loadPlugins();
    startAutoRefresh();
});

function startAutoRefresh() {
    // Auto-refresh every 5 seconds
    autoRefresh = setInterval(loadData, 5000);
}

async function loadData() {
    await Promise.all([loadTasks(), loadExecutions(), loadStats()]);
}

async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        const data = await response.json();
        document.getElementById('statsText').textContent = 
            `📊 ${data.tasks_count} tasks | 🔌 ${data.plugins_count} plugins`;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

async function loadTasks() {
    try {
        const response = await fetch(`${API_BASE}/tasks`);
        const tasks = await response.json();
        displayTasks(tasks);
    } catch (error) {
        console.error('Error loading tasks:', error);
        document.getElementById('tasks-container').innerHTML = 
            '<div class="empty-state">❌ Error loading tasks</div>';
    }
}

async function loadExecutions() {
    try {
        const response = await fetch(`${API_BASE}/executions?limit=50`);
        const executions = await response.json();
        displayExecutions(executions);
    } catch (error) {
        console.error('Error loading executions:', error);
        document.getElementById('logs-container').innerHTML = 
            '<div class="empty-state">❌ Error loading execution logs</div>';
    }
}

async function loadPlugins() {
    try {
        const response = await fetch(`${API_BASE}/plugins`);
        const plugins = await response.json();
        const select = document.getElementById('taskPlugin');
        
        if (plugins.length === 0) {
            select.innerHTML = '<option value="">No plugins available</option>';
            return;
        }
        
        select.innerHTML = plugins.map(p => 
            `<option value="${p.module_name}">${p.name} (${p.class_name})</option>`
        ).join('');
    } catch (error) {
        console.error('Error loading plugins:', error);
        document.getElementById('taskPlugin').innerHTML = 
            '<option value="">Error loading plugins</option>';
    }
}

function displayTasks(tasks) {
    const container = document.getElementById('tasks-container');
    
    if (tasks.length === 0) {
        container.innerHTML = '<div class="empty-state">📋 No tasks yet. Add your first task!</div>';
        return;
    }
    
    container.innerHTML = tasks.map(task => `
        <div class="task-card">
            <div class="task-info">
                <h3>${escapeHtml(task.name)}</h3>
                <p>📦 Plugin: <strong>${task.module_name}</strong></p>
                <p>⏰ Schedule: <strong>${task.schedule}</strong></p>
                <p>🔄 Retries: ${task.retries} (${task.retry_delay}s delay)</p>
                <p>🕐 Last Run: ${task.last_run ? formatTime(task.last_run) : 'Never'}</p>
                <span class="task-status ${task.enabled ? 'status-enabled' : 'status-disabled'}">
                    ${task.enabled ? '✓ Enabled' : '✗ Disabled'}
                </span>
            </div>
            <div class="task-actions">
                <button onclick="toggleTask(${task.id})" title="${task.enabled ? 'Disable' : 'Enable'} task">
                    ${task.enabled ? '⏸️ Disable' : '▶️ Enable'}
                </button>
                <button onclick="viewLogs(${task.id}, '${escapeHtml(task.name)}')" title="View execution logs">
                    📊 View Logs
                </button>
            </div>
        </div>
    `).join('');
}

function displayExecutions(executions) {
    const container = document.getElementById('logs-container');
    
    if (executions.length === 0) {
        container.innerHTML = '<div class="empty-state">📊 No execution logs yet</div>';
        return;
    }
    
    container.innerHTML = executions.slice(0, 20).map(exec => {
        const duration = exec.end_time && exec.start_time ? 
            calculateDuration(exec.start_time, exec.end_time) : 'In progress';
        
        return `
            <div class="log-entry">
                <div class="log-header">
                    <div>
                        <strong>${escapeHtml(exec.task_name || 'Task #' + exec.task_id)}</strong>
                        <br>
                        <small>⏱️ Started: ${formatTime(exec.start_time)}</small>
                        ${exec.end_time ? `<br><small>✅ Ended: ${formatTime(exec.end_time)} (${duration})</small>` : ''}
                    </div>
                    <span class="log-status ${exec.status}">${exec.status}</span>
                </div>
                ${exec.output ? `<div class="log-output">${escapeHtml(exec.output)}</div>` : ''}
                ${exec.error_log ? `<div class="log-output error-log">${escapeHtml(exec.error_log)}</div>` : ''}
            </div>
        `;
    }).join('');
}

async function toggleTask(taskId) {
    try {
        const response = await fetch(`${API_BASE}/tasks/${taskId}/toggle`, {
            method: 'PATCH'
        });
        
        if (response.ok) {
            loadTasks();
        } else {
            const error = await response.json();
            alert('Error: ' + (error.detail || 'Failed to toggle task'));
        }
    } catch (error) {
        console.error('Error toggling task:', error);
        alert('Failed to toggle task');
    }
}

async function viewLogs(taskId, taskName) {
    try {
        const response = await fetch(`${API_BASE}/tasks/${taskId}/logs`);
        const logs = await response.json();
        
        const container = document.getElementById('logs-container');
        container.innerHTML = `
            <button onclick="loadExecutions()" style="margin-bottom: 15px;">← Back to All Logs</button>
            <h3>Logs for: ${escapeHtml(taskName)}</h3>
        ` + (logs.length > 0 ? logs.map(exec => {
            const duration = exec.end_time && exec.start_time ? 
                calculateDuration(exec.start_time, exec.end_time) : 'In progress';
            
            return `
                <div class="log-entry">
                    <div class="log-header">
                        <div>
                            <small>⏱️ Started: ${formatTime(exec.start_time)}</small>
                            ${exec.end_time ? `<br><small>✅ Ended: ${formatTime(exec.end_time)} (${duration})</small>` : ''}
                        </div>
                        <span class="log-status ${exec.status}">${exec.status}</span>
                    </div>
                    ${exec.output ? `<div class="log-output">${escapeHtml(exec.output)}</div>` : ''}
                    ${exec.error_log ? `<div class="log-output error-log">${escapeHtml(exec.error_log)}</div>` : ''}
                </div>
            `;
        }).join('') : '<div class="empty-state">No logs for this task</div>');
    } catch (error) {
        console.error('Error loading task logs:', error);
        alert('Failed to load task logs');
    }
}

function showAddTask() {
    document.getElementById('addTaskModal').style.display = 'block';
}

function closeAddTask() {
    document.getElementById('addTaskModal').style.display = 'none';
    document.getElementById('addTaskForm').reset();
}

document.getElementById('addTaskForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const taskData = {
        name: document.getElementById('taskName').value,
        module_name: document.getElementById('taskPlugin').value,
        schedule: document.getElementById('taskSchedule').value,
        retries: parseInt(document.getElementById('taskRetries').value),
        retry_delay: parseInt(document.getElementById('taskRetryDelay').value),
        enabled: true
    };
    
    try {
        const response = await fetch(`${API_BASE}/tasks`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(taskData)
        });
        
        if (response.ok) {
            closeAddTask();
            loadData();
        } else {
            const error = await response.json();
            alert('Error: ' + (error.detail || 'Failed to create task'));
        }
    } catch (error) {
        console.error('Error creating task:', error);
        alert('Failed to create task');
    }
});

function formatTime(isoString) {
    if (!isoString) return 'N/A';
    const date = new Date(isoString);
    return date.toLocaleString();
}

function calculateDuration(startTime, endTime) {
    const start = new Date(startTime);
    const end = new Date(endTime);
    const diffMs = end - start;
    
    if (diffMs < 1000) return `${diffMs}ms`;
    if (diffMs < 60000) return `${(diffMs / 1000).toFixed(1)}s`;
    return `${(diffMs / 60000).toFixed(1)}m`;
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Close modal when clicking outside
window.onclick = function(event) {
    const modal = document.getElementById('addTaskModal');
    if (event.target === modal) {
        closeAddTask();
    }
}
