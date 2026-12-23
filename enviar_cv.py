#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enviador de CVs — interfaz web local (sin Tkinter)
Compatible con Python 3.9+ en macOS, Windows y Linux.
Uso: python3 enviar_cv.py
"""

import os
import sys
import re
import json
import time
import random
import base64
import threading
import webbrowser
import smtplib
from email.message import EmailMessage
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

# === CONSTANTES ===
ARCHIVO_CV = "cv.pdf"
ARCHIVO_MAILS = "mails.txt"
ARCHIVO_LOG = "envios_log.txt"
ARCHIVO_SESION = "sesion.json"
MAX_REINTENTOS = 2
ESPERA_MIN_DEF = 120
ESPERA_MAX_DEF = 300

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# === DIRECTORIO BASE (compatible con PyInstaller) ===
def obtener_directorio_base():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = obtener_directorio_base()


def ruta(nombre):
    return os.path.join(BASE_DIR, nombre)


# === PROVEEDORES ===
PROVEEDORES = {
    "gmail": {
        "nombre": "Gmail", "longitud": 16,
        "url": "https://myaccount.google.com/apppasswords",
        "smtp_server": "smtp.gmail.com", "smtp_port": 465, "use_ssl": True,
        "nota": "Contraseña de aplicación de 16 caracteres (sin espacios).",
    },
    "outlook": {
        "nombre": "Outlook / Hotmail / Microsoft 365", "longitud": 16,
        "url": "https://account.microsoft.com/security",
        "smtp_server": "smtp.office365.com", "smtp_port": 587, "use_ssl": False,
        "nota": "Contraseña de aplicación de 16 caracteres (sin espacios).",
    },
    "yahoo": {
        "nombre": "Yahoo Mail", "longitud": 16,
        "url": "https://login.yahoo.com/account/security",
        "smtp_server": "smtp.mail.yahoo.com", "smtp_port": 465, "use_ssl": True,
        "nota": "Contraseña de aplicación de 16 caracteres (sin espacios).",
    },
    "apple": {
        "nombre": "Apple iCloud", "longitud": 16,
        "url": "https://appleid.apple.com",
        "smtp_server": "smtp.mail.me.com", "smtp_port": 587, "use_ssl": False,
        "nota": "Contraseña específica de app (formato xxxx-xxxx-xxxx-xxxx).",
    },
}


# === UTILIDADES ===
def validar_email(correo):
    return bool(EMAIL_REGEX.match(correo))


def parsear_destinatarios(texto):
    validos, vistos = [], set()
    for linea in texto.splitlines():
        correo = linea.split("#", 1)[0].strip()
        if not correo or not validar_email(correo):
            continue
        if correo.lower() in vistos:
            continue
        vistos.add(correo.lower())
        validos.append(correo)
    return validos


def cargar_sesion():
    r = ruta(ARCHIVO_SESION)
    if not os.path.isfile(r):
        return None
    try:
        with open(r, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def guardar_sesion(datos):
    try:
        with open(ruta(ARCHIVO_SESION), "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def registrar_log_linea(linea):
    try:
        with open(ruta(ARCHIVO_LOG), "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except Exception:
        pass


def obtener_proveedor(clave):
    prov = PROVEEDORES.get(clave)
    if not prov:
        return None
    p = prov.copy()
    p["clave"] = clave
    return p


def conectar_smtp(prov, correo, password):
    if prov["use_ssl"]:
        s = smtplib.SMTP_SSL(prov["smtp_server"], prov["smtp_port"], timeout=30)
    else:
        s = smtplib.SMTP(prov["smtp_server"], prov["smtp_port"], timeout=30)
        s.starttls()
    s.login(correo, password)
    return s


def construir_mensaje(remitente, destinatario, asunto, cuerpo, datos_cv):
    msg = EmailMessage()
    msg["From"] = remitente
    msg["To"] = destinatario
    msg["Subject"] = asunto
    msg.set_content(cuerpo)
    if datos_cv is not None:
        msg.add_attachment(
            datos_cv, maintype="application", subtype="pdf", filename=ARCHIVO_CV
        )
    return msg


# === ESTADO GLOBAL ===
ESTADO = {
    "lock": threading.Lock(),
    "sending": False,
    "stop_event": threading.Event(),
    "progress": 0,
    "total": 0,
    "log": [],
    "enviados": set(),
    "cred_ok": None,
    "cred_msg": "",
}

sesion_inicial = cargar_sesion()
if sesion_inicial:
    ESTADO["enviados"] = set(x.lower() for x in sesion_inicial.get("enviados", []))


def log(msg):
    with ESTADO["lock"]:
        ESTADO["log"].append(msg)
        if len(ESTADO["log"]) > 500:
            ESTADO["log"] = ESTADO["log"][-500:]


# === WORKER DE ENVÍO ===
def _worker_envio(prov, correo, password, dests, asuntos, cuerpos, datos_cv,
                  emin, emax, omitir_enviados, cfg_sesion):
    ok_count = 0
    err_count = 0

    log("Conectando con %s..." % prov["smtp_server"])
    try:
        with conectar_smtp(prov, correo, password):
            pass
    except Exception as e:
        log("ERROR de conexión/autenticación: %s" % e)
        with ESTADO["lock"]:
            ESTADO["sending"] = False
            ESTADO["progress"] = 0
        return

    log("Conexión correcta. Iniciando envíos...\n")

    with ESTADO["lock"]:
        ya_enviados = set(ESTADO["enviados"])

    pendientes = [
        d for d in dests
        if not (omitir_enviados and d.lower() in ya_enviados)
    ]

    with ESTADO["lock"]:
        ESTADO["total"] = len(pendientes)
        ESTADO["progress"] = 0

    if not pendientes:
        log("No hay destinatarios pendientes.")
        with ESTADO["lock"]:
            ESTADO["sending"] = False
        return

    for i, dest in enumerate(pendientes, start=1):
        if ESTADO["stop_event"].is_set():
            log("Detenido por el usuario.")
            break

        asunto = asuntos[(i - 1) % len(asuntos)]
        cuerpo = cuerpos[(i - 1) % len(cuerpos)]
        msg = construir_mensaje(correo, dest, asunto, cuerpo, datos_cv)

        exito = False
        ultimo_error = None
        for intento in range(1, MAX_REINTENTOS + 2):
            try:
                with conectar_smtp(prov, correo, password) as s:
                    s.send_message(msg)
                exito = True
                break
            except smtplib.SMTPAuthenticationError as e:
                ultimo_error = e
                log("ERROR de autenticación. Deteniendo.")
                with ESTADO["lock"]:
                    ESTADO["sending"] = False
                return
            except Exception as e:
                ultimo_error = e
                if intento <= MAX_REINTENTOS:
                    espera = 5 * intento
                    log("  [%d/%d] Reintento %d en %ds (%s)" % (i, len(pendientes), intento, espera, e))
                    time.sleep(espera)

        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        if exito:
            ok_count += 1
            log("[%d/%d] OK → %s" % (i, len(pendientes), dest))
            with ESTADO["lock"]:
                ESTADO["enviados"].add(dest.lower())
            registrar_log_linea("%s | OK    | %s | %s" % (ts, dest, asunto))
        else:
            err_count += 1
            log("[%d/%d] ERROR → %s: %s" % (i, len(pendientes), dest, ultimo_error))
            registrar_log_linea("%s | ERROR | %s | %s" % (ts, dest, ultimo_error))

        with ESTADO["lock"]:
            ESTADO["progress"] = i
            cfg_sesion["enviados"] = sorted(ESTADO["enviados"])
        guardar_sesion(cfg_sesion)

        if i < len(pendientes) and not ESTADO["stop_event"].is_set():
            espera = random.randint(emin, emax)
            log("   espera %ds..." % espera)
            for _ in range(espera):
                if ESTADO["stop_event"].is_set():
                    break
                time.sleep(1)

    log("\nFIN: %d enviados, %d errores." % (ok_count, err_count))
    with ESTADO["lock"]:
        ESTADO["sending"] = False


# === HTML DE LA INTERFAZ ===
HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Enviador de CVs</title>
<style>
  :root {
    --bg: #f5f5f7; --card: #ffffff; --text: #1d1d1f; --muted: #6e6e73;
    --border: #d2d2d7; --primary: #0071e3; --green: #248a3d; --red: #d70015;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 24px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: var(--bg); color: var(--text);
  }
  .wrap { max-width: 920px; margin: 0 auto; }
  h1 { font-size: 22px; margin: 0 0 4px; }
  .sub { color: var(--muted); font-size: 13px; margin-bottom: 16px; }
  .tabs { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
  .tab-btn {
    border: 1px solid var(--border); background: var(--card); color: var(--text);
    padding: 8px 14px; border-radius: 8px; cursor: pointer; font-size: 14px;
  }
  .tab-btn.active { background: var(--primary); border-color: var(--primary); color: #fff; }
  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 18px; margin-bottom: 14px;
  }
  label { display: block; font-size: 13px; color: var(--muted); margin: 10px 0 4px; }
  input[type=text], input[type=password], input[type=number], select, textarea {
    width: 100%; padding: 9px 10px; border: 1px solid var(--border); border-radius: 8px;
    font-size: 14px; background: #fff; color: var(--text); font-family: inherit;
  }
  textarea { resize: vertical; }
  .row { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
  .row > * { flex: 1; min-width: 180px; }
  button {
    border: 1px solid var(--border); background: #fff; color: var(--text);
    padding: 9px 14px; border-radius: 8px; cursor: pointer; font-size: 14px;
  }
  button:hover { filter: brightness(0.97); }
  button:disabled { opacity: 0.5; cursor: default; }
  .btn-primary { background: var(--primary); border-color: var(--primary); color: #fff; }
  .btn-green { background: var(--green); border-color: var(--green); color: #fff; }
  .btn-red { background: var(--red); border-color: var(--red); color: #fff; }
  .note { font-size: 12px; color: var(--muted); margin-top: 6px; }
  a { color: var(--primary); }
  .hidden { display: none; }
  .msg-ok { color: var(--green); font-weight: 600; margin-left: 10px; }
  .msg-err { color: var(--red); font-weight: 600; margin-left: 10px; }
  .cuerpos-wrap { display: flex; gap: 12px; margin-top: 8px; }
  .cuerpos-left { width: 180px; }
  .cuerpos-right { flex: 1; }
  .cuerpo-item {
    padding: 8px 10px; border: 1px solid var(--border); border-radius: 6px;
    margin-bottom: 6px; cursor: pointer; font-size: 14px; background: #fff;
  }
  .cuerpo-item.active { background: #e8f2ff; border-color: var(--primary); font-weight: 600; }
  .progress-outer {
    height: 18px; background: #e5e5ea; border-radius: 9px; overflow: hidden; margin: 10px 0;
  }
  .progress-inner { height: 100%; width: 0%; background: var(--green); transition: width 0.3s; }
  #logBox {
    width: 100%; height: 220px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px; background: #111; color: #eee; border-radius: 8px; padding: 10px; border: 1px solid #333;
  }
  .status-bar { font-size: 13px; color: var(--muted); margin-top: 6px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Enviador de CVs</h1>
  <div class="sub">Interfaz local — se ejecuta con tu Python y se abre en el navegador.</div>

  <div class="tabs">
    <button class="tab-btn active" id="btn-cuenta" onclick="showTab('cuenta')">1. Cuenta</button>
    <button class="tab-btn" id="btn-dest" onclick="showTab('dest')">2. Destinatarios</button>
    <button class="tab-btn" id="btn-msg" onclick="showTab('msg')">3. Mensaje</button>
    <button class="tab-btn" id="btn-envio" onclick="showTab('envio')">4. Envío</button>
  </div>

  <!-- CUENTA -->
  <div id="tab-cuenta" class="card">
    <label>Proveedor</label>
    <select id="proveedor" onchange="actualizarNotaProv()">
      <option value="gmail">Gmail</option>
      <option value="outlook">Outlook / Hotmail / Microsoft 365</option>
      <option value="yahoo">Yahoo Mail</option>
      <option value="apple">Apple iCloud</option>
    </select>
    <div class="note" id="provNota"></div>
    <div class="note"><a id="provUrl" href="#" target="_blank"></a></div>

    <label>Correo remitente</label>
    <input type="text" id="correo" placeholder="tu-correo@gmail.com">

    <label>Contraseña de aplicación</label>
    <input type="password" id="password" placeholder="16 caracteres sin espacios">

    <div class="row" style="margin-top:14px;">
      <div>
        <label>Espera mínima (segundos)</label>
        <input type="number" id="emin" value="120" min="30">
      </div>
      <div>
        <label>Espera máxima (segundos)</label>
        <input type="number" id="emax" value="300" min="30">
      </div>
    </div>

    <div style="margin-top:14px;">
      <button onclick="probarCreds()">Probar credenciales</button>
      <span id="credMsg" class="note"></span>
    </div>
  </div>

  <!-- DESTINATARIOS -->
  <div id="tab-dest" class="card hidden">
    <label>Un correo por línea (las líneas con # se ignoran)</label>
    <textarea id="destinatarios" rows="14" oninput="actualizarContador()"></textarea>
    <div class="row" style="margin-top:10px; align-items:center;">
      <div>
        <button onclick="guardarMails()">Guardar mails.txt</button>
        <button onclick="cargarMailsServidor()">Recargar mails.txt</button>
      </div>
      <div id="destCount" class="note" style="text-align:right;">0 correos válidos</div>
    </div>
  </div>

  <!-- MENSAJE -->
  <div id="tab-msg" class="card hidden">
    <label>Asuntos (uno por línea)</label>
    <textarea id="asuntos" rows="5"></textarea>

    <label>Cuerpos (selecciona uno para editar)</label>
    <div class="cuerpos-wrap">
      <div class="cuerpos-left">
        <div id="cuerposLista"></div>
        <button style="width:100%; margin-top:4px;" onclick="nuevoCuerpo()">+ Nuevo</button>
        <button style="width:100%; margin-top:4px;" onclick="eliminarCuerpo()">X Eliminar</button>
      </div>
      <div class="cuerpos-right">
        <textarea id="cuerpoEditor" rows="12" oninput="onCuerpoEdit()"></textarea>
      </div>
    </div>
  </div>

  <!-- ENVÍO -->
  <div id="tab-envio" class="card hidden">
    <label>CV adjunto (opcional)</label>
    <div class="row">
      <div>
        <input type="file" id="cvFile" accept=".pdf,application/pdf" onchange="onCvChange()">
      </div>
      <div style="flex:0 0 auto;">
        <span id="cvNombre" class="note">(sin adjunto seleccionado)</span>
        <button onclick="quitarCv()">Quitar</button>
      </div>
    </div>
    <div class="note">Si no eliges ninguno, se usará <b>cv.pdf</b> de la carpeta del programa si existe.</div>

    <div style="margin-top:12px;">
      <label style="display:flex; gap:8px; align-items:center; cursor:pointer;">
        <input type="checkbox" id="omitirEnviados" checked style="width:auto;">
        Omitir correos ya enviados en esta sesión
      </label>
    </div>

    <div class="row" style="margin-top:12px;">
      <div>
        <button class="btn-green" id="btnEnviar" onclick="iniciarEnvio()">Enviar</button>
        <button class="btn-red" id="btnDetener" onclick="detenerEnvio()" disabled>Detener</button>
      </div>
      <div style="text-align:right;">
        <span id="enviadosInfo" class="note"></span>
        <button onclick="borrarSesion()">Borrar sesión</button>
      </div>
    </div>

    <div class="progress-outer"><div class="progress-inner" id="progressBar"></div></div>
    <div class="status-bar" id="statusBar">Listo</div>

    <label>Registro</label>
    <textarea id="logBox" readonly></textarea>
  </div>
</div>

<script>
const PROVEEDORES = {
  gmail: {
    nota: "Contraseña de aplicación de 16 caracteres (sin espacios).",
    url: "https://myaccount.google.com/apppasswords"
  },
  outlook: {
    nota: "Contraseña de aplicación de 16 caracteres (sin espacios).",
    url: "https://account.microsoft.com/security"
  },
  yahoo: {
    nota: "Contraseña de aplicación de 16 caracteres (sin espacios).",
    url: "https://login.yahoo.com/account/security"
  },
  apple: {
    nota: "Contraseña específica de app (formato xxxx-xxxx-xxxx-xxxx).",
    url: "https://appleid.apple.com"
  }
};

let cuerpos = [""];
let activeCuerpo = 0;
let cvBase64 = null;
let cvNombre = "";
let enviadosCount = 0;

function showTab(name) {
  ["cuenta", "dest", "msg", "envio"].forEach(t => {
    document.getElementById("tab-" + t).classList.toggle("hidden", t !== name);
    document.getElementById("btn-" + t).classList.toggle("active", t === name);
  });
}

function actualizarNotaProv() {
  const p = PROVEEDORES[document.getElementById("proveedor").value];
  document.getElementById("provNota").textContent = p.nota;
  const a = document.getElementById("provUrl");
  a.textContent = "→ " + p.url;
  a.href = p.url;
}

function parseDestinatarios() {
  const txt = document.getElementById("destinatarios").value;
  const re = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
  const out = [];
  const vistos = new Set();
  txt.split(/\r?\n/).forEach(linea => {
    let c = linea.split("#")[0].trim();
    if (!c || !re.test(c)) return;
    const low = c.toLowerCase();
    if (vistos.has(low)) return;
    vistos.add(low);
    out.push(c);
  });
  return out;
}

function actualizarContador() {
  const todos = parseDestinatarios();
  document.getElementById("destCount").textContent = todos.length + " correos válidos";
}

function renderCuerpos() {
  const cont = document.getElementById("cuerposLista");
  cont.innerHTML = "";
  cuerpos.forEach((c, idx) => {
    const div = document.createElement("div");
    div.className = "cuerpo-item" + (idx === activeCuerpo ? " active" : "");
    div.textContent = "Cuerpo " + (idx + 1);
    div.onclick = () => {
      activeCuerpo = idx;
      document.getElementById("cuerpoEditor").value = cuerpos[idx] || "";
      renderCuerpos();
    };
    cont.appendChild(div);
  });
  document.getElementById("cuerpoEditor").value = cuerpos[activeCuerpo] || "";
}

function nuevoCuerpo() {
  cuerpos.push("");
  activeCuerpo = cuerpos.length - 1;
  renderCuerpos();
}

function eliminarCuerpo() {
  if (cuerpos.length <= 1) return;
  cuerpos.splice(activeCuerpo, 1);
  activeCuerpo = Math.max(0, activeCuerpo - 1);
  renderCuerpos();
}

function onCuerpoEdit() {
  cuerpos[activeCuerpo] = document.getElementById("cuerpoEditor").value;
}

function onCvChange() {
  const f = document.getElementById("cvFile").files[0];
  if (!f) {
    cvBase64 = null;
    cvNombre = "";
    document.getElementById("cvNombre").textContent = "(sin adjunto seleccionado)";
    return;
  }
  cvNombre = f.name;
  document.getElementById("cvNombre").textContent = f.name;
  const reader = new FileReader();
  reader.onload = () => {
    const res = reader.result;
    cvBase64 = res.split(",")[1] || null;
  };
  reader.readAsDataURL(f);
}

function quitarCv() {
  document.getElementById("cvFile").value = "";
  cvBase64 = null;
  cvNombre = "";
  document.getElementById("cvNombre").textContent = "(sin adjunto seleccionado)";
}

async function api(path, payload) {
  const opts = payload ? {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  } : { method: "GET" };
  const r = await fetch(path, opts);
  return await r.json();
}

async function probarCreds() {
  const msgEl = document.getElementById("credMsg");
  msgEl.textContent = "Probando...";
  msgEl.className = "note";
  const res = await api("/api/test_creds", {
    proveedor: document.getElementById("proveedor").value,
    correo: document.getElementById("correo").value.trim(),
    password: document.getElementById("password").value
  });
  if (res.ok) {
    msgEl.textContent = "OK — credenciales correctas";
    msgEl.className = "msg-ok";
  } else {
    msgEl.textContent = "Error: " + res.msg;
    msgEl.className = "msg-err";
  }
}

async function guardarMails() {
  const txt = document.getElementById("destinatarios").value;
  await api("/api/save_mails", {texto: txt});
  actualizarContador();
  alert("Guardado en mails.txt");
}

async function cargarMailsServidor() {
  const res = await api("/api/init");
  if (res.mails_txt !== undefined) {
    document.getElementById("destinatarios").value = res.mails_txt;
    actualizarContador();
  }
}

function obtenerAsuntos() {
  return document.getElementById("asuntos").value
    .split(/\r?\n/).map(s => s.trim()).filter(Boolean);
}

async function iniciarEnvio() {
  const prov = document.getElementById("proveedor").value;
  const correo = document.getElementById("correo").value.trim();
  const password = document.getElementById("password").value;
  const dests = parseDestinatarios();
  const asuntos = obtenerAsuntos();
  const cuerposValidos = cuerpos.map(c => c.trim()).filter(Boolean);
  const emin = parseInt(document.getElementById("emin").value) || 120;
  const emax = parseInt(document.getElementById("emax").value) || 300;

  if (!correo || !password) { alert("Falta correo o contraseña"); return; }
  if (!dests.length) { alert("No hay destinatarios válidos"); return; }
  if (!asuntos.length) { alert("Añade al menos un asunto"); return; }
  if (!cuerposValidos.length) { alert("Añade al menos un cuerpo"); return; }

  await api("/api/save_mails", {texto: document.getElementById("destinatarios").value});

  const res = await api("/api/start", {
    proveedor: prov,
    correo: correo,
    password: password,
    destinatarios: dests,
    asuntos: asuntos,
    cuerpos: cuerposValidos,
    emin: emin,
    emax: emax,
    omitir_enviados: document.getElementById("omitirEnviados").checked,
    cv_base64: cvBase64,
    cv_nombre: cvNombre
  });
  if (!res.ok) {
    alert("Error: " + res.msg);
  }
}

async function detenerEnvio() {
  await api("/api/stop", {});
}

async function borrarSesion() {
  await api("/api/clear_session", {});
  enviadosCount = 0;
  document.getElementById("enviadosInfo").textContent = "Enviados: 0";
}

async function pollStatus() {
  try {
    const st = await api("/api/status");
    document.getElementById("btnEnviar").disabled = st.sending;
    document.getElementById("btnDetener").disabled = !st.sending;
    document.getElementById("progressBar").style.width =
      (st.total ? Math.round(100 * st.progress / st.total) : 0) + "%";
    document.getElementById("statusBar").textContent =
      st.sending ? ("Enviando " + st.progress + "/" + st.total + "...") :
      (st.total ? ("Listo — " + st.progress + "/" + st.total) : "Listo");

    const logEl = document.getElementById("logBox");
    if (logEl.value !== st.log) {
      logEl.value = st.log;
      logEl.scrollTop = logEl.scrollHeight;
    }
    enviadosCount = st.enviados_count || 0;
    document.getElementById("enviadosInfo").textContent = "Enviados: " + enviadosCount;
  } catch (e) {}
}

async function init() {
  actualizarNotaProv();
  renderCuerpos();
  const res = await api("/api/init");

  if (res.mails_txt !== undefined) {
    document.getElementById("destinatarios").value = res.mails_txt;
  }
  const s = res.sesion;
  if (s) {
    if (s.proveedor) document.getElementById("proveedor").value = s.proveedor;
    if (s.remitente) document.getElementById("correo").value = s.remitente;
    if (s.espera_min) document.getElementById("emin").value = s.espera_min;
    if (s.espera_max) document.getElementById("emax").value = s.espera_max;
    if (Array.isArray(s.asuntos)) {
      document.getElementById("asuntos").value = s.asuntos.join("\n");
    }
    if (Array.isArray(s.cuerpos) && s.cuerpos.length) {
      cuerpos = s.cuerpos;
      activeCuerpo = 0;
      renderCuerpos();
    }
    if (Array.isArray(s.enviados)) {
      enviadosCount = s.enviados.length;
      document.getElementById("enviadosInfo").textContent = "Enviados: " + enviadosCount;
    }
  }
  actualizarNotaProv();
  actualizarContador();
  setInterval(pollStatus, 700);
}

window.addEventListener("DOMContentLoaded", init);
</script>
</body>
</html>
"""


# === SERVIDOR HTTP ===
class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _leer_json(self):
        largo = int(self.headers.get("Content-Length", "0") or 0)
        if largo <= 0:
            return {}
        raw = self.rfile.read(largo)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            data = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if self.path == "/api/init":
            mails_txt = ""
            if os.path.isfile(ruta(ARCHIVO_MAILS)):
                try:
                    with open(ruta(ARCHIVO_MAILS), "r", encoding="utf-8") as f:
                        mails_txt = f.read()
                except Exception:
                    pass
            self._send_json({
                "mails_txt": mails_txt,
                "sesion": cargar_sesion(),
            })
            return

        if self.path == "/api/status":
            with ESTADO["lock"]:
                self._send_json({
                    "sending": ESTADO["sending"],
                    "progress": ESTADO["progress"],
                    "total": ESTADO["total"],
                    "log": "".join(ESTADO["log"]),
                    "enviados_count": len(ESTADO["enviados"]),
                })
            return

        self._send_json({"ok": False, "msg": "Not found"}, 404)

    def do_POST(self):
        data = self._leer_json()

        if self.path == "/api/save_mails":
            texto = data.get("texto", "")
            try:
                with open(ruta(ARCHIVO_MAILS), "w", encoding="utf-8") as f:
                    f.write(texto)
                self._send_json({"ok": True})
            except Exception as e:
                self._send_json({"ok": False, "msg": str(e)})
            return

        if self.path == "/api/test_creds":
            clave = data.get("proveedor", "gmail")
            prov = obtener_proveedor(clave)
            if not prov:
                self._send_json({"ok": False, "msg": "Proveedor no válido"})
                return
            correo = data.get("correo", "").strip()
            password = re.sub(r"\s+", "", data.get("password", ""))
            if clave == "apple":
                password = password.replace("-", "")
            if not validar_email(correo):
                self._send_json({"ok": False, "msg": "Correo no válido"})
                return
            if len(password) != prov["longitud"]:
                self._send_json({"ok": False, "msg": "La contraseña debe tener %d caracteres" % prov["longitud"]})
                return
            try:
                with conectar_smtp(prov, correo, password):
                    pass
                self._send_json({"ok": True})
            except Exception as e:
                self._send_json({"ok": False, "msg": str(e)})
            return

        if self.path == "/api/start":
            with ESTADO["lock"]:
                if ESTADO["sending"]:
                    self._send_json({"ok": False, "msg": "Ya hay un envío en curso"})
                    return
            clave = data.get("proveedor", "gmail")
            prov = obtener_proveedor(clave)
            if not prov:
                self._send_json({"ok": False, "msg": "Proveedor no válido"})
                return
            correo = data.get("correo", "").strip()
            password = re.sub(r"\s+", "", data.get("password", ""))
            if clave == "apple":
                password = password.replace("-", "")
            if not validar_email(correo):
                self._send_json({"ok": False, "msg": "Correo no válido"})
                return
            if len(password) != prov["longitud"]:
                self._send_json({"ok": False, "msg": "La contraseña debe tener %d caracteres" % prov["longitud"]})
                return

            dests = data.get("destinatarios", [])
            asuntos = data.get("asuntos", [])
            cuerpos = data.get("cuerpos", [])
            if not dests or not asuntos or not cuerpos:
                self._send_json({"ok": False, "msg": "Faltan destinatarios, asuntos o cuerpos"})
                return

            emin = int(data.get("emin") or ESPERA_MIN_DEF)
            emax = int(data.get("emax") or ESPERA_MAX_DEF)
            omitir = bool(data.get("omitir_enviados", True))

            datos_cv = None
            if data.get("cv_base64"):
                try:
                    datos_cv = base64.b64decode(data["cv_base64"])
                except Exception:
                    datos_cv = None
            elif os.path.isfile(ruta(ARCHIVO_CV)):
                try:
                    with open(ruta(ARCHIVO_CV), "rb") as f:
                        datos_cv = f.read()
                except Exception:
                    datos_cv = None

            cfg_sesion = {
                "proveedor": clave,
                "remitente": correo,
                "asuntos": asuntos,
                "cuerpos": cuerpos,
                "espera_min": emin,
                "espera_max": emax,
                "enviados": sorted(ESTADO["enviados"]),
            }
            guardar_sesion(cfg_sesion)

            with ESTADO["lock"]:
                ESTADO["sending"] = True
                ESTADO["stop_event"].clear()
                ESTADO["progress"] = 0
                ESTADO["total"] = 0
                ESTADO["log"] = []

            hilo = threading.Thread(
                target=_worker_envio,
                args=(prov, correo, password, dests, asuntos, cuerpos, datos_cv,
                      emin, emax, omitir, cfg_sesion),
                daemon=True,
            )
            hilo.start()
            self._send_json({"ok": True})
            return

        if self.path == "/api/stop":
            ESTADO["stop_event"].set()
            self._send_json({"ok": True})
            return

        if self.path == "/api/clear_session":
            with ESTADO["lock"]:
                ESTADO["enviados"] = set()
            if os.path.isfile(ruta(ARCHIVO_SESION)):
                try:
                    os.remove(ruta(ARCHIVO_SESION))
                except Exception:
                    pass
            self._send_json({"ok": True})
            return

        self._send_json({"ok": False, "msg": "Not found"}, 404)


# === MAIN ===
def main():
    puerto = 8765
    servidor = None
    for p in range(8765, 8790):
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            puerto = p
            break
        except OSError:
            continue
    if servidor is None:
        print("No se pudo abrir ningún puerto libre.")
        return

    url = "http://127.0.0.1:%d/" % puerto
    print("Interfaz abierta en: %s" % url)
    print("Pulsa Ctrl+C en esta terminal para cerrar.")
    threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nCerrando...")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()