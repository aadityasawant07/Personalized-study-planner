document.addEventListener('DOMContentLoaded', () => {
    // Determine which page we are on
    if (document.getElementById('subjects-list')) {
        loadSubjects();
        document.getElementById('add-subject-form').onsubmit = addSubject;
    }
    
    if (document.getElementById('schedule-container')) {
        loadSchedule();
        initExamCountdowns();
        checkNotifications();
    }
});

function initExamCountdowns() {
    document.querySelectorAll('.countdown').forEach(el => {
        const examDate = new Date(el.dataset.date);
        const today = new Date();
        
        // Reset time to midnight to compare just the dates (local time)
        examDate.setHours(0,0,0,0);
        today.setHours(0,0,0,0);
        
        const diffTime = examDate - today;
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24)); 
        
        el.innerText = diffDays >= 0 ? diffDays : "Passed";
        if(diffDays <= 3 && diffDays >= 0) {
             el.style.color = "#ef4444";
        } else if (diffDays < 0) {
             el.style.color = "#94a3b8";
             el.style.fontSize = "1rem";
        }
    });
}

function requestNotificationPermission() {
    if (!("Notification" in window)) {
        alert("This browser does not support desktop notifications");
        return;
    }
    Notification.requestPermission().then(permission => {
        if(permission === 'granted') new Notification("EduTech Alert", { body: "Notifications Enabled!" });
    });
}

function checkNotifications() {
    // Determine if we need to alert. For now, let's just alert if there are tasks for today
    // Real implementation would check specifically against time.
    // Let's check every minute.
    setInterval(() => {
        const hour = new Date().getHours();
        // Mock logic: Alert if it's 9am, 2pm, etc.
        // Or simply nudge user if they have incomplete tasks.
    }, 60000);
}

async function addSubject(e) {
    e.preventDefault();
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData.entries());

    const res = await fetch('/api/subjects', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });

    if (res.ok) {
        e.target.reset();
        loadSubjects();
    }
}

async function loadSubjects() {
    const res = await fetch('/api/subjects');
    const subjects = await res.json();
    
    const container = document.getElementById('subjects-list');
    
    // Add Clear Button if header doesn't exist or just prepend/append it?
    // Let's rewrite the whole container content including a header.
    let html = `
        <div style="display:flex; justify-content:space-between; align-items:center;">
             <p>Existing Subjects: ${subjects.length}</p>
             ${subjects.length > 0 ? `<button onclick="clearSubjects()" class="btn" style="background: #ef4444; color: white; padding: 0.5rem;">Clear All</button>` : ''}
        </div>
    `;

    html += subjects.map(s => `
        <div class="subject-card" style="border-left-color: ${s.color}">
            <div>
                <strong>${s.name}</strong><br>
                <small>Diff: ${s.difficulty} | Hours: ${s.total_hours_needed}</small>
            </div>
            <button onclick="deleteSubject(${s.id})" class="btn" style="background:transparent; color:#ef4444; border:1px solid #ef4444; padding: 0.25rem 0.5rem;">✕</button>
        </div>
    `).join('');
    container.innerHTML = html;
}

async function deleteSubject(id) {
    if(!confirm("Delete this subject?")) return;
    await fetch(`/api/subjects/${id}`, { method: 'DELETE' });
    loadSubjects();
}

async function clearSubjects() {
    if(!confirm("Are you sure? This will delete ALL subjects and tasks!")) return;
    await fetch('/api/subjects/clear', { method: 'DELETE' });
    loadSubjects();
}

async function generatePlan() {
    const hours = document.getElementById('daily-hours').value;
    const res = await fetch('/api/generate-plan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ daily_hours: hours })
    });
    
    if (res.ok) {
        alert('Plan generated! Redirecting to dashboard...');
        window.location.href = '/';
    }
}

async function clearSchedule() {
    if(!confirm("Are you sure you want to clear the entire schedule? (Subjects will remain)")) return;
    await fetch('/api/tasks/all', { method: 'DELETE' });
    loadSchedule();
}

async function loadSchedule() {
    const res = await fetch('/api/tasks');
    const tasks = await res.json();
    
    const container = document.getElementById('schedule-container');
    
    if (tasks.length === 0) {
        container.innerHTML = '<p>No schedule found. Go to Setup to generate one!</p>';
        container.style.gridTemplateColumns = "1fr"; 
        return;
    } else {
        // Use auto-fill with smaller min-width (250px) to fit more columns like "History"
        container.style.gridTemplateColumns = "repeat(auto-fill, minmax(250px, 1fr))"; 
    }
    
    // Group by Subject Name
    const grouped = {};
    tasks.forEach(t => {
        if (!grouped[t.subject_name]) {
             grouped[t.subject_name] = { 
                 color: t.subject_color, 
                 difficulty: t.subject_difficulty, // Capture difficulty
                 tasks: [] 
             };
        }
        grouped[t.subject_name].tasks.push(t);
    });

    // Sort by Difficulty Descending (10 -> 1)
    const sortedGroups = Object.entries(grouped).sort(([, a], [, b]) => b.difficulty - a.difficulty);

    container.innerHTML = sortedGroups.map(([subName, data]) => `
        <div class="glass-container" style="background: rgba(0,0,0,0.2); border-left: 5px solid ${data.color};">
            <h4 style="margin-top:0; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 0.5rem; display:flex; justify-content:space-between;">
                <span>${subName} <small style="opacity:0.5; font-size:0.7em;">(Diff: ${data.difficulty})</small></span>
                <span style="font-size:0.8rem; font-weight:normal; opacity:0.7;">${data.tasks.length} sessions</span>
            </h4>
            
            <div style="max-height: 300px; overflow-y: auto; padding-right: 5px;">
                ${data.tasks.sort((a,b) => new Date(a.scheduled_date) - new Date(b.scheduled_date)).map(t => `
                    <div class="task-item ${t.is_completed ? 'completed' : ''}" 
                         style="background: transparent; border: 1px solid rgba(255,255,255,0.1); margin-bottom: 0.5rem; padding: 0.5rem;">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-size: 0.8rem; color: #94a3b8;">${new Date(t.scheduled_date).toDateString().slice(0, 10)}</span>
                            <span style="font-size: 0.8rem; opacity: 0.7;">${t.duration_minutes}m</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 0.25rem;">
                            <span onclick="toggleTask(${t.id})" style="cursor:pointer; font-weight: 500;">${t.title}</span>
                             <div style="display: flex; gap: 4px;">
                                <button onclick="startFocus('${t.title}', ${t.duration_minutes})" style="background:none; border:none; color: #10b981; cursor:pointer; font-size:1rem;" title="Start Focus">▶️</button>
                                <button onclick="editTask(${t.id}, '${t.title}', ${t.duration_minutes})" style="background:none; border:none; color: #fff; cursor:pointer;" title="Edit">✎</button>
                                <button onclick="deleteTask(${t.id})" style="background:none; border:none; color: #ff6b6b; cursor:pointer;" title="Delete">✕</button>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `).join('');
    
    // Update stats
    const completed = tasks.filter(t => t.is_completed).length;
    document.getElementById('streak-count').innerText = completed;

    // Calculate Today's Hours
    const todayStr = new Date().toISOString().split('T')[0];
    const todayMins = tasks
        .filter(t => t.scheduled_date === todayStr)
        .reduce((sum, t) => sum + t.duration_minutes, 0);
    
    document.getElementById('today-hours').innerText = (todayMins / 60).toFixed(1);
}

async function toggleTask(id) {
    await fetch(`/api/tasks/${id}/toggle`, { method: 'POST' });
    loadSchedule();
}

async function deleteTask(id) {
    if(!confirm("Remove this task?")) return;
    await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
    loadSchedule();
}

async function editTask(id, oldTitle, oldDur) {
    const newTitle = prompt("New Task Title:", oldTitle);
    if(newTitle === null) return;
    const newDur = prompt("Duration (minutes):", oldDur);
    if(newDur === null) return;
    
    await fetch(`/api/tasks/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: newTitle, duration: newDur })
    });
    loadSchedule();
}

// --- Focus Timer Logic ---
let timerInterval;
let timeLeft = 0;
let isPaused = false;

function startFocus(title, duration) {
    document.getElementById('focus-modal').style.display = 'flex';
    document.getElementById('focus-title').innerText = title;
    
    timeLeft = duration * 60; // seconds
    updateTimerDisplay();
    
    isPaused = false;
    document.getElementById('pause-btn').innerText = "Pause";
    document.getElementById('pause-btn').onclick = togglePause;
    
    if(timerInterval) clearInterval(timerInterval);
    timerInterval = setInterval(() => {
        if(!isPaused) {
            timeLeft--;
            updateTimerDisplay();
            if(timeLeft <= 0) {
                clearInterval(timerInterval);
                new Notification("Session Complete", { body: "Great job! Take a break." });
                alert("Session Complete!");
                stopFocus();
            }
        }
    }, 1000);
}

function stopFocus() {
    clearInterval(timerInterval);
    document.getElementById('focus-modal').style.display = 'none';
}

function togglePause() {
    isPaused = !isPaused;
    document.getElementById('pause-btn').innerText = isPaused ? "Resume" : "Pause";
}

function updateTimerDisplay() {
    const m = Math.floor(timeLeft / 60);
    const s = timeLeft % 60;
    document.getElementById('timer-display').innerText = 
        `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}
