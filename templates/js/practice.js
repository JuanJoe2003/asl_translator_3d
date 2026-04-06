import { requireAuth } from './auth.js';
import { completeLesson } from './progress.js';

let userAuth = null;
let signs = [], currentIndex = 0;
let scoreCorrect = 0, scoreWrong = 0, scoreXP = 0, hearts = 3;
let cameraActive = false, captureInProgress = false;

let handsModel = null;
let camera = null;
let currentPrediction = "?";

async function init() {
    try { userAuth = await requireAuth(); } 
    catch(e) { console.error(e); }

    // Grab the full playlist from the Learn page
    const playlistStr = sessionStorage.getItem('vv_lesson_playlist');
    const indexStr = sessionStorage.getItem('vv_lesson_index');
    
    if (playlistStr) {
        signs = JSON.parse(playlistStr);
        currentIndex = parseInt(indexStr) || 0;
    } else {
        // Fallback safety net
        signs = [
            { id: 'asl-b', name: 'Letter B', letter: 'B', hint: 'Four fingers up, thumb folded' },
            { id: 'asl-d', name: 'Letter D', letter: 'D', hint: 'Index finger up' }
        ];
        currentIndex = 0;
    }
    
    updateProgressBar();
    loadSign(currentIndex);

    // Initialize MediaPipe AI
    handsModel = new Hands({
        locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`
    });
    
    handsModel.setOptions({
        maxNumHands: 1, modelComplexity: 1, minDetectionConfidence: 0.5, minTrackingConfidence: 0.5
    });
    
    handsModel.onResults(onMediaPipeResults);
}

// 🧠 MATH ENGINE
function detectLetterGeometry(landmarks) {
    const get2DDist = (p1, p2) => Math.hypot(landmarks[p1].x - landmarks[p2].x, landmarks[p1].y - landmarks[p2].y);
    const palmSize = get2DDist(0, 9);
    if (palmSize === 0) return "Waiting...";

    const indexUp = landmarks[8].y < landmarks[6].y;
    const middleUp = landmarks[12].y < landmarks[10].y;
    const ringUp = landmarks[16].y < landmarks[14].y;
    const pinkyUp = landmarks[20].y < landmarks[18].y;
    
    const f = [indexUp, middleUp, ringUp, pinkyUp];
    const is = (arr) => f[0]===arr[0] && f[1]===arr[1] && f[2]===arr[2] && f[3]===arr[3];
    const thumbOut = get2DDist(4, 17) > (palmSize * 0.8);

    if (is([true, true, true, true])) return "B";
    if (is([true, true, true, false])) return "W";
    if (is([false, true, true, true]) && get2DDist(4,8)/palmSize < 0.4) return "F"; 
    if (is([true, true, false, false])) return (get2DDist(8, 12) / palmSize) > 0.3 ? "V" : "U";
    if (is([true, false, false, false])) return thumbOut ? "L" : "D";
    if (is([false, false, false, true])) return thumbOut ? "Y" : "I";
    
    if (is([false, false, false, false])) {
        if (landmarks[8].y < landmarks[5].y + (palmSize * 0.2)) {
            return (get2DDist(4, 8) / palmSize < 0.4) ? "O" : "C"; 
        } else {
            const distThumbToPinky = get2DDist(4, 17) / palmSize;
            if (distThumbToPinky < 0.5) return "M";
            else if (get2DDist(8, 0) / palmSize < 0.4) return "E";
            else if (get2DDist(4, 5) / palmSize < 0.4) return "A";
            else return "S";
        }
    }
    return "?";
}

// 🟢🔴 UI FEEDBACK
function onMediaPipeResults(results) {
    if (!cameraActive) return;
    
    const target = signs[currentIndex].letter || signs[currentIndex].name;
    const labelEl = document.getElementById('detection-label');
    const webcamBox = document.getElementById('webcam-container');

    if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
        const landmarks = results.multiHandLandmarks[0];
        currentPrediction = detectLetterGeometry(landmarks);
        
        if (currentPrediction === "Waiting...") {
            labelEl.innerHTML = `<span style="color: var(--muted);">Analyzing...</span>`;
            webcamBox.style.borderColor = 'var(--border)';
        } else if (currentPrediction === target) {
            labelEl.innerHTML = `<span style="color: var(--correct); font-weight: bold;">✅ Perfect! You are signing ${target}!</span>`;
            webcamBox.style.borderColor = 'var(--correct)';
        } else {
            labelEl.innerHTML = `<span style="color: var(--wrong); font-weight: bold;">❌ AI sees: ${currentPrediction} (Keep adjusting)</span>`;
            webcamBox.style.borderColor = 'var(--wrong)';
        }
        
        document.getElementById('confidence-fill').style.width = '100%';
        document.getElementById('detection-pct').textContent = '100%';
    } else {
        currentPrediction = "?";
        labelEl.innerHTML = `<span style="color: var(--muted);">No hand detected in frame</span>`;
        document.getElementById('confidence-fill').style.width = '0%';
        document.getElementById('detection-pct').textContent = '0%';
        webcamBox.style.borderColor = 'var(--border)';
    }
}

window.startCamera = async function() {
    const videoElement = document.getElementById('webcam-video');
    document.getElementById('cam-overlay').classList.add('hidden');
    document.getElementById('capture-btn').disabled = false;
    
    cameraActive = true;
    camera = new Camera(videoElement, {
        onFrame: async () => { if (cameraActive) await handsModel.send({ image: videoElement }); },
        width: 640, height: 480
    });
    camera.start();
}

window.captureSign = async function() {
    if (!cameraActive || captureInProgress) return;
    captureInProgress = true;
    
    const target = signs[currentIndex].letter || signs[currentIndex].name;
    const isCorrect = (currentPrediction === target);

    if (isCorrect) {
        scoreCorrect++; scoreXP += 10; showResult(true, {predicted: currentPrediction}); spawnXpFloat('+10 XP');
    } else {
        scoreWrong++; hearts = Math.max(0, hearts - 1); showResult(false, {predicted: currentPrediction});
        updateHearts(); if (hearts === 0) setTimeout(finishLesson, 1500);
    }
    updateScores();
    captureInProgress = false;
}

function loadSign(index) {
    // If we reach the end of the playlist, finish the lesson!
    if (index >= signs.length) return finishLesson();
    
    const sign = signs[index];
    document.getElementById('target-emoji').textContent = sign.emoji || '🤟';
    document.getElementById('target-name').textContent = sign.letter || sign.name;
    document.getElementById('target-hint').textContent = sign.hint || '';
    document.getElementById('ref-emoji').textContent = sign.emoji || '🤟';
    document.getElementById('ref-letter').textContent = sign.letter || sign.name;
    document.getElementById('ref-word').textContent = ''; 
    hideResult(); resetDetectionBar(); updateProgressBar();
}

// ⏭️ CRITICAL FIX: Proceed to the next index instead of ending!
window.skipSign = function() { 
    currentIndex++;
    loadSign(currentIndex);
}

window.nextSign = function() { 
    currentIndex++;
    loadSign(currentIndex);
}

function resetDetectionBar() { document.getElementById('detection-label').textContent = 'Show your sign...'; document.getElementById('confidence-fill').style.width = '0%'; document.getElementById('detection-pct').textContent = '—'; document.getElementById('webcam-container').style.borderColor = 'var(--border)'; }
function updateScores() { document.getElementById('score-correct').textContent = scoreCorrect; document.getElementById('score-wrong').textContent = scoreWrong; document.getElementById('score-xp').textContent = scoreXP; }
function updateHearts() { for (let i = 1; i <= 3; i++) document.getElementById(`h${i}`).classList.toggle('lost', i > hearts); }
function updateProgressBar() { document.getElementById('progress-fill').style.width = Math.round(((currentIndex) / signs.length) * 100) + '%'; document.getElementById('progress-label').textContent = `${currentIndex + 1} / ${signs.length}`; }
function showResult(isCorrect, res) { document.getElementById('result-card').className = `result-card show ${isCorrect ? 'correct-card' : 'wrong-card'}`; document.getElementById('result-title').textContent = isCorrect ? 'Great Job!' : 'Try Again!'; document.getElementById('result-sub').textContent = isCorrect ? `You signed ${res.predicted}!` : `That looked like ${res.predicted}.`; }
function hideResult() { document.getElementById('result-card').className = 'result-card'; }
function spawnXpFloat(t) { const el = document.createElement('div'); el.className = 'xp-float'; el.textContent = t; const rect = document.getElementById('score-xp').getBoundingClientRect(); el.style.left = rect.left + 'px'; el.style.top = rect.top + 'px'; document.body.appendChild(el); setTimeout(() => el.remove(), 1200); }

async function finishLesson() {
    cameraActive = false;
    if (camera) camera.stop();
    
    if (scoreXP > 0 && userAuth) {
        await completeLesson(userAuth.uid, 'unit-custom', signs[0].id, scoreXP);
    }

    document.getElementById('cel-correct').textContent = scoreCorrect; 
    document.getElementById('cel-xp').textContent = scoreXP; 
    document.getElementById('cel-accuracy').textContent = (scoreCorrect + scoreWrong > 0 ? Math.round((scoreCorrect / (scoreCorrect + scoreWrong)) * 100) : 0) + '%'; 
    document.getElementById('celebration').classList.add('show');
}

// Start everything up
init();