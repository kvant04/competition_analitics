/**
 * Competitor Monitor - Frontend Application
 * Мониторинг конкурентов - MVP ассистент
 */

// === State ===
const state = {
    currentTab: 'text',
    selectedImage: null,
    isLoading: false
};

// === DOM Elements ===
const elements = {
    navButtons: document.querySelectorAll('.nav-btn'),
    tabContents: document.querySelectorAll('.tab-content'),
    competitorText: document.getElementById('competitor-text'),
    analyzeTextBtn: document.getElementById('analyze-text-btn'),
    uploadZone: document.getElementById('upload-zone'),
    imageInput: document.getElementById('image-input'),
    previewContainer: document.getElementById('preview-container'),
    imagePreview: document.getElementById('image-preview'),
    removeImageBtn: document.getElementById('remove-image'),
    analyzeImageBtn: document.getElementById('analyze-image-btn'),
    urlInput: document.getElementById('url-input'),
    parseBtn: document.getElementById('parse-btn'),
    parseAllBtn: document.getElementById('parse-all-btn'),
    historyList: document.getElementById('history-list'),
    clearHistoryBtn: document.getElementById('clear-history-btn'),
    resultsSection: document.getElementById('results-section'),
    resultsContent: document.getElementById('results-content'),
    closeResultsBtn: document.getElementById('close-results'),
    loadingOverlay: document.getElementById('loading-overlay'),
    loadingOverlayText: document.getElementById('loading-overlay-text')
};

// === API Functions ===
const api = {
    baseUrl: '',
    
    async analyzeText(text) {
        const response = await fetch(`${this.baseUrl}/analyze_text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });
        return response.json();
    },

    async analyzeImage(file) {
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch(`${this.baseUrl}/analyze_image`, {
            method: 'POST',
            body: formData
        });
        return response.json();
    },

    async parseDemo(url) {
        const response = await fetch(`${this.baseUrl}/parse_demo`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });
        return response.json();
    },

    async parseCompetitors() {
        const response = await fetch(`${this.baseUrl}/parse_competitors`, {
            method: 'POST'
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
            const d = data.detail;
            const msg = Array.isArray(d)
                ? d.map((x) => x.msg || x).join('; ')
                : typeof d === 'string'
                  ? d
                  : 'Ошибка запроса';
            return { _httpError: msg };
        }
        return data;
    },

    async getHistory() {
        const response = await fetch(`${this.baseUrl}/history`);
        return response.json();
    },

    async clearHistory() {
        const response = await fetch(`${this.baseUrl}/history`, {
            method: 'DELETE'
        });
        return response.json();
    }
};

// === UI Functions ===
const ui = {
    showLoading() {
        state.isLoading = true;
        elements.loadingOverlay.hidden = false;
    },

    hideLoading() {
        state.isLoading = false;
        elements.loadingOverlay.hidden = true;
        if (elements.loadingOverlayText) {
            elements.loadingOverlayText.textContent = 'Анализирую данные...';
        }
    },

    setLoadingMessage(text) {
        if (elements.loadingOverlayText) {
            elements.loadingOverlayText.textContent = text;
        }
    },

    showTab(tabId) {
        state.currentTab = tabId;
        elements.navButtons.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabId);
        });
        elements.tabContents.forEach(content => {
            content.classList.toggle('active', content.id === `${tabId}-tab`);
        });
        if (tabId === 'history') {
            this.loadHistory();
        }
    },

    showResults(html) {
        elements.resultsContent.innerHTML = html;
        elements.resultsSection.hidden = false;
        elements.resultsSection.scrollIntoView({ behavior: 'smooth' });
    },

    hideResults() {
        elements.resultsSection.hidden = true;
    },

    showError(message) {
        const html = `
            <div class="error-message">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                    <line x1="12" y1="8" x2="12" y2="12"/>
                    <line x1="12" y1="16" x2="12.01" y2="16"/>
                </svg>
                <span>${message}</span>
            </div>
        `;
        this.showResults(html);
    },

    scoreBar(label, value) {
        const v = typeof value === 'number' && !Number.isNaN(value) ? Math.min(10, Math.max(0, value)) : 0;
        const pct = (v / 10) * 100;
        return `
            <div class="metric-bar">
                <div class="metric-bar__head">
                    <span class="metric-bar__title">${label}</span>
                    <span class="metric-bar__num">${v}/10</span>
                </div>
                <div class="score-bar">
                    <div class="score-fill" style="width: ${pct}%"></div>
                </div>
            </div>
        `;
    },

    renderTextAnalysis(analysis) {
        const unique = analysis.unique_value || analysis.unique_offers || [];
        const metrics = `
            <div class="result-block">
                <h3>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
                    </svg>
                    Оценки
                </h3>
                ${this.scoreBar('Понятность текста', analysis.clarity_score)}
                ${this.scoreBar('Конверсионный потенциал', analysis.conversion_potential)}
                ${this.scoreBar('Потенциал анимации / визуала', analysis.animation_potential)}
            </div>
        `;
        return `
            ${metrics}
            ${this.renderResultBlock('Сильные стороны', analysis.strengths, 'strengths')}
            ${this.renderResultBlock('Слабые стороны', analysis.weaknesses, 'weaknesses')}
            ${this.renderResultBlock('Уникальная ценность', unique, 'unique')}
            ${this.renderResultBlock('Рекомендации', analysis.recommendations, 'recommendations')}
            ${analysis.summary ? `
                <div class="result-block result-summary">
                    <h3>
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                            <polyline points="14 2 14 8 20 8"/>
                        </svg>
                        Резюме
                    </h3>
                    <p>${analysis.summary}</p>
                </div>
            ` : ''}
        `;
    },

    renderImageAnalysis(analysis) {
        const insights = analysis.insights || analysis.marketing_insights || [];
        const metrics = `
            <div class="result-block">
                <h3>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
                    </svg>
                    Оценки
                </h3>
                ${this.scoreBar('Качество дизайна', analysis.design_score ?? analysis.visual_style_score)}
                ${this.scoreBar('Понятность визуала', analysis.clarity_score)}
                ${this.scoreBar('Конверсионный потенциал', analysis.conversion_potential)}
                ${this.scoreBar('Потенциал анимации', analysis.animation_potential)}
            </div>
        `;
        return `
            <div class="result-block">
                <h3>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                        <circle cx="8.5" cy="8.5" r="1.5"/>
                        <polyline points="21 15 16 10 5 21"/>
                    </svg>
                    Описание изображения
                </h3>
                <p>${analysis.description || ''}</p>
            </div>
            ${metrics}
            ${this.renderResultBlock('Инсайты', insights, 'insights')}
            ${this.renderResultBlock('Рекомендации', analysis.recommendations, 'recommendations')}
        `;
    },

    renderParsedContent(data) {
        const parsed = data;
        return `
            <div class="parsed-content">
                <div class="label">URL:</div>
                <div class="value">${parsed.url}</div>
                <div class="label">Title:</div>
                <div class="value">${parsed.title || 'Не найден'}</div>
                <div class="label">H1:</div>
                <div class="value">${parsed.h1 || 'Не найден'}</div>
                <div class="label">Первый абзац:</div>
                <div class="value">${parsed.first_paragraph || 'Не найден'}</div>
            </div>
            ${parsed.analysis ? this.renderTextAnalysis(parsed.analysis) : ''}
        `;
    },

    renderBatchResults(batch) {
        let html = `
            <div class="result-block result-summary">
                <h3>Пакетный парсинг COMPETITOR_URLS</h3>
                <p>Успешно: <strong>${batch.succeeded}</strong> из <strong>${batch.total}</strong>
                (ошибок: ${batch.failed})</p>
            </div>
        `;
        batch.results.forEach((r) => {
            html += `<div class="batch-url-heading">${r.url}</div>`;
            if (r.success && r.data) {
                html += this.renderParsedContent(r.data);
            } else {
                html += `
                    <div class="error-message">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <circle cx="12" cy="12" r="10"/>
                            <line x1="12" y1="8" x2="12" y2="12"/>
                            <line x1="12" y1="16" x2="12.01" y2="16"/>
                        </svg>
                        <span>${r.error || 'Ошибка'}</span>
                    </div>
                `;
            }
        });
        return html;
    },

    renderResultBlock(title, items, type) {
        if (!items || items.length === 0) return '';

        const icons = {
            strengths: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
            weaknesses: '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
            unique: '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
            recommendations: '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
            insights: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>'
        };

        return `
            <div class="result-block">
                <h3>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        ${icons[type] || icons.recommendations}
                    </svg>
                    ${title}
                </h3>
                <ul>
                    ${items.map(item => `<li>${item}</li>`).join('')}
                </ul>
            </div>
        `;
    },

    async loadHistory() {
        try {
            const data = await api.getHistory();
            this.renderHistory(data.items);
        } catch (error) {
            console.error('Failed to load history:', error);
        }
    },

    renderHistory(items) {
        if (!items || items.length === 0) {
            elements.historyList.innerHTML = `
                <div class="history-empty">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"/>
                        <polyline points="12 6 12 12 16 14"/>
                    </svg>
                    <p>История пуста</p>
                </div>
            `;
            return;
        }

        const icons = {
            text: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
            image: '<rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>',
            parse: '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>'
        };

        const typeLabels = {
            text: 'Анализ текста',
            image: 'Анализ изображения',
            parse: 'Парсинг сайта'
        };

        elements.historyList.innerHTML = items.map(item => {
            const date = new Date(item.timestamp);
            const timeStr = date.toLocaleString('ru-RU', {
                day: '2-digit',
                month: '2-digit',
                hour: '2-digit',
                minute: '2-digit'
            });

            return `
                <div class="history-item">
                    <div class="history-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            ${icons[item.request_type] || icons.text}
                        </svg>
                    </div>
                    <div class="history-content">
                        <div class="history-type">${typeLabels[item.request_type] || item.request_type}</div>
                        <div class="history-summary">${item.request_summary}</div>
                    </div>
                    <div class="history-time">${timeStr}</div>
                </div>
            `;
        }).join('');
    }
};

// === Event Handlers ===
const handlers = {
    handleNavClick(e) {
        const btn = e.target.closest('.nav-btn');
        if (btn) {
            ui.showTab(btn.dataset.tab);
        }
    },

    async handleAnalyzeText() {
        const text = elements.competitorText.value.trim();
        if (text.length < 10) {
            ui.showError('Введите текст минимум 10 символов для анализа');
            return;
        }
        ui.showLoading();
        try {
            const result = await api.analyzeText(text);
            if (result.success && result.analysis) {
                ui.showResults(ui.renderTextAnalysis(result.analysis));
            } else {
                ui.showError(result.error || 'Произошла ошибка при анализе');
            }
        } catch (error) {
            ui.showError('Ошибка соединения с сервером');
            console.error(error);
        } finally {
            ui.hideLoading();
        }
    },

    handleUploadClick() {
        elements.imageInput.click();
    },

    handleImageSelect(e) {
        const file = e.target.files[0];
        if (file) {
            this.processImage(file);
        }
    },

    handleDragOver(e) {
        e.preventDefault();
        elements.uploadZone.classList.add('dragover');
    },

    handleDragLeave(e) {
        e.preventDefault();
        elements.uploadZone.classList.remove('dragover');
    },

    handleDrop(e) {
        e.preventDefault();
        elements.uploadZone.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            this.processImage(file);
        }
    },

    processImage(file) {
        state.selectedImage = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            elements.imagePreview.src = e.target.result;
            elements.previewContainer.hidden = false;
            elements.uploadZone.querySelector('.upload-content').hidden = true;
            elements.analyzeImageBtn.disabled = false;
        };
        reader.readAsDataURL(file);
    },

    handleRemoveImage() {
        state.selectedImage = null;
        elements.imageInput.value = '';
        elements.imagePreview.src = '';
        elements.previewContainer.hidden = true;
        elements.uploadZone.querySelector('.upload-content').hidden = false;
        elements.analyzeImageBtn.disabled = true;
    },

    async handleAnalyzeImage() {
        if (!state.selectedImage) {
            ui.showError('Выберите изображение для анализа');
            return;
        }
        ui.showLoading();
        try {
            const result = await api.analyzeImage(state.selectedImage);
            if (result.success && result.analysis) {
                ui.showResults(ui.renderImageAnalysis(result.analysis));
            } else {
                ui.showError(result.error || 'Произошла ошибка при анализе изображения');
            }
        } catch (error) {
            ui.showError('Ошибка соединения с сервером');
            console.error(error);
        } finally {
            ui.hideLoading();
        }
    },

    async handleParse() {
        let url = elements.urlInput.value.trim();
        if (!url) {
            ui.showError('Введите URL сайта для парсинга');
            return;
        }
        if (!url.startsWith('http://') && !url.startsWith('https://')) {
            url = 'https://' + url;
        }
        ui.setLoadingMessage('Открываю страницу и анализирую… (Selenium и ИИ, до 1–2 мин.)');
        ui.showLoading();
        try {
            const result = await api.parseDemo(url);
            if (result.success && result.data) {
                ui.showResults(ui.renderParsedContent(result.data));
            } else {
                ui.showError(result.error || 'Не удалось распарсить сайт');
            }
        } catch (error) {
            ui.showError('Ошибка соединения с сервером');
            console.error(error);
        } finally {
            ui.hideLoading();
        }
    },

    async handleParseAll() {
        ui.setLoadingMessage(
            'Пакетный парсинг: каждый сайт — браузер + ИИ. Обычно 1–3 мин. на URL. Окно можно не закрывать, дождитесь ответа.'
        );
        ui.showLoading();
        try {
            const data = await api.parseCompetitors();
            if (data._httpError) {
                ui.showError(data._httpError);
                return;
            }
            if (typeof data.total === 'number' && Array.isArray(data.results)) {
                ui.showResults(ui.renderBatchResults(data));
            } else {
                ui.showError('Некорректный ответ сервера');
            }
        } catch (error) {
            ui.showError('Ошибка соединения с сервером');
            console.error(error);
        } finally {
            ui.hideLoading();
        }
    },

    async handleClearHistory() {
        if (!confirm('Вы уверены, что хотите очистить историю?')) {
            return;
        }
        try {
            await api.clearHistory();
            ui.renderHistory([]);
        } catch (error) {
            console.error('Failed to clear history:', error);
        }
    },

    handleCloseResults() {
        ui.hideResults();
    }
};

function init() {
    elements.navButtons.forEach(btn => {
        btn.addEventListener('click', handlers.handleNavClick.bind(handlers));
    });
    elements.analyzeTextBtn.addEventListener('click', handlers.handleAnalyzeText.bind(handlers));
    elements.uploadZone.addEventListener('click', handlers.handleUploadClick.bind(handlers));
    elements.imageInput.addEventListener('change', handlers.handleImageSelect.bind(handlers));
    elements.uploadZone.addEventListener('dragover', handlers.handleDragOver.bind(handlers));
    elements.uploadZone.addEventListener('dragleave', handlers.handleDragLeave.bind(handlers));
    elements.uploadZone.addEventListener('drop', handlers.handleDrop.bind(handlers));
    elements.removeImageBtn.addEventListener('click', handlers.handleRemoveImage.bind(handlers));
    elements.analyzeImageBtn.addEventListener('click', handlers.handleAnalyzeImage.bind(handlers));
    elements.parseBtn.addEventListener('click', handlers.handleParse.bind(handlers));
    if (elements.parseAllBtn) {
        elements.parseAllBtn.addEventListener('click', handlers.handleParseAll.bind(handlers));
    }
    elements.urlInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handlers.handleParse.call(handlers);
    });
    elements.clearHistoryBtn.addEventListener('click', handlers.handleClearHistory.bind(handlers));
    elements.closeResultsBtn.addEventListener('click', handlers.handleCloseResults.bind(handlers));
    ui.showTab('text');
}

document.addEventListener('DOMContentLoaded', init);
