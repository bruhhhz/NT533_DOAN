/* =====================================================
   NT533 BenchTask — app.js (no task manager)
===================================================== */

const state = {
  tab:       'benchmark',
  logFilter: 'all',
};

document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  initTheme();
  initBenchmark();
  initLoadTest();
  initLogs();
  loadInfo();
  startStatsPolling();
});

// ── Theme toggle ────────────────────────────────────
function initTheme() {
  const btn  = document.getElementById('themeToggle');
  const icon = document.getElementById('themeIcon');
  const saved = localStorage.getItem('theme') || 'light';
  applyTheme(saved);

  btn.addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme');
    applyTheme(cur === 'dark' ? 'light' : 'dark');
  });

  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    localStorage.setItem('theme', t);
    // moon for light (click to go dark), sun for dark (click to go light)
    icon.innerHTML = t === 'dark' ? '&#9788;' : '&#9790;';
  }
}

// ── Tab switching ────────────────────────────────────
function initTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const tab = btn.dataset.tab;
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById('tab-' + tab).classList.add('active');
      state.tab = tab;
      if (tab === 'monitor') fetchStats();
      if (tab === 'logs')    loadLogs();
    });
  });
}

// ── Benchmark ────────────────────────────────────────
function initBenchmark() {
  const cpuSlider = document.getElementById('cpuN');
  cpuSlider.addEventListener('input', () => {
    document.getElementById('cpuNVal').textContent = Number(cpuSlider.value).toLocaleString('vi');
  });

  const ioSlider = document.getElementById('ioIter');
  ioSlider.addEventListener('input', () => {
    document.getElementById('ioIterVal').textContent = ioSlider.value;
  });

  document.getElementById('runCpu').addEventListener('click', () => runBench('cpu'));
  document.getElementById('runIo').addEventListener('click',  () => runBench('io'));
  document.getElementById('runMixed').addEventListener('click', () => runBench('mixed'));
}

async function runBench(type) {
  const btn = document.getElementById('run' + cap(type));
  const out = document.getElementById(type + 'Result');
  const origText = btn.textContent;

  btn.disabled = true;
  btn.textContent = 'Đang chạy...';

  const url = type === 'cpu'
    ? `/benchmark/cpu?n=${document.getElementById('cpuN').value}`
    : type === 'io'
    ? `/benchmark/io?iter=${document.getElementById('ioIter').value}`
    : '/benchmark/mixed';

  try {
    const t0  = performance.now();
    const res = await fetch(url);
    const rtt = (performance.now() - t0).toFixed(0);
    const d   = await res.json();
    const cls = d.duration_ms < 100 ? 'fast' : d.duration_ms > 500 ? 'slow' : '';

    let rows = `
      <div class="result-row">
        <span class="result-key">Thời gian xử lý (server)</span>
        <span class="result-val ${cls}">${d.duration_ms} ms</span>
      </div>
      <div class="result-row">
        <span class="result-key">Round-trip time (client)</span>
        <span class="result-val">${rtt} ms</span>
      </div>
      <div class="result-row">
        <span class="result-key">Môi trường</span>
        <span class="result-val">${d.environment}</span>
      </div>
    `;
    if (type === 'cpu')
      rows += `<div class="result-row"><span class="result-key">Số nguyên tố tìm được</span><span class="result-val">${d.prime_count?.toLocaleString('vi')}</span></div>`;
    if (type === 'io')
      rows += `<div class="result-row"><span class="result-key">Vòng lặp DB</span><span class="result-val">${d.iterations}</span></div>`;
    if (type === 'mixed')
      rows += `<div class="result-row"><span class="result-key">Hash (SHA-256)</span><span class="result-val">${d.hash}</span></div>`;

    out.innerHTML = rows;
    out.classList.remove('hidden');
    toast(`${type.toUpperCase()}: ${d.duration_ms} ms`, 'ok');
  } catch (e) {
    out.innerHTML = `<div class="result-row"><span class="result-val slow">Lỗi: ${e.message}</span></div>`;
    out.classList.remove('hidden');
    toast('Lỗi kết nối', 'err');
  } finally {
    btn.disabled = false;
    btn.textContent = origText;
  }
}

// ── Load Test ────────────────────────────────────────
function initLoadTest() {
  document.getElementById('runLoad').addEventListener('click', runLoadTest);
}

async function runLoadTest() {
  const users    = +document.getElementById('loadUsers').value;
  const reqs     = +document.getElementById('loadReqs').value;
  const endpoint = document.getElementById('loadEndpoint').value;
  const total    = users * reqs;
  const btn      = document.getElementById('runLoad');
  const progress = document.getElementById('loadProgress');
  const fill     = document.getElementById('progressFill');
  const label    = document.getElementById('progressLabel');
  const result   = document.getElementById('loadResult');

  btn.disabled = true;
  btn.textContent = 'Đang chạy...';
  progress.classList.remove('hidden');
  result.classList.add('hidden');
  fill.style.width = '0%';

  const durs = [], errs = [];
  let done = 0;

  const req = async () => {
    const t0 = performance.now();
    try {
      const r = await fetch(endpoint);
      if (!r.ok) errs.push(r.status);
      durs.push(performance.now() - t0);
    } catch { errs.push('err'); }
    done++;
    fill.style.width = Math.round(done / total * 100) + '%';
    label.textContent = `${done} / ${total} requests hoàn thành`;
  };

  const t0 = performance.now();
  for (let i = 0; i < reqs; i++) {
    await Promise.all(Array.from({ length: users }, req));
  }
  const elapsed = performance.now() - t0;

  durs.sort((a, b) => a - b);
  const avg = durs.reduce((s, v) => s + v, 0) / durs.length;
  const p50 = durs[Math.floor(durs.length * 0.5)];
  const p99 = durs[Math.floor(durs.length * 0.99)];
  const rps = (total / (elapsed / 1000)).toFixed(1);

  result.innerHTML = `
    <p class="result-summary">Hoàn thành ${total} requests trong ${(elapsed / 1000).toFixed(2)}s — Errors: ${errs.length}</p>
    <div class="stat-grid">
      <div class="stat-item"><div class="stat-num">${rps}</div><div class="stat-lbl">Req / sec</div></div>
      <div class="stat-item"><div class="stat-num">${avg.toFixed(0)} ms</div><div class="stat-lbl">Avg Latency</div></div>
      <div class="stat-item"><div class="stat-num">${p50?.toFixed(0)} ms</div><div class="stat-lbl">P50 Latency</div></div>
      <div class="stat-item"><div class="stat-num">${p99?.toFixed(0)} ms</div><div class="stat-lbl">P99 Latency</div></div>
    </div>
    <p class="note">Users: ${users} &nbsp;|&nbsp; Requests/user: ${reqs} &nbsp;|&nbsp; Endpoint: ${endpoint}</p>
  `;
  result.classList.remove('hidden');
  progress.classList.add('hidden');
  btn.disabled = false;
  btn.textContent = 'Chạy Load Test';
  toast(`${rps} req/s, avg ${avg.toFixed(0)} ms`, 'ok');
}

// ── Stats polling ─────────────────────────────────────
function startStatsPolling() {
  fetchStats();
  setInterval(fetchStats, 5000);
}

async function fetchStats() {
  try {
    const res = await fetch('/api/stats');
    const d   = await res.json();

    document.getElementById('hCpu').textContent = d.system.cpu_percent + '%';
    document.getElementById('hRam').textContent = d.system.memory_percent + '%';

    if (state.tab === 'monitor') {
      document.getElementById('mCpuVal').textContent = d.system.cpu_percent + '%';
      document.getElementById('mCpuBar').style.width = Math.min(d.system.cpu_percent, 100) + '%';

      document.getElementById('mRamVal').textContent    = d.system.memory_percent + '%';
      document.getElementById('mRamBar').style.width    = Math.min(d.system.memory_percent, 100) + '%';
      document.getElementById('mRamDetail').textContent = `${d.system.memory_used_mb} MB / ${d.system.memory_total_mb} MB đang sử dụng`;

      document.getElementById('mBmCount').textContent = (d.recent_benchmarks?.length || 0) + ' gần đây';

      const recent = d.recent_benchmarks || [];
      document.getElementById('mRecentTable').innerHTML = recent.slice(0, 5).map(l =>
        `<tr>
          <td>${l.endpoint}</td>
          <td>${l.duration_ms?.toFixed(1)} ms</td>
        </tr>`
      ).join('') || '<tr><td colspan="2">Chưa có</td></tr>';
    }
  } catch { /* silent */ }
}

async function loadInfo() {
  try {
    const res = await fetch('/info');
    const d   = await res.json();

    const chipEl = document.getElementById('envChip');
    chipEl.textContent = {
      vm:          'Virtual Machine',
      docker:      'Docker Container',
      serverless:  'Serverless (OpenFaaS)',
      development: 'Development',
    }[d.environment] || d.environment;

    document.getElementById('mEnvName').textContent = chipEl.textContent;
    document.getElementById('envTable').innerHTML = [
      ['App',      d.app],
      ['Version',  d.version],
      ['Platform', d.platform],
      ['Python',   d.python_version],
      ['Host',     d.hostname],
    ].map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join('');
  } catch { /* silent */ }
}

// ── Logs ─────────────────────────────────────────────
function initLogs() {
  document.querySelectorAll('.chip[data-logfilter]').forEach(chip => {
    chip.addEventListener('click', () => {
      document.querySelectorAll('.chip[data-logfilter]').forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      state.logFilter = chip.dataset.logfilter;
      loadLogs();
    });
  });
  document.getElementById('logRefresh').addEventListener('click', loadLogs);
}

async function loadLogs() {
  const tbody = document.getElementById('logBody');
  tbody.innerHTML = '<tr><td colspan="5" class="empty-cell">Đang tải...</td></tr>';
  try {
    const q   = state.logFilter !== 'all' ? `?endpoint=${encodeURIComponent(state.logFilter)}` : '';
    const res = await fetch('/api/benchmark-history' + q);
    const d   = await res.json();

    if (!d.logs?.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="empty-cell">Chưa có log nào</td></tr>';
      return;
    }
    tbody.innerHTML = d.logs.map(l => {
      const cls = l.duration_ms < 50 ? 'd-fast' : l.duration_ms > 300 ? 'd-slow' : 'd-mid';
      return `<tr>
        <td>${l.id}</td>
        <td>${l.endpoint}</td>
        <td class="${cls}">${l.duration_ms?.toFixed(2)}</td>
        <td>${l.environment}</td>
        <td>${fmtDate(l.timestamp)}</td>
      </tr>`;
    }).join('');
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="5" class="empty-cell" style="color:var(--red)">Lỗi: ${e.message}</td></tr>`;
  }
}

// ── Helpers ───────────────────────────────────────────
function toast(msg, type = 'info') {
  const stack = document.getElementById('toastStack');
  const el    = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 220); }, 3000);
}

function fmtDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('vi-VN', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
}

function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
