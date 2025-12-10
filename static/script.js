const app = {
    state: {
        token: localStorage.getItem('token'),
        user: null,
        currentQuiz: null,
        currentQuestionIndex: 0,
        score: 0,
        answers: [], // Store user answers for review/export
        mode: 'quiz' // 'quiz' or 'flashcards'
    },

    init() {
        this.checkAuth();
        this.setupEventListeners();
    },

    setupEventListeners() {
        // Logout button listener (dynamic)
        document.addEventListener('click', (e) => {
            if (e.target.id === 'logout-btn') {
                this.logout();
            }
        });
    },

    // Navigation
    navigate(pageId) {
        // Auth guard
        if (['dashboard', 'quiz', 'results'].includes(pageId) && !this.state.token) {
            this.navigate('auth');
            return;
        }

        // If going to auth but already logged in, go to dashboard
        if (pageId === 'auth' && this.state.token) {
            this.navigate('dashboard');
            return;
        }

        // Hide all sections
        document.querySelectorAll('section').forEach(el => el.classList.remove('active'));
        // Show target section
        document.getElementById(`${pageId}-page`).classList.add('active');

        // Update Nav
        this.updateNav();

        // Page specific init
        if (pageId === 'dashboard') {
            this.loadScores();
            this.loadQuizzes();
        }
    },

    updateNav() {
        const navLinks = document.getElementById('nav-links');
        if (this.state.token) {
            navLinks.innerHTML = `
                <button onclick="app.navigate('dashboard')">Dashboard</button>
                <button id="logout-btn" class="btn-primary">Logout</button>
            `;
        } else {
            navLinks.innerHTML = `
                <button onclick="app.navigate('auth')">Login</button>
                <button onclick="app.navigate('auth')" class="btn-primary">Get Started</button>
            `;
        }
    },

    // Authentication
    switchAuthTab(tab) {
        document.querySelectorAll('.auth-tab').forEach(el => el.classList.remove('active'));
        event.target.classList.add('active');

        if (tab === 'login') {
            document.getElementById('login-form').classList.remove('hidden');
            document.getElementById('register-form').classList.add('hidden');
        } else {
            document.getElementById('login-form').classList.add('hidden');
            document.getElementById('register-form').classList.remove('hidden');
        }
    },

    async handleLogin(e) {
        e.preventDefault();
        const formData = new FormData(e.target);

        try {
            const response = await fetch('/token', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Login failed');

            const data = await response.json();
            this.state.token = data.access_token;
            localStorage.setItem('token', data.access_token);
            await this.checkAuth();
            this.navigate('dashboard');
        } catch (err) {
            alert('Invalid credentials');
        }
    },

    async handleRegister(e) {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData.entries());

        try {
            const response = await fetch('/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });

            if (!response.ok) throw new Error('Registration failed');

            alert('Registration successful! Please login.');
            this.switchAuthTab('login');
        } catch (err) {
            alert('Username already exists or invalid data');
        }
    },

    async checkAuth() {
        if (!this.state.token) {
            this.updateNav();
            return;
        }

        try {
            const response = await fetch('/users/me', {
                headers: { 'Authorization': `Bearer ${this.state.token}` }
            });

            if (response.ok) {
                this.state.user = await response.json();
                document.getElementById('user-greeting').textContent = `Welcome back, ${this.state.user.username}!`;
                this.updateNav();
            } else {
                this.logout();
            }
        } catch (err) {
            this.logout();
        }
    },

    logout() {
        this.state.token = null;
        this.state.user = null;
        localStorage.removeItem('token');
        this.navigate('landing');
    },

    // Quiz Generation
    handleFileSelect(input) {
        const fileName = input.files[0]?.name || 'Click to upload PDF';
        document.getElementById('file-name').textContent = fileName;
    },

    switchInputTab(tab) {
        // Update tabs
        document.querySelectorAll('.input-tab').forEach(el => el.classList.remove('active'));
        event.target.classList.add('active');

        // Update sections
        ['pdf', 'text', 'url'].forEach(t => {
            const el = document.getElementById(`input-${t}`);
            if (t === tab) {
                el.classList.add('active');
                el.classList.remove('hidden');
            } else {
                el.classList.remove('active');
                el.classList.add('hidden');
            }
        });

        this.state.activeInput = tab;
    },

    updateFormState() {
        const type = document.getElementById('quiz-type-select').value;
        const modeGroup = document.getElementById('mode-group');
        const diffGroup = document.getElementById('difficulty-group');
        const btn = document.getElementById('generate-btn');

        if (type === 'study_guide') {
            modeGroup.classList.add('hidden');
            diffGroup.classList.add('hidden');
            btn.textContent = 'Generate Smart Notes';
        } else {
            modeGroup.classList.remove('hidden');
            diffGroup.classList.remove('hidden');
            btn.textContent = 'Generate Quiz';
        }
    },

    async handleGenerateNotes(e) {
        e.preventDefault();
        const btn = document.getElementById('generate-notes-btn');
        const originalText = btn.textContent;
        btn.textContent = 'Analyzing...';
        btn.disabled = true;

        const formData = new FormData(e.target);

        // Validation
        const fileInput = document.getElementById('note-pdf-upload');
        if (!fileInput.files[0]) {
            alert('Please upload a PDF file.');
            btn.textContent = originalText;
            btn.disabled = false;
            return;
        }

        // Append token
        if (this.state.token) {
            formData.append('token', this.state.token);
        }

        try {
            const response = await fetch('/generate-quiz', {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${this.state.token}` },
                body: formData
            });

            if (!response.ok) throw new Error('Generation failed');

            const data = await response.json();
            this.showStudyGuide(data.study_guide);

        } catch (err) {
            alert('Error generating notes. Please try again.');
            console.error(err);
        } finally {
            btn.textContent = originalText;
            btn.disabled = false;
        }
    },

    async handleGenerate(e) {
        e.preventDefault();
        const btn = document.getElementById('generate-btn');
        const originalText = btn.textContent;
        btn.textContent = 'Generating...';
        btn.disabled = true;

        const formData = new FormData(e.target);

        // Handle different Input Modes
        if (this.state.activeInput === 'pdf' || !this.state.activeInput) {
            const fileInput = document.getElementById('pdf-upload');
            if (!fileInput.files[0]) {
                alert('Please select a PDF file');
                this.resetGenerateBtn(btn, originalText);
                return;
            }
            formData.append('file', fileInput.files[0]);
        } else if (this.state.activeInput === 'text') {
            const text = document.getElementById('text-input').value;
            if (!text.trim()) {
                alert('Please enter some text');
                this.resetGenerateBtn(btn, originalText);
                return;
            }
            formData.append('text_input', text);
        } else if (this.state.activeInput === 'url') {
            const url = document.getElementById('url-input').value;
            if (!url.trim()) {
                alert('Please enter a URL');
                this.resetGenerateBtn(btn, originalText);
                return;
            }
            formData.append('url_input', url);
        }
        // Append token if user is logged in
        if (this.state.token) {
            formData.append('token', this.state.token);
        }

        try {
            const response = await fetch('/generate-quiz', {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${this.state.token}` },
                body: formData
            });

            if (!response.ok) throw new Error('Generation failed');

            const data = await response.json();


            if (formData.get('quiz_type') === 'study_guide') {
                this.showStudyGuide(data.study_guide);
            } else {
                this.startQuiz(data, formData.get('quiz_type'));
            }
        } catch (err) {
            alert('Error generating quiz. Please try again.');
            console.error(err);
        } finally {
            this.resetGenerateBtn(btn, originalText);
        }
    },

    resetGenerateBtn(btn, text) {
        btn.textContent = text;
        btn.disabled = false;
    },

    // Quiz Logic
    startQuiz(data, type) {
        this.state.currentQuiz = data.questions;
        this.state.mode = type;
        this.state.currentQuestionIndex = 0;
        this.state.score = 0;
        this.state.answers = [];

        this.navigate('quiz');
        this.renderQuestion();
    },

    renderQuestion() {
        const container = document.getElementById('question-container');
        const question = this.state.currentQuiz[this.state.currentQuestionIndex];
        const total = this.state.currentQuiz.length;

        // Update progress
        const progress = ((this.state.currentQuestionIndex) / total) * 100;
        document.getElementById('progress-fill').style.width = `${progress}%`;

        if (this.state.mode === 'flashcards') {
            container.innerHTML = `
                <div class="flashcard" onclick="this.classList.toggle('flipped')">
                    <div class="flashcard-inner">
                        <div class="flashcard-front">
                            ${question.question}
                        </div>
                        <div class="flashcard-back">
                            ${question.answer}
                        </div>
                    </div>
                </div>
                <p class="text-center mt-4" style="color: var(--text-secondary)">Click card to flip</p>
            `;
            document.getElementById('next-btn').textContent = this.state.currentQuestionIndex === total - 1 ? 'Finish' : 'Next Card';
        } else {
            // Quiz Mode
            let optionsHtml = '';
            question.options.forEach(opt => {
                optionsHtml += `<button class="option-btn" onclick="app.selectOption(this, '${opt.replace(/'/g, "\\'")}')">${opt}</button>`;
            });

            container.innerHTML = `
                <div class="question-card">
                    <h3 class="question-text">${this.state.currentQuestionIndex + 1}. ${question.question}</h3>
                    <div class="options-grid">
                        ${optionsHtml}
                    </div>
                </div>
            `;
            document.getElementById('next-btn').textContent = this.state.currentQuestionIndex === total - 1 ? 'Finish' : 'Next Question';
            // Disable next button until option selected
            document.getElementById('next-btn').disabled = true;
            document.getElementById('next-btn').style.opacity = '0.5';
        }
    },

    selectOption(btn, answer) {
        // Deselect others
        document.querySelectorAll('.option-btn').forEach(el => el.classList.remove('selected'));
        // Select this
        btn.classList.add('selected');

        // Save answer temporarily
        this.state.currentAnswer = answer;

        // Show explanation if WRONG (Optional - keeping it simple for now)
        // const question = this.state.currentQuiz[this.state.currentQuestionIndex];
        // if (answer !== question.answer && question.explanation) {
        //    alert(`Incorrect. ${question.explanation}`);
        // }

        // Enable next button
        const nextBtn = document.getElementById('next-btn');
        nextBtn.disabled = false;
        nextBtn.style.opacity = '1';
    },

    nextQuestion() {
        const question = this.state.currentQuiz[this.state.currentQuestionIndex];

        if (this.state.mode === 'quiz') {
            // Check answer
            if (this.state.currentAnswer === question.answer) {
                this.state.score++;
            }
            // Removed immediate alert. Explanations are now shown at the end.

            this.state.answers.push({
                question: question.question,
                selected: this.state.currentAnswer,
                correct: question.answer
            });
            this.state.currentAnswer = null;
        }

        this.state.currentQuestionIndex++;

        if (this.state.currentQuestionIndex >= this.state.currentQuiz.length) {
            this.finishQuiz();
        } else {
            this.renderQuestion();
        }
    },

    async finishQuiz() {
        const total = this.state.currentQuiz.length;
        const percentage = Math.round((this.state.score / total) * 100);

        document.getElementById('final-score').textContent = `${percentage}%`;
        document.getElementById('score-details').textContent = `You got ${this.state.score} out of ${total} questions correct.`;

        // Update circle gradient
        document.querySelector('.score-circle').style.setProperty('--score-percent', `${percentage}%`);

        // Render detailed results with explanations
        const detailedResults = document.getElementById('detailed-results');
        if (detailedResults) {
            detailedResults.innerHTML = this.state.currentQuiz.map((q, i) => {
                const answerObj = this.state.answers[i];
                const userAnswer = answerObj ? answerObj.selected : 'Skipped';
                const isCorrect = userAnswer === q.answer;
                const explanation = q.explanation || "No explanation provided.";

                return `
                    <div class="result-item" style="background: rgba(255,255,255,0.05); padding: 1rem; margin-bottom: 1rem; border-radius: 8px; border-left: 4px solid ${isCorrect ? '#4caf50' : '#f44336'}">
                        <p class="mb-2"><strong>Q${i + 1}: ${q.question}</strong></p>
                        <p class="mb-1" style="color: ${isCorrect ? '#4caf50' : '#f44336'}">Your Answer: ${userAnswer}</p>
                        ${!isCorrect ? `<p class="mb-2" style="color: #4caf50">Correct Answer: ${q.answer}</p>` : ''}
                        <div style="margin-top: 0.5rem; font-size: 0.9em; opacity: 0.9; background: rgba(0,0,0,0.2); padding: 0.8rem; border-radius: 6px;">
                            <strong>AI Explanation:</strong> ${explanation}
                        </div>
                    </div>
                `;
            }).join('');
        }

        this.navigate('results');

        // Submit score if logged in
        if (this.state.token && this.state.mode === 'quiz') {
            try {
                await fetch('/submit-score', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${this.state.token}`
                    },
                    body: JSON.stringify({
                        score: this.state.score,
                        total_questions: total
                    })
                });
            } catch (err) {
                console.error('Failed to save score', err);
            }
        }
    },

    // History & Export
    async loadScores() {
        const list = document.getElementById('scores-list');
        // ... previous score loading logic ...
    },

    async loadQuizzes() {
        const list = document.getElementById('quizzes-list');
        if (!list) return;

        try {
            const response = await fetch('/my-quizzes', {
                headers: { 'Authorization': `Bearer ${this.state.token}` }
            });
            const quizzes = await response.json();

            if (quizzes.length === 0) {
                list.innerHTML = '<p class="text-center">No saved quizzes.</p>';
                return;
            }

            list.innerHTML = quizzes.map(q => `
                <div class="result-card" onclick="app.retakeQuiz(${q.id})">
                    <div style="flex:1">
                        <strong>${q.title}</strong>
                        <br>
                        <small>${new Date(q.created_at).toLocaleDateString()} • ${q.question_count} Questions</small>
                    </div>
                    <button class="btn-sm">Retake</button>
                </div>
            `).join('');

        } catch (err) {
            console.error(err);
            list.innerHTML = '<p class="text-center">Failed to load quizzes.</p>';
        }
    },

    async retakeQuiz(id) {
        try {
            const response = await fetch(`/quizzes/${id}`, {
                headers: { 'Authorization': `Bearer ${this.state.token}` }
            });
            const data = await response.json();
            this.startQuiz(data, 'quiz'); // Defaulting to quiz mode for retakes
        } catch (err) {
            alert('Failed to load quiz');
        }
    },



    showStudyGuide(markdown) {
        // Simple formatter
        let formatted = markdown
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') // Bold
            .replace(/\n/g, '<br>'); // Newlines

        const contentDiv = document.getElementById('study-guide-content');
        if (contentDiv) {
            contentDiv.innerHTML = formatted;
        }
        this.navigate('study-guide');
    }
};

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    app.init();
    // Start at landing or dashboard depending on auth
    if (localStorage.getItem('token')) {
        app.navigate('dashboard');
    } else {
        app.navigate('landing');
    }
});
