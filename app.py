import streamlit as st
import streamlit.components.v1 as components
import numpy as np
import pandas as pd
from decimal import Decimal, getcontext
import math

# Precisión extendida (Axioma de Identidad Natural)
getcontext().prec = 80

st.set_page_config(
    page_title="Trayector Cardíaco M0 - Ley de Torres",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==============================================================================
# 1. APLICACIÓN MÓVIL INTEGRADA: SENSOR PPG + MOTOR DE DESENTROPÍA EN VIVO
# ==============================================================================

APP_PPG_TORRES_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; }
  body {
    font-family: 'Courier New', monospace;
    background-color: #0e1117;
    color: #fafafa;
    margin: 0;
    padding: 10px;
  }
  .seccion {
    background: #131722;
    border: 1px solid #262730;
    border-radius: 10px;
    padding: 14px;
    margin-bottom: 14px;
  }
  .titulo-sec {
    font-size: 15px;
    font-weight: bold;
    color: #fafafa;
    margin-bottom: 10px;
    border-bottom: 1px solid #262730;
    padding-bottom: 6px;
  }
  .controles {
    display: flex;
    gap: 8px;
    margin-bottom: 10px;
  }
  button {
    flex: 1;
    padding: 12px 8px;
    font-family: 'Courier New', monospace;
    font-weight: bold;
    font-size: 13px;
    border: none;
    border-radius: 6px;
    cursor: pointer;
  }
  #btnIniciar { background-color: #ff4b4b; color: white; }
  #btnDetener { background-color: #31333f; color: #ccc; }
  #btnReiniciar { background-color: #1f2937; color: #9ca3af; flex: 0.6; }

  #estado {
    font-size: 12px;
    color: #ffd166;
    line-height: 1.4;
    margin-bottom: 10px;
  }

  /* Grid de métricas dinámicas */
  .grid-metricas {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 10px;
  }
  .tarjeta {
    background: #1a1f2e;
    border: 1px solid #2a3142;
    border-radius: 8px;
    padding: 10px 6px;
    text-align: center;
  }
  .tarjeta-etiqueta {
    font-size: 10px;
    color: #9fa6b2;
    margin-bottom: 4px;
    text-transform: uppercase;
  }
  .tarjeta-valor {
    font-size: 16px;
    font-weight: bold;
    color: #00cc96;
    word-break: break-all;
  }
  .tarjeta-sub {
    font-size: 10px;
    color: #6b7280;
    margin-top: 3px;
  }

  canvas {
    width: 100%;
    height: 165px;
    background: #090b10;
    border: 1px solid #262730;
    border-radius: 8px;
    display: block;
  }
  .leyenda {
    display: flex;
    justify-content: center;
    gap: 16px;
    font-size: 11px;
    margin-top: 6px;
    color: #cbd5e1;
  }
  .dot-rojo { color: #ff4b4b; font-weight: bold; }
  .dot-verde { color: #00cc96; font-weight: bold; }
  .dot-azul { color: #38bdf8; font-weight: bold; }

  textarea {
    width: 100%;
    background: #090b10;
    color: #00cc96;
    border: 1px solid #31333f;
    border-radius: 6px;
    padding: 8px;
    font-family: 'Courier New', monospace;
    font-size: 11px;
    margin-top: 6px;
  }
  .btn-copiar {
    width: 100%;
    margin-top: 6px;
    background-color: #00cc96;
    color: #0e1117;
  }
</style>
</head>
<body>

<!-- SECCIÓN 1: CAPTURA ÓPTICA EN VIVO -->
<div class="seccion">
  <div class="titulo-sec">1. Sensor Óptico PPG (Moto G72 — Flash + Lente Principal)</div>
  <div id="estado">
    Apoya suavemente la yema del dedo cubriendo el <b>Flash LED y el lente superior grande</b>, luego pulsa <b>Encender Flash</b>.
  </div>
  <div class="controles">
    <button id="btnIniciar" onclick="iniciarSensor()">Encender Flash</button>
    <button id="btnDetener" onclick="detenerSensor()">Pausar</button>
    <button id="btnReiniciar" onclick="reiniciarDatos()">Limpiar</button>
  </div>

  <canvas id="ondaVivoCanvas" width="600" height="165"></canvas>
  <div class="leyenda">
    <span><span class="dot-rojo">━━</span> Señal Óptica Capilar (Pulso en Vivo)</span>
  </div>
</div>

<!-- SECCIÓN 2: MÉTRICAS DE CONSERVACIÓN DE IDENTIDAD (ACTUALIZACIÓN EN TIEMPO REAL) -->
<div class="seccion">
  <div class="titulo-sec">2. Métricas de Conservación de Identidad (Teorema de Torres)</div>

  <div class="grid-metricas">
    <div class="tarjeta">
      <div class="tarjeta-etiqueta">Ritmo Cardíaco</div>
      <div class="tarjeta-valor" id="m_bpm">--</div>
      <div class="tarjeta-sub" id="m_n">n = 0 latidos</div>
    </div>
    <div class="tarjeta">
      <div class="tarjeta-etiqueta">Identidad Natural (M0)</div>
      <div class="tarjeta-valor" id="m_m0">--</div>
      <div class="tarjeta-sub" id="m_mn">Mn: -- ms</div>
    </div>
    <div class="tarjeta">
      <div class="tarjeta-etiqueta">Conservación M0 (D)</div>
      <div class="tarjeta-valor" id="m_cons">--</div>
      <div class="tarjeta-sub" id="m_factord">Factor D: --</div>
    </div>
  </div>

  <div class="grid-metricas">
    <div class="tarjeta">
      <div class="tarjeta-etiqueta">Trayector (Ñ = ΣΔΦ)</div>
      <div class="tarjeta-valor" id="m_trayector">--</div>
      <div class="tarjeta-sub">Ordenador de Fase</div>
    </div>
    <div class="tarjeta">
      <div class="tarjeta-etiqueta">Último / Huella ΔΦ</div>
      <div class="tarjeta-valor" id="m_dphi">--</div>
      <div class="tarjeta-sub" id="m_huella">Huella: --</div>
    </div>
    <div class="tarjeta">
      <div class="tarjeta-etiqueta">Entropía Torres (Snat)</div>
      <div class="tarjeta-valor" id="m_snat" style="font-size:13px;">--</div>
      <div class="tarjeta-sub">Mn / n!</div>
    </div>
  </div>
</div>

<!-- SECCIÓN 3: ONDA SINUSOIDAL COMPARATIVA (Mn vs M0) -->
<div class="seccion">
  <div class="titulo-sec">3. Onda Sinusoidal: Pulso Observado (Mn) vs. Identidad Pura (M0)</div>
  <canvas id="ondaComparativaCanvas" width="600" height="165"></canvas>
  <div class="leyenda">
    <span><span class="dot-rojo">━━</span> Pulso Observado (Mn)</span>
    <span><span class="dot-verde">━━</span> Identidad Natural (M0 = D)</span>
  </div>
</div>

<!-- SECCIÓN 4: TRAZA DEL DIFERENCIAL DE FASE (ΔΦ) -->
<div class="seccion">
  <div class="titulo-sec">4. Diferencial de Fase (ΔΦ) Latido a Latido</div>
  <canvas id="faseCanvas" width="600" height="145"></canvas>
  <div class="leyenda">
    <span><span class="dot-azul">━━</span> ΔΦ Instantáneo</span>
    <span><span style="color:#6b7280;">┄┄</span> Orden Puro (ΔΦ = 1.0000)</span>
  </div>
</div>

<!-- SECCIÓN 5: REGISTRO R-R EXPORTABLE -->
<div class="seccion">
  <div class="titulo-sec">5. Registro de Intervalos R-R Capturados (ms)</div>
  <textarea id="salidaRR" rows="2" readonly placeholder="Esperando detección de latidos..."></textarea>
  <button class="btn-copiar" id="btnCopiar" onclick="copiarRR()">Copiar Serie R-R</button>
</div>

<video id="video" playsinline style="display:none;"></video>
<canvas id="procCanvas" width="64" height="64" style="display:none;"></canvas>

<script>
let stream = null;
let animId = null;
let activo = false;

const video = document.getElementById('video');
const procCanvas = document.getElementById('procCanvas');
const procCtx = procCanvas.getContext('2d', { willReadFrequently: true });

const vivoCanvas = document.getElementById('ondaVivoCanvas');
const vivoCtx = vivoCanvas.getContext('2d');

const compCanvas = document.getElementById('ondaComparativaCanvas');
const compCtx = compCanvas.getContext('2d');

const faseCanvas = document.getElementById('faseCanvas');
const faseCtx = faseCanvas.getContext('2d');

let bufferSeñal = [];
let intervalosRR = [];
let ultimoPicoTiempo = 0;
let subiendo = false;
let valorAnterior = 0;

// Escala de punto fijo BigInt (10^18) para evitar Momentum Falso (M0b)
const ESCALA = 1000000000000000000n;

async function iniciarSensor() {
  const estado = document.getElementById('estado');
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: {
        facingMode: { ideal: "environment" },
        width: { ideal: 128 },
        height: { ideal: 128 },
        frameRate: { ideal: 60 }
      },
      audio: false
    });

    video.srcObject = stream;
    await video.play();

    const track = stream.getVideoTracks()[0];
    const capacidades = track.getCapabilities ? track.getCapabilities() : {};
    if (capacidades.torch) {
      await track.applyConstraints({ advanced: [{ torch: true }] });
      estado.innerHTML = "<span style='color:#00cc96;'>● Flash LED encendido.</span> Mantén el dedo quieto; las métricas de Torres se actualizarán automáticamente a partir del 2.º latido.";
    } else {
      estado.innerHTML = "<span style='color:#ffd166;'>● Cámara activa.</span> Si el flash no encendió, activa la linterna del teléfono.";
    }

    activo = true;
    procesarFrame();
  } catch (err) {
    estado.innerHTML = "<span style='color:#ff4b4b;'>Error de cámara:</span> " + err.message;
  }
}

function detenerSensor() {
  activo = false;
  if (animId) cancelAnimationFrame(animId);
  if (stream) {
    stream.getTracks().forEach(t => t.stop());
    stream = null;
  }
  document.getElementById('estado').innerHTML = "Sensor en pausa. Puedes reanudar o copiar tu serie R-R abajo.";
}

function reiniciarDatos() {
  bufferSeñal = [];
  intervalosRR = [];
  ultimoPicoTiempo = 0;
  subiendo = false;
  valorAnterior = 0;
  document.getElementById('salidaRR').value = "";
  ['m_bpm','m_m0','m_cons','m_trayector','m_dphi','m_snat'].forEach(id => {
    document.getElementById(id).innerText = "--";
  });
  document.getElementById('m_n').innerText = "n = 0 latidos";
  document.getElementById('m_mn').innerText = "Mn: -- ms";
  document.getElementById('m_factord').innerText = "Factor D: --";
  document.getElementById('m_huella').innerText = "Huella: --";
  vivoCtx.clearRect(0, 0, vivoCanvas.width, vivoCanvas.height);
  compCtx.clearRect(0, 0, compCanvas.width, compCanvas.height);
  faseCtx.clearRect(0, 0, faseCanvas.width, faseCanvas.height);
}

function procesarFrame() {
  if (!activo) return;

  procCtx.drawImage(video, 0, 0, 64, 64);
  const frame = procCtx.getImageData(0, 0, 64, 64).data;

  let sumaRojo = 0;
  let sumaVerde = 0;
  const pixeles = frame.length / 4;
  for (let i = 0; i < frame.length; i += 4) {
    sumaRojo += frame[i];
    sumaVerde += frame[i + 1];
  }
  const promRojo = sumaRojo / pixeles;
  const promVerde = sumaVerde / pixeles;

  const señalInvertida = 255 - promRojo;
  bufferSeñal.push(señalInvertida);
  if (bufferSeñal.length > 180) bufferSeñal.shift();

  if (bufferSeñal.length > 20) {
    const mediaCorta = promedio(bufferSeñal.slice(-4));
    const mediaLarga = promedio(bufferSeñal.slice(-25));
    const filtrada = mediaCorta - mediaLarga;
    const ahora = performance.now();

    if (promRojo > 120 && promRojo > promVerde * 1.4) {
      if (filtrada > valorAnterior && filtrada > 0.15) {
        subiendo = true;
      } else if (subiendo && filtrada < valorAnterior) {
        subiendo = false;
        const deltaMs = ahora - ultimoPicoTiempo;

        if (ultimoPicoTiempo > 0 && deltaMs >= 300 && deltaMs <= 1500) {
          intervalosRR.push(Number(deltaMs.toFixed(2)));
          document.getElementById('salidaRR').value = intervalosRR.join(", ");
          actualizarMotorTorres();
        }
        ultimoPicoTiempo = ahora;
      }
    }
    valorAnterior = filtrada;
  }

  dibujarOndaVivo();
  animId = requestAnimationFrame(procesarFrame);
}

// ==============================================================================
// MOTOR MATEMÁTICO DE TORRES EN TIEMPO REAL (M0, Mn, ΔΦ, Ñ, Snat, D)
// ==============================================================================
function actualizarMotorTorres() {
  const n = intervalosRR.length;
  document.getElementById('m_n').innerText = `n = ${n} latidos`;

  if (n < 2) {
    const bpm1 = 60000 / intervalosRR[0];
    document.getElementById('m_bpm').innerText = `${bpm1.toFixed(1)} BPM`;
    document.getElementById('m_mn').innerText = `Mn: ${intervalosRR[0].toFixed(2)} ms`;
    return;
  }

  // Conversión a BigInt escalado (18 decimales) para precisión de fase
  const rrBig = intervalosRR.map(v => BigInt(Math.round(v * 1e6)) * 1000000000000n);

  let trayectorBig = 0n;
  const deltasFloat = [];

  for (let i = 0; i < n - 1; i++) {
    const dPhiBig = (rrBig[i + 1] * ESCALA) / rrBig[i];
    trayectorBig += dPhiBig;
    deltasFloat.push(Number(dPhiBig) / 1e18);
  }

  // Momentum Observado (Mn)
  const sumaRRBig = rrBig.reduce((a, b) => a + b, 0n);
  const mnBig = sumaRRBig / BigInt(n);
  const mnMs = Number(mnBig) / 1e18;
  const bpmPromedio = 60000 / mnMs;

  // Desentropía de Torres (D): Factor de igualación final
  const trayectorIdealBig = BigInt(n - 1) * ESCALA;
  const factorDBig = (trayectorIdealBig * ESCALA) / trayectorBig;
  const m0Big = (mnBig * factorDBig) / ESCALA;

  const m0Ms = Number(m0Big) / 1e18;
  const factorD = Number(factorDBig) / 1e18;
  const trayectorN = Number(trayectorBig) / 1e18;

  // Conservación de Identidad (%)
  const errorFase = Math.abs(1.0 - factorD);
  const conservacionPct = Math.max(0.0, (1.0 - errorFase) * 100.0);

  // Huella digital ΔΦ (media * desviación estándar)
  const mediaDelta = promedio(deltasFloat);
  const varDelta = promedio(deltasFloat.map(x => Math.pow(x - mediaDelta, 2)));
  const huellaDelta = mediaDelta * Math.sqrt(varDelta);
  const ultimoDelta = deltasFloat[deltasFloat.length - 1];

  // Entropía de Torres (Snat = Mn / n!)
  const nEfectivo = Math.min(n, 50);
  let factorial = 1.0;
  for (let k = 2; k <= nEfectivo; k++) factorial *= k;
  const sNat = mnMs / factorial;

  // Actualizar tarjetas en vivo
  document.getElementById('m_bpm').innerText = `${bpmPromedio.toFixed(1)} BPM`;
  document.getElementById('m_m0').innerText = `${m0Ms.toFixed(2)} ms`;
  document.getElementById('m_mn').innerText = `Mn: ${mnMs.toFixed(2)} ms`;
  document.getElementById('m_cons').innerText = `${conservacionPct.toFixed(2)}%`;
  document.getElementById('m_factord').innerText = `Factor D: ${factorD.toFixed(5)}`;
  document.getElementById('m_trayector').innerText = trayectorN.toFixed(5);
  document.getElementById('m_dphi').innerText = ultimoDelta.toFixed(4);
  document.getElementById('m_huella').innerText = `Huella: ${huellaDelta.toFixed(5)}`;
  document.getElementById('m_snat').innerText = sNat.toExponential(4);

  // Actualizar gráficas comparativas y de fase
  dibujarOndaComparativa(intervalosRR, m0Ms);
  dibujarTrazaFase(deltasFloat);
}

function dibujarOndaVivo() {
  const w = vivoCanvas.width;
  const h = vivoCanvas.height;
  vivoCtx.clearRect(0, 0, w, h);
  if (bufferSeñal.length < 10) return;

  const ventana = bufferSeñal.slice(-150);
  const min = Math.min(...ventana);
  const max = Math.max(...ventana);
  const rango = (max - min) || 1;

  vivoCtx.strokeStyle = "#ff4b4b";
  vivoCtx.lineWidth = 2.5;
  vivoCtx.beginPath();
  for (let i = 0; i < ventana.length; i++) {
    const x = (i / (ventana.length - 1)) * w;
    const norm = (ventana[i] - min) / rango;
    const y = h - (norm * (h - 24) + 12);
    if (i === 0) vivoCtx.moveTo(x, y);
    else vivoCtx.lineTo(x, y);
  }
  vivoCtx.stroke();
}

function dibujarOndaComparativa(rrList, m0Ms) {
  const w = compCanvas.width;
  const h = compCanvas.height;
  compCtx.clearRect(0, 0, w, h);

  // Mostrar últimos 12 latidos para claridad visual
  const subRR = rrList.slice(-12);
  const puntosMn = [];
  const puntosM0 = [];

  let faseMn = 0.0;
  let faseM0 = 0.0;
  const freqM0 = 1000.0 / m0Ms;

  for (const rr of subRR) {
    const dur = rr / 1000.0;
    const pasos = 24;
    const dt = dur / pasos;
    const freqInst = 1000.0 / rr;

    for (let s = 0; s < pasos; s++) {
      faseMn += 2 * Math.PI * freqInst * dt;
      faseM0 += 2 * Math.PI * freqM0 * dt;
      puntosMn.push(Math.sin(faseMn) + 0.25 * Math.sin(2 * faseMn));
      puntosM0.push(Math.sin(faseM0) + 0.25 * Math.sin(2 * faseM0));
    }
  }

  trazarSerie(compCtx, puntosMn, w, h, "#ff4b4b", 2.2);
  trazarSerie(compCtx, puntosM0, w, h, "#00cc96", 2.0);
}

function trazarSerie(ctx, datos, w, h, color, grosor) {
  if (datos.length < 2) return;
  ctx.strokeStyle = color;
  ctx.lineWidth = grosor;
  ctx.beginPath();
  for (let i = 0; i < datos.length; i++) {
    const x = (i / (datos.length - 1)) * w;
    // Rango sinusoidal aprox [-1.3, 1.3]
    const norm = (datos[i] + 1.3) / 2.6;
    const y = h - (norm * (h - 24) + 12);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();
}

function dibujarTrazaFase(deltas) {
  const w = faseCanvas.width;
  const h = faseCanvas.height;
  faseCtx.clearRect(0, 0, w, h);

  // Línea de referencia Orden Puro (ΔΦ = 1.0)
  const yCentro = h / 2;
  faseCtx.strokeStyle = "#4b5563";
  faseCtx.setLineDash([5, 5]);
  faseCtx.lineWidth = 1;
  faseCtx.beginPath();
  faseCtx.moveTo(0, yCentro);
  faseCtx.lineTo(w, yCentro);
  faseCtx.stroke();
  faseCtx.setLineDash([]);

  if (deltas.length < 2) return;

  const ventana = deltas.slice(-20);
  const maxDesv = Math.max(0.05, ...ventana.map(d => Math.abs(d - 1.0)));

  faseCtx.strokeStyle = "#38bdf8";
  faseCtx.lineWidth = 2.5;
  faseCtx.beginPath();

  for (let i = 0; i < ventana.length; i++) {
    const x = (i / (ventana.length - 1)) * w;
    const desvNorm = (ventana[i] - 1.0) / maxDesv;
    const y = yCentro - (desvNorm * (h / 2 - 16));
    if (i === 0) faseCtx.moveTo(x, y);
    else faseCtx.lineTo(x, y);
  }
  faseCtx.stroke();
}

function promedio(arr) {
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}

function copiarRR() {
  const campo = document.getElementById('salidaRR');
  campo.select();
  navigator.clipboard.writeText(campo.value);
  const btn = document.getElementById('btnCopiar');
  btn.innerText = "¡Serie R-R Copiada al Portapapeles!";
  setTimeout(() => { btn.innerText = "Copiar Serie R-R"; }, 2000);
}
</script>
</body>
</html>
"""

# ==============================================================================
# 2. INTERFAZ PRINCIPAL + AUDITORÍA PYTHON DE 80 DÍGITOS (OPCIONAL)
# ==============================================================================

st.title("Trayector Cardíaco M0 — Ley de Torres")
st.caption("Sistema de Auditoría de Identidad Estructural y Desentropía de Fase (M0 = D)")

components.html(APP_PPG_TORRES_HTML, height=1120, scrolling=False)

with st.expander("Auditoría Offline de Alta Precisión (80 Dígitos Decimal)"):
    st.write("Pega aquí una serie R-R capturada si deseas verificar el cálculo con precisión Decimal de 80 dígitos:")
    rr_manual = st.text_input("Serie R-R (ms):", placeholder="Ej: 812.5, 820.1, 808.4...")
    if rr_manual:
        try:
            vals = [Decimal(x.strip()) for x in rr_manual.split(",") if x.strip()]
            if len(vals) >= 2:
                n = len(vals)
                deltas = [vals[i + 1] / vals[i] for i in range(n - 1)]
                trayector = sum(deltas)
                mn = sum(vals) / Decimal(str(n))
                factor_d = Decimal(str(n - 1)) / trayector
                m0 = mn * factor_d
                s_nat = mn / Decimal(str(math.factorial(min(n, 50))))
                st.json({
                    "n_latidos": n,
                    "M0_ms": str(m0)[:25],
                    "Mn_ms": str(mn)[:25],
                    "Trayector_N": str(trayector)[:25],
                    "Factor_D": str(factor_d)[:25],
                    "S_nat": f"{s_nat:.10e}"
                })
        except Exception as e:
            st.error(f"Error en formato numérico: {e}")
