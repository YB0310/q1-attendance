/* Q1 可视化前端：上传 → 计算 → 三类图表 → 筛选 → 导出 */
const files = { emp: null, punch: null, leave: null, trip: null };
const RULES = {
  emp: ['全员', '明细', '员工'],
  punch: ['打卡', '考勤'],
  leave: ['请假'],
  trip: ['出差']
};
let charts = {};

function $(id) { return document.getElementById(id); }
function setMsg(text, color) { $('msg').textContent = text; $('msg').style.color = color || '#dc2626'; }

function autoClassify(fileList) {
  Array.from(fileList).forEach(f => {
    const n = f.name.toLowerCase();
    for (const [key, keys] of Object.entries(RULES)) {
      if (keys.some(k => n.includes(k))) { setFile(key, f); break; }
    }
  });
}

function setFile(key, file) {
  if (!file) return;
  files[key] = file;
  const box = document.querySelector(`.drop[data-key="${key}"]`);
  box.classList.add('filled');
  box.querySelector('small').textContent = file.name;
  checkReady();
}

function checkReady() {
  const all = Object.values(files).every(Boolean);
  $('btnAnalyze').disabled = !all;
  $('status').textContent = all ? '4 个文件已就绪' : '等待上传（缺少 ' +
    Object.entries(files).filter(([k, v]) => !v).map(([k]) => k).join(', ') + '）';
}

document.querySelectorAll('.drop').forEach(box => {
  const key = box.dataset.key;
  const input = box.querySelector('input');
  box.addEventListener('click', () => input.click());
  input.addEventListener('change', e => setFile(key, e.target.files[0]));
  box.addEventListener('dragover', e => { e.preventDefault(); box.classList.add('over'); });
  box.addEventListener('dragleave', () => box.classList.remove('over'));
  box.addEventListener('drop', e => {
    e.preventDefault(); box.classList.remove('over');
    if (e.dataTransfer.files.length) setFile(key, e.dataTransfer.files[0]);
  });
});
document.body.addEventListener('dragover', e => e.preventDefault());
document.body.addEventListener('drop', e => e.preventDefault());

function initCharts() {
  charts.bar = echarts.init($('chartBar'));
  charts.pie = echarts.init($('chartPie'));
  charts.line = echarts.init($('chartLine'));
  window.addEventListener('resize', () => Object.values(charts).forEach(c => c.resize()));
}

function renderCharts(data) {
  const rows = data.by_branch || [];
  charts.bar.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['上午缺卡', '下午缺卡'], bottom: 0 },
    grid: { left: 60, right: 20, top: 20, bottom: 50 },
    xAxis: { type: 'category', data: rows.map(r => r.name), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value' },
    series: [
      { name: '上午缺卡', type: 'bar', data: rows.map(r => Number(r.am)), itemStyle: { color: '#1652f0' } },
      { name: '下午缺卡', type: 'bar', data: rows.map(r => Number(r.pm)), itemStyle: { color: '#38bdf8' } }
    ]
  });
  const am = Number(data.ratio?.am || 0), pm = Number(data.ratio?.pm || 0);
  charts.pie.setOption({
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie', radius: ['40%', '68%'],
      data: [
        { value: am, name: '上午缺卡', itemStyle: { color: '#f97316' } },
        { value: pm, name: '下午缺卡', itemStyle: { color: '#1652f0' } }
      ],
      label: { formatter: '{b}: {c} ({d}%)' }
    }]
  });
  const dates = data.by_date || [];
  charts.line.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['上午缺卡', '下午缺卡'], bottom: 0 },
    grid: { left: 50, right: 20, top: 20, bottom: 45 },
    xAxis: { type: 'category', data: dates.map(r => r.d) },
    yAxis: { type: 'value' },
    series: [
      { name: '上午缺卡', type: 'line', smooth: true, data: dates.map(r => Number(r.am)), itemStyle: { color: '#f97316' } },
      { name: '下午缺卡', type: 'line', smooth: true, data: dates.map(r => Number(r.pm)), itemStyle: { color: '#1652f0' } }
    ]
  });
}

function fillFilters() {
  const branches = [...new Set((window.__allRows || []).map(r => r['分公司']))].sort();
  const dates = [...new Set((window.__allRows || []).map(r => r['日期']))].sort();
  const fb = $('fBranch'), fd = $('fDate');
  fb.innerHTML = '<option value="">全部分公司</option>' + branches.map(b => `<option>${b}</option>`).join('');
  fd.innerHTML = '<option value="">全部日期</option>' + dates.map(d => `<option>${d}</option>`).join('');
}

function renderTable(rows) {
  const tb = $('tbl').querySelector('tbody');
  if (!rows.length) { tb.innerHTML = '<tr><td colspan="5" class="empty">无匹配记录</td></tr>'; return; }
  tb.innerHTML = rows.map(r => `<tr>
    <td>${r['分公司']}</td><td>${r['员工ID']}</td><td>${r['日期']}</td>
    <td class="${r['上午是否缺卡'] === '是' ? 'miss' : 'ok'}">${r['上午是否缺卡']}</td>
    <td class="${r['下午是否缺卡'] === '是' ? 'miss' : 'ok'}">${r['下午是否缺卡']}</td></tr>`).join('');
}

$('btnAnalyze').addEventListener('click', async () => {
  const fd = new FormData();
  Object.entries(files).forEach(([k, f]) => fd.append(k, f));
  $('btnAnalyze').disabled = true;
  $('status').textContent = '计算中...';
  setMsg('', '#64748b');
  try {
    const resp = await fetch('/api/analyze', { method: 'POST', body: fd });
    const json = await resp.json();
    if (json.code !== 0) throw new Error(json.message || '计算失败');
    const d = json.data;
    $('kRows').textContent = d.total_rows;
    $('kAm').textContent = d.am_missing;
    $('kPm').textContent = d.pm_missing;
    $('kBranch').textContent = d.branch_count;
    $('kEx').textContent = d.exemption_count;
    window.__allRows = d.preview || [];
    fillFilters();
    renderTable(window.__allRows);
    const c = await (await fetch('/api/charts')).json();
    if (c.code === 0) renderCharts(c.data);
    $('status').textContent = d.persisted ? '计算完成 · 已入库' : '计算完成 · 内存模式';
    setMsg('已完成，可筛选或导出结果', '#16a34a');
  } catch (e) {
    setMsg(e.message);
    $('status').textContent = '计算失败';
  } finally {
    checkReady();
  }
});

$('btnQuery').addEventListener('click', async () => {
  const q = new URLSearchParams({
    branch: $('fBranch').value, date: $('fDate').value,
    am: $('fAm').value, pm: $('fPm').value, keyword: $('fKeyword').value,
    size: 200
  });
  const res = await (await fetch('/api/records?' + q)).json();
  if (res.code === 0) { renderTable(res.data.rows); $('recCount').textContent = `命中 ${res.data.total} 条`; }
});

$('btnExport').addEventListener('click', () => { window.location.href = '/api/export'; });

initCharts();
checkReady();
