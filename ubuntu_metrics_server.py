#!/usr/bin/env python3
import http.server
import socketserver
import json
import subprocess
import time
import re
import glob
import os
import urllib.request

PORT = 8000

# ── METRİC GETTERS ───────────────────────────────────────────────

def get_gpu_metrics():
    gpu = {
        "usePercent": 0, "vramMB": 0, "vramPercent": 0,
        "tempC": 0, "tempJunc": 0, "tempMem": 0,
        "powerW": 0, "voltMV": 0, "fanRPM": 0,
        "sclk": 0, "mclk": 0
    }
    try:
        out = subprocess.check_output(
            ['rocm-smi', '-a', '--json'],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2
        )
        data = json.loads(out)
        card_key = next((k for k in data.keys() if k.startswith('card')), None)
        if card_key and data.get(card_key):
            card = data[card_key]
            lc_card = {k.lower(): v for k, v in card.items()}

            def extract_num(val):
                if isinstance(val, dict):
                    val = val.get('current', str(val))
                s = str(val).lower()
                m = re.search(r"(\d+(\.\d+)?)", s)
                return float(m.group(1)) if m else 0.0

            def find_val(keywords):
                for k, v in lc_card.items():
                    if all(word in k for word in keywords):
                        return extract_num(v)
                return 0.0

            gpu["usePercent"]  = find_val(['gpu', 'use', '%']) or find_val(['gfx', 'activity', '%']) or find_val(['activity'])
            gpu["tempC"]       = find_val(['temperature', 'edge']) or find_val(['temperature', 'gpu'])
            gpu["tempJunc"]    = find_val(['temperature', 'junction'])
            gpu["tempMem"]     = find_val(['temperature', 'memory'])
            gpu["powerW"]      = find_val(['power', 'w']) or find_val(['power'])
            gpu["voltMV"]      = find_val(['voltage', 'mv']) or find_val(['voltage'])
            gpu["fanRPM"]      = find_val(['fan', 'speed']) or find_val(['fan', 'rpm']) or find_val(['fan'])
            gpu["sclk"]        = find_val(['sclk']) or find_val(['gpu', 'clock'])
            gpu["mclk"]        = find_val(['mclk']) or find_val(['mem', 'clock'])
            gpu["vramPercent"] = find_val(['vram', 'use', '%'])
            vram_bytes = find_val(['vram', 'total', 'used'])
            if vram_bytes > 0:
                gpu["vramMB"] = round(vram_bytes / (1024*1024), 1)
    except: pass
    return gpu

def get_cpu_metrics():
    res = {"usePercent": 0, "tempC": 0.0}
    try:
        out = subprocess.check_output(['top', '-bn1'], text=True, timeout=1)
        for line in out.split('\n'):
            if 'Cpu(s)' in line:
                m = re.search(r'(\d+\.\d+)\s+id', line)
                if m:
                    res["usePercent"] = round(100.0 - float(m.group(1)), 1)
                break
    except: pass
    try:
        t_paths = ['/sys/class/thermal/thermal_zone0/temp', '/sys/class/hwmon/hwmon0/temp1_input']
        for p in t_paths:
            if os.path.exists(p):
                with open(p, 'r') as f:
                    res["tempC"] = round(float(f.read().strip()) / 1000.0, 1)
                break
    except: pass
    return res

def get_ram_metrics():
    try:
        out = subprocess.check_output(['free', '-m'], text=True, timeout=1)
        for line in out.strip().split('\n'):
            if line.startswith('Mem:') or line.startswith('Bellek:'):
                parts = line.split()
                total = int(parts[1])
                used  = int(parts[2])
                return {"total": total, "used": used, "usePercent": round((used/total)*100, 1)}
    except: pass
    return {"total": 0, "used": 0, "usePercent": 0}

# ── LMS HELPERS ──────────────────────────────────────────────────

LMS_PID_FILE = '/tmp/.lmstudio_pid'
LMS_API_BASE = "http://localhost:1234/v1"

def find_lmstudio_path():
    for path in ['/usr/bin/lm-studio', '/usr/local/bin/lm-studio']:
        if os.path.exists(path):
            print(f"  [LM Studio] Found: {path}")
            return path
    return 'lm-studio'

def find_lms_cli():
    """'lms' CLI aracının tam yolunu döndürür (yoksa None)."""
    candidates = [
        os.path.expanduser("~/.lmstudio/bin/lms"),
        os.path.expanduser("~/lm-studio/bin/lms"),
        "/usr/local/bin/lms",
        "/usr/bin/lms",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    # PATH'de var mı?
    try:
        out = subprocess.check_output(["which", "lms"], stderr=subprocess.DEVNULL, text=True).strip()
        if out:
            return out
    except Exception:
        pass
    return None

def lms_start():
    path = find_lmstudio_path()
    try:
        # Terminalde çalıştığını kanıtladığımız komut:
        # lm-studio --no-sandbox
        args = [path, '--no-sandbox']
        
        proc = subprocess.Popen(
            args, 
            stdout=subprocess.DEVNULL, 
            stderr=subprocess.DEVNULL, 
            start_new_session=True
        )
        
        pid = proc.pid
        with open(LMS_PID_FILE, 'w') as f:
            f.write(str(pid))
        
        print(f"  [LM Studio] Başlatıldı (PID: {pid})")
        return {"ok": True, "path": path, "pid": pid}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def lms_stop():
    try:
        # PID dosyasından PID oku
        if os.path.exists(LMS_PID_FILE):
            with open(LMS_PID_FILE, 'r') as f:
                pid = int(f.read().strip())
                subprocess.run(['kill', '-9', str(pid)], check=False)
                print(f"  [LM Studio] Kapatıldı (PID: {pid})")
        
        # Processleri temizle
        subprocess.run(['pkill', '-f', 'LM-Studio'], check=False)
        subprocess.run(['pkill', '-f', 'lmstudio'],  check=False)
        subprocess.run(['pkill', '-f', 'lm-studio'],  check=False)
        
        # PID dosyasını sil
        if os.path.exists(LMS_PID_FILE):
            os.remove(LMS_PID_FILE)
        
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def lms_status():
    try:
        # PID dosyasından kontrol et
        if os.path.exists(LMS_PID_FILE):
            with open(LMS_PID_FILE, 'r') as f:
                pid = int(f.read().strip())
            
            # Process var mı kontrol et
            try:
                subprocess.check_output(['kill', '-0', str(pid)], stderr=subprocess.DEVNULL)
                return {"running": True, "pid": pid, "from_pidfile": True}
            except Exception:
                pass
        
        # Fallback: pgrep ile kontrol et - lm-studio
        try:
            out = subprocess.check_output(['pgrep', '-f', 'lm-studio'], text=True, timeout=1)
            pids = out.strip().split()
            if pids:
                return {"running": True, "pids": pids}
        except Exception:
            pass
        
        # Fallback: pgrep ile kontrol et - LM.Studio
        try:
            out = subprocess.check_output(['pgrep', '-f', 'LM.Studio'], text=True, timeout=1)
            pids = out.strip().split()
            if pids:
                return {"running": True, "pids": pids}
        except Exception:
            pass
        
        return {"running": False, "pid": None}
    except Exception as e:
        return {"running": False, "error": str(e)}

def get_lms_models():
    """İndirilen TÜM modelleri + hangilerinin yüklü olduğunu döndürür."""

    # ── Adım 0: /api/v1/models (en güvenilir — 25 model döndürüyor) ───────
    try:
        url = "http://localhost:1234/api/v1/models"
        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode())
            models = data.get('data', [])
            if models:
                print(f"  [LMS] /api/v1/models: {len(models)} model")
                # /v1/models'dan yüklü olanları işaretle
                loaded_ids = set()
                try:
                    with urllib.request.urlopen(f"{LMS_API_BASE}/models", timeout=3) as r2:
                        for m in json.loads(r2.read().decode()).get('data', []):
                            loaded_ids.add(m.get('id', ''))
                except Exception:
                    pass
                result = []
                for m in models:
                    mid = m.get('id', '')
                    state = 'loaded' if mid in loaded_ids else m.get('state', 'not-loaded')
                    result.append({
                        "id":               mid,
                        "state":            state,
                        "architecture":     m.get('architecture', ''),
                        "maxContextLength": m.get('maxContextLength') or m.get('max_context_length'),
                        "sizeGB":           m.get('sizeGB') or 0.0,
                    })
                result.sort(key=lambda x: (0 if x['state'] == 'loaded' else 1, x['id']))
                return result
    except Exception as e:
        print(f"  [LMS] /api/v1/models: {e}")

    disk_models = {}  # model_id -> {id, sizeGB, state, ...}

    # ── Adım 1A: lms ls --json (fallback) ─────────────────────────────────
    lms_cli = find_lms_cli()
    if lms_cli:
        # Önce --json dene
        try:
            out = subprocess.check_output(
                [lms_cli, "ls", "--json"], text=True, timeout=10, stderr=subprocess.DEVNULL
            )
            data = json.loads(out)
            if isinstance(data, list):
                for m in data:
                    mid = m.get("identifier") or m.get("path") or m.get("id", "")
                    if mid:
                        disk_models[mid] = {
                            "id":               mid,
                            "sizeGB":           m.get("size") or m.get("sizeGb") or 0.0,
                            "state":            "not-loaded",
                            "architecture":     m.get("architecture") or m.get("arch", ""),
                            "maxContextLength": m.get("maxContextLength") or m.get("context"),
                        }
                print(f"  [LMS] lms ls --json: {len(disk_models)} model")
        except Exception:
            pass  # --json desteklenmiyor, text parse dene

    # ── Adım 1B: lms ls text parse (json yoksa) ────────────────────────────
    if not disk_models and lms_cli:
        try:
            out = subprocess.check_output(
                [lms_cli, "ls"], text=True, timeout=10, stderr=subprocess.DEVNULL
            )
            print(f"  [LMS] lms ls raw:\n{out[:500]}")
            for line in out.strip().split('\n'):
                line = line.strip()
                # Başlık ve ayraç satırlarını atla
                skip_prefixes = ('identifier', 'model', '─', '━', 'no ', 'name', '#')
                if not line or any(line.lower().startswith(p) for p in skip_prefixes):
                    continue
                # Truncated satır işareti (…) varsa temizle
                parts = line.split()
                if not parts:
                    continue
                model_id = parts[0].rstrip('…').rstrip('...')
                if not model_id or '/' not in model_id:
                    continue
                size_gb = 0.0
                for i, p in enumerate(parts):
                    try:
                        nxt = parts[i+1] if i+1 < len(parts) else ''
                        v = float(p.replace(',', '.'))
                        if 0.1 < v < 1000 and nxt.upper().startswith('GB'):
                            size_gb = v; break
                    except (ValueError, IndexError):
                        pass
                arch = ""
                for p in parts[1:]:
                    if p.replace('_','').replace('-','').replace('.','').isalpha() and len(p) > 3:
                        arch = p; break
                disk_models[model_id] = {
                    "id":               model_id,
                    "sizeGB":           size_gb,
                    "state":            "not-loaded",
                    "architecture":     arch,
                    "maxContextLength": None,
                }
            print(f"  [LMS] lms ls text: {len(disk_models)} model")
        except Exception as e:
            print(f"  [LMS] lms ls hatası: {e}")

    # ── Adım 1C: Disk taraması (fallback) — ID: publisher/repo_dir ────────
    if not disk_models:
        lms_model_dirs = [
            os.path.expanduser("~/.lmstudio/models"),
            os.path.expanduser("~/.cache/lm-studio/models"),
            os.path.expanduser("~/lm-studio/models"),
            "/root/.lmstudio/models",
        ]
        for base_dir in lms_model_dirs:
            if not os.path.isdir(base_dir):
                continue
            for root, dirs, files in os.walk(base_dir):
                for fname in files:
                    if not fname.lower().endswith('.gguf'):
                        continue
                    fpath = os.path.join(root, fname)
                    try:
                        size_gb = round(os.path.getsize(fpath) / (1024**3), 2)
                    except OSError:
                        size_gb = 0.0
                    rel = os.path.relpath(fpath, base_dir).replace("\\", "/")
                    parts = rel.split("/")
                    # Sadece publisher/repo_dir — lms load bu formatı bekler
                    if len(parts) >= 2:
                        model_id = "/".join(parts[:2])
                    else:
                        model_id = parts[0]
                    if model_id not in disk_models:
                        disk_models[model_id] = {
                            "id":               model_id,
                            "path":             fpath,
                            "sizeGB":           size_gb,
                            "state":            "not-loaded",
                            "architecture":     "",
                            "maxContextLength": None,
                        }
        print(f"  [LMS] Disk tarama: {len(disk_models)} model (publisher/repo format)")

    # ── Adım 2: Yüklü modelleri tespit et ─────────────────────────────────
    loaded_ids = set()

    # Yöntem A: lms ps (en güvenilir)
    lms_cli = find_lms_cli()
    if lms_cli:
        try:
            out = subprocess.check_output([lms_cli, "ps"], text=True, timeout=5, stderr=subprocess.DEVNULL)
            print(f"  [LMS] lms ps raw: {out[:300]}")
            skip_ps = ('identifier', 'model', '─', '━', 'no ', 'name', '#')
            for line in out.strip().split('\n'):
                line = line.strip()
                if not line or any(line.lower().startswith(p) for p in skip_ps):
                    continue
                parts = line.split()
                if parts and '/' in parts[0]:
                    loaded_ids.add(parts[0].rstrip('…').rstrip('...'))
            # /v1/models'dan da ekle (yüklü olanlar burada görünür)
            try:
                with urllib.request.urlopen(f"{LMS_API_BASE}/models", timeout=3) as r:
                    for m in json.loads(r.read().decode()).get('data', []):
                        loaded_ids.add(m.get('id', ''))
            except Exception:
                pass
            print(f"  [LMS] lms ps + v1: {len(loaded_ids)} yüklü model")
        except Exception as e:
            print(f"  [LMS] lms ps: {e}")

    # Yöntem B: /v1/models API (yüklü olanları gösterir)
    if not loaded_ids:
        try:
            with urllib.request.urlopen(f"{LMS_API_BASE}/models", timeout=3) as response:
                data = json.loads(response.read().decode())
                for m in data.get('data', []):
                    loaded_ids.add(m.get('id', ''))
            print(f"  [LMS] /v1/models: {len(loaded_ids)} yüklü")
        except Exception as e:
            print(f"  [LMS] /v1/models: {e}")

    # Yöntem C: /api/v1/models
    try:
        url = "http://localhost:1234/api/v1/models"
        with urllib.request.urlopen(url, timeout=3) as response:
            data = json.loads(response.read().decode())
            api_models = data.get('data', [])
            for m in api_models:
                mid = m.get('id', '')
                if m.get('state') == 'loaded':
                    loaded_ids.add(mid)
                for disk_id, disk_m in disk_models.items():
                    if mid in disk_id or disk_id in mid or mid.split('/')[-1] in disk_id:
                        if m.get('architecture'):
                            disk_m['architecture'] = m.get('architecture')
                        if m.get('maxContextLength'):
                            disk_m['maxContextLength'] = m.get('maxContextLength')
                        break
            print(f"  [LMS] /api/v1/models: {len(api_models)} model")
    except Exception as e:
        print(f"  [LMS] /api/v1/models: {e}")

    # Yüklü ID'lerle modelleri güncelle
    for disk_id, disk_m in disk_models.items():
        for lid in loaded_ids:
            lid_low  = lid.lower().replace('-', '').replace('_', '')
            disk_low = disk_id.lower().replace('-', '').replace('_', '')
            if lid == disk_id or lid in disk_id or disk_id in lid or lid_low in disk_low or disk_low in lid_low:
                disk_m['state'] = 'loaded'
                break

    # ── Adım 3: Disk modeli yoksa, sadece API modellerini döndür ──────────
    if not disk_models:
        try:
            url = "http://localhost:1234/api/v1/models"
            with urllib.request.urlopen(url, timeout=3) as response:
                data = json.loads(response.read().decode())
                api_list = data.get('data', [])
                if api_list:
                    print(f"  [LMS] Disk yok, /api/v1/models: {len(api_list)} model")
                    return api_list
        except Exception:
            pass
        try:
            with urllib.request.urlopen(f"{LMS_API_BASE}/models", timeout=3) as response:
                data = json.loads(response.read().decode())
                return data.get('data', [])
        except Exception:
            pass
        return []

    # Yüklü olanlar başa gelsin
    result = sorted(disk_models.values(), key=lambda m: (0 if m['state'] == 'loaded' else 1, m['id']))
    return result

def unload_lms_model(model_id):
    """Belirli bir modeli GPU belleğinden boşaltır."""
    # Yöntem 1: lms CLI (en güvenilir)
    lms_cli = find_lms_cli()
    if lms_cli:
        try:
            result = subprocess.run(
                [lms_cli, "unload", model_id],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0:
                print(f"  [LMS] Model boşaltıldı (cli): {model_id}")
                return {"ok": True, "message": f"{model_id} boşaltıldı."}
            else:
                err = result.stderr.strip() or result.stdout.strip()
                print(f"  [LMS] lms unload hata: {err}")
        except Exception as e:
            print(f"  [LMS] lms unload exception: {e}")

    # Yöntem 2: /api/v1/models/unload (henüz resmi endpoint yok, deneme)
    try:
        url = "http://localhost:1234/api/v1/models/unload"
        payload = json.dumps({"identifier": model_id}).encode('utf-8')
        req = urllib.request.Request(url, data=payload, method='POST')
        req.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode())
            print(f"  [LMS] Model boşaltıldı (api/v1): {model_id}")
            return {"ok": True, "message": f"{model_id} boşaltıldı.", "detail": result}
    except Exception as e:
        print(f"  [LMS] /api/v1/models/unload: {e}")
        return {"ok": False, "error": str(e)}

def set_lms_model(model_id, context_length=None, gpu_layers=None):
    """Belirli bir modeli LM Studio'ya yükler.
    Önce /api/v1/models/load denenir, sonra lms CLI, son çare completion."""
    # Yöntem 1: /api/v1/models/load  ← sunucu logunda teyit edildi
    try:
        url = "http://localhost:1234/api/v1/models/load"
        body = {"model": model_id}   # /api/v1/ "model" field istiyor, "identifier" değil
        # config sadece sağlanmışsa ekle
        config = {}
        if context_length:
            config["contextLength"] = int(context_length)
        if gpu_layers is not None:
            if gpu_layers == "max":
                config["gpuOffload"] = "max"
            elif gpu_layers == "off" or str(gpu_layers) == "0":
                config["gpuOffload"] = "off"
            else:
                try:
                    config["gpuOffload"] = int(gpu_layers)
                except (ValueError, TypeError):
                    config["gpuOffload"] = "max"
        if config:
            body["config"] = config

        print(f"  [LMS] POST /api/v1/models/load  body={body}")
        payload = json.dumps(body).encode('utf-8')
        req = urllib.request.Request(url, data=payload, method='POST')
        req.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(req, timeout=120) as response:
            result = json.loads(response.read().decode())
            print(f"  [LMS] Model yüklendi (v1): {model_id}")
            return {"ok": True, "message": f"{model_id} yüklendi.", "detail": result}
    except Exception as e:
        print(f"  [LMS] /api/v1/models/load başarısız: {e}")

    # Yöntem 2: lms CLI — sadece model_id, LM Studio kendi varsayılanlarını kullanır
    lms_cli = find_lms_cli()
    if lms_cli:
        try:
            cmd = [lms_cli, "load", model_id]
            print(f"  [LMS] Çalıştırılıyor: {' '.join(cmd)}")
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                stdout, stderr = proc.communicate(timeout=180)
                out = stdout.strip() or stderr.strip()
                print(f"  [LMS] lms load çıktı (rc={proc.returncode}): {out[:200]}")
                # returncode != 0 olsa bile LM Studio bazen yüklemeyi başlatır
                return {"ok": True, "message": f"{model_id} yüklendi.", "detail": out}
            except subprocess.TimeoutExpired:
                proc.kill()
                # Büyük modelde beklenen — yükleniyor sayılır
                print(f"  [LMS] lms load timeout — model yükleniyor: {model_id}")
                return {"ok": True, "message": f"{model_id} yükleniyor (büyük model)..."}
        except Exception as e:
            print(f"  [LMS] lms load exception: {e}")

    # Yöntem 3: Dummy completion isteği (son çare)
    try:
        payload = json.dumps({
            "model": model_id,
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 1
        }).encode('utf-8')
        req = urllib.request.Request(f"{LMS_API_BASE}/chat/completions", data=payload, method='POST')
        req.add_header('Content-Type', 'application/json')
        with urllib.request.urlopen(req, timeout=30) as response:
            print(f"  [LMS] Model completion yöntemiyle yüklendi: {model_id}")
            return {"ok": True, "message": f"{model_id} yüklendi (completion yöntemiyle)."}
    except Exception as e:
        return {"ok": False, "error": str(e)}

# ── WEB SERVER ───────────────────────────────────────────────────

class MetricsHandler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, data):
        try:
            body = json.dumps(data).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With')
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            print(f"[ERR] Send JSON: {e}")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        if self.path == '/metrics':
            self._send_json({
                "gpu": get_gpu_metrics(),
                "cpu": get_cpu_metrics(),
                "ram": get_ram_metrics(),
                "timestamp": time.time()
            })
        elif self.path == '/lms-status':
            self._send_json(lms_status())
        elif self.path == '/lms-models':
            self._send_json({"models": get_lms_models()})
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        post_data = None
        try:
            clen = int(self.headers.get('Content-Length', 0))
            if clen > 0:
                post_data = json.loads(self.rfile.read(clen))
        except Exception as e:
            print(f"[WARN] POST body parse: {e}")

        if self.path == '/lms-start':
            self._send_json(lms_start())
        elif self.path == '/lms-stop':
            self._send_json(lms_stop())
        elif self.path == '/lms-set-model':
            try:
                model_id      = post_data.get('model_id')      if post_data else None
                context_length = post_data.get('context_length') if post_data else None
                gpu_layers     = post_data.get('gpu_layers')     if post_data else None
                if not model_id:
                    self._send_json({"ok": False, "error": "model_id eksik"})
                    return
                result = set_lms_model(model_id, context_length, gpu_layers)
                self._send_json(result)
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)})
        elif self.path == '/lms-unload-model':
            try:
                model_id = post_data.get('model_id') if post_data else None
                if not model_id:
                    self._send_json({"ok": False, "error": "model_id eksik"})
                    return
                result = unload_lms_model(model_id)
                self._send_json(result)
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)})
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, fmt, *args):
        # Console'a log basarken zaman damgası ekle
        sys_time = time.strftime('%H:%M:%S')
        print(f"[{sys_time}] {self.address_string()} - {fmt % args}")

class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    print("\n" + "="*45)
    print("⬡ LM STUDIO MONITOR SERVER v1.0")
    print(f"⬡ Port     : {PORT}")
    print(f"⬡ Host     : 0.0.0.0 (Global)")
    
    lms_path = find_lmstudio_path()
    print(f"⬡ LMS Path : {lms_path}")
    
    # LM Studio'yu başlatmaya çalış
    print("\n[LM Studio] Başlangıç başlatma denemesi...")
    lms_result = lms_start()
    if lms_result["ok"]:
        print(f"  ✓ LM Studio başlatıldı: {lms_result['path']}")
    else:
        print(f"  ⚠ LM Studio başlatılamadı: {lms_result.get('error', 'Bilinmeyen hata')}")
        print("  → Manuel olarak başlatmak için: curl -X POST http://localhost:8000/lms-start")
    
    print("="*45 + "\n")
    try:
        with ReusableTCPServer(("0.0.0.0", PORT), MetricsHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n⬡ Kapatılıyor...")
    except Exception as e:
        print(f"\n⬡ KRİTİK HATA: {e}")
