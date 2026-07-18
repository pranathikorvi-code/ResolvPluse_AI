/* ==========================================================================
   ResolvPulse AI — Tab Engine + Real PDF.js Extraction + Dynamic Analysis
   ========================================================================== */

'use strict';

// ── PDF.js worker ─────────────────────────────────────────────────────────────
if (typeof pdfjsLib !== 'undefined') {
    pdfjsLib.GlobalWorkerOptions.workerSrc =
        'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.4.120/pdf.worker.min.js';
}

// ── CUSP Agent: Dynamic Text Extraction Engine ───────────────────────────────
// No DEFAULT_INSIGHTS_HTML. Everything is derived live from the input text.

// ── DOM References ────────────────────────────────────────────────────────────

const processBtn = document.getElementById('process-btn');
const dataFeed = document.getElementById('data-feed');
const tokenInput = document.getElementById('hf-token');
const outputArea = document.getElementById('output-area');
const inputError = document.getElementById('input-error');
const copyBtn = document.getElementById('copy-btn');
const toggleToken = document.getElementById('toggle-token');
const btnContent = processBtn.querySelector('.btn-content');
const btnLoader = processBtn.querySelector('.btn-loader');
const uploadZone = document.getElementById('upload-zone');
const pdfInput = document.getElementById('pdf-input');
const uploadStatus = document.getElementById('upload-status');
const uploadFilename = document.getElementById('upload-filename');
const uploadClear = document.getElementById('upload-clear');
const feedSourceBadge = document.getElementById('feed-source-badge');
const successToast = document.getElementById('success-toast');
const toastClose = document.getElementById('toast-close');
const insightsBadge = document.getElementById('insights-badge');
const simulationMode = document.getElementById('simulation-mode');

// ── State ─────────────────────────────────────────────────────────────────────

let toastTimer = null;

// ── Tab Switching ─────────────────────────────────────────────────────────────

const tabBtns = document.querySelectorAll('.tab-btn');
const tabPanels = document.querySelectorAll('.tab-panel');

tabBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        const target = btn.dataset.tab;

        tabBtns.forEach(b => {
            b.classList.toggle('active', b.dataset.tab === target);
            b.setAttribute('aria-selected', b.dataset.tab === target ? 'true' : 'false');
        });

        tabPanels.forEach(p => {
            p.classList.toggle('active', p.id === `panel-${target}`);
        });

        // Dismiss the notification badge when insights tab is opened
        if (target === 'insights') insightsBadge.hidden = true;
    });
});

// ── Simulation Mode Control ──────────────────────────────────────────────────
if (simulationMode) {
    simulationMode.addEventListener('change', () => {
        renderDataset(simulationMode.value);
    });
}

// ── Toast Notification ────────────────────────────────────────────────────────

function showToast() {
    successToast.hidden = false;
    requestAnimationFrame(() => successToast.classList.add('show'));
    clearTimeout(toastTimer);
    toastTimer = setTimeout(hideToast, 5000);
}

function hideToast() {
    successToast.classList.remove('show');
    setTimeout(() => { successToast.hidden = true; }, 300);
}

toastClose.addEventListener('click', hideToast);

// ── Token visibility toggle ───────────────────────────────────────────────────

toggleToken.addEventListener('click', () => {
    const show = tokenInput.type === 'password';
    tokenInput.type = show ? 'text' : 'password';
    document.getElementById('eye-icon').innerHTML = show
        ? `<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"></path>
       <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"></path>
       <line x1="1" y1="1" x2="23" y2="23"></line>`
        : `<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
       <circle cx="12" cy="12" r="3"></circle>`;
});

// ── Copy button ───────────────────────────────────────────────────────────────

copyBtn.addEventListener('click', async () => {
    const text = outputArea.innerText || outputArea.textContent;
    if (!text) return;
    try {
        await navigator.clipboard.writeText(text);
    } catch {
        const ta = document.createElement('textarea');
        ta.value = text; ta.style.cssText = 'position:fixed;opacity:0';
        document.body.appendChild(ta); ta.select();
        document.execCommand('copy'); document.body.removeChild(ta);
    }
    const saved = copyBtn.innerHTML;
    copyBtn.textContent = '✓ Copied!';
    copyBtn.style.color = 'var(--color-ok)';
    setTimeout(() => { copyBtn.innerHTML = saved; copyBtn.style.color = ''; }, 2000);
});

// ── PDF Upload Logic ──────────────────────────────────────────────────────────

uploadZone.addEventListener('click', () => pdfInput.click());
uploadZone.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pdfInput.click(); }
});

uploadZone.addEventListener('dragover', e => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
uploadZone.addEventListener('drop', e => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file && file.name.toLowerCase().endsWith('.pdf')) loadPdf(file);
});

pdfInput.addEventListener('change', () => {
    if (pdfInput.files[0]) loadPdf(pdfInput.files[0]);
});

uploadClear.addEventListener('click', e => {
    e.stopPropagation();
    pdfInput.value = '';
    uploadStatus.hidden = true;
    feedSourceBadge.hidden = true;
    uploadZone.classList.remove('has-file');
    dataFeed.value = "Manager note: Foot traffic went crazy between 5 PM and 8 PM today. Sai wants a leave tomorrow, and compliance says we shouldn't breach overtime limits.";
});

// ── Real PDF Text Extraction via pdf.js ──────────────────────────────────────

async function loadPdf(file) {
    // Show loading state in the upload zone while extracting
    const originalInner = document.getElementById('upload-zone').innerHTML;
    uploadZone.innerHTML = `
    <div class="upload-zone-inner" style="pointer-events:none">
      <span class="upload-icon">⏳</span>
      <p class="upload-label">Reading PDF…</p>
      <p class="upload-sub">${file.name}</p>
    </div>`;
    uploadZone.style.pointerEvents = 'none';

    try {
        if (typeof pdfjsLib === 'undefined') {
            throw new Error('PDF.js library failed to load. Check your internet connection.');
        }

        const arrayBuffer = await file.arrayBuffer();
        const pdfDoc = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
        const pageTexts = [];

        for (let i = 1; i <= pdfDoc.numPages; i++) {
            const page = await pdfDoc.getPage(i);
            const content = await page.getTextContent();
            // Join items, preserving line breaks where the y-position changes significantly
            let lastY = null;
            const lines = [];
            content.items.forEach(item => {
                if (lastY !== null && Math.abs(item.transform[5] - lastY) > 5) {
                    lines.push('\n');
                }
                lines.push(item.str);
                lastY = item.transform[5];
            });
            pageTexts.push(lines.join(' ').replace(/ {2,}/g, ' ').trim());
        }

        const fullText = pageTexts.join('\n\n--- Page Break ---\n\n').trim();

        if (!fullText) {
            throw new Error('No readable text found in this PDF. It may be a scanned image-only document.');
        }

        // Populate textarea with actual extracted content
        dataFeed.value = fullText;

        // Show status badge
        uploadFilename.textContent = `${file.name} (${pdfDoc.numPages} page${pdfDoc.numPages > 1 ? 's' : ''})`;
        uploadStatus.hidden = false;
        feedSourceBadge.hidden = false;
        feedSourceBadge.textContent = `Extracted from PDF`;

        // Restore upload zone to its confirmed state
        uploadZone.innerHTML = `
      <input type="file" id="pdf-input" accept=".pdf" hidden aria-hidden="true" />
      <div class="upload-zone-inner">
        <span class="upload-icon">📄</span>
        <p class="upload-label">Click or drag &amp; drop a PDF</p>
        <p class="upload-sub">Invoices · Schedules · Store Logs</p>
      </div>`;
        uploadZone.classList.add('has-file');

        // Re-wire the new file input since we rebuilt the innerHTML
        document.getElementById('pdf-input').addEventListener('change', () => {
            const f = document.getElementById('pdf-input').files[0];
            if (f) loadPdf(f);
        });

    } catch (err) {
        // Restore upload zone on error
        uploadZone.innerHTML = originalInner;
        uploadZone.classList.remove('has-file');

        // Show error under the upload zone
        inputError.textContent = `PDF Read Error: ${err.message}`;
        inputError.hidden = false;
    } finally {
        uploadZone.style.pointerEvents = '';
    }
}

// ── Process Intelligence Button ───────────────────────────────────────────────

processBtn.addEventListener('click', () => {

    const text = dataFeed.value.trim();
    inputError.hidden = true;

    if (!text) {
        inputError.textContent = 'The data feed is empty. Please paste notes or upload a PDF.';
        inputError.hidden = false;
        dataFeed.focus();
        return;
    }

    // Loading state
    processBtn.disabled = true;
    btnContent.hidden = true;
    btnLoader.hidden = false;
    copyBtn.hidden = true;

    outputArea.innerHTML = `
    <div class="loading-state" role="status">
      <div class="loading-spinner-lg"></div>
      <p class="loading-text">Analysing operational data…</p>
    </div>`;

    setTimeout(() => {
        renderInsights(text);
        updateTrafficChart(text);   // recalculate chart every time
        processBtn.disabled = false;
        btnContent.hidden = false;
        btnLoader.hidden = true;
        copyBtn.hidden = false;

        // Show the insights-ready badge + toast
        insightsBadge.hidden = false;
        showToast();
    }, 1500);

});

// ═══════════════════════════════════════════════════════════════════════════════
// CUSP AGENT — Dynamic Text Scanning & Extraction Engine
// ═══════════════════════════════════════════════════════════════════════════════

/**
 * extractSignals(text)
 * Scans raw text and returns a structured signals object containing all
 * dynamically discovered entities: currency amounts, time blocks, names,
 * mode, absence alerts, peak hours, and more.
 */
function extractSignals(text) {
    const lower = text.toLowerCase();

    // ── 1. MODE DETECTION ─────────────────────────────────────────────────────
    const isHR = /\b(resume|cv|experience|applying|applicant|candidate|skills|qualification|education|degree|internship|objective|references|profile|employment|university)\b/i.test(text);
    const mode = isHR ? 'HR' : 'OPERATIONS';

    // ── 2. FINANCIAL NUMBERS (₹ prefix, or near keywords) ────────────────────
    const currencyMatches = [];
    // Match ₹ followed by digit groups (e.g. ₹1,200 or ₹8500)
    const rupeeRx = /₹\s?([\d,]+(?:\.\d{1,2})?)/g;
    let m;
    while ((m = rupeeRx.exec(text)) !== null) currencyMatches.push('₹' + m[1].replace(/,/g, ''));
    // Match numbers near variance/mismatch/discrepancy keywords
    const varianceRx = /(?:variance|mismatch|discrepancy|shortage|excess)[^\d₹]{0,30}([\d,]+(?:\.\d{1,2})?)/gi;
    while ((m = varianceRx.exec(text)) !== null) {
        const val = '₹' + m[1].replace(/,/g, '');
        if (!currencyMatches.includes(val)) currencyMatches.push(val);
    }
    // Match general "Rs." or "INR" amounts
    const rsRx = /(?:rs\.|inr)\s?([\d,]+(?:\.\d{1,2})?)/gi;
    while ((m = rsRx.exec(text)) !== null) {
        const val = '₹' + m[1].replace(/,/g, '');
        if (!currencyMatches.includes(val)) currencyMatches.push(val);
    }

    // ── 3. TIME BLOCKS ────────────────────────────────────────────────────────
    const timeMatches = [];
    // 24-hr: 17:00, 18:30 etc.
    const time24Rx = /\b([01]?\d|2[0-3]):([0-5]\d)\b/g;
    while ((m = time24Rx.exec(text)) !== null) {
        const h = parseInt(m[1], 10);
        const min = m[2];
        const suffix = h >= 12 ? 'PM' : 'AM';
        const h12 = h === 0 ? 12 : h > 12 ? h - 12 : h;
        timeMatches.push({ raw: m[0], hour24: h, label: `${h12}:${min} ${suffix}` });
    }
    // 12-hr: 5 PM, 6:30 PM, 5PM etc.
    const time12Rx = /\b(1[0-2]|[1-9])(?::([0-5]\d))?\s?(am|pm)\b/gi;
    while ((m = time12Rx.exec(text)) !== null) {
        const h12 = parseInt(m[1], 10);
        const min = m[2] || '00';
        const suffix = m[3].toUpperCase();
        const hour24 = suffix === 'PM' && h12 !== 12 ? h12 + 12 : (suffix === 'AM' && h12 === 12 ? 0 : h12);
        // Avoid duplicates from 24-hr match
        if (!timeMatches.some(t => t.hour24 === hour24)) {
            timeMatches.push({ raw: m[0], hour24, label: `${h12}:${min} ${suffix}` });
        }
    }
    // Deduplicate and sort by hour
    timeMatches.sort((a, b) => a.hour24 - b.hour24);

    // ── 4. PERSON NAMES ───────────────────────────────────────────────────────
    // Scan for capitalised single-word proper names (Title Case isolated words)
    // Exclude common English words that happen to be title-case
    const STOPWORDS = new Set([
        'Manager', 'Note', 'Foot', 'Traffic', 'Store', 'Shift', 'Staff', 'Leave', 'The', 'And',
        'For', 'But', 'She', 'His', 'Her', 'Their', 'This', 'That', 'With', 'From', 'Data',
        'Peak', 'Zone', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday',
        'January', 'February', 'March', 'April', 'June', 'July', 'August', 'September', 'October',
        'November', 'December', 'Page', 'Break', 'Team', 'Board', 'Floor', 'Lane', 'Lane',
        'Active', 'Today', 'Tomorrow', 'Please', 'Hello', 'Dear', 'Also', 'When', 'Should',
        'Would', 'Could', 'Might', 'Must', 'Will', 'Compliance', 'Overtime', 'Limit', 'Front',
        'End', 'Back', 'Report', 'Vendor', 'Invoice', 'Stock', 'Inventory', 'No', 'Yes'
    ]);
    const nameRx = /\b([A-Z][a-z]{2,14})\b/g;
    const rawNames = [];
    while ((m = nameRx.exec(text)) !== null) {
        if (!STOPWORDS.has(m[1]) && !rawNames.includes(m[1])) rawNames.push(m[1]);
    }
    // Also check for explicit "applicant:" or "candidate:" label
    const labeledNameRx = /(?:applicant|candidate|name|employee|staff)\s*[:\-]\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)/gi;
    const labeledNames = [];
    while ((m = labeledNameRx.exec(text)) !== null) labeledNames.push(m[1].trim());
    const allNames = [...new Set([...labeledNames, ...rawNames])].slice(0, 6);

    // ── 5. ABSENCE / LATE / LEAVE DETECTION ──────────────────────────────────
    const absenceAlerts = [];
    const absenceRx = /\b([A-Z][a-z]{2,14})\b[^.!?\n]{0,60}\b(leave|absent|absence|late|missing|sick|off|unexcused|not coming|won'?t be|won'?t come|holiday|personal day)\b/gi;
    while ((m = absenceRx.exec(text)) !== null) {
        if (!STOPWORDS.has(m[1])) absenceAlerts.push({ name: m[1], reason: m[2] });
    }
    // Reverse: keyword then name
    const absenceRxRev = /\b(leave|absent|absence|late|missing|sick|off|unexcused)\b[^.!?\n]{0,40}\b([A-Z][a-z]{2,14})\b/gi;
    while ((m = absenceRxRev.exec(text)) !== null) {
        if (!STOPWORDS.has(m[2]) && !absenceAlerts.some(a => a.name === m[2])) {
            absenceAlerts.push({ name: m[2], reason: m[1] });
        }
    }

    // ── 6. COMPLIANCE / OVERTIME RISK ────────────────────────────────────────
    const hasOvertime = /\b(overtime|ot\b|labour law|labor law|compliance|breach|threshold|cap|regulatory|restrict)\b/i.test(text);
    const hasRegisterIssue = /\b(register|till|cash|cashier|shortfall|discrepancy|mismatch|variance|error)\b/i.test(text);

    // ── 7. CUSTOMER COMPLAINTS ────────────────────────────────────────────────
    const complaints = [];
    const complaintRx = /\b([A-Z][a-z]{2,14})\b[^.!?\n]{0,80}\b(complaint|complain|issue|problem|angry|upset|waiting|waited|queue|long|delay|slow|rude)\b/gi;
    while ((m = complaintRx.exec(text)) !== null) {
        if (!STOPWORDS.has(m[1])) {
            const snippet = text.substring(m.index, m.index + Math.min(120, text.length - m.index)).replace(/\n/g, ' ').trim();
            if (!complaints.some(c => c.name === m[1])) complaints.push({ name: m[1], log: snippet });
        }
    }

    // ── 8. SKILL SETS (HR mode) ───────────────────────────────────────────────
    const skillRx = /\b(python|java|javascript|react|node|sql|excel|marketing|sales|finance|accounting|management|leadership|communication|design|figma|photoshop|machine learning|ml|ai|data|analysis|analytics|c\+\+|html|css|project management|agile|scrum|operations|logistics)\b/gi;
    const skills = [];
    while ((m = skillRx.exec(text)) !== null) {
        const s = m[1].trim();
        if (!skills.includes(s)) skills.push(s);
    }

    // ── 9. PEAK HOUR DETECTION for chart ─────────────────────────────────────
    // Find the single most prominent time spike mentioned near surge keywords
    const spikeRx = /(?:spike|surge|crazy|peak|rush|busiest|heavy|high traffic|crowded)[^.!?\n]{0,60}(?:(1[0-2]|[1-9])(?::([0-5]\d))?\s?(am|pm)|([01]?\d|2[0-3]):([0-5]\d))/gi;
    const spikeHours = [];
    while ((m = spikeRx.exec(text)) !== null) {
        let h24;
        if (m[4] !== undefined) {
            h24 = parseInt(m[4], 10); // 24-hr
        } else {
            const h12 = parseInt(m[1], 10);
            const suffix = (m[3] || '').toUpperCase();
            h24 = suffix === 'PM' && h12 !== 12 ? h12 + 12 : (suffix === 'AM' && h12 === 12 ? 0 : h12);
        }
        spikeHours.push(h24);
    }
    // Also honor explicit time mentions near foot traffic keywords
    const trafficRx = /(?:foot traffic|traffic|customers|volume)[^.!?\n]{0,80}(?:(1[0-2]|[1-9])(?::([0-5]\d))?\s?(am|pm))/gi;
    while ((m = trafficRx.exec(text)) !== null) {
        const h12 = parseInt(m[1], 10);
        const suffix = (m[3] || '').toUpperCase();
        const h24 = suffix === 'PM' && h12 !== 12 ? h12 + 12 : (suffix === 'AM' && h12 === 12 ? 0 : h12);
        if (!spikeHours.includes(h24)) spikeHours.push(h24);
    }

    return {
        mode,
        currencyMatches,
        timeMatches,
        allNames,
        absenceAlerts,
        hasOvertime,
        hasRegisterIssue,
        complaints,
        skills,
        spikeHours,
        labeledNames
    };
}

// ── Dynamic Insight Renderer ──────────────────────────────────────────────────

function renderInsights(text) {
    const sig = extractSignals(text);

    if (sig.mode === 'HR') {
        renderHRLayout(text, sig);
    } else {
        renderOpsLayout(text, sig);
    }
}

// ── HR Mode Layout ────────────────────────────────────────────────────────────

function renderHRLayout(text, sig) {
    const candidateName = sig.labeledNames[0] || sig.allNames[0] || 'Candidate';
    const skillList = sig.skills.length
        ? sig.skills.map(s => `<span class="skill-chip">${s}</span>`).join(' ')
        : '<em>No specific skills detected — review raw text.</em>';

    const otherNames = sig.allNames.filter(n => n !== candidateName);

    // Extract any lines that look like bullet points or experience entries
    const bulletLines = text.split(/\n|\.|;/).filter(l => l.trim().length > 15 && l.trim().length < 180);
    const topLines = bulletLines.slice(0, 5).map(l => `<li>${l.trim()}</li>`).join('');

    outputArea.innerHTML = `
    <div class="markdown-output agent-output">
      <div class="agent-mode-badge agent-badge-hr">🤖 CUSP AGENT · HR EVALUATION MODE</div>

      <h3>👤 APPLICANT PROFILE — <span style="color:var(--color-accent)">${candidateName}</span></h3>
      <div class="agent-block">
        <div class="agent-row"><span class="agent-label">Primary Candidate</span><span class="agent-value">${candidateName}</span></div>
        ${otherNames.length ? `<div class="agent-row"><span class="agent-label">Referenced Persons</span><span class="agent-value">${otherNames.join(', ')}</span></div>` : ''}
        ${sig.timeMatches.length ? `<div class="agent-row"><span class="agent-label">Temporal References</span><span class="agent-value">${sig.timeMatches.map(t => t.label).join(' · ')}</span></div>` : ''}
      </div>

      <h3>🧠 EXTRACTED SKILL MAP</h3>
      <div class="skill-chip-wrap">${skillList}</div>

      <h3>📋 PROFILE HIGHLIGHTS</h3>
      <ul class="agent-bullets">
        ${topLines || '<li>No structured bullet points found — paste a formatted CV for richer extraction.</li>'}
      </ul>

      ${sig.currencyMatches.length ? `
      <h3>💰 FINANCIAL / COMPENSATION SIGNALS</h3>
      <div class="agent-block">
        ${sig.currencyMatches.map(v => `<div class="agent-row"><span class="agent-label">Detected Figure</span><span class="agent-value agent-value-warn">${v}</span></div>`).join('')}
      </div>` : ''}

      <h3>⚙️ AGENT CONFIDENCE MATRIX</h3>
      <div class="confidence-grid">
        <div class="conf-item"><div class="conf-bar" style="--pct:${sig.skills.length > 4 ? 92 : sig.skills.length * 18}%"></div><span>Skill Coverage</span></div>
        <div class="conf-item"><div class="conf-bar" style="--pct:${sig.allNames.length > 0 ? 88 : 20}%"></div><span>Identity Resolution</span></div>
        <div class="conf-item"><div class="conf-bar" style="--pct:${topLines ? 74 : 30}%"></div><span>Experience Extraction</span></div>
      </div>
    </div>`;
}

// ── Operations Mode Layout ────────────────────────────────────────────────────

function renderOpsLayout(text, sig) {
    // ── Critical Risk block ───────────────────────────────────────────────────
    let criticalItems = '';
    if (sig.absenceAlerts.length) {
        sig.absenceAlerts.forEach(a => {
            criticalItems += `<li><strong>⚠️ Absence Alert — ${a.name}:</strong> Staff member flagged for <em>${a.reason}</em>. Immediate shift coverage required to prevent floor-level bottleneck.</li>`;
        });
    }
    if (sig.currencyMatches.length) {
        sig.currencyMatches.forEach(v => {
            criticalItems += `<li><strong>💸 Financial Discrepancy:</strong> Figure of <strong style="color:#fbbf24">${v}</strong> identified${sig.hasRegisterIssue ? ' on register/till' : ' in operational log'}. Audit trail recommended.</li>`;
        });
    }
    if (sig.hasOvertime) {
        criticalItems += `<li><strong>📋 Compliance Risk:</strong> Overtime or regulatory threshold language detected. Hard-cap enforcement required before end-of-shift.</li>`;
    }
    if (!criticalItems) {
        criticalItems = `<li>No critical risk signals detected in this feed. All parameters within nominal range.</li>`;
    }

    // ── Performance Insights block ────────────────────────────────────────────
    let perfItems = '';
    if (sig.timeMatches.length) {
        const peakTimes = sig.timeMatches.filter(t => sig.spikeHours.includes(t.hour24));
        const timeStr = peakTimes.length
            ? peakTimes.map(t => t.label).join(' → ')
            : sig.timeMatches.map(t => t.label).join(' · ');
        if (peakTimes.length) {
            perfItems += `<li><strong>📍 Traffic Spike Locked:</strong> Sustained customer volume compression isolated during <strong style="color:#fb923c">${timeStr}</strong>. Staffing model should surge-buffer ±1 hour around this window.</li>`;
        } else {
            perfItems += `<li><strong>🕐 Time References Detected:</strong> Operational windows noted at ${timeStr}. No explicit spike confirmed.</li>`;
        }
    } else {
        perfItems += `<li>Traffic flow operating within nominal baseline parameters. No time-specific surge detected in feed.</li>`;
    }
    if (sig.allNames.length > 2) {
        perfItems += `<li><strong>👥 Personnel Count:</strong> ${sig.allNames.length} individuals cross-referenced in this feed — ${sig.allNames.join(', ')}.</li>`;
    }

    // ── Customer Interaction Audit block ─────────────────────────────────────
    let auditItems = '';
    if (sig.complaints.length) {
        sig.complaints.forEach(c => {
            auditItems += `<li><strong>${c.name}:</strong> <em>"${c.log}…"</em></li>`;
        });
    } else {
        auditItems = `<li>No customer interaction anomalies flagged in this dataset. Sentiment log appears clean.</li>`;
    }

    // ── Action Plan block ─────────────────────────────────────────────────────
    let actionItems = '';
    if (sig.absenceAlerts.length) {
        sig.absenceAlerts.forEach(a => {
            actionItems += `<li><strong>Shift Cover:</strong> Mobilise relief staff to cover ${a.name}'s ${a.reason} slot immediately.</li>`;
        });
    }
    if (sig.currencyMatches.length) {
        actionItems += `<li><strong>Financial Review:</strong> Request EOD register reconciliation for ${sig.currencyMatches.join(', ')} variance figure(s).</li>`;
    }
    if (sig.hasOvertime) {
        actionItems += `<li><strong>Overtime Cap:</strong> Enforce hard-stop at regulatory threshold. Notify floor supervisor before last shift slot.</li>`;
    }
    if (!actionItems) {
        actionItems = `<li>Continue standard operational protocol. No corrective actions required at this time.</li>`;
    }

    outputArea.innerHTML = `
    <div class="markdown-output agent-output">
      <div class="agent-mode-badge agent-badge-ops">🤖 CUSP AGENT · OPERATIONS INTELLIGENCE MODE</div>

      <h3>🚨 CRITICAL RISK DETECTED</h3>
      <ul class="agent-bullets agent-bullets-warn">${criticalItems}</ul>

      <h3>📈 PERFORMANCE INSIGHTS</h3>
      <ul class="agent-bullets">${perfItems}</ul>

      <h3>🦺 CUSTOMER INTERACTION AUDIT</h3>
      <ul class="agent-bullets">${auditItems}</ul>

      <h3>✅ ACTION PLAN</h3>
      <ol class="agent-bullets">${actionItems}</ol>

      ${sig.allNames.length ? `
      <h3>🧩 ENTITY REGISTRY</h3>
      <div class="agent-block">
        <div class="agent-row"><span class="agent-label">Personnel Detected</span><span class="agent-value">${sig.allNames.join(', ')}</span></div>
        ${sig.timeMatches.length ? `<div class="agent-row"><span class="agent-label">Time Windows</span><span class="agent-value">${sig.timeMatches.map(t => t.label).join(' · ')}</span></div>` : ''}
        ${sig.currencyMatches.length ? `<div class="agent-row"><span class="agent-label">Financial Figures</span><span class="agent-value agent-value-warn">${sig.currencyMatches.join(', ')}</span></div>` : ''}
      </div>` : ''}
    </div>`;
}

// ═══════════════════════════════════════════════════════════════════════════════
// Foot Traffic Chart — Fully Dynamic, Signal-Driven Bar Rendering
// ═══════════════════════════════════════════════════════════════════════════════

// Chart maps: index 0 = 8 AM, 1 = 9 AM … 14 = 10 PM
// SVG baseline: y=242 = 0%, chart height = 222px (y=20 = 100%)
const CHART_TOTAL_H = 222;   // pixel height for 100%
const CHART_BASE_Y = 242;   // SVG y at 0%

/**
 * percentToBar(pct) — converts a 0-100 percentage to SVG [y, height]
 */
function percentToBar(pct) {
    const clamped = Math.max(0, Math.min(100, pct));
    const h = Math.round((clamped / 100) * CHART_TOTAL_H);
    const y = CHART_BASE_Y - h;
    return [y, h];
}

/**
 * buildDynamicBarData(spikeHours)
 * Returns an array of 15 objects [{pct, isPeak}] for bars 8AM–10PM.
 * If spike hours are detected, those bars are set to 95%, surrounding
 * bars taper dynamically, and all others drop to 10%.
 */
function buildDynamicBarData(spikeHours) {
    // Chart slot hours: 8,9,10,11,12,13,14,15,16,17,18,19,20,21,22
    const SLOT_HOURS = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22];
    const barData = SLOT_HOURS.map(h => ({ hour: h, pct: 10, isPeak: false }));

    if (spikeHours.length === 0) {
        // No spike detected — gentle random-ish normal day curve
        const NORMAL_PCT = [12, 22, 35, 42, 55, 60, 52, 48, 38, 28, 20, 14, 10, 8, 5];
        barData.forEach((b, i) => { b.pct = NORMAL_PCT[i] || 10; });
        return barData;
    }

    // Mark explicit spike bars and their immediate neighbours
    spikeHours.forEach(sh => {
        const idx = SLOT_HOURS.indexOf(sh);
        if (idx === -1) return;
        barData[idx].pct = 95;
        barData[idx].isPeak = true;
        // Taper neighbours
        if (idx - 1 >= 0) { barData[idx - 1].pct = Math.max(barData[idx - 1].pct, 72); barData[idx - 1].isPeak = true; }
        if (idx - 2 >= 0) { barData[idx - 2].pct = Math.max(barData[idx - 2].pct, 48); }
        if (idx + 1 < 15) { barData[idx + 1].pct = Math.max(barData[idx + 1].pct, 80); barData[idx + 1].isPeak = true; }
        if (idx + 2 < 15) { barData[idx + 2].pct = Math.max(barData[idx + 2].pct, 45); }
        if (idx + 3 < 15) { barData[idx + 3].pct = Math.max(barData[idx + 3].pct, 25); }
    });

    return barData;
}

/**
 * updateTrafficChart(text)
 * Called after Process Intelligence click. Extracts signals and drives the chart.
 */
function updateTrafficChart(text) {
    const sig = extractSignals(text);
    _lastSig = sig; // cache for simulationMode change

    if (sig.mode === 'HR' || sig.spikeHours.length === 0 && !/(traffic|foot|customer|volume|rush|busy)/i.test(text)) {
        // HR mode or no traffic content at all → flat / nominal
        if (simulationMode) simulationMode.value = 'dataset-b';
        renderDynamicChart([], sig);
    } else {
        if (simulationMode) simulationMode.value = 'dataset-a';
        renderDynamicChart(sig.spikeHours, sig);
    }
}

let _lastSig = null; // persists signals for manual simulation-mode changes

/**
 * renderDynamicChart(spikeHours, sig)
 * Builds bar heights from detected spike hours, updates SVG, metric cards.
 */
function renderDynamicChart(spikeHours, sig) {
    const barData = buildDynamicBarData(spikeHours);
    const bars = document.querySelectorAll('#panel-traffic .bar-fill');

    // ── Update SVG bars ───────────────────────────────────────────────────────
    bars.forEach((bar, i) => {
        const bd = barData[i] || { pct: 10, isPeak: false };
        const [y, h] = percentToBar(bd.pct);
        bar.setAttribute('y', y);
        bar.setAttribute('height', Math.max(h, 2)); // always at least 2px visible
        bar.setAttribute('fill', bd.isPeak ? 'url(#peakGrad)' : 'url(#normalGrad)');
        // Update tooltip
        const titleEl = bar.querySelector('title');
        const LABELS = ['8A', '9A', '10A', '11A', '12P', '1P', '2P', '3P', '4P', '5P', '6P', '7P', '8P', '9P', '10P'];
        if (titleEl) titleEl.textContent = `${LABELS[i] || i}: ${Math.round(bd.pct)}%${bd.isPeak ? ' 🔴 PEAK' : ''}`;

        // Replay CSS grow animation
        bar.classList.remove('bar-fill');
        void bar.getBoundingClientRect();
        bar.classList.add('bar-fill');
    });

    // ── Peak zone overlay & label ─────────────────────────────────────────────
    const hasPeak = barData.some(b => b.isPeak);
    const svg = document.querySelector('#panel-traffic .traffic-svg');
    const peakZone = svg ? svg.querySelector('rect:not(.bar-fill)') : null;
    const peakLabel = svg ? svg.querySelector('.chart-peak-label') : null;
    if (peakZone) peakZone.style.opacity = hasPeak ? '1' : '0';
    if (peakLabel) peakLabel.style.opacity = hasPeak ? '1' : '0';

    // ── Metric cards ──────────────────────────────────────────────────────────
    const grid = document.querySelector('#panel-traffic .metric-grid');
    if (!grid) return;

    if (!hasPeak) {
        // No peak — flat / HR mode
        const modeLabel = (sig && sig.mode === 'HR') ? 'HR Profile Mode — No Traffic Data' : 'No Surge Detected — Baseline Normal';
        grid.innerHTML = `
          <div class="metric-card metric-time">
            <div class="metric-icon">✅</div>
            <div class="metric-value">${modeLabel}</div>
            <div class="metric-label">Peak Traffic Window</div>
          </div>
          <div class="metric-card">
            <div class="metric-icon">📉</div>
            <div class="metric-value">~${Math.round(barData.reduce((s, b) => s + b.pct, 0) / barData.length)}%
              <span class="metric-tag" style="background:rgba(52,211,153,.15);color:#34d399;border-color:rgba(52,211,153,.3)">Normal</span>
            </div>
            <div class="metric-label">Avg. Hourly Density Index</div>
          </div>
          <div class="metric-card metric-staff">
            <div class="metric-icon">🏪</div>
            <div class="metric-value">1 Lane Active</div>
            <div class="metric-label">Recommended Front-End Cashiers</div>
          </div>`;
    } else {
        // Dynamic peak mode
        const peakBars = barData.filter(b => b.isPeak);
        const maxPct = Math.round(Math.max(...peakBars.map(b => b.pct)));
        const SLOT_LABELS = { 8: '8 AM', 9: '9 AM', 10: '10 AM', 11: '11 AM', 12: '12 PM', 13: '1 PM', 14: '2 PM', 15: '3 PM', 16: '4 PM', 17: '5 PM', 18: '6 PM', 19: '7 PM', 20: '8 PM', 21: '9 PM', 22: '10 PM' };
        const peakStart = SLOT_LABELS[Math.min(...peakBars.map(b => b.hour))] || '';
        const peakEnd = SLOT_LABELS[Math.max(...peakBars.map(b => b.hour))] || '';
        const laneRec = maxPct > 85 ? '4–5 Lanes' : maxPct > 65 ? '3 Lanes' : '2 Lanes';
        grid.innerHTML = `
          <div class="metric-card metric-time">
            <div class="metric-icon">⏱️</div>
            <div class="metric-value">${peakStart} – ${peakEnd} Peak</div>
            <div class="metric-label">Detected Surge Window</div>
          </div>
          <div class="metric-card metric-density">
            <div class="metric-icon">🔴</div>
            <div class="metric-value">${maxPct}% <span class="metric-tag">High Volatility</span></div>
            <div class="metric-label">Peak Density Index</div>
          </div>
          <div class="metric-card metric-staff">
            <div class="metric-icon">🏪</div>
            <div class="metric-value">${laneRec} Active</div>
            <div class="metric-label">Recommended Front-End Cashiers</div>
          </div>`;
    }
}

/**
 * renderDataset(mode)  — called by the Simulation Mode <select> dropdown.
 * Re-uses the last known signals so the dropdown still works manually.
 */
function renderDataset(mode) {
    const isDatasetA = mode === 'dataset-a';
    const sig = _lastSig || { mode: isDatasetA ? 'OPERATIONS' : 'HR', spikeHours: [] };
    if (isDatasetA) {
        // Force a representative 5–8 PM spike if no real spike was captured
        const spikes = sig.spikeHours.length ? sig.spikeHours : [17, 18, 19, 20];
        renderDynamicChart(spikes, sig);
    } else {
        renderDynamicChart([], sig);
    }
}