import { requireAuth, logOut } from './auth.js';
import { getUserProgress } from './progress.js';

const TARGET_LETTERS = [
    { id: 'asl-b', name: 'Letter B', letter: 'B', hint: 'Four fingers up, thumb folded', media: 'https://upload.wikimedia.org/wikipedia/commons/d/d4/Sign_language_B.svg', xp: 10, time: '1 min' },
    { id: 'asl-d', name: 'Letter D', letter: 'D', hint: 'Index finger up', media: 'https://upload.wikimedia.org/wikipedia/commons/e/ec/Sign_language_D.svg', xp: 10, time: '1 min' },
    { id: 'asl-f', name: 'Letter F', letter: 'F', hint: 'Index & thumb make circle', media: 'https://upload.wikimedia.org/wikipedia/commons/8/87/Sign_language_F.svg', xp: 10, time: '1 min' },
    { id: 'asl-i', name: 'Letter I', letter: 'I', hint: 'Pinky finger straight up', media: 'https://upload.wikimedia.org/wikipedia/commons/1/1a/Sign_language_I.svg', xp: 10, time: '1 min' },
    { id: 'asl-l', name: 'Letter L', letter: 'L', hint: 'Thumb and index form an L', media: 'https://upload.wikimedia.org/wikipedia/commons/d/d2/Sign_language_L.svg', xp: 10, time: '1 min' },
    { id: 'asl-o', name: 'Letter O', letter: 'O', hint: 'All fingers touch thumb in O shape', media: 'https://upload.wikimedia.org/wikipedia/commons/e/e0/Sign_language_O.svg', xp: 10, time: '1 min' },
    { id: 'asl-u', name: 'Letter U', letter: 'U', hint: 'Index and middle fingers together', media: 'https://upload.wikimedia.org/wikipedia/commons/8/84/Sign_language_U.svg', xp: 10, time: '1 min' },
    { id: 'asl-v', name: 'Letter V', letter: 'V', hint: 'Index and middle fingers apart', media: 'https://upload.wikimedia.org/wikipedia/commons/c/ca/Sign_language_V.svg', xp: 10, time: '1 min' },
    { id: 'asl-w', name: 'Letter W', letter: 'W', hint: 'Three middle fingers up', media: 'https://upload.wikimedia.org/wikipedia/commons/8/83/Sign_language_W.svg', xp: 10, time: '1 min' },
    { id: 'asl-y', name: 'Letter Y', letter: 'Y', hint: 'Thumb and pinky out', media: 'https://upload.wikimedia.org/wikipedia/commons/1/1d/Sign_language_Y.svg', xp: 10, time: '1 min' }
];

async function initAuth() {
    try {
        const user = await requireAuth();
        const prog = await getUserProgress(user.uid);
        
        // Update sidebar with user data safely
        const avatar = document.getElementById('sb-avatar');
        if(avatar) avatar.textContent = (prog.name || 'U')[0].toUpperCase();
        
        const name = document.getElementById('sb-name');
        if(name) name.textContent = prog.name;
        
        const level = document.getElementById('sb-level');
        if(level) level.textContent = `⚡ ${prog.xp} XP`;

        const logoutBtn = document.getElementById('logout-link');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', async (e) => {
                e.preventDefault(); await logOut();
            });
        }
    } catch (error) {
        console.error("Auth failed on learn page:", error);
    }
}

function renderLessons() {
    const container = document.getElementById('units-container');
    if (!container) return;
    
    container.innerHTML = `<div class="lessons-grid" id="main-grid"></div>`;
    const grid = document.getElementById('main-grid');

    // Draw every letter button dynamically
    TARGET_LETTERS.forEach((lesson, index) => {
        const row = document.createElement('div');
        row.className = 'lesson-row';
        row.innerHTML = `
            <div class="lesson-node current-node" onclick='window.showLessonPopup(${index}, event)'>
                <div class="lesson-btn current">${lesson.letter}</div>
                <div class="lesson-label">${lesson.name}</div>
            </div>
        `;
        grid.appendChild(row);
    });
}

// Map popup logic to the window so HTML clicks can find it
window.showLessonPopup = function(index, event) {
    window.activeLessonIndex = index;
    const lesson = TARGET_LETTERS[index];
    const popup = document.getElementById('lesson-popup');
    
    document.getElementById('popup-media').src = lesson.media;
    document.getElementById('popup-title').textContent = `Sign: ${lesson.name}`;
    document.getElementById('popup-sub').textContent = lesson.hint;
    
    popup.classList.add('show');
    
    // Position the popup nicely
    const px = event.clientX;
    const py = event.clientY;
    requestAnimationFrame(() => {
        let left = px + 20, top = py - 60;
        if (left + popup.offsetWidth > window.innerWidth - 20) left = px - popup.offsetWidth - 20;
        popup.style.left = left + 'px';
        popup.style.top = top + 'px';
    });
}

window.closePopup = function() {
    document.getElementById('lesson-popup').classList.remove('show');
    window.activeLessonIndex = null;
}

window.startLesson = function() {
    if (window.activeLessonIndex === null || window.activeLessonIndex === undefined) return;
    
    // CRITICAL FIX: Save the entire playlist array AND the starting index
    sessionStorage.setItem('vv_lesson_playlist', JSON.stringify(TARGET_LETTERS));
    sessionStorage.setItem('vv_lesson_index', window.activeLessonIndex);
    
    window.location.href = 'practice.html';
}

window.toggleSidebar = function() { document.getElementById('sidebar').classList.toggle('open'); }

// Run render immediately so the screen is never blank!
renderLessons();
// Fetch user details in the background
initAuth();