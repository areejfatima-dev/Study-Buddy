/**
 * app.js — Study Buddy Dashboard
 * Handles: auth guard, dark mode, tabs, file upload, summarize, quiz, history
 */

/* ═══════════════════════════════════════════════════════════════════════════
   CONFIG
═══════════════════════════════════════════════════════════════════════════ */
const API = '';  // same origin — no prefix needed

/* ═══════════════════════════════════════════════════════════════════════════
   STATE
═══════════════════════════════════════════════════════════════════════════ */
let currentLanguage  = 'english';
let currentDifficulty = 'medium';
let currentNoteId    = null;
let currentQuizId    = null;
let score            = { correct: 0, total: 0 };

/* ═══════════════════════════════════════════════════════════════════════════
   AUTH GUARD
═══════════════════════════════════════════════════════════════════════════ */
const token = localStorage.getItem('sb_token');
if (!token) {
  window.location.href = '/static/login.html';
}

/* ═══════════════════════════════════════════════════════════════════════════
   API HELPER
═══════════════════════════════════════════════════════════════════════════ */
async function apiFetch(path, options = {}) {
  const headers = {
    'Authorization': `Bearer ${token}`,
    ...(options.headers || {}),
  };
  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API}${path}`, { ...options, headers });

  if (res.status === 401) {
    localStorage.removeItem('sb_token');
    window.location.href = '/static/login.html';
    throw new Error('Unauthorized');
  }

  const data = await res.json().catch(() => ({ detail: 'Invalid server response.' }));

  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

/* ═══════════════════════════════════════════════════════════════════════════
   TOAST
═══════════════════════════════════════════════════════════════════════════ */
function showToast(message, type = 'info', duration = 3500) {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.animation = 'none';
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(40px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

function escapeHtml(value = '') {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/* ═══════════════════════════════════════════════════════════════════════════
   DARK MODE
═══════════════════════════════════════════════════════════════════════════ */
const darkToggle = document.getElementById('darkToggle');
const savedDark  = localStorage.getItem('sb_dark') === 'true';
if (savedDark) document.body.classList.add('dark');

darkToggle.addEventListener('click', () => {
  document.body.classList.toggle('dark');
  localStorage.setItem('sb_dark', document.body.classList.contains('dark'));
});

/* ═══════════════════════════════════════════════════════════════════════════
   USER PROFILE
═══════════════════════════════════════════════════════════════════════════ */
(async () => {
  try {
    const user = await apiFetch('/auth/me');
    const firstName = user.name.split(' ')[0];
    document.getElementById('userName').textContent    = user.name;
    document.getElementById('welcomeName').textContent = firstName;
  } catch {
    // token already handled above
  }
})();

/* ═══════════════════════════════════════════════════════════════════════════
   LOGOUT
═══════════════════════════════════════════════════════════════════════════ */
document.getElementById('logoutBtn').addEventListener('click', () => {
  localStorage.removeItem('sb_token');
  window.location.href = '/static/login.html';
});

/* ═══════════════════════════════════════════════════════════════════════════
   INPUT TABS (Paste / Upload)
═══════════════════════════════════════════════════════════════════════════ */
document.querySelectorAll('[data-tab]').forEach(btn => {
  btn.addEventListener('click', () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll('[data-tab]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('pastePanel').classList.toggle('active', tab === 'paste');
    document.getElementById('uploadPanel').classList.toggle('active', tab === 'upload');
  });
});

/* ═══════════════════════════════════════════════════════════════════════════
   RESULT TABS (Results / History)
═══════════════════════════════════════════════════════════════════════════ */
document.querySelectorAll('[data-result-tab]').forEach(btn => {
  btn.addEventListener('click', () => {
    const tab = btn.dataset.resultTab;
    document.querySelectorAll('[data-result-tab]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('resultsPanel').classList.toggle('active', tab === 'results');
    document.getElementById('historyPanel').classList.toggle('active', tab === 'history');
    if (tab === 'history') loadHistory();
  });
});

/* ═══════════════════════════════════════════════════════════════════════════
   HISTORY SUB-TABS (Notes / Quizzes)
═══════════════════════════════════════════════════════════════════════════ */
document.querySelectorAll('[data-hist-tab]').forEach(btn => {
  btn.addEventListener('click', () => {
    const tab = btn.dataset.histTab;
    document.querySelectorAll('[data-hist-tab]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('notesHistPanel').classList.toggle('hidden', tab !== 'notes');
    document.getElementById('quizzesHistPanel').classList.toggle('hidden', tab !== 'quizzes');
  });
});

/* ═══════════════════════════════════════════════════════════════════════════
   LANGUAGE TOGGLE
═══════════════════════════════════════════════════════════════════════════ */
document.querySelectorAll('.lang-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.lang-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentLanguage = btn.dataset.lang;
  });
});

/* ═══════════════════════════════════════════════════════════════════════════
   DIFFICULTY PILLS
═══════════════════════════════════════════════════════════════════════════ */
document.querySelectorAll('.difficulty-pill').forEach(pill => {
  pill.addEventListener('click', () => {
    document.querySelectorAll('.difficulty-pill').forEach(p => {
      p.classList.remove('active-easy', 'active-medium', 'active-hard');
    });
    const diff = pill.dataset.diff;
    pill.classList.add(`active-${diff}`);
    currentDifficulty = diff;
  });
});

/* ═══════════════════════════════════════════════════════════════════════════
   NUM QUESTIONS SLIDER
═══════════════════════════════════════════════════════════════════════════ */
const numSlider = document.getElementById('numQuestions');
const numVal    = document.getElementById('numQVal');
numSlider.addEventListener('input', () => { numVal.textContent = numSlider.value; });

/* ═══════════════════════════════════════════════════════════════════════════
   CHAR COUNTER
═══════════════════════════════════════════════════════════════════════════ */
const notesInput  = document.getElementById('notesInput');
const charCounter = document.getElementById('charCounter');

notesInput.addEventListener('input', () => {
  const len = notesInput.value.length;
  charCounter.textContent = `${len.toLocaleString()} / 50,000 characters`;
  charCounter.classList.toggle('warn', len > 40000 && len <= 50000);
  charCounter.classList.toggle('over', len > 50000);
});

/* ═══════════════════════════════════════════════════════════════════════════
   FILE UPLOAD (drag & drop)
═══════════════════════════════════════════════════════════════════════════ */
const uploadZone    = document.getElementById('uploadZone');
const fileInput     = document.getElementById('fileInput');
const uploadStatus  = document.getElementById('uploadStatus');
const uploadFilename = document.getElementById('uploadFilename');
const uploadedName  = document.getElementById('uploadedName');

['dragenter','dragover'].forEach(evt => {
  uploadZone.addEventListener(evt, e => {
    e.preventDefault();
    uploadZone.classList.add('drag-over');
  });
});
['dragleave','drop'].forEach(evt => {
  uploadZone.addEventListener(evt, e => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
  });
});
uploadZone.addEventListener('drop', e => {
  const file = e.dataTransfer.files[0];
  if (file) handleFileUpload(file);
});
fileInput.addEventListener('change', () => {
  const file = fileInput.files[0];
  if (file) handleFileUpload(file);
});

async function handleFileUpload(file) {
  const allowedExt = ['.pdf', '.docx'];
  const ext = '.' + file.name.split('.').pop().toLowerCase();
  if (!allowedExt.includes(ext)) {
    showToast('Only .pdf and .docx files are supported.', 'error');
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    showToast('File exceeds 10 MB limit.', 'error');
    return;
  }

  uploadStatus.textContent = '⏳ Extracting text…';
  uploadZone.classList.remove('has-file');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const headers = { 'Authorization': `Bearer ${token}` };
    const res = await fetch('/notes/upload', { method: 'POST', headers, body: formData });
    const data = await res.json();

    if (!res.ok) throw new Error(data.detail || 'Upload failed');

    notesInput.value = data.extracted_text;
    notesInput.dispatchEvent(new Event('input')); // update char counter

    uploadZone.classList.add('has-file');
    uploadedName.textContent = file.name;
    uploadStatus.textContent = `✅ ${data.char_count.toLocaleString()} characters extracted`;

    // Switch to paste tab so user can review
    document.querySelector('[data-tab="paste"]').click();
    showToast('Text extracted! Review before summarizing.', 'success');
  } catch (err) {
    uploadStatus.textContent = '';
    showToast(err.message, 'error', 6000);
  }
}

/* ═══════════════════════════════════════════════════════════════════════════
   LOADING STATE HELPERS
═══════════════════════════════════════════════════════════════════════════ */
function showLoading(msg = 'AI is thinking…') {
  document.getElementById('emptyState').classList.add('hidden');
  document.getElementById('summarySection').classList.add('hidden');
  document.getElementById('highlightSection').classList.add('hidden');
  document.getElementById('quizSection').classList.add('hidden');
  const lo = document.getElementById('loadingState');
  lo.classList.remove('hidden');
  document.getElementById('loadingMsg').textContent = msg;
}
function hideLoading() {
  document.getElementById('loadingState').classList.add('hidden');
}

/* ═══════════════════════════════════════════════════════════════════════════
   SUMMARIZE
═══════════════════════════════════════════════════════════════════════════ */
document.getElementById('summarizeBtn').addEventListener('click', async () => {
  const notes = notesInput.value.trim();
  if (!notes || notes.length < 10) {
    showToast('Please enter at least 10 characters of notes.', 'error');
    return;
  }

  // Make sure we're on results tab
  document.querySelector('[data-result-tab="results"]').click();

  const btn = document.getElementById('summarizeBtn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Summarizing…';
  showLoading('Generating your summary…');

  try {
    const data = await apiFetch('/notes/summarize', {
      method: 'POST',
      body: JSON.stringify({ notes, language: currentLanguage }),
    });

    currentNoteId = data.note_id;
    hideLoading();
    renderSummary(data.summary);
    showToast('Summary generated!', 'success');
  } catch (err) {
    hideLoading();
    document.getElementById('emptyState').classList.remove('hidden');
    showToast(err.message, 'error', 6000);
  } finally {
    btn.disabled = false;
    btn.innerHTML = '✨ Summarize';
  }
});

function renderSummary(markdown) {
  const section = document.getElementById('summarySection');
  const content = document.getElementById('summaryContent');

  // Render **bold** and • bullets as HTML
  let html = markdown
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/^• (.+)/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>')
    .replace(/\n/g, '<br/>');

  content.innerHTML = html;
  section.classList.remove('hidden');
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* Copy summary */
document.getElementById('copySummaryBtn').addEventListener('click', () => {
  const text = document.getElementById('summaryContent').innerText;
  navigator.clipboard.writeText(text).then(() => showToast('Copied to clipboard!', 'success'));
});

/* ═══════════════════════════════════════════════════════════════════════════
   HIGHLIGHT
═══════════════════════════════════════════════════════════════════════════ */
document.getElementById('highlightBtn').addEventListener('click', async () => {
  const notes = notesInput.value.trim();
  if (!notes || notes.length < 10) {
    showToast('Please enter at least 10 characters of notes.', 'error');
    return;
  }

  document.querySelector('[data-result-tab="results"]').click();

  const btn = document.getElementById('highlightBtn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Highlighting…';
  showLoading('Highlighting key points…');

  try {
    const payload = { notes, language: currentLanguage };
    if (currentNoteId) payload.note_id = currentNoteId;

    const data = await apiFetch('/notes/highlight', {
      method: 'POST',
      body: JSON.stringify(payload),
    });

    currentNoteId = data.note_id;
    hideLoading();
    renderHighlights(data.highlights || '');
    showToast('Highlights generated!', 'success');
  } catch (err) {
    hideLoading();
    document.getElementById('emptyState').classList.remove('hidden');
    showToast(err.message, 'error', 6000);
  } finally {
    btn.disabled = false;
    btn.innerHTML = '🔍 Highlight';
  }
});

function renderHighlights(highlights) {
  const section = document.getElementById('highlightSection');
  const content = document.getElementById('highlightContent');
  const source = String(highlights || '').trim();

  if (!source) {
    content.innerHTML = '<em>No highlights were generated.</em>';
    section.classList.remove('hidden');
    section.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  }

  const escaped = escapeHtml(source);
  const html = escaped
    .replace(/&lt;mark&gt;/gi, '<mark>')
    .replace(/&lt;\/mark&gt;/gi, '</mark>')
    .replace(/\n/g, '<br/>');

  content.innerHTML = html || '<em>No highlights were generated.</em>';
  section.classList.remove('hidden');
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* Copy highlights */
document.getElementById('copyHighlightBtn').addEventListener('click', () => {
  const text = document.getElementById('highlightContent').innerText;
  navigator.clipboard.writeText(text).then(() => showToast('Copied to clipboard!', 'success'));
});

/* ═══════════════════════════════════════════════════════════════════════════
   QUIZ GENERATE
═══════════════════════════════════════════════════════════════════════════ */
document.getElementById('quizBtn').addEventListener('click', async () => {
  const notes = notesInput.value.trim();
  if (!notes || notes.length < 10) {
    showToast('Please enter at least 10 characters of notes.', 'error');
    return;
  }

  document.querySelector('[data-result-tab="results"]').click();

  const btn = document.getElementById('quizBtn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Generating…';
  showLoading(`Crafting ${numSlider.value} ${currentDifficulty} questions…`);

  try {
    const payload = {
      notes,
      difficulty: currentDifficulty,
      language: currentLanguage,
      num_questions: parseInt(numSlider.value),
    };
    if (currentNoteId) payload.note_id = currentNoteId;

    const data = await apiFetch('/quiz/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    });

    currentQuizId = data.quiz_id;
    score = { correct: 0, total: data.questions.length };
    hideLoading();
    renderQuiz(data.questions, data.difficulty, data.quiz_id);
    showToast(`Quiz ready — ${data.questions.length} questions!`, 'success');
  } catch (err) {
    hideLoading();
    document.getElementById('emptyState').classList.remove('hidden');
    showToast(err.message, 'error', 6000);
  } finally {
    btn.disabled = false;
    btn.innerHTML = '🧠 Generate Quiz';
  }
});

function renderQuiz(questions, difficulty, quizId) {
  const section   = document.getElementById('quizSection');
  const list      = document.getElementById('quizList');
  const scoreNum  = document.getElementById('scoreNum');
  const scoreDen  = document.getElementById('scoreDen');
  const scoreBar  = document.getElementById('scoreBar');
  const scorePct  = document.getElementById('scorePercent');

  score = { correct: 0, total: questions.length };
  scoreNum.textContent = 0;
  scoreDen.textContent = questions.length;
  scoreBar.style.width = '0%';
  scorePct.textContent = '0%';

  list.innerHTML = '';

  questions.forEach((q, idx) => {
    const card = document.createElement('div');
    card.className = 'quiz-card';
    card.style.animationDelay = `${idx * 60}ms`;

    const optionsHtml = q.options.map(opt => `
      <button class="quiz-option" data-label="${opt.label}" aria-label="Option ${opt.label}">
        <span class="opt-label">${opt.label}</span>
        <span>${opt.text}</span>
      </button>
    `).join('');

    card.innerHTML = `
      <div class="quiz-question-text">
        <span class="quiz-question-number">${idx + 1}</span>
        <span>${q.question}</span>
      </div>
      <div class="quiz-options">
        ${optionsHtml}
      </div>
      ${q.explanation ? `<div class="quiz-explanation" id="exp-${idx}">${q.explanation}</div>` : ''}
    `;

    // Option click handler
    card.querySelectorAll('.quiz-option').forEach(optBtn => {
      optBtn.addEventListener('click', () => {
        if (card.classList.contains('answered')) return; // already answered
        card.classList.add('answered');

        const chosen  = optBtn.dataset.label;
        const correct = q.correct_answer;
        const isRight = chosen === correct;

        card.querySelectorAll('.quiz-option').forEach(b => {
          b.classList.add('answered');
          if (b.dataset.label === correct) b.classList.add('correct');
        });
        if (!isRight) optBtn.classList.add('incorrect');

        if (isRight) {
          score.correct++;
          scoreNum.textContent = score.correct;
        }

        // Update progress bar
        const answeredCount = list.querySelectorAll('.quiz-card.answered').length;
        const pct = Math.round((answeredCount / questions.length) * 100);
        const scorePct2 = Math.round((score.correct / questions.length) * 100);
        scoreBar.style.width = `${scorePct2}%`;
        scorePct.textContent = `${scorePct2}%`;

        // Show explanation
        const exp = card.querySelector(`#exp-${idx}`);
        if (exp) exp.classList.add('show');
      });
    });

    list.appendChild(card);
  });

  section.classList.remove('hidden');
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ═══════════════════════════════════════════════════════════════════════════
   DOWNLOAD PDF
═══════════════════════════════════════════════════════════════════════════ */
document.getElementById('downloadPdfBtn').addEventListener('click', async () => {
  if (!currentQuizId) {
    showToast('Generate a quiz first!', 'error');
    return;
  }

  const btn = document.getElementById('downloadPdfBtn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Generating PDF…';

  try {
    const res = await fetch(`/quiz/${currentQuizId}/download`, {
      headers: { 'Authorization': `Bearer ${token}` },
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Download failed');
    }

    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = `study_buddy_quiz_${currentQuizId}.pdf`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast('PDF downloaded!', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '⬇️ Download PDF';
  }
});

/* ═══════════════════════════════════════════════════════════════════════════
   HISTORY
═══════════════════════════════════════════════════════════════════════════ */
let historyLoaded = false;
let notesHistoryList = [];

function formatDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

async function loadHistory() {
  if (historyLoaded) return;

  // Notes history
  const notesGrid    = document.getElementById('notesHistGrid');
  const notesLoading = document.getElementById('notesHistLoading');
  const notesEmpty   = document.getElementById('notesHistEmpty');

  notesLoading.classList.remove('hidden');
  try {
    const notes = await apiFetch('/notes/history?limit=50');
    notesHistoryList = notes;
    notesLoading.classList.add('hidden');

    if (notes.length === 0) {
      notesEmpty.classList.remove('hidden');
    } else {
      notesGrid.innerHTML = notes.map(n => `
        <div class="history-card" data-note-id="${n.id}">
          <div class="history-card-content" style="cursor: pointer;" title="${escapeHtml(n.title || '(untitled)')}">
            <div class="history-card-type note">📝 Note</div>
            <div class="history-card-title">${escapeHtml(n.title || '(untitled)')}</div>
            <div style="font-size:0.82rem; color: var(--clr-text-muted); margin-bottom: var(--space-2); line-height:1.5;">
              ${n.summary ? truncate(escapeHtml(n.summary), 100) : 'No summary yet.'}
            </div>
            <div class="history-card-meta">
              <span>🌐 ${escapeHtml(n.language)}</span>
              <span>📅 ${formatDate(n.created_at)}</span>
            </div>
          </div>
          <button class="btn btn-outline btn-sm mt-3 w-full btn-delete-note" onclick="deleteNoteFromHistory(this, ${n.id})" style="border-color: var(--clr-border); color: var(--clr-text-soft);">
            🗑️ Delete Note
          </button>
        </div>
      `).join('');

      notesGrid.querySelectorAll('.history-card').forEach(card => {
        const contentEl = card.querySelector('.history-card-content');
        if (contentEl) {
          contentEl.addEventListener('click', () => {
            const noteId = Number(card.dataset.noteId);
            const found = notesHistoryList.find(n => n.id === noteId);
            if (found) {
              openHistoryNote(found.id, found.title, found.content, found.summary, found.highlights);
            }
          });
        }
      });
    }
  } catch (err) {
    notesLoading.classList.add('hidden');
    showToast('Failed to load notes history.', 'error');
  }

  // Quizzes history
  const quizGrid    = document.getElementById('quizzesHistGrid');
  const quizLoading = document.getElementById('quizzesHistLoading');
  const quizEmpty   = document.getElementById('quizzesHistEmpty');

  quizLoading.classList.remove('hidden');
  try {
    const quizzes = await apiFetch('/quiz/history?limit=50');
    quizLoading.classList.add('hidden');

    if (quizzes.length === 0) {
      quizEmpty.classList.remove('hidden');
    } else {
      quizGrid.innerHTML = quizzes.map(q => `
        <div class="history-card" data-quiz-id="${q.id}">
          <div class="history-card-type quiz">🧠 Quiz</div>
          <div class="history-card-title">Quiz #${q.id}</div>
          <div style="display:flex; gap: var(--space-2); margin-bottom: var(--space-3); flex-wrap:wrap;">
            <span class="badge badge-${q.difficulty}">${q.difficulty.toUpperCase()}</span>
            <span class="badge badge-purple">${q.question_count} Qs</span>
            <span class="badge badge-purple">🌐 ${q.language}</span>
          </div>
          <div class="history-card-meta">
            <span>📅 ${formatDate(q.created_at)}</span>
          </div>
          <button class="btn btn-outline btn-sm mt-4 w-full" onclick="redownloadQuiz(this, ${q.id})">
            ⬇️ Download PDF
          </button>
        </div>
      `).join('');
    }
  } catch (err) {
    quizLoading.classList.add('hidden');
    showToast('Failed to load quiz history.', 'error');
  }

  historyLoaded = true;
}

function truncate(str, len) {
  const value = String(str || '');
  return value.length > len ? value.slice(0, len) + '…' : value;
}

function openHistoryNote(noteId, title, content, summary, highlights) {
  document.querySelector('[data-result-tab="results"]').click();
  document.getElementById('emptyState').classList.add('hidden');
  document.getElementById('notesInput').value = content || title || '';
  document.getElementById('notesInput').dispatchEvent(new Event('input'));
  currentNoteId = Number(noteId);
  if (summary) {
    renderSummary(summary);
    document.getElementById('highlightSection').classList.add('hidden');
  } else if (highlights) {
    renderHighlights(highlights);
    document.getElementById('summarySection').classList.add('hidden');
  } else {
    document.getElementById('summarySection').classList.add('hidden');
    document.getElementById('highlightSection').classList.add('hidden');
    document.getElementById('emptyState').classList.remove('hidden');
  }
  showToast('Opened saved note from history.', 'success');
}

async function redownloadQuiz(btn, quizId) {
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner spinner-dark"></span>';

  try {
    const res = await fetch(`/quiz/${quizId}/download`, {
      headers: { 'Authorization': `Bearer ${token}` },
    });
    if (!res.ok) throw new Error('Download failed');

    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = `study_buddy_quiz_${quizId}.pdf`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast('PDF downloaded!', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.innerHTML = '⬇️ Download PDF';
  }
}

async function deleteNoteFromHistory(btn, noteId) {
  if (!confirm("Are you sure you want to delete this note? This will also delete any quizzes generated from it.")) {
    return;
  }

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner spinner-dark"></span> Deleting…';

  try {
    const res = await fetch(`/notes/${noteId}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${token}` },
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Delete failed');
    }

    showToast('Note deleted successfully!', 'success');
    
    // Remove the card from UI
    const card = btn.closest('.history-card');
    if (card) card.remove();

    // Update local history array
    notesHistoryList = notesHistoryList.filter(n => n.id !== noteId);

    // If there are no notes left, show the empty state
    if (notesHistoryList.length === 0) {
      document.getElementById('notesHistEmpty').classList.remove('hidden');
    }
  } catch (err) {
    showToast(err.message, 'error');
    btn.disabled = false;
    btn.innerHTML = '🗑️ Delete Note';
  }
}
