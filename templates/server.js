const express = require('express');
const cors = require('cors');
const path = require('path');
const app = express();

app.use(cors());
app.use(express.json());

// This tells the server to host all files in your current folder
app.use(express.static(path.join(__dirname)));

// Mock Database
let users = [
    { id: 1, name: "Fabio Sebastian", xp: 1250, streak: 5, lastActive: "2026-03-29", avatar: "👤" }
];

function updateStreak(user) {
    const today = new Date().toISOString().split('T')[0];
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    const yesterdayStr = yesterday.toISOString().split('T')[0];

    if (user.lastActive === today) return user.streak; 
    if (user.lastActive === yesterdayStr) {
        user.streak += 1;
    } else {
        user.streak = 1; 
    }
    user.lastActive = today;
    return user.streak;
}

app.post('/api/progress', (req, res) => {
    const { xp } = req.body; 
    const user = users[0]; 
    user.xp += (xp || 0);
    const newStreak = updateStreak(user);
    res.json({ success: true, newXp: user.xp, streak: newStreak });
});

app.listen(5000, () => {
    console.log("🚀 VisualVoice running! Go to: http://localhost:5000/login.html");
});