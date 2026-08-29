const API_URL = 'https://pathfinder-ai-backend-rby4.onrender.com';

let state = {
    profile: null,
    roadmap: [],
    stats: {},
    chatHistory: [],
    activeFilter: 'all'
};

let currentModalCourse = null;

document.addEventListener('DOMContentLoaded', () => {
    initApp();
    setupEventListeners();
});

function initApp() {
    const savedProfile = localStorage.getItem('pathfinder_profile');
    const savedRoadmap = localStorage.getItem('pathfinder_roadmap');
    const savedStats = localStorage.getItem('pathfinder_stats');

    if (savedProfile && savedRoadmap) {
        state.profile = JSON.parse(savedProfile);
        state.roadmap = JSON.parse(savedRoadmap);
        state.stats = savedStats ? JSON.parse(savedStats) : {};
        showScreen('dashboard');
        renderDashboard();
    }
}

function setupEventListeners() {
    document.getElementById('onboarding-form').addEventListener('submit', handleOnboardingSubmit);
    document.getElementById('btn-edit-profile').addEventListener('click', () => showScreen('onboarding'));
    document.getElementById('chat-send-btn').addEventListener('click', handleChatSubmit);
    document.getElementById('chat-input').addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            handleChatSubmit();
        }
    });
    document.getElementById('btn-export-json').addEventListener('click', exportRoadmap);
    document.getElementById('modal-close-btn').addEventListener('click', () => {
        document.getElementById('course-modal').classList.remove('active');
    });
    document.getElementById('modal-mark-complete-btn').addEventListener('click', () => {
        if (currentModalCourse) {
            toggleCourseState(currentModalCourse.title);
        }
    });
}

function showScreen(name) {
    document.querySelectorAll('.screen').forEach(el => el.classList.remove('active'));
    document.getElementById(`${name}-screen`).classList.add('active');
}

async function handleOnboardingSubmit(e) {
    e.preventDefault();
    state.profile = {
        goal: document.getElementById('goal-input').value.trim(),
        level: document.getElementById('level-select').value,
        interests: ['Backend Development', 'Machine Learning & AI'],
        completed: state.profile ? (state.profile.completed || []) : []
    };
    showScreen('dashboard');
    await fetchLearningPath();
    renderDashboard();
    seedChatWelcome();
}

async function fetchLearningPath() {
    try {
        const res = await fetch(`${API_URL}/api/profile`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(state.profile)
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error);
            return;
        }
        state.roadmap = data.path;
        state.stats = data.stats;
        persistState();
    } catch (err) {
        console.error('Failed to fetch learning path:', err);
        showToast('Could not reach the backend. Is it running on port 5000?');
    }
}

function persistState() {
    localStorage.setItem('pathfinder_profile', JSON.stringify(state.profile));
    localStorage.setItem('pathfinder_roadmap', JSON.stringify(state.roadmap));
    localStorage.setItem('pathfinder_stats', JSON.stringify(state.stats));
}

function renderDashboard() {
    document.getElementById('profile-name').textContent = 'Student Learner';
    document.getElementById('profile-level-badge').textContent = state.profile.level;
    document.getElementById('profile-goal-text').textContent = state.profile.goal;

    renderRoadmap();
    renderStats();
    renderSkills();
}

function renderRoadmap() {
    const container = document.getElementById('timeline-container');
    container.innerHTML = '';

    state.roadmap.forEach(m => {
        const mEl = document.createElement('div');
        mEl.className = 'milestone-block';
        mEl.innerHTML = `<h3>${m.name}</h3><p>${m.description}</p><div class="courses-list"></div>`;

        const list = mEl.querySelector('.courses-list');
        m.courses.forEach(c => {
            const isDone = (state.profile.completed || []).includes(c.title);
            const cEl = document.createElement('div');
            cEl.className = `course-card${isDone ? ' completed' : ''}`;
            cEl.innerHTML = `
                <div class="course-card-header">
                    <h4>${c.title}</h4>
                    <button class="course-check-btn" data-title="${c.title}" title="Mark as completed">
                        <i class="fa-solid ${isDone ? 'fa-circle-check' : 'fa-circle'}"></i>
                    </button>
                </div>
                <p>${c.description}</p>
                <div class="course-meta">
                    <span class="badge badge-${c.difficulty.toLowerCase()}">${c.difficulty}</span>
                    <span class="badge badge-duration">${c.duration}</span>
                </div>
            `;
            cEl.querySelector('.course-check-btn').addEventListener('click', (ev) => {
                ev.stopPropagation();
                toggleCourseState(c.title);
            });
            cEl.addEventListener('click', () => showModal(c));
            list.appendChild(cEl);
        });
        container.appendChild(mEl);
    });
}

function renderStats() {
    const completedCount = (state.profile.completed || []).length;
    const totalCourses = (state.stats.totalCourses || 0) + completedCount;
    const pct = totalCourses > 0 ? Math.round((completedCount / totalCourses) * 100) : 0;

    document.getElementById('stat-completed-count').textContent = `${completedCount}/${totalCourses}`;
    document.getElementById('stat-total-hours').textContent = `${state.stats.totalHours || 0}h`;
    document.getElementById('overall-progress-pct').textContent = `${pct}%`;

    const circle = document.getElementById('overall-progress-bar');
    const circumference = 251.2;
    const offset = circumference - (pct / 100) * circumference;
    circle.style.strokeDashoffset = offset;
}

function renderSkills() {
    const skillsList = document.getElementById('skills-list');
    skillsList.innerHTML = '';
    const categories = state.stats.categories || {};
    const totalInCats = Object.values(categories).reduce((a, b) => a + b, 0) || 1;

    Object.entries(categories).forEach(([cat, count]) => {
        const pct = Math.round((count / totalInCats) * 100);
        const row = document.createElement('div');
        row.className = 'skill-row';
        row.innerHTML = `
            <div class="skill-row-label"><span>${cat}</span><span>${pct}%</span></div>
            <div class="skill-bar-track"><div class="skill-bar-fill" style="width:${pct}%"></div></div>
        `;
        skillsList.appendChild(row);
    });
}

function toggleCourseState(title) {
    if (!state.profile.completed) state.profile.completed = [];
    const idx = state.profile.completed.indexOf(title);
    if (idx === -1) {
        state.profile.completed.push(title);
        showToast(`Marked "${title}" as completed!`);
    } else {
        state.profile.completed.splice(idx, 1);
        showToast(`Marked "${title}" as not started.`);
    }

    // Update UI immediately (optimistic)
    renderStats();
    renderRoadmapCourseCard(title);

    if (currentModalCourse && currentModalCourse.title === title) {
        document.getElementById('course-modal').classList.remove('active');
    }

    // Persist immediately so a refresh always matches what's on screen
    persistState();

    // Sync path with backend in background, but keep completed courses visible
    syncPathInBackground();
}

function renderRoadmapCourseCard(title) {
    // Re-render full roadmap to keep card completed state, badges, and re-attached listeners in sync
    renderRoadmap();
}

async function syncPathInBackground() {
    try {
        const res = await fetch(`${API_URL}/api/profile`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(state.profile)
        });
        const data = await res.json();
        if (data.error) return;
        state.roadmap = data.path;
        state.stats = data.stats;
        persistState();
        renderDashboard();
    } catch (err) {
        console.error('Background sync failed:', err);
    }
}

function showModal(course) {
    currentModalCourse = course;
    document.getElementById('modal-course-title').textContent = course.title;
    document.getElementById('modal-course-description').textContent = course.description;
    document.getElementById('modal-project-title').textContent = course.project.title;
    document.getElementById('modal-project-description').textContent = course.project.description;

    const reviewsEl = document.getElementById('modal-course-reviews');
    reviewsEl.innerHTML = '';
    (course.reviews || []).slice(0, 3).forEach(r => {
        const p = document.createElement('p');
        p.className = 'review-quote';
        p.textContent = `"${r}"`;
        reviewsEl.appendChild(p);
    });

    const isDone = (state.profile.completed || []).includes(course.title);
    const btn = document.getElementById('modal-mark-complete-btn');
    btn.textContent = isDone ? 'Mark as Not Started' : 'Mark as Completed';

    document.getElementById('course-modal').classList.add('active');
}

function seedChatWelcome() {
    const messagesEl = document.getElementById('chat-messages');
    messagesEl.innerHTML = '';
    appendChatMessage('assistant',
        "Hi! I'm your PathFinder learning assistant. Ask me why a course was recommended, or tell me to add/remove a course from your path.");
}

function appendChatMessage(role, text) {
    const messagesEl = document.getElementById('chat-messages');
    const el = document.createElement('div');
    el.className = `chat-message chat-message-${role}`;
    el.innerHTML = formatChatText(text);
    messagesEl.appendChild(el);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function formatChatText(text) {
    // Minimal markdown-ish formatting for **bold** and *italic* and newlines
    return text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/\n/g, '<br>');
}

async function handleChatSubmit() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();
    if (!message) return;

    appendChatMessage('user', message);
    input.value = '';

    try {
        const res = await fetch(`${API_URL}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message, profile: state.profile })
        });
        const data = await res.json();
        if (data.error) {
            appendChatMessage('assistant', data.error);
            return;
        }
        appendChatMessage('assistant', data.response);

        if (data.path) {
            state.roadmap = data.path;
        }
        if (data.completed) {
            state.profile.completed = data.completed;
        }
        if (data.interests) {
            state.profile.interests = data.interests;
        }
        if (data.path || data.completed || data.interests) {
            persistState();
            // Recompute stats to stay consistent with the new path
            await fetchLearningPath();
            renderDashboard();
        }
    } catch (err) {
        console.error('Chat request failed:', err);
        appendChatMessage('assistant', "Sorry, I couldn't reach the backend. Please make sure it's running.");
    }
}

function exportRoadmap() {
    const exportData = {
        profile: state.profile,
        roadmap: state.roadmap,
        stats: state.stats,
        exportedAt: new Date().toISOString()
    };
    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pathfinder_roadmap.json';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast('Roadmap exported as JSON!');
}

let toastTimeout = null;
function showToast(message) {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.classList.add('active');
    if (toastTimeout) clearTimeout(toastTimeout);
    toastTimeout = setTimeout(() => {
        toast.classList.remove('active');
    }, 2800);
}
