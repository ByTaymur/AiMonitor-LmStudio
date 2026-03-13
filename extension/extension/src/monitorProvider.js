const vscode = require('vscode');

class MonitorViewProvider {
  constructor(context) {
    this._ctx = context;
    this._view = null;
  }

  resolveWebviewView(webviewView) {
    this._view = webviewView;
    webviewView.webview.options = {
      enableScripts: true,
      localResourceRoots: [this._ctx.extensionUri]
    };
    const cfg = vscode.workspace.getConfiguration('lmstudio');
    const remoteIp = cfg.get('remoteIp') || '192.168.1.100';
    webviewView.webview.html = this._getHtml(webviewView.webview, remoteIp);
    webviewView.webview.onDidReceiveMessage(async msg => {
      if (msg.type === 'saveIp') {
        await vscode.workspace.getConfiguration('lmstudio').update('remoteIp', msg.ip, vscode.ConfigurationTarget.Global);
        vscode.window.showInformationMessage('IP kaydedildi: ' + msg.ip);
      }
    });
  }

  _getHtml(webview, remoteIp) {
    const nonce = getNonce();
    return `<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Server Monitor</title>
<style nonce="${nonce}">
:root{--bg:#0a0d14;--card:#0d1117;--border:#1e2a3a;--text:#c9d1d9;--acc:#58a6ff;--ok:#22c55e;--warn:#f59e0b;--err:#ef4444;--pur:#8b5cf6}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Courier New',monospace;font-size:11px;background:var(--bg);color:var(--text);padding:8px;overflow-x:hidden}
::-webkit-scrollbar{width:4px}::-webkit-scrollbar-track{background:var(--bg)}::-webkit-scrollbar-thumb{background:var(--border)}
h3{font-size:10px;color:var(--acc);letter-spacing:2px;text-transform:uppercase;margin-bottom:8px;font-weight:700}
h4{font-size:9px;color:#4a5568;letter-spacing:2px;text-transform:uppercase;margin-bottom:6px;border-bottom:1px solid #1e2a3a;padding-bottom:3px}
.card{background:var(--card);border:1px solid var(--border);border-radius:4px;padding:12px;margin-bottom:8px}
.row{display:flex;justify-content:space-between;align-items:center;margin-bottom:5px}
.lbl{font-size:9px;color:#4a5568;text-transform:uppercase;letter-spacing:1px}
.bar{height:6px;background:#1a1f2e;border-radius:3px;overflow:hidden;margin-top:2px;margin-bottom:4px;position:relative}
.bf{position:absolute;top:0;left:0;height:100%;border-radius:3px;transition:width 0.8s ease}
.tabs{display:flex;gap:4px;margin-bottom:12px}
.tab{padding:6px 8px;font-size:10px;cursor:pointer;letter-spacing:1px;text-transform:uppercase;border:1px solid var(--border);background:transparent;color:#4a5568;border-radius:2px;flex:1;text-align:center}
.tab.active{background:#0d1929;color:var(--acc);border-color:var(--acc)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;flex-shrink:0}
.dot-ok{background:var(--ok);box-shadow:0 0 6px var(--ok)}.dot-warn{background:var(--warn);box-shadow:0 0 6px var(--warn)}.dot-err{background:var(--err);box-shadow:0 0 6px var(--err)}
.ok{color:var(--ok)}.er{color:var(--err)}.wr{color:var(--warn)}
.bdg{font-size:8px;padding:1px 5px;border-radius:2px;letter-spacing:1px;font-weight:700}
.bdg-ok{background:#052e16;color:var(--ok);border:1px solid #166534}
.bdg-warn{background:#1c1300;color:var(--warn);border:1px solid #713f12}
.bdg-err{background:#1c0a0a;color:var(--err);border:1px solid #7f1d1d}
.bdg-blue{background:#0d1929;color:var(--acc);border:1px solid #1e3a5f}
.bdg-pur{background:#1e1040;color:var(--pur);border:1px solid #4c1d95}
input[type="text"],select{width:100%;padding:5px;background:#000;color:#fff;border:1px solid var(--border);border-radius:3px;margin-bottom:5px;font-family:inherit;font-size:11px}
select option{background:#0d1117}
button{width:100%;padding:6px;background:var(--border);color:#fff;border:none;border-radius:3px;cursor:pointer;font-family:inherit;font-size:10px;text-transform:uppercase;margin-bottom:4px;font-weight:700;letter-spacing:1px}
button:hover{filter:brightness(1.4)}
.btn-sm{padding:3px 8px;width:auto;margin:0;font-size:9px;display:inline-block}
.btn-ok{background:#052e16;color:var(--ok)}
.btn-danger{background:#3d0b0b;color:var(--err)}
.btn-blue{background:#0d1929;color:var(--acc)}
.btn-pur{background:#1e1040;color:var(--pur)}
.btn-grey{background:#1a1f2e;color:#8b949e}
.split2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.log-line{font-size:10px;padding:3px 0;border-bottom:1px solid var(--card);display:flex;gap:8px}
.model-row{padding:8px;border-bottom:1px solid var(--border)}
.model-row:last-child{border-bottom:none}
.model-row-top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.model-cfg{background:#060a10;border:1px solid #1e2a3a;border-radius:3px;padding:8px;margin-top:6px}
.cfg-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:6px}
.cfg-lbl{font-size:9px;color:#4a5568;margin-bottom:3px;text-transform:uppercase;letter-spacing:1px}
@keyframes blink{0%,100%{opacity:1}50%{opacity:0}}
@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
.spin{display:inline-block;animation:spin 1s linear infinite}
</style>
</head>
<body>

<div style="display:flex;justify-content:space-between;border-bottom:1px solid var(--border);padding-bottom:10px;margin-bottom:12px">
  <div>
    <h3>⬡ AI SERVER MONITOR</h3>
    <div style="font-size:10px;color:#4a5568;letter-spacing:2px">RX 7900 XTX · ROCm · Ubuntu</div>
  </div>
  <div style="text-align:right">
    <div style="display:flex;align-items:center;gap:6px;font-size:10px;justify-content:flex-end">
      <div id="conn-dot" class="dot dot-err"></div>
      <span id="conn-text" class="er">BAĞLANTI YOK</span>
    </div>
    <div id="clock" style="font-size:11px;color:var(--ok);margin-top:4px">00:00:00<span style="animation:blink 1s step-start infinite">_</span></div>
  </div>
</div>

<div class="card" style="border-color:#1e3a5f;display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;padding:10px 12px">
  <div style="flex:1;min-width:0">
    <div style="font-size:9px;color:#4a5568;letter-spacing:2px;text-transform:uppercase;display:flex;align-items:center;gap:8px">
      AKTİF MODEL <span id="lm-status-badge" class="bdg" style="background:#161b22;color:#8b949e">BEKLENİYOR</span>
    </div>
    <div id="active-model-name" style="font-size:13px;color:var(--acc);font-weight:700;margin-top:3px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">Yüklü model yok</div>
  </div>
  <div style="display:flex;gap:5px;flex-shrink:0;margin-left:10px">
    <button class="btn-sm btn-ok" id="btn-lms-start">▶ LMS</button>
    <button class="btn-sm btn-danger" id="btn-lms-stop">■ DUR</button>
  </div>
</div>

<div class="tabs">
  <div class="tab active" id="tab0" onclick="switchTab(0)">⬡ Dash</div>
  <div class="tab" id="tab1" onclick="switchTab(1)">⊞ Model</div>
  <div class="tab" id="tab2" onclick="switchTab(2)">⚙ Ayar</div>
  <div class="tab" id="tab3" onclick="switchTab(3)">▤ Log</div>
</div>

<!-- TAB 0: DASHBOARD -->
<div id="view0">
  <div class="card" style="padding:0;overflow:hidden;background:#05080f;margin-bottom:8px">
    <h4 style="margin:10px 12px 8px;color:var(--text)">CANLI GPU İZLEME</h4>
    <div style="display:flex;gap:14px;padding:0 12px;font-size:9px;color:#8b949e;margin-bottom:8px">
      <span><span style="display:inline-block;width:8px;height:2px;background:var(--ok);vertical-align:middle;margin-right:3px"></span>Yük%</span>
      <span><span style="display:inline-block;width:8px;height:2px;background:#ef4444;vertical-align:middle;margin-right:3px"></span>Isı°C</span>
      <span><span style="display:inline-block;width:8px;height:2px;background:var(--warn);vertical-align:middle;margin-right:3px"></span>GüçW</span>
      <span><span style="display:inline-block;width:8px;height:2px;background:var(--acc);vertical-align:middle;margin-right:3px"></span>VRAM%</span>
    </div>
    <canvas id="gpuChart" width="400" height="120" style="width:100%;height:120px;display:block"></canvas>
  </div>

  <div class="card" style="margin-bottom:8px">
    <h4>SİSTEM YÜKÜ</h4>
    <div style="display:flex;flex-direction:column;gap:10px">
      <div>
        <div class="row" style="margin-bottom:3px">
          <span style="font-size:10px;color:#c9d1d9">CPU</span>
          <div style="display:flex;gap:10px;font-size:11px;font-weight:700">
            <span id="vd-cu" class="ok">—%</span>
            <span id="vd-ctemp" style="color:var(--err)">—</span>
          </div>
        </div>
        <div class="bar"><div id="bd-cu" class="bf" style="width:0%;background:var(--ok)"></div></div>
      </div>
      <div>
        <div class="row" style="margin-bottom:3px">
          <span style="font-size:10px;color:#c9d1d9">GPU</span>
          <div style="display:flex;gap:10px;font-size:11px;font-weight:700">
            <span id="vd-gu2" style="color:var(--acc)">—%</span>
            <span id="vd-gtemp2" style="color:var(--err)">—</span>
          </div>
        </div>
        <div class="bar"><div id="bd-gu2" class="bf" style="width:0%;background:var(--acc)"></div></div>
      </div>
      <div>
        <div class="row" style="margin-bottom:3px">
          <span style="font-size:10px;color:#c9d1d9">RAM</span>
          <div style="display:flex;gap:10px;font-size:11px;font-weight:700">
            <span id="vd-ru" style="color:#58a6ff">—%</span>
            <span id="vd-rmb" style="color:#8b949e">—</span>
          </div>
        </div>
        <div class="bar"><div id="bd-ru" class="bf" style="width:0%;background:#58a6ff"></div></div>
      </div>
    </div>
  </div>

  <div class="card">
    <h4>GPU DONANIM DETAYLARI</h4>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
      <div class="row" style="margin:0"><span class="lbl">Fan</span><span id="g-fan" style="font-weight:700;color:#c9d1d9">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">Isı Edge</span><span id="g-tedge" style="font-weight:700;color:var(--err)">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">Güç</span><span id="g-pow" style="font-weight:700;color:var(--warn)">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">Isı Junction</span><span id="g-tjunc" style="font-weight:700;color:var(--err)">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">Voltaj</span><span id="g-volt" style="font-weight:700;color:#d2a8ff">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">Isı Memory</span><span id="g-tmem" style="font-weight:700;color:var(--err)">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">VRAM</span><span id="g-vram" style="font-weight:700;color:var(--ok)">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">GPU Clk</span><span id="g-sclk" style="font-weight:700;color:#79c0ff">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">Kullanım</span><span id="g-act" style="font-weight:700;color:var(--ok)">—</span></div>
      <div class="row" style="margin:0"><span class="lbl">Mem Clk</span><span id="g-mclk" style="font-weight:700;color:#ff7b72">—</span></div>
    </div>
  </div>

  <div class="card" style="padding:5px;display:flex;justify-content:space-around;background:#05080f">
    <div><span class="lbl" style="margin-right:6px">Metrics</span><span id="st-hw" class="er" style="font-weight:700">✗ YOK</span></div>
    <div><span class="lbl" style="margin-right:6px">LMS API</span><span id="st-lm" class="er" style="font-weight:700">✗ YOK</span></div>
  </div>
</div>

<!-- TAB 1: MODELS -->
<div id="view1" style="display:none">
  <div class="card" style="margin-bottom:8px;padding:8px 10px;display:flex;align-items:center;gap:8px">
    <button class="btn-sm btn-blue" id="btn-refresh-models">↻ Yenile</button>
    <span id="model-count" style="font-size:10px;color:#4a5568"></span>
    <span id="model-status" style="font-size:9px;margin-left:auto"></span>
  </div>
  <div id="model-list" class="card" style="padding:0;overflow:hidden"></div>
  <div id="model-empty" style="display:none;text-align:center;padding:20px;color:#4a5568;font-size:10px;border:1px solid var(--border);border-radius:4px">
    Sunucudan model listesi alınamadı.<br>Bağlantıyı ve metrics sunucusunu kontrol edin.
  </div>
</div>

<!-- TAB 2: AYARLAR -->
<div id="view2" style="display:none">
  <div class="card">
    <h4>SUNUCU BAĞLANTISI</h4>
    <div class="lbl" style="margin-bottom:3px">Uzak Sunucu IP Adresi</div>
    <input type="text" id="ipInput" value="${remoteIp}" spellcheck="false" placeholder="192.168.1.100"/>
    <button id="saveBtn" class="btn-blue">💾 KAYDET VE BAĞLAN</button>
  </div>

  <div class="card">
    <h4>VARSAYILAN MODEL YÜKLEME AYARLARI</h4>
    <div class="cfg-lbl" style="margin-bottom:3px">Context Uzunluğu (token)</div>
    <select id="default-ctx">
      <option value="2048">2,048</option>
      <option value="4096" selected>4,096</option>
      <option value="8192">8,192</option>
      <option value="16384">16,384</option>
      <option value="32768">32,768</option>
      <option value="65536">65,536</option>
    </select>
    <div class="cfg-lbl" style="margin-bottom:3px">GPU Katmanları</div>
    <select id="default-gpu-layers">
      <option value="max" selected>Maksimum (Tüm GPU)</option>
      <option value="off">Kapalı (CPU Only)</option>
      <option value="10">10 Katman</option>
      <option value="20">20 Katman</option>
      <option value="30">30 Katman</option>
      <option value="40">40 Katman</option>
    </select>
    <div style="font-size:9px;color:#4a5568;margin-top:2px">Model sekmesinde her model için bu ayarlar özelleştirilebilir.</div>
  </div>

  <div class="card" id="last-model-card" style="display:none">
    <h4>★ SON YÜKLENEN MODEL</h4>
    <div id="last-model-info" style="font-size:11px;color:var(--acc);font-weight:700;margin-bottom:6px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap"></div>
    <div id="last-model-cfg" style="font-size:9px;color:#4a5568;margin-bottom:8px"></div>
    <button class="btn-pur" id="btn-reload-last">↺ SON MODELİ YENİDEN YUKLE</button>
  </div>

  <div class="card">
    <h4>LM STUDIO PROSES KONTROLÜ</h4>
    <div class="split2" style="margin-bottom:6px">
      <button class="btn-ok" id="btn-lms-start-2">▶ LM STUDIO BAŞLAT</button>
      <button class="btn-danger" id="btn-lms-stop-2">■ LM STUDIO DURDUR</button>
    </div>
    <div id="lms-proc-status" style="font-size:10px;color:#4a5568;text-align:center"></div>
  </div>
</div>

<!-- TAB 3: LOG -->
<div id="view3" style="display:none">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
    <span style="font-size:10px;color:#4a5568">Son 80 işlem</span>
    <button class="btn-sm btn-grey" id="btn-clear-log">Temizle</button>
  </div>
  <div class="card" style="max-height:500px;overflow-y:auto;padding:6px" id="log-container"></div>
</div>

<script nonce="${nonce}">
(function(){
const vsc = acquireVsCodeApi();

// ── State ──────────────────────────────────────────────────────────────────
let targetIp = "${remoteIp}";
let isHwOk = false;
let isLmsOk = false;
let serverModels = [];
let expandedModelId = null;

// ── Son Yüklenen Model Hafızası (localStorage) ──────────────────────────────
function saveLastModel(modelId, contextLength, gpuLayers) {
  try {
    localStorage.setItem('lms_last_model', JSON.stringify({
      id: modelId,
      ctx: contextLength || null,
      gpu: gpuLayers || 'max',
      ts: Date.now()
    }));
  } catch(e) {}
}
function getLastModel() {
  try {
    const raw = localStorage.getItem('lms_last_model');
    return raw ? JSON.parse(raw) : null;
  } catch(e) { return null; }
}

const MAX_POINTS = 60;
const chartData = {
  act:  Array(MAX_POINTS).fill(0),
  temp: Array(MAX_POINTS).fill(0),
  pow:  Array(MAX_POINTS).fill(0),
  vram: Array(MAX_POINTS).fill(0)
};

// ── Clock ──────────────────────────────────────────────────────────────────
setInterval(function() {
  const d = new Date();
  const el = document.getElementById('clock');
  if(el) el.innerHTML = d.toLocaleTimeString("tr-TR",{hour12:false}) + '<span style="animation:blink 1s step-start infinite">_</span>';
}, 1000);

// ── Tabs ───────────────────────────────────────────────────────────────────
window.switchTab = function(n) {
  for(let i = 0; i < 4; i++){
    document.getElementById('tab'+i).className = (i===n) ? 'tab active' : 'tab';
    document.getElementById('view'+i).style.display = (i===n) ? 'block' : 'none';
  }
};

// ── Log ────────────────────────────────────────────────────────────────────
function log(msg, type) {
  type = type || 'info';
  const d = new Date().toLocaleTimeString("tr-TR",{hour12:false});
  const c = document.getElementById('log-container');
  if(!c) return;
  const col = type==='err'?'var(--err)':type==='ok'?'var(--ok)':type==='warn'?'var(--warn)':'#6b7280';
  const icn = type==='err'?'✗':type==='ok'?'✓':type==='warn'?'⚠':'·';
  const div = document.createElement('div');
  div.className = 'log-line';
  div.style.color = col;
  div.innerHTML = '<span style="color:#4a5568;flex-shrink:0">'+d+'</span><span>'+icn+'</span><span style="color:#c9d1d9">'+msg+'</span>';
  c.insertBefore(div, c.firstChild);
  while(c.children.length > 80) c.removeChild(c.lastChild);
}
document.getElementById('btn-clear-log').addEventListener('click', function() {
  document.getElementById('log-container').innerHTML = '';
});

// ── Chart ──────────────────────────────────────────────────────────────────
function drawChart() {
  const canvas = document.getElementById('gpuChart');
  if(!canvas) return;
  const ctx = canvas.getContext('2d');
  const w = canvas.width, h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  ctx.strokeStyle = '#1e2a3a';
  ctx.lineWidth = 1;
  for(let i = 1; i < 4; i++){
    ctx.beginPath(); ctx.moveTo(0, h*(i/4)); ctx.lineTo(w, h*(i/4)); ctx.stroke();
  }
  const dx = w / (MAX_POINTS - 1);
  function plot(arr, color, maxVal) {
    ctx.beginPath(); ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.lineJoin = 'round';
    for(let i = 0; i < MAX_POINTS; i++){
      const x = i * dx;
      const y = h - (Math.min(arr[i], maxVal) / maxVal) * h;
      if(i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  plot(chartData.act,  '#22c55e', 100);
  plot(chartData.temp, '#ef4444', 110);
  plot(chartData.pow,  '#f59e0b', 400);
  plot(chartData.vram, '#58a6ff', 100);
}

// ── Hardware Poll ──────────────────────────────────────────────────────────
async function pollHardware() {
  try {
    const res = await fetch('http://'+targetIp+':8000/metrics', {signal: AbortSignal.timeout(2500)});
    if(!res.ok) throw new Error('HTTP '+res.status);
    const m = await res.json();
    isHwOk = true;
    document.getElementById('st-hw').textContent = '✓ OK';
    document.getElementById('st-hw').className = 'ok';

    function set(id, val) {
      const el = document.getElementById(id);
      if(el) el.textContent = val;
    }

    let gu = 0, vu = 0, temp = 0, power = 0;
    if(m.gpu){
      set('g-fan',   m.gpu.fanRPM    ? m.gpu.fanRPM + ' rpm' : '—');
      set('g-act',   m.gpu.usePercent != null ? m.gpu.usePercent + ' %' : '—');
      set('g-pow',   m.gpu.powerW    ? m.gpu.powerW + ' W' : '—');
      set('g-volt',  m.gpu.voltMV    ? m.gpu.voltMV + ' mV' : '—');
      set('g-vram',  m.gpu.vramMB    ? Math.round(m.gpu.vramMB) + ' MB' : (m.gpu.vramPercent != null ? Math.round(m.gpu.vramPercent/100*24576) + ' MB' : '—'));
      set('g-tmem',  m.gpu.tempMem   ? m.gpu.tempMem + ' °C' : '—');
      set('g-tjunc', m.gpu.tempJunc  ? m.gpu.tempJunc + ' °C' : '—');
      set('g-tedge', m.gpu.tempC     ? m.gpu.tempC + ' °C' : '—');
      set('g-sclk',  m.gpu.sclk      ? m.gpu.sclk + ' MHz' : '—');
      set('g-mclk',  m.gpu.mclk      ? m.gpu.mclk + ' MHz' : '—');
      gu    = m.gpu.usePercent || 0;
      vu    = m.gpu.vramPercent || (m.gpu.vramMB ? (m.gpu.vramMB / 24576) * 100 : 0);
      temp  = m.gpu.tempJunc || m.gpu.tempC || 0;
      power = m.gpu.powerW || 0;
      chartData.act.push(gu);    chartData.act.shift();
      chartData.temp.push(temp); chartData.temp.shift();
      chartData.pow.push(power); chartData.pow.shift();
      chartData.vram.push(vu);   chartData.vram.shift();
      if(document.getElementById('view0').style.display !== 'none') drawChart();
    }

    const cu = m.cpu ? (m.cpu.usePercent || 0) : 0;
    const cT = m.cpu ? (m.cpu.tempC || 0) : 0;
    const rt = m.ram ? (m.ram.total || 1) : 1;
    const ru = m.ram ? (m.ram.used  || 0) : 0;
    const rp = (ru / rt) * 100;

    set('vd-cu', cu.toFixed(0) + '%');
    set('vd-ctemp', cT > 0 ? cT + ' °C' : '—');
    document.getElementById('bd-cu').style.width = cu + '%';
    document.getElementById('bd-cu').style.background = cu>90 ? '#ef4444' : cu>70 ? '#f59e0b' : '#22c55e';

    set('vd-gu2', gu.toFixed(0) + '%');
    set('vd-gtemp2', temp > 0 ? temp + ' °C' : '—');
    document.getElementById('bd-gu2').style.width = gu + '%';
    document.getElementById('bd-gu2').style.background = gu>90 ? '#ef4444' : gu>70 ? '#f59e0b' : '#58a6ff';

    set('vd-ru',  rp.toFixed(0) + '%');
    set('vd-rmb', (ru/1024).toFixed(1) + 'G / ' + (rt/1024).toFixed(0) + 'G');
    document.getElementById('bd-ru').style.width = rp + '%';
    document.getElementById('bd-ru').style.background = rp>90 ? '#ef4444' : rp>70 ? '#f59e0b' : '#58a6ff';

  } catch(e) {
    isHwOk = false;
    document.getElementById('st-hw').textContent = '✗ YOK';
    document.getElementById('st-hw').className = 'er';
  }
}

// ── LMS API Poll ───────────────────────────────────────────────────────────
async function pollLMS() {
  try {
    const res = await fetch('http://'+targetIp+':1234/v1/models', {signal: AbortSignal.timeout(3000)});
    if(!res.ok) throw new Error('HTTP '+res.status);
    const data = await res.json();
    const models = data.data || [];
    isLmsOk = true;
    document.getElementById('st-lm').textContent = '✓ OK';
    document.getElementById('st-lm').className = 'ok';

    if(models.length > 0){
      document.getElementById('active-model-name').textContent = models.map(function(m){ return m.id; }).join(' + ');
      document.getElementById('lm-status-badge').textContent = '🟢 HAZIR';
      document.getElementById('lm-status-badge').style.color = 'var(--ok)';
    } else {
      document.getElementById('active-model-name').textContent = 'Yüklü model yok';
      document.getElementById('lm-status-badge').textContent = 'BOŞTA';
      document.getElementById('lm-status-badge').style.color = '#8b949e';
    }
  } catch(e) {
    isLmsOk = false;
    document.getElementById('st-lm').textContent = '✗ YOK';
    document.getElementById('st-lm').className = 'er';
    document.getElementById('active-model-name').textContent = 'Bağlantı Yok';
    if(e.name === 'TimeoutError'){
      document.getElementById('lm-status-badge').textContent = '⏳ YÜKLENİYOR...';
      document.getElementById('lm-status-badge').style.color = '#a78bfa';
    } else {
      document.getElementById('lm-status-badge').textContent = '🔴 BAĞLANTI YOK';
      document.getElementById('lm-status-badge').style.color = 'var(--err)';
    }
  }
}

// ── Model List ─────────────────────────────────────────────────────────────
async function refreshModels() {
  const statusEl = document.getElementById('model-status');
  statusEl.textContent = '⟳ Yükleniyor...';
  statusEl.style.color = 'var(--warn)';
  try {
    const res = await fetch('http://'+targetIp+':8000/lms-models', {signal: AbortSignal.timeout(6000)});
    if(!res.ok) throw new Error('HTTP '+res.status);
    const data = await res.json();
    serverModels = data.models || [];
    statusEl.textContent = '';
    document.getElementById('model-count').textContent = serverModels.length + ' model';
    if(serverModels.length === 0){
      document.getElementById('model-empty').style.display = 'block';
      document.getElementById('model-list').style.display = 'none';
    } else {
      document.getElementById('model-empty').style.display = 'none';
      document.getElementById('model-list').style.display = 'block';
      renderModelList();
    }
  } catch(e) {
    statusEl.textContent = '✗ ' + e.message;
    statusEl.style.color = 'var(--err)';
    document.getElementById('model-empty').style.display = 'block';
    document.getElementById('model-list').style.display = 'none';
    log('Model listesi alınamadı: ' + e.message, 'err');
  }
}

function renderModelList() {
  const container = document.getElementById('model-list');
  if(serverModels.length === 0){ container.innerHTML = ''; return; }

  const lastModel = getLastModel();

  let html = '';
  for(let i = 0; i < serverModels.length; i++){
    const m = serverModels[i];
    const isLoaded   = (m.state === 'loaded') || (m.loaded === true);
    const isExpanded = (expandedModelId === m.id);
    const arch       = m.architecture || m.arch || '';
    const maxCtx     = m.maxContextLength || '';
    const modelIdShort = m.id.split('/').pop();

    // Bu model daha önce yüklendi mi?
    const isLastUsed = lastModel && lastModel.id === m.id;
    const lastCtx    = isLastUsed ? (lastModel.ctx || null) : null;
    const lastGpu    = isLastUsed ? (lastModel.gpu || 'max') : null;
    const lastCtxLabel = lastCtx ? lastCtx.toLocaleString() + ' ctx' : '';
    const lastGpuLabel = lastGpu === 'max' ? 'Max GPU' : lastGpu === 'off' ? 'CPU' : lastGpu + ' katman';

    // Defaults from settings (read at render time)
    const defCtxNow = document.getElementById('default-ctx') ? document.getElementById('default-ctx').value : '4096';
    const defGpuNow = document.getElementById('default-gpu-layers') ? document.getElementById('default-gpu-layers').value : 'max';

    let topBadgeHtml = '';
    if(isLoaded)     topBadgeHtml += '<span class="bdg bdg-ok" style="margin-right:3px">● YUKLU</span>';
    else             topBadgeHtml += '<span class="bdg bdg-warn" style="margin-right:3px">○ YOK</span>';
    if(isLastUsed && !isLoaded)
                     topBadgeHtml += '<span class="bdg bdg-pur" style="margin-right:3px">★ SON YUKLU</span>';
    if(arch)         topBadgeHtml += '<span class="bdg bdg-blue" style="margin-right:3px">'+arch+'</span>';
    if(maxCtx)       topBadgeHtml += '<span style="font-size:9px;color:#4a5568">ctx:'+maxCtx+'</span>';
    if(isLastUsed && !isLoaded && (lastCtx || lastGpu)) {
      topBadgeHtml += '<span style="font-size:9px;color:var(--pur);margin-left:3px">'+(lastCtxLabel?lastCtxLabel+' · ':'')+lastGpuLabel+'</span>';
    }

    let actionBtnHtml = '';
    if(isLoaded){
      actionBtnHtml = '<button class="btn-sm btn-danger" data-action="unload" data-model-id="'+i+'">■ BOŞALT</button>';
    } else {
      // YUKLE butonu: son yüklü modelse o ayarlarla, değilse varsayılanlarla
      const loadLabel = isLastUsed ? '↺ YENİDEN YUKLE' : '▶ YUKLE';
      actionBtnHtml = '<button class="btn-sm btn-ok" style="margin-right:4px" data-action="load-default" data-model-id="'+i+'">'+ loadLabel +'</button>'
        + '<button class="btn-sm btn-grey" data-action="toggle" data-model-id="'+i+'" title="Özel ayarlar">⚙</button>';
    }

    let cfgHtml = '';
    if(isExpanded && !isLoaded){
      // Modelin desteklediği max context'i context seçeneklerine ekle
      const modelMaxCtx = m.maxContextLength || null;
      const ctxOptions = ['2048','4096','8192','16384','32768','65536'];
      if(modelMaxCtx && !ctxOptions.includes(String(modelMaxCtx))) ctxOptions.push(String(modelMaxCtx));
      let ctxOpts = ctxOptions.map(function(v){
        const label = parseInt(v).toLocaleString() + (v === String(modelMaxCtx) ? ' (MAX)' : '');
        return '<option value="'+v+'"'+(v===defCtxNow?' selected':'')+'>'+label+'</option>';
      }).join('');

      const sizeInfo = m.sizeGB ? ' · '+m.sizeGB+'GB' : '';
      const ctxInfo  = modelMaxCtx ? ' · Max '+parseInt(modelMaxCtx).toLocaleString()+' token' : '';

      cfgHtml = '<div class="model-cfg">'
        + '<div style="font-size:9px;color:#4a5568;margin-bottom:6px">'
        + (arch?arch+' · ':'') + modelIdShort + sizeInfo + ctxInfo
        + '</div>'
        + '<div class="cfg-grid">'
        + '<div><div class="cfg-lbl">Context Uzunluğu</div>'
        + '<select id="ctx-sel-'+i+'" style="margin-bottom:0">'+ctxOpts+'</select></div>'
        + '<div><div class="cfg-lbl">GPU Katmanları</div>'
        + '<select id="gpu-sel-'+i+'" style="margin-bottom:0">'
        + '<option value="max"'+(defGpuNow==='max'?' selected':'')+'>Maksimum (Otomatik)</option>'
        + '<option value="off"'+(defGpuNow==='off'?' selected':'')+'>CPU Only</option>'
        + '<option value="10"'+(defGpuNow==='10'?' selected':'')+'>10 Katman</option>'
        + '<option value="20"'+(defGpuNow==='20'?' selected':'')+'>20 Katman</option>'
        + '<option value="30"'+(defGpuNow==='30'?' selected':'')+'>30 Katman</option>'
        + '<option value="38"'+(defGpuNow==='38'?' selected':'')+'>38 Katman</option>'
        + '<option value="40"'+(defGpuNow==='40'?' selected':'')+'>40 Katman</option>'
        + '</select></div>'
        + '</div>'
        + '<button class="btn-ok btn-sm" style="width:100%;padding:5px;margin-top:4px" data-action="load" data-model-id="'+i+'">▶ YUKLE</button>'
        + '</div>';
    }

    html += '<div class="model-row">'
      + '<div class="model-row-top">'
      + '<div style="flex:1;min-width:0;padding-right:8px">'
      + '<div style="font-size:11px;color:'+(isLoaded?'var(--acc)':'var(--text)')+';font-weight:'+(isLoaded?'700':'400')+';overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'
      + (isLoaded ? '▶ ' : '') + m.id
      + '</div>'
      + '<div style="display:flex;align-items:center;flex-wrap:wrap;gap:3px;margin-top:3px">'
      + topBadgeHtml
      + '</div>'
      + '</div>'
      + '<div style="flex-shrink:0">' + actionBtnHtml + '</div>'
      + '</div>'
      + cfgHtml
      + '</div>';
  }
  container.innerHTML = html;
}

// Event delegation for model list
document.getElementById('model-list').addEventListener('click', function(e) {
  const btn = e.target.closest('button[data-action]');
  if(!btn) return;
  const action  = btn.dataset.action;
  const modelIdx = parseInt(btn.dataset.modelId, 10);
  const m = serverModels[modelIdx];
  if(!m) return;

  if(action === 'toggle'){
    expandedModelId = (expandedModelId === m.id) ? null : m.id;
    renderModelList();
  } else if(action === 'load-default'){
    // Son yüklenen modelse o ayarlarla, yoksa Ayar sekmesi varsayılanlarıyla yükle
    const lastModel = getLastModel();
    const isLastUsed = lastModel && lastModel.id === m.id;
    const defCtx = document.getElementById('default-ctx').value;
    const defGpu = document.getElementById('default-gpu-layers').value;
    const ctx = isLastUsed && lastModel.ctx ? lastModel.ctx : (defCtx || null);
    const gpu = isLastUsed && lastModel.gpu ? lastModel.gpu : (defGpu || 'max');
    doLoadModel(m.id, ctx, gpu);
  } else if(action === 'load'){
    // Özel ayarlarla yükle (expand panelinden)
    const ctxEl = document.getElementById('ctx-sel-'+modelIdx);
    const gpuEl = document.getElementById('gpu-sel-'+modelIdx);
    const ctxVal = ctxEl ? ctxEl.value : '';
    const gpuVal = gpuEl ? gpuEl.value : 'max';
    doLoadModel(m.id, ctxVal || null, gpuVal || 'max');
  } else if(action === 'unload'){
    doUnloadModel(m.id);
  }
});

async function doLoadModel(modelId, contextLength, gpuLayers) {
  saveLastModel(modelId, contextLength, gpuLayers);
  log('Model yükleniyor: ' + modelId + (contextLength ? ' ctx:' + contextLength : '') + ' gpu:' + gpuLayers, 'warn');
  expandedModelId = null;
  renderModelList();

  document.getElementById('lm-status-badge').textContent = '⏳ YÜKLENİYOR...';
  document.getElementById('lm-status-badge').style.color = '#a78bfa';
  document.getElementById('active-model-name').textContent = 'Yükleniyor: ' + modelId;

  const payload = {model_id: modelId};
  if(contextLength) payload.context_length = parseInt(contextLength, 10);
  if(gpuLayers)     payload.gpu_layers = gpuLayers;

  try {
    const res = await fetch('http://'+targetIp+':8000/lms-set-model', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(120000)
    });
    const result = await res.json();
    if(result.ok){
      log('✓ Model yüklendi: ' + modelId, 'ok');
      await refreshModels();
    } else {
      log('✗ Yükleme başarısız: ' + (result.error || 'bilinmeyen hata'), 'err');
    }
  } catch(e) {
    if(e.name === 'TimeoutError') log('Model yükleme devam ediyor (timeout normal)...', 'warn');
    else log('✗ Yükleme hatası: ' + e.message, 'err');
    await refreshModels();
  }
}

async function doUnloadModel(modelId) {
  log('Model boşaltılıyor: ' + modelId, 'warn');
  try {
    const res = await fetch('http://'+targetIp+':8000/lms-unload-model', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({model_id: modelId}),
      signal: AbortSignal.timeout(15000)
    });
    const result = await res.json();
    if(result.ok){
      log('✓ Model boşaltıldı: ' + modelId, 'ok');
      await refreshModels();
    } else {
      log('✗ Boşaltma hatası: ' + (result.error || 'hata'), 'err');
    }
  } catch(e) {
    log('✗ Boşaltma isteği başarısız: ' + e.message, 'err');
  }
}

document.getElementById('btn-refresh-models').addEventListener('click', refreshModels);

// ── LMS Process Control ────────────────────────────────────────────────────
async function lmsStart() {
  log('LM Studio başlatılıyor...', 'warn');
  const el = document.getElementById('lms-proc-status');
  if(el) el.textContent = '⟳ Başlatılıyor...';
  try {
    const res = await fetch('http://'+targetIp+':8000/lms-start', {
      method: 'POST',
      signal: AbortSignal.timeout(10000)
    });
    const result = await res.json();
    if(result.ok){
      log('✓ LM Studio başlatıldı (PID:' + result.pid + ')', 'ok');
      if(el) el.textContent = '✓ Başlatıldı';
    } else {
      log('✗ LM Studio başlatılamadı: ' + (result.error || 'hata'), 'err');
      if(el) el.textContent = '✗ ' + (result.error || 'Hata');
    }
  } catch(e) {
    log('✗ LMS start hatası: ' + e.message, 'err');
    if(el) el.textContent = '✗ Bağlantı hatası';
  }
}

async function lmsStop() {
  log('LM Studio durduruluyor...', 'warn');
  const el = document.getElementById('lms-proc-status');
  if(el) el.textContent = '⟳ Durduruluyor...';
  try {
    const res = await fetch('http://'+targetIp+':8000/lms-stop', {
      method: 'POST',
      signal: AbortSignal.timeout(10000)
    });
    const result = await res.json();
    if(result.ok){
      log('✓ LM Studio durduruldu', 'ok');
      if(el) el.textContent = '✓ Durduruldu';
      document.getElementById('active-model-name').textContent = 'Yüklü model yok';
      document.getElementById('lm-status-badge').textContent = 'DURDURULDU';
      document.getElementById('lm-status-badge').style.color = 'var(--err)';
      await refreshModels();
    } else {
      log('✗ Durdurma hatası: ' + (result.error || 'hata'), 'err');
      if(el) el.textContent = '✗ ' + (result.error || 'Hata');
    }
  } catch(e) {
    log('✗ LMS stop hatası: ' + e.message, 'err');
    if(el) el.textContent = '✗ Bağlantı hatası';
  }
}

document.getElementById('btn-lms-start').addEventListener('click', lmsStart);
document.getElementById('btn-lms-stop').addEventListener('click', lmsStop);
document.getElementById('btn-lms-start-2').addEventListener('click', lmsStart);
document.getElementById('btn-lms-stop-2').addEventListener('click', lmsStop);

// ── Son Model Kartı ────────────────────────────────────────────────────────
function updateLastModelCard() {
  const last = getLastModel();
  const card = document.getElementById('last-model-card');
  if(!last || !last.id){ card.style.display = 'none'; return; }
  card.style.display = 'block';
  document.getElementById('last-model-info').textContent = last.id;
  const ctxLabel = last.ctx ? last.ctx.toLocaleString() + ' token' : 'Varsayılan ctx';
  const gpuLabel = last.gpu === 'max' ? 'Max GPU' : last.gpu === 'off' ? 'CPU Only' : last.gpu + ' GPU katman';
  document.getElementById('last-model-cfg').textContent = ctxLabel + ' · ' + gpuLabel;
}
document.getElementById('btn-reload-last').addEventListener('click', function() {
  const last = getLastModel();
  if(!last || !last.id){ log('Kaydedilmiş model yok', 'warn'); return; }
  switchTab(1);
  doLoadModel(last.id, last.ctx || null, last.gpu || 'max');
});
updateLastModelCard();

// ── IP Save ────────────────────────────────────────────────────────────────
document.getElementById('saveBtn').addEventListener('click', function() {
  let newIp = document.getElementById('ipInput').value.trim().replace(/^https?:\\/\\//, '');
  if(newIp && newIp !== targetIp){
    targetIp = newIp;
    vsc.postMessage({type: 'saveIp', ip: targetIp});
    log('IP kaydedildi: ' + targetIp, 'info');
    isHwOk = false;
    isLmsOk = false;
    serverModels = [];
    document.getElementById('model-list').innerHTML = '';
    document.getElementById('model-empty').style.display = 'none';
    document.getElementById('model-count').textContent = '';
  }
});

// ── Main Poll Loop ─────────────────────────────────────────────────────────
let isPolling = false;
async function pollLoop() {
  if(isPolling){ setTimeout(pollLoop, 1000); return; }
  isPolling = true;
  try {
    await Promise.all([pollHardware(), pollLMS()]);
    const dot = document.getElementById('conn-dot');
    const txt = document.getElementById('conn-text');
    if(isHwOk && isLmsOk){
      dot.className = 'dot dot-ok'; txt.className = 'ok'; txt.textContent = 'BAĞLI ✓';
    } else if(isHwOk || isLmsOk){
      dot.className = 'dot dot-warn'; txt.className = 'wr'; txt.textContent = 'KISMİ ⚠';
    } else {
      dot.className = 'dot dot-err'; txt.className = 'er'; txt.textContent = 'BAĞLANTI YOK ✗';
    }
  } catch(e){ console.error(e); }
  finally { isPolling = false; setTimeout(pollLoop, 2500); }
}

// ── Init ───────────────────────────────────────────────────────────────────
pollLoop();
refreshModels();

})();
</script>
</body>
</html>`;
  }
}

function getNonce() {
  let t = '';
  const c = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  for(let i = 0; i < 32; i++) t += c.charAt(Math.floor(Math.random() * c.length));
  return t;
}

module.exports = { MonitorViewProvider };
