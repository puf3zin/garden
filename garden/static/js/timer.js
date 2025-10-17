// garden/static/js/timer.js

const timerContainer = document.querySelector('.timer-container');
const categoriesData = JSON.parse(timerContainer.dataset.categories);
const soundUrl = timerContainer.dataset.soundUrl;

let timeLeftInSeconds = 25 * 60;
let timerInterval = null;
let currentMode = 'focus';
let isPaused = false;
const DURATIONS = {
    focus: 25,
    short_break: 5,
    long_break: 15
};

const timerDisplay = document.getElementById('timer-display');
const mainControlBtn = document.getElementById('main-control-btn');
const resetBtn = document.getElementById('reset-btn');
const categorySelect = document.getElementById('category-select');
const activitySelect = document.getElementById('activity-select');
const focusSettingsDiv = document.getElementById('focus-settings');
const durationSlider = document.getElementById('duration-slider');

const modeButtons = {
    focus: document.getElementById('mode-focus'),
    short_break: document.getElementById('mode-short-break'),
    long_break: document.getElementById('mode-long-break')
};
const notificationSound = new Audio(soundUrl);

function updateSliderProgress() {
    const min = durationSlider.min;
    const max = durationSlider.max;
    const value = durationSlider.value;
    const percentage = ((value - min) / (max - min)) * 100;
    durationSlider.style.setProperty('--slider-progress', `${percentage}%`);
}

function updateDisplay() {
    const minutes = Math.floor(timeLeftInSeconds / 60);
    const seconds = timeLeftInSeconds % 60;
    const displayString = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
    timerDisplay.textContent = displayString;
    document.title = `${displayString} - Foco`;
}

function updateDisplayBasedOnSelection() {
    let durationMinutes;
    if (currentMode === 'focus') {
        durationMinutes = parseInt(durationSlider.value);
    } else {
        durationMinutes = DURATIONS[currentMode];
    }
    timeLeftInSeconds = durationMinutes * 60;
    updateDisplay();
}

function checkCanStart() {
    if (currentMode === 'focus') {
        const categorySelected = categorySelect.value && categorySelect.value !== "";
        const activitySelected = activitySelect.value && activitySelect.value !== "";
        mainControlBtn.disabled = !(categorySelected && activitySelected);
    } else {
        mainControlBtn.disabled = false;
    }
}

function setMode(mode) {
    currentMode = mode;
    for (const key in modeButtons) { modeButtons[key].classList.remove('active'); }
    modeButtons[mode].classList.add('active');
    if (mode === 'focus') {
        focusSettingsDiv.style.display = 'block';
        durationSlider.value = DURATIONS.focus;
    } else {
        focusSettingsDiv.style.display = 'none';
    }
    resetTimer(true);
}

function startTimer() {
    isPaused = false;
    document.body.classList.add('focus-mode-active');
    updateDisplayBasedOnSelection();
    timerInterval = setInterval(updateTimer, 1000);
    mainControlBtn.textContent = 'Pausar';
    resetBtn.disabled = false;
}

function pauseTimer() {
    isPaused = !isPaused;
    if (isPaused) {
        clearInterval(timerInterval);
        timerInterval = null;
        mainControlBtn.textContent = 'Continuar';
        document.body.classList.remove('focus-mode-active');
    } else {
        timerInterval = setInterval(updateTimer, 1000);
        mainControlBtn.textContent = 'Pausar';
        document.body.classList.add('focus-mode-active');
    }
}

function resetTimer(isModeChange = false) {
    clearInterval(timerInterval);
    timerInterval = null;
    isPaused = false;
    document.body.classList.remove('focus-mode-active');
    updateDisplayBasedOnSelection();
    updateSliderProgress();
    mainControlBtn.textContent = 'Começar';
    resetBtn.disabled = true;
    checkCanStart();
}

function updateTimer() {
    timeLeftInSeconds--;
    if (timeLeftInSeconds < 0) {
        clearInterval(timerInterval);
        timerInterval = null;
        const playPromise = notificationSound.play();
        if (playPromise !== undefined) {
            playPromise.catch(error => console.error("Erro ao tocar som:", error));
        }
        const completedMode = currentMode;
        if (completedMode === 'focus') {
            alert('Sessão de Foco Concluída! Hora de uma pausa.');
            logSession();
            setMode('short_break');
        } else {
            alert('Pausa Concluída! Hora de voltar ao foco.');
            setMode('focus');
        }
    } else {
        updateDisplay();
    }
}

async function logSession() {
    const durationMinutes = parseInt(durationSlider.value);
    const data = {
        category_id: categorySelect.value,
        activity_type_id: activitySelect.value,
        duration_minutes: durationMinutes
    };
    try {
        const response = await fetch('/log_session', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (response.ok) {
            console.log('Sessão salva com sucesso!');
        } else {
            console.error('Falha ao salvar a sessão.');
        }
    } catch (error) {
        console.error('Erro de rede:', error);
    }
}

categorySelect.addEventListener('change', () => {
    const selectedCategoryId = categorySelect.value;
    const selectedCategory = categoriesData.find(cat => cat.id == selectedCategoryId);
    activitySelect.innerHTML = '<option value="" disabled selected>-- Escolha uma Atividade --</option>';
    activitySelect.value = "";
    if (selectedCategory && selectedCategory.activity_types.length > 0) {
        selectedCategory.activity_types.forEach(activity => {
            const option = document.createElement('option');
            option.value = activity.id;
            option.textContent = activity.name;
            activitySelect.appendChild(option);
        });
        activitySelect.disabled = false;
    } else {
        activitySelect.disabled = true;
    }
    checkCanStart();
});

activitySelect.addEventListener('change', checkCanStart);

durationSlider.addEventListener('input', () => {
    if (!timerInterval) {
        updateDisplayBasedOnSelection();
    }
    updateSliderProgress();
});

mainControlBtn.addEventListener('click', () => {
    if (timerInterval || isPaused) {
        pauseTimer();
    } else {
        startTimer();
    }
});

resetBtn.addEventListener('click', () => resetTimer(false));
modeButtons.focus.addEventListener('click', () => setMode('focus'));
modeButtons.short_break.addEventListener('click', () => setMode('short_break'));
modeButtons.long_break.addEventListener('click', () => setMode('long_break'));

setMode('focus');
updateSliderProgress();
checkCanStart();