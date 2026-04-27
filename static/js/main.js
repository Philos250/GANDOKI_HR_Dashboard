/* RwandAir HR Dashboard — Core JS */

/* ── Sidebar toggle ──────────────────────────── */
function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('open');
  document.getElementById('sidebarOverlay').classList.toggle('open');
}

/* ── Number formatters ───────────────────────── */
function fmt(n, decimals = 0) {
  if (n == null || isNaN(n)) return '—';
  return Number(n).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function fmtUSD(n) {
  if (n == null || isNaN(n)) return '—';
  if (n >= 1_000_000) return '$' + (n / 1_000_000).toFixed(2) + 'M';
  if (n >= 1_000)     return '$' + (n / 1_000).toFixed(0) + 'K';
  return '$' + n;
}

/* ── Chart.js global defaults (light theme) ─── */
function applyChartDefaults() {
  if (!window.Chart) return;
  Chart.defaults.color = '#6B8BB5';
  Chart.defaults.font.family = "'Lato', sans-serif";
  Chart.defaults.font.size = 12;
  Chart.defaults.plugins.legend.labels.boxWidth = 10;
  Chart.defaults.plugins.legend.labels.padding = 16;
  Chart.defaults.plugins.tooltip.backgroundColor = '#0F2052';
  Chart.defaults.plugins.tooltip.borderColor = 'rgba(28,78,157,0.2)';
  Chart.defaults.plugins.tooltip.borderWidth = 1;
  Chart.defaults.plugins.tooltip.titleFont = { family: "'Lato', sans-serif", weight: '900' };
  Chart.defaults.plugins.tooltip.bodyFont  = { family: "'Lato', sans-serif" };
  Chart.defaults.plugins.tooltip.padding = 12;
  Chart.defaults.plugins.tooltip.cornerRadius = 8;
  Chart.defaults.scale.grid.color = 'rgba(28,78,157,0.06)';
  Chart.defaults.scale.border = { dash: [4, 4], color: 'transparent' };
  Chart.defaults.scale.ticks = { color: '#6B8BB5' };
}

document.addEventListener('DOMContentLoaded', applyChartDefaults);

/* ── Keyboard: Escape closes modal ──────────── */
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeModal();
});

/* ─────────────────────────────────────────────
   MODAL SYSTEM
   ───────────────────────────────────────────── */

/**
 * Open the global modal.
 * @param {string} title       - Header title text
 * @param {string} body        - Inner HTML for modal body
 * @param {string} [subtitle]  - Optional header subtitle
 * @param {boolean} [wide]     - Use wide panel (720px)
 * @param {string} [footer]    - Optional footer HTML (replaces default close btn)
 */
function openModal(title, body, subtitle = '', wide = false, footer = null) {
  const overlay = document.getElementById('globalModal');
  const panel   = document.getElementById('modalPanel');

  document.getElementById('modalTitle').textContent    = title;
  document.getElementById('modalSubtitle').textContent = subtitle;
  document.getElementById('modalBody').innerHTML       = body;

  if (footer) {
    document.getElementById('modalFooter').innerHTML = footer;
  } else {
    document.getElementById('modalFooter').innerHTML =
      '<button class="btn btn-ghost" onclick="closeModal()">Close</button>';
  }

  panel.classList.toggle('wide', wide);
  overlay.classList.add('open');
  document.body.style.overflow = 'hidden';
}

function closeModal() {
  document.getElementById('globalModal').classList.remove('open');
  document.body.style.overflow = '';
}

/* Click on overlay background closes modal */
document.getElementById('globalModal').addEventListener('click', function (e) {
  if (e.target === this) closeModal();
});

/* ─────────────────────────────────────────────
   KPI MODAL — used in index.html & workforce.html
   ───────────────────────────────────────────── */
const KPI_ICONS = {
  'Total Active Employees':    { icon: '👥', bg: 'rgba(28,78,157,0.08)',  note: 'Total employees currently on active payroll across all departments.' },
  'Overall Turnover Rate':     { icon: '📉', bg: 'rgba(230,57,70,0.08)',  note: 'Percentage of the workforce that left during the period. Industry average is 15%.' },
  'Total Departures':          { icon: '🚪', bg: 'rgba(245,158,11,0.08)', note: 'Number of employees who exited the organisation in the past 12 months.' },
  'Avg Time to Fill':          { icon: '⏱️', bg: 'rgba(28,78,157,0.08)',  note: 'Average calendar days from job posting to offer acceptance. Target is ≤ 42 days.' },
  'Engagement Score':          { icon: '💬', bg: 'rgba(135,207,46,0.1)',  note: 'Monthly pulse score on a 1–5 scale. Industry benchmark is 3.8.' },
  'Training Compliance':       { icon: '🎓', bg: 'rgba(135,207,46,0.1)',  note: 'Percentage of employees who have completed mandatory training. Target ≥ 80%.' },
  'High-Risk Employees':       { icon: '⚠️', bg: 'rgba(230,57,70,0.08)', note: 'Employees with a flight risk score ≥ 60. Requires immediate HR engagement.' },
  'First-Year Turnover':       { icon: '🔄', bg: 'rgba(245,158,11,0.08)', note: 'Attrition rate among employees with < 1 year of tenure. Industry avg is 18%.' },
  'Active Headcount':          { icon: '👥', bg: 'rgba(28,78,157,0.08)',  note: 'Total active employees at the selected department / period filter.' },
};

function openKpiModal(kpi) {
  const meta = KPI_ICONS[kpi.label] || { icon: '📊', bg: 'rgba(28,78,157,0.08)', note: '' };
  const val  = `${kpi.value}${kpi.unit || ''}`;

  const body = `
    <div class="modal-kpi-hero">
      <div class="modal-kpi-icon" style="background:${meta.bg}">${meta.icon}</div>
      <div>
        <div class="modal-kpi-label">${kpi.label}</div>
        <div class="modal-kpi-value">${val}</div>
        ${kpi.badge ? `<div class="kpi-badge ${kpi.badgeClass}" style="margin-top:10px">${kpi.badge}</div>` : ''}
      </div>
    </div>
    ${meta.note ? `<p style="font-size:13.5px;color:var(--text-body);line-height:1.7">${meta.note}</p>` : ''}
  `;

  openModal(kpi.label, body, 'KPI Detail');
}

/* ─────────────────────────────────────────────
   EMPLOYEE RISK MODAL — used in risk.html
   ───────────────────────────────────────────── */
function openEmployeeModal(r) {
  const initials = (r.First_Name[0] + r.Last_Name[0]).toUpperCase();
  const scoreColor = r.Risk_Category === 'High' ? 'var(--red)'
                   : r.Risk_Category === 'Medium' ? 'var(--amber)'
                   : 'var(--green)';

  const body = `
    <div class="modal-emp-header">
      <div class="modal-emp-avatar">${initials}</div>
      <div>
        <div style="font-size:18px;font-weight:900;color:var(--text-head)">${r.First_Name} ${r.Last_Name}</div>
        <div style="font-size:12px;color:var(--text-muted);margin-top:2px">${r.Employee_ID} · ${r.Job_Title}</div>
        <span class="risk-badge ${r.Risk_Category}" style="margin-top:8px">${r.Risk_Category} Risk</span>
      </div>
    </div>

    <div style="margin-bottom:20px">
      <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.1em;color:var(--text-muted);margin-bottom:8px">Flight Risk Score</div>
      <div style="display:flex;align-items:center;gap:12px">
        <div class="progress-track" style="flex:1;height:10px">
          <div class="progress-fill${r.Risk_Category === 'High' ? ' danger' : r.Risk_Category === 'Medium' ? ' warn' : ' green'}"
               style="width:${r.Flight_Risk_Score}%"></div>
        </div>
        <strong style="font-size:20px;font-weight:900;color:${scoreColor}">${r.Flight_Risk_Score}<span style="font-size:12px;font-weight:400;color:var(--text-muted)">/100</span></strong>
      </div>
    </div>

    <div class="modal-detail-grid">
      <div class="modal-detail-item">
        <div class="modal-detail-label">Department</div>
        <div class="modal-detail-value">${r.Department}</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Tenure</div>
        <div class="modal-detail-value">${r.Tenure_Years} years</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Salary</div>
        <div class="modal-detail-value">$${fmt(r.Salary)}</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Potential</div>
        <div class="modal-detail-value">
          <span class="risk-badge ${r.Potential}">${r.Potential}</span>
        </div>
      </div>
    </div>

    <div style="margin-top:16px;padding:14px;background:#FFF8E7;border:1px solid rgba(245,158,11,0.25);border-radius:var(--radius-sm)">
      <div style="font-size:12px;font-weight:700;color:#92680A;margin-bottom:4px">Recommended Action</div>
      <div style="font-size:13px;color:var(--text-body)">
        ${r.Risk_Category === 'High'
          ? 'Schedule a 1-on-1 retention conversation within 72 hours. Review salary vs. department benchmark and identify training gaps.'
          : r.Risk_Category === 'Medium'
          ? 'Include in the next quarterly engagement survey follow-up. Consider mentorship or development opportunities.'
          : 'No immediate action required. Continue regular check-ins to maintain engagement.'}
      </div>
    </div>
  `;

  openModal(`${r.First_Name} ${r.Last_Name}`, body, 'Employee Risk Profile');
}

/* ─────────────────────────────────────────────
   REQUISITION MODAL — used in recruitment.html
   ───────────────────────────────────────────── */
function openReqModal(r) {
  const body = `
    <div class="modal-detail-grid">
      <div class="modal-detail-item">
        <div class="modal-detail-label">Requisition ID</div>
        <div class="modal-detail-value">${r.Requisition_ID}</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Department</div>
        <div class="modal-detail-value">${r.Department}</div>
      </div>
      <div class="modal-detail-item" style="grid-column:span 2">
        <div class="modal-detail-label">Job Title</div>
        <div class="modal-detail-value">${r.Job_Title}</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Date Opened</div>
        <div class="modal-detail-value">${r.Date_Opened ? r.Date_Opened.split('T')[0] : '—'}</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Days Open</div>
        <div class="modal-detail-value" style="color:var(--red);font-size:18px">${r.Days_Open} days</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Applicants</div>
        <div class="modal-detail-value">${r.Applicants}</div>
      </div>
      <div class="modal-detail-item">
        <div class="modal-detail-label">Status</div>
        <div class="modal-detail-value"><span class="risk-badge High">Aged</span></div>
      </div>
    </div>

    <div style="margin-top:16px;padding:14px;background:#FFF5F5;border:1px solid rgba(230,57,70,0.2);border-radius:var(--radius-sm)">
      <div style="font-size:12px;font-weight:700;color:var(--red);margin-bottom:4px">⚠ Aging Alert</div>
      <div style="font-size:13px;color:var(--text-body)">
        This requisition has been open <strong>${r.Days_Open} days</strong> —
        ${Math.round(r.Days_Open - 42)} days over the 42-day industry benchmark.
        Escalate to hiring manager immediately and review candidate pipeline.
      </div>
    </div>
  `;

  openModal(r.Job_Title, body, `${r.Department} · Aged Requisition`);
}
