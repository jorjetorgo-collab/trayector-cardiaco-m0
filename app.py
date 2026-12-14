import streamlit as st
import numpy as np
import pandas as pd
from decimal import Decimal, getcontext
import math

# Configuración de precisión extendida (Axioma de Identidad Natural)
getcontext().prec = 80

st.set_page_config(
    page_title="Trayector Cardíaco M0 - Ley de Torres",
    layout="wide"
)

# ==============================================================================
# NÚCLEO MATEMÁTICO: LEY DE CONSERVACIÓN DE LA IDENTIDAD (TEOREMA DE TORRES)
# ==============================================================================

def calcular_metricas_torres(intervalos_rr_ms):
    """
    Procesa la serie de intervalos R-R (en milisegundos) como Momentum Observado (Mn)
    y calcula el Diferencial de Fase (ΔΦ), el Trayector (Ñ) y la Desentropía (D).
    """
    n = len(intervalos_rr_ms)
    if n < 2:
        return None

    # Conversión a Decimal de alta precisión para evitar Momentum Falso (M0b)
    rr_dec = [Decimal(str(x)) if x > 0 else Decimal('0.0001') for x in intervalos_rr_ms]

    # 1. Diferenciales de fase instantáneos (ΔΦ_i = RR_{i+1} / RR_i)
    deltas_phi = []
    for i in range(n - 1):
        d_phi = rr_dec[i + 1] / rr_dec[i]
        deltas_phi.append(d_phi)

    # 2. Ordenador de Fase / Trayector (Ñ = Σ ΔΦ)
    trayector_N = sum(deltas_phi)

    # Huella digital del segmento (Extractor Ciego: media * desviación estándar)
    deltas_float = [float(d) for d in deltas_phi]
    huella_delta_phi = float(np.mean(deltas_float) * np.std(deltas_float))

    # 3. Momentum Observado (Mn) y Momentum Natural (M0)
    # M0 es la media armónica/estructural conservada del sistema cerrado
    m_observado = sum(rr_dec) / Decimal(str(n))
    bpm_promedio = Decimal('60000') / m_observado

    # 4. Entropía del sistema (n!) y Entropía de Torres (S_nat = Mn / n!)
    # Limitamos n! efectivo para evitar desbordamiento en muestras muy largas
    n_factorial = Decimal(str(math.factorial(min(n, 50))))
    s_nat = m_observado / n_factorial

    # 5. Desentropía de Torres (D): Igualación final mediante el Trayector
    # Proporción de conservación entre el trayector ideal (n - 1) y el trayector observado (Ñ)
    trayector_ideal = Decimal(str(n - 1))
    factor_desentropia = trayector_ideal / trayector_N if trayector_N != 0 else Decimal('1')
    m0_reconstruido = m_observado * factor_desentropia

    # Índice de Sinceridad / Conservación (100% = orden puro sin desviación)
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
    """
    Genera la onda sinusoidal del pulso observado (Mn con desfase)
    y la onda desentrópica (M0 conservado tras aplicar el Trayector).
    """
    t_total = []
    onda_observada = []
    onda_m0_conservada = []

    tiempo_acumulado = 0.0
    fase_observada = 0.0
    fase_m0 = 0.0

    # Frecuencia natural pura derivada de M0
    freq_m0_hz = 1000.0 / metricas["M0_ms"]

    for rr in intervalos_rr_ms:
        duracion_seg = rr / 1000.0
        n_puntos = max(10, int(duracion_seg * resolucion_hz))
        dt = duracion_seg / n_puntos
        freq_inst_hz = 1000.0 / rr

        for _ in range(n_puntos):
            tiempo_acumulado += dt
            # Fase acumulada real (con desplazamiento de latido)
            fase_observada += 2.0 * np.pi * freq_inst_hz * dt
            # Fase acumulada invariante (M0)
            fase_m0 += 2.0 * np.pi * freq_m0_hz * dt

            # Modulación sinusoidal del pulso + armónico sistólico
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
# INTERFAZ DE AUDITORÍA CARDÍACA (STREAMLIT)
# ==============================================================================

st.title("Auditoría de Pulso Cardíaco — Ley de Conservación de Identidad")
st.markdown(
    "**Marco Teórico:** Teorema de Torres ($M_0 = D$) | "
    "*El caos en la variabilidad cardíaca no es ausencia de orden, sino un orden no trayectado.*"
)

with st.sidebar:
    st.header("Parámetros del Sustrato (Mn)")
    modo = st.radio(
        "Fuente de Datos Cardíacos:",
        ("Simulador Fisiológico (Benchmark)", "Inyección Manual de Intervalos R-R (ms)")
    )

    if modo == "Simulador Fisiológico (Benchmark)":
        bpm_base = st.slider("Frecuencia Cardíaca Basal M0 (BPM)", 45, 180, 72)
        n_latidos = st.slider("Ventana de Observación (n latidos)", 5, 40, 15)
        desfase_hrv = st.slider("Desfase / Variabilidad (Entropía HRV %)", 0.0, 25.0, 4.5, step=0.5)
        semilla = st.number_input("Semilla de Fase (Observador)", value=42, step=1)

        rng = np.random.default_rng(int(semilla))
        rr_base_ms = 60000.0 / bpm_base
        ruido = rng.normal(0, rr_base_ms * (desfase_hrv / 100.0), size=n_latidos)
        intervalos_rr = np.clip(rr_base_ms + ruido, 250.0, 2000.0).tolist()
    else:
        st.info("Introduce intervalos R-R en milisegundos separados por comas.")
        entrada_rr = st.text_area(
            "Serie R-R (ms):",
            value="833.3, 829.1, 840.5, 831.0, 815.4, 835.2, 838.9, 828.0, 833.8"
        )
        try:
            intervalos_rr = [float(x.strip()) for x in entrada_rr.split(",") if x.strip()]
        except ValueError:
            st.error("Formato inválido. Usa números separados por comas.")
            intervalos_rr = []

if len(intervalos_rr) >= 2:
    metricas = calcular_metricas_torres(intervalos_rr)

    # Panel de Métricas de Torres
    st.subheader("1. Métricas de Conservación y Desentropía")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Frecuencia Media", f"{metricas['bpm']:.1f} BPM", f"n = {metricas['n_latidos']} latidos")
    c2.metric("Identidad Natural (M0)", f"{metricas['M0_ms']:.2f} ms", f"Mn: {metricas['Mn_ms']:.2f} ms")
    c3.metric("Trayector (Ñ = ΣΔΦ)", f"{metricas['trayector_N']:.6f}", f"Huella ΔΦ: {metricas['huella_delta_phi']:.6f}")
    c4.metric("Entropía de Torres (Snat)", metricas["S_nat"])
    c5.metric("Conservación M0 (D)", f"{metricas['conservacion_pct']:.3f}%", f"Factor D: {metricas['factor_D']:.6f}")

    # Gráfica 1: Onda Sinusoidal del Pulso (Mn vs M0)
    st.subheader("2. Onda Sinusoidal del Pulso: Momentum Observado (Mn) vs. Identidad Reconstruida (M0)")
    df_ondas = generar_ondas_sinusoidales(intervalos_rr, metricas)
    st.line_chart(
        df_ondas.set_index("Tiempo (s)"),
        color=["#FF4B4B", "#00CC96"],
        height=350
    )

    # Gráfica 2: Evolución del Diferencial de Fase (ΔΦ) latido a latido
    col_izq, col_der = st.columns([2, 1])

    with col_izq:
        st.subheader("3. Traza del Diferencial de Fase (ΔΦ) por Latido")
        df_fase = pd.DataFrame({
            "Transición de Latido": range(1, len(metricas["deltas_phi"]) + 1),
            "Diferencial de Fase (ΔΦ)": metricas["deltas_phi"],
            "Línea de Orden Puro (ΔΦ = 1.0)": [1.0] * len(metricas["deltas_phi"])
        }).set_index("Transición de Latido")
        st.line_chart(df_fase, color=["#1F77B4", "#888888"], height=280)

    with col_der:
        st.subheader("4. Registro de Intervalos R-R")
        df_tabla = pd.DataFrame({
            "Latido #": range(1, len(intervalos_rr) + 1),
            "R-R (ms)": [round(x, 2) for x in intervalos_rr],
            "ΔΦ": [None] + [round(d, 6) for d in metricas["deltas_phi"]]
        })
        st.dataframe(df_tabla, use_container_width=True, height=280)

else:
    st.warning("Se requieren al menos 2 latidos (intervalos R-R) para calcular el Diferencial de Fase (ΔΦ).")
