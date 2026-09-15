from __future__ import annotations

import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000/api/v1").rstrip("/")


st.set_page_config(
    page_title="Monitoramento RFID",
    page_icon="🔐",
    layout="wide",
)


@st.cache_data(ttl=5)
def get_json(path: str, params: dict | None = None):
    response = requests.get(f"{API_URL}{path}", params=params, timeout=15)
    response.raise_for_status()
    return response.json()


def load_data():
    return (
        get_json("/stats"),
        get_json("/accesses", {"limit": 500}),
        get_json("/alerts", {"limit": 200}),
    )


st.title("Monitoramento de acessos RFID")
st.caption("Protótipo acadêmico para detecção de acessos anômalos")

if st.button("Atualizar dados"):
    st.cache_data.clear()

try:
    stats, accesses, alerts = load_data()
except requests.RequestException as exc:
    st.error(f"Não foi possível consultar a API em {API_URL}: {exc}")
    st.stop()

columns = st.columns(6)
columns[0].metric("Acessos", stats["total_acessos"])
columns[1].metric("Permitidos", stats["acessos_permitidos"])
columns[2].metric("Negados", stats["acessos_negados"])
columns[3].metric("Alertas", stats["total_alertas"])
columns[4].metric("Novos", stats["alertas_novos"])
latency = stats["latencia_media_ms"]
columns[5].metric("Latência média", f"{latency:.3f} ms" if latency is not None else "sem modelo")

active_models = ", ".join(stats["modelos_ativos"]) or "nenhum modelo treinado"
st.info(f"Modelo ativo: {active_models}")

access_frame = pd.DataFrame(accesses)
alert_frame = pd.DataFrame(alerts)

if not access_frame.empty:
    access_frame["data_hora"] = pd.to_datetime(access_frame["data_hora"], utc=True)
    st.subheader("Filtros")
    filter_columns = st.columns(3)
    areas = ["Todas", *sorted(access_frame["area"].dropna().unique().tolist())]
    selected_area = filter_columns[0].selectbox("Área", areas)
    result_options = ["Todos", "PERMITIDO", "NEGADO"]
    selected_result = filter_columns[1].selectbox("Resultado da regra", result_options)
    only_anomalies = filter_columns[2].checkbox("Somente anomalias")

    filtered = access_frame.copy()
    if selected_area != "Todas":
        filtered = filtered[filtered["area"] == selected_area]
    if selected_result != "Todos":
        filtered = filtered[filtered["resultado_leitura"] == selected_result]
    if only_anomalies:
        filtered = filtered[
            (filtered["resultado_leitura"] == "NEGADO") | (filtered["classificacao"] == "ANOMALO")
        ]

    chart_columns = st.columns(2)
    by_area = filtered.groupby("area", as_index=False).size().rename(columns={"size": "acessos"})
    chart_columns[0].plotly_chart(
        px.bar(by_area, x="area", y="acessos", title="Acessos por área"),
        use_container_width=True,
    )
    by_hour = (
        filtered.assign(hora=filtered["data_hora"].dt.hour)
        .groupby("hora", as_index=False)
        .size()
        .rename(columns={"size": "acessos"})
    )
    chart_columns[1].plotly_chart(
        px.line(by_hour, x="hora", y="acessos", markers=True, title="Acessos por hora"),
        use_container_width=True,
    )

    st.subheader("Últimos acessos")
    columns_to_show = [
        "data_hora",
        "pessoa",
        "tipos_vinculo",
        "unidades",
        "local",
        "area",
        "ponto",
        "tipo_acesso",
        "resultado_leitura",
        "classificacao",
        "score_anomalia",
        "motivo_regra",
    ]
    st.dataframe(filtered[columns_to_show], use_container_width=True, hide_index=True)
else:
    st.warning("Ainda não existem registros de acesso. Execute o simulador.")

st.subheader("Alertas")
if alert_frame.empty:
    st.success("Nenhum alerta registrado.")
else:
    alert_frame["data_hora"] = pd.to_datetime(alert_frame["data_hora"], utc=True)
    st.dataframe(
        alert_frame[
            [
                "data_hora",
                "nivel",
                "status",
                "pessoa",
                "local",
                "area",
                "ponto",
                "algoritmo",
                "score_anomalia",
                "mensagem",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )
