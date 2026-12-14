import streamlit as st
import streamlit.components.v1 as components
import numpy as np
import pandas as pd
from decimal import Decimal, getcontext
import math

# Precisión extendida para evitar Momentum Falso (M0b) - Axioma de Identidad Natural
getcontext().prec = 80

st.set_page_config(
    page_title="Trayector Cardíaco PPG - Ley de Torres",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==============================================================================
# 1. SENSOR ÓPTICO PPG (CÁMARA + FLASH DEL SMARTPHONE VIA WEBRTC)
# ==============================================================================

SENSOR_PPG_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<style>
  body {
    font-family: 'Courier New', monospace;
    background-color: #0e1117;
    color: #fafafa;
    margin: 0;
    padding: 12px;
    border-radius: 10px;
    border: 1px solid #262730;
  }
  .panel {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .controles {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
  button {
    flex: 1;
    min-width: 130px;
    padding: 12px;
    font-family: 'Courier New', monospace;
    font-weight: bold;
    font-size: 14px;
    border: none;
    border-radius: 6px;
    cursor: pointer;
  }
  #btnIniciar { background-color: #ff4b4b; color: white; }
  #btnDetener { background-color: #31333f; color: #ccc; }
  #btnCopiar { background-color: #00cc96; color: #0e1117; display: none; }
  .metricas-vivo {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    background: #161a24;
    padding: 10px;
    border-radius: 6px;
    text-align: center;
  }
  .valor { font-size: 18px; font-weight: bold; color: #00cc96; }
  .etiqueta { font-size: 11px; color: #9fa6b2; }
  canvas {
    width: 100%;
    height: 150px;
    background: #090b10;
    border: 1px solid #262730;
    border-radius: 6px;
  }
  #estado {
    font-size: 12px;
    color: #ffd166;
    line-height: 1.4;
  }
  #salidaRR {
    width: 100%;
    box-sizing: border-box;
    background: #161a24;
    color: #00cc96;
    border: 1px solid #31333f;
    border-radius: 6px;
    padding: 8px;
    font-family: 'Courier New', monospace;
    font-size: 12px;
  }
</style>
</head>
<body>
<div class="panel">
  <div id="estado">
    1. Toca <b>Encender Flash y Sensor</b>.<br>
    2. Cubre suavemente la cámara trasera y el flash con la yema de tu dedo (sin presionar fuerte).
  </div>

  <div class="controles">
    <button id="btnIniciar" onclick="iniciarSensor()">Encender Flash y Sensor</button>
    <button id="btnDetener" onclick="detenerSensor()">Detener</button>
  </div>

  <div class="metricas-vivo">
    <div>
      <div class="valor" id="bpmVivo">--</div>
      <div class="etiqueta">BPM INSTANTÁNEO</div>
    </div>
    <div>
      <div class="valor" id="deltaVivo">--</div>
      <div class="etiqueta">ÚLTIMO ΔΦ</div>
    </div>
    <div>
      <div class="valor" id="conteoLatidos">0</div>
      <div class="etiqueta">LATIDOS (n)</div>
    </div>
  </div>

  <canvas id="ondaCanvas" width="600" height="150"></canvas>

  <div>
    <div class="etiqueta" style="margin-bottom:4px;">Serie R-R Capturada (ms) — Lista para Auditoría de Torres:</div>
    <textarea id="salidaRR" rows="2" readonly placeholder="Aquí aparecerán los intervalos R-R reales en milisegundos..."></textarea>
    <button id="btnCopiar" style="width:100%; margin-top:6px;" onclick="copiarRR()">Copiar Serie R-R para Analizar Abajo</button>
  </div>
</div>

<!-- Elementos ocultos para captura de video -->
<video id="video" playsinline style="display:none;"></video>
<canvas id="procCanvas" width="64" height="64" style="display:none;"></canvas>

<script>
let stream = null;
let animId = null;
let activo = false;

const video = document.getElementById('video');
const procCanvas = document.getElementById('procCanvas');
const procCtx = procCanvas.getContext('2d', { willReadFrequently: true });
const ondaCanvas = document.getElementById('ondaCanvas');
const ondaCtx = ondaCanvas.getContext('2d');

let bufferSeñal = [];
let tiemposPicos = [];
let intervalosRR = [];
let ultimoPicoTiempo = 0;
let subiendo = false;
let valorAnterior = 0;

async function iniciarSensor() {
  const estado = document.getElementById('estado');
  try {
    // Solicitar cámara trasera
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

    // Intentar encender el flash (torch)
    const track = stream.getVideoTracks()[0];
    const capacidades = track.getCapabilities ? track.getCapabilities() : {};
    if (capacidades.torch) {
      await track.applyConstraints({ advanced: [{ torch: true }] });
      estado.innerHTML = "<span style='color:#00cc96;'>● Flash activo.</span> Mantén el dedo quieto sobre el lente y la luz hasta capturar al menos 8-15 latidos.";
    } else {
      estado.innerHTML = "<span style='color:#ffd166;'>● Cámara activa (sin control automático de flash en este navegador).</span> Usa una fuente de luz externa o enciende la linterna.";
    }

    // Reiniciar buffers
    bufferSeñal = [];
    tiemposPicos = [];
    intervalosRR = [];
    ultimoPicoTiempo = 0;
    activo = true;
    document.getElementById('btnCopiar').style.display = 'none';
    procesarFrame();
  } catch (err) {
    estado.innerHTML = "<span style='color:#ff4b4b;'>Error de acceso a cámara:</span> " + err.message + ". Asegúrate de abrir el enlace en Chrome/Safari con HTTPS y dar permiso de cámara.";
  }
}

function detenerSensor() {
  activo = false;
  if (animId) cancelAnimationFrame(animId);
  if (stream) {
    stream.getTracks().forEach(t => t.stop());
    stream = null;
  }
  document.getElementById('estado').innerHTML = "Sensor detenido. Copia la serie R-R capturada y pégala en el panel inferior.";
  if (intervalosRR.length >= 2) {
    document.getElementById('btnCopiar').style.display = 'block';
  }
}

function procesarFrame() {
  if (!activo) return;

  procCtx.drawImage(video, 0, 0, 64, 64);
  const frame = procCtx.getImageData(0, 0, 64, 64).data;

  // Extraer promedio del canal Rojo (R) y verificar saturación de dedo
  let sumaRojo = 0;
  let sumaVerde = 0;
  const pixeles = frame.length / 4;
  for (let i = 0; i < frame.length; i += 4) {
    sumaRojo += frame[i];
    sumaVerde += frame[i + 1];
  }
  const promRojo = sumaRojo / pixeles;
  const promVerde = sumaVerde / pixeles;

  // Invertimos señal porque mayor volumen sanguíneo = mayor absorción = menor luz reflejada
  const señalInvertida = 255 - promRojo;
  bufferSeñal.push(señalInvertida);
  if (bufferSeñal.length > 180) bufferSeñal.shift();

  // Filtro pasa-banda simple (media móvil corta - media móvil larga)
  if (bufferSeñal.length > 20) {
    const mediaCorta = promedio(bufferSeñal.slice(-4));
    const mediaLarga = promedio(bufferSeñal.slice(-25));
    const filtrada = mediaCorta - mediaLarga;

    const ahora = performance.now();

    // Detección de dedo colocado (canal rojo dominante sobre verde)
    if (promRojo > 120 && promRojo > promVerde * 1.4) {
      // Detección de cresta sistólica (cruce de pendiente positiva a negativa)
      if (filtrada > valorAnterior && filtrada > 0.15) {
        subiendo = true;
      } else if (subiendo && filtrada < valorAnterior) {
        subiendo = false;
        const deltaMs = ahora - ultimoPicoTiempo;

        // Filtro fisiológico (40 a 200 BPM -> 300ms a 1500ms)
        if (ultimoPicoTiempo > 0 && deltaMs >= 300 && deltaMs <= 1500) {
          intervalosRR.push(Number(deltaMs.toFixed(2)));
          actualizarUI(deltaMs);
        }
        ultimoPicoTiempo = ahora;
      }
    }
    valorAnterior = filtrada;
  }

  dibujarOnda();
  animId = requestAnimationFrame(procesarFrame);
}

function promedio(arr) {
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}

function actualizarUI(rrActual) {
  const n = intervalosRR.length;
  const bpm = 60000 / rrActual;
  document.getElementById('bpmVivo').innerText = bpm.toFixed(1);
  document.getElementById('conteoLatidos').innerText = n;

  if (n >= 2) {
    const dPhi = intervalosRR[n - 1] / intervalosRR[n - 2];
    document.getElementById('deltaVivo').innerText = dPhi.toFixed(4);
  }
  document.getElementById('salidaRR').value = intervalosRR.join(", ");
}

function dibujarOnda() {
  const w = ondaCanvas.width;
  const h = ondaCanvas.height;
  ondaCtx.clearRect(0, 0, w, h);

  if (bufferSeñal.length < 10) return;

  // Normalizar últimos 150 puntos para visualización sinusoidal clara
  const ventana = bufferSeñal.slice(-150);
  const min = Math.min(...ventana);
  const max = Math.max(...ventana);
  const rango = (max - min) || 1;

  ondaCtx.strokeStyle = "#ff4b4b";
  ondaCtx.lineWidth = 2.5;
  ondaCtx.beginPath();

  for (let i = 0; i < ventana.length; i++) {
    const x = (i / (ventana.length - 1)) * w;
    const norm = (ventana[i] - min) / rango;
    const y = h - (norm * (h - 24) + 12);
    if (i === 0) ondaCtx.moveTo(x, y);
    else ondaCtx.lineTo(x, y);
  }
  ondaCtx.stroke();
}

function copiarRR() {
  const campo = document.getElementById('salidaRR');
  campo.select();
  navigator.clipboard.writeText(campo.value);
  document.getElementById('btnCopiar').innerText = "¡Copiado! Pégalo en el cuadro de abajo";
}
</script>
</body>
</html>
"""

# ==============================================================================
# 2. NÚCLEO MATEMÁTICO: LEY DE CONSERVACIÓN DE LA IDENTIDAD (TEOREMA DE TORRES)
# ==============================================================================

def calcular_metricas_torres(intervalos_rr_ms):
    n = len(intervalos_rr_ms)
    if n < 2:
        return None

    rr_dec = [Decimal(str(x)) if x > 0 else Decimal('0.0001') for x in intervalos_rr_ms]

    # Diferenciales de fase instantáneos (ΔΦ_i = RR_{i+1} / RR_i)
    deltas_phi = [rr_dec[i + 1] / rr_dec[i] for i in range(n - 1)]

    # Ordenador de Fase / Trayector (Ñ = Σ ΔΦ)
    trayector_N = sum(deltas_phi)

    deltas_float = [float(d) for d in deltas_phi]
    huella_delta_phi = float(np.mean(deltas_float) * np.std(deltas_float))

    m_observado = sum(rr_dec) / Decimal(str(n))
    bpm_promedio = Decimal('60000') / m_observado

    # Entropía de Torres (Snat = Mn / n!)
    n_factorial = Decimal(str(math.factorial(min(n, 50))))
    s_nat = m_observado / n_factorial

    # Desentropía de Torres (D): Igualación final
    trayector_ideal = Decimal(str(n - 1))
    factor_desentropia = trayector_ideal / trayector_N if trayector_N != 0 else Decimal('1')
    m0_reconstruido = m_observado * factor_desentropia

    error_fase = abs(Decimal('1') - factor_desentropia)
    conservacion_pct = max(0.0, float((Decimal('1') - error_fase) * Decimal('100')))

    return {
        "n_latidos": n,
        "bpm": float(bpm_promedio),
        "M0_ms": float(m0_reconstruido),
        "Mn_ms": float(m_observado),
        "deltas_phi": deltas_float,
        "huella_delta_phi": huella_delta_phi,
        "trayector_N": float(trayector_N),
        "S_nat": f"{s_nat:.6e}",
        "conservacion_pct": conservacion_pct,
        "factor_D": float(factor_desentropia)
    }


def generar_ondas_sinusoidales(intervalos_rr_ms, metricas, resolucion_hz=250):
    t_total = []
    onda_observada = []
    onda_m0_conservada = []

    tiempo_acumulado = 0.0
    fase_observada = 0.0
    fase_m0 = 0.0
    freq_m0_hz = 1000.0 / metricas["M0_ms"]

    for rr in intervalos_rr_ms:
        duracion_seg = rr / 1000.0
        n_puntos = max(10, int(duracion_seg * resolucion_hz))
        dt = duracion_seg / n_puntos
        freq_inst_hz = 1000.0 / rr

        for _ in range(n_puntos):
            tiempo_acumulado += dt
            fase_observada += 2.0 * np.pi * freq_inst_hz * dt
            fase_m0 += 2.0 * np.pi * freq_m0_hz * dt

            pulso_mn = np.sin(fase_observada) + 0.25 * np.sin(2 * fase_observada)
            pulso_m0 = np.sin(fase_m0) + 0.25 * np.sin(2 * fase_m0)

            t_total.append(tiempo_acumulado)
            onda_observada.append(pulso_mn)
            onda_m0_conservada.append(pulso_m0)

    return pd.DataFrame({
        "Tiempo (s)": t_total,
        "Pulso Observado (Mn)": onda_observada,
        "Identidad Natural (M0 - Desentropía)": onda_m0_conservada
    })


# ==============================================================================
# 3. INTERFAZ MÓVIL DE AUDITORÍA CARDÍACA
# ==============================================================================

st.title("Trayector Cardíaco M0 (Sensor Óptico PPG)")
st.caption("Ley de Conservación de la Identidad — Teorema de Torres (M0 = D)")

modo = st.radio(
    "Modo de Captura:",
    ("Sensor Óptico Smartphone (Flash + Cámara)", "Simulador Benchmark"),
    horizontal=True
)

if modo == "Sensor Óptico Smartphone (Flash + Cámara)":
    st.subheader("Paso 1: Captura Óptica en Vivo")
    components.html(SENSOR_PPG_HTML, height=440)

    st.subheader("Paso 2: Auditoría de Desentropía (Pegar Serie R-R)")
    entrada_rr = st.text_area(
        "Pega aquí los intervalos R-R capturados por el sensor (en ms):",
        value="810.5, 825.0, 805.2, 818.4, 830.1, 812.0, 809.8, 822.3",
        height=70
    )
    try:
        intervalos_rr = [float(x.strip()) for x in entrada_rr.split(",") if x.strip()]
    except ValueError:
        st.error("Formato inválido. Asegúrate de que solo haya números separados por comas.")
        intervalos_rr = []
else:
    col_s1, col_s2, col_s3 = st.columns(3)
    bpm_base = col_s1.slider("BPM Basal (M0)", 45, 180, 72)
    n_latidos = col_s2.slider("Latidos (n)", 5, 40, 15)
    desfase_hrv = col_s3.slider("Desfase HRV (%)", 0.0, 25.0, 4.5, step=0.5)

    rng = np.random.default_rng(42)
    rr_base_ms = 60000.0 / bpm_base
    ruido = rng.normal(0, rr_base_ms * (desfase_hrv / 100.0), size=n_latidos)
    intervalos_rr = np.clip(rr_base_ms + ruido, 250.0, 2000.0).tolist()

if len(intervalos_rr) >= 2:
    metricas = calcular_metricas_torres(intervalos_rr)

    st.markdown("---")
    st.subheader("Métricas de Conservación de Identidad")
    c1, c2, c3 = st.columns(3)
    c1.metric("Ritmo Cardíaco", f"{metricas['bpm']:.1f} BPM", f"n = {metricas['n_latidos']} latidos")
    c2.metric("Identidad Natural (M0)", f"{metricas['M0_ms']:.2f} ms", f"Mn: {metricas['Mn_ms']:.2f} ms")
    c3.metric("Conservación M0 (D)", f"{metricas['conservacion_pct']:.2f}%", f"Factor D: {metricas['factor_D']:.5f}")

    c4, c5, c6 = st.columns(3)
    c4.metric("Trayector (Ñ = ΣΔΦ)", f"{metricas['trayector_N']:.5f}")
    c5.metric("Huella ΔΦ", f"{metricas['huella_delta_phi']:.5f}")
    c6.metric("Entropía Torres (Snat)", metricas["S_nat"])

    st.subheader("Onda Sinusoidal: Pulso Observado (Mn) vs. Identidad Pura (M0)")
    df_ondas = generar_ondas_sinusoidales(intervalos_rr, metricas)
    st.line_chart(
        df_ondas.set_index("Tiempo (s)"),
        color=["#FF4B4B", "#00CC96"],
        height=300
    )

    st.subheader("Diferencial de Fase (ΔΦ) Latido a Latido")
    df_fase = pd.DataFrame({
        "Latido": range(1, len(metricas["deltas_phi"]) + 1),
        "Diferencial de Fase (ΔΦ)": metricas["deltas_phi"],
        "Orden Puro (1.0)": [1.0] * len(metricas["deltas_phi"])
    }).set_index("Latido")
    st.line_chart(df_fase, color=["#1F77B4", "#888888"], height=240)
else:
    st.warning("Se requieren al menos 2 latidos capturados para calcular el Diferencial de Fase (ΔΦ).")
