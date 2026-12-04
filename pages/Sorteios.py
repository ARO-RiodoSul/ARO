import streamlit as st
import pandas as pd
import os
import pickle
import random

st.set_page_config(
    page_title="Sorteios - ARO Rio do Sul",
    page_icon="🎲",
    layout="wide"
)

# =========================================================================================
# 1. VERIFICAÇÃO DE ACESSO (INTEGRADA COM O APP.PY)
# =========================================================================================
if not st.session_state.get("autenticado", False):
    st.warning("⚠️ Faça Login na página principal antes de acessar os Sorteios.")
    st.stop()

role_atual = str(st.session_state.get("user_role", "visitante")).strip().lower()
usuario_logado = str(st.session_state.get("username", "Visitante")).strip()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO_PATH = os.path.join(BASE_DIR, "logo.png")
ARQUIVO_CONFIRMADOS = os.path.join(BASE_DIR, "inscricoes_confirmadas.pkl")
ARQUIVO_EVENTO = os.path.join(BASE_DIR, "status_evento.pkl")

# =========================================================================================
# 2. CARREGAMENTO DOS PARTICIPANTES DO RELATÓRIO DA PÁGINA ADM
# =========================================================================================
def carregar_participantes_relatorio():
    df = pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Estaca", "Valor", "Clube"])
    if os.path.exists(ARQUIVO_CONFIRMADOS):
        try:
            with open(ARQUIVO_CONFIRMADOS, "rb") as f:
                df = pickle.load(f)
        except Exception:
            pass
    elif "dados_torneios_internos" in st.session_state:
        df = st.session_state["dados_torneios_internos"]

    data_ev = None
    if os.path.exists(ARQUIVO_EVENTO):
        try:
            with open(ARQUIVO_EVENTO, "rb") as f:
                data_ev = pickle.load(f)
        except Exception:
            pass
    elif "torneio_ativo_data" in st.session_state:
        data_ev = st.session_state["torneio_ativo_data"]

    if df is not None and not df.empty:
        df_ord = df.reset_index(drop=True).copy()
        df_ord.insert(0, "Nº", range(1, len(df_ord) + 1))
        return df_ord, data_ev
    return pd.DataFrame(), data_ev

df_relatorio, torneio_data = carregar_participantes_relatorio()

# Inicializa estados do sorteador
if "numero_sorteado_atual" not in st.session_state:
    st.session_state["numero_sorteado_atual"] = None
if "revelar_ganhador_atual" not in st.session_state:
    st.session_state["revelar_ganhador_atual"] = False
if "historico_sorteios_aro" not in st.session_state:
    st.session_state["historico_sorteios_aro"] = []

# =========================================================================================
# 3. CABEÇALHO DA PÁGINA DE SORTEIOS
# =========================================================================================
col_l, col_t = st.columns([1, 5])
with col_l:
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, width=85)
with col_t:
    st.markdown("<h1 style='margin: 0; color: #1E3A8A;'>🎲 Sorteador Oficial - ARO Rio do Sul</h1>", unsafe_allow_html=True)
    st.caption(f"Conectado como: **{usuario_logado}** ({role_atual.upper()})")

st.markdown("---")
if df_relatorio.empty:
    st.warning("⚠️ Nenhum participante confirmado encontrado no Relatório da Administração no momento.")
    st.info("Assim que houver aves confirmadas no torneio na página ADM, o sorteador será liberado automaticamente do nº 1 até o último inscrito.")
    st.stop()

total_inscritos = len(df_relatorio)
data_str = torneio_data.strftime("%d/%m/%Y") if torneio_data else "Torneio Atual"

# =========================================================================================
# 4. PAINEL DE CONFIGURAÇÃO E BOTÃO DE SORTEIO
# =========================================================================================
c_info1, c_info2, c_info3 = st.columns(3)
c_info1.metric("📅 Evento Ativo", data_str)
c_info2.metric("🔢 Intervalo do Sorteio", f"Nº 1 até Nº {total_inscritos}")
c_info3.metric("🏆 Já Sorteados", len(st.session_state["historico_sorteios_aro"]))

st.markdown("<br>", unsafe_allow_html=True)

evitar_repetidos = st.checkbox("Não repetir números já sorteados neste evento", value=True)

ja_sorteados = [item["Nº"] for item in st.session_state["historico_sorteios_aro"]]
if evitar_repetidos:
    numeros_disponiveis = [n for n in range(1, total_inscritos + 1) if n not in ja_sorteados]
else:
    numeros_disponiveis = list(range(1, total_inscritos + 1))

if st.button("🎲 SORTEAR NÚMERO ALEATÓRIO", type="primary", use_container_width=True):
    if not numeros_disponiveis:
        st.error("Todos os números inscritos já foram sorteados! Clique no botão de reiniciar lá embaixo para começar de volta.")
    else:
        escolhido = random.choice(numeros_disponiveis)
        st.session_state["numero_sorteado_atual"] = escolhido
        st.session_state["revelar_ganhador_atual"] = False
        st.rerun()

# =========================================================================================
# 5. EXIBIÇÃO DO NÚMERO SORTEADO E BOTÃO PARA PUXAR DADOS DO RELATÓRIO
# =========================================================================================
num_sorteado = st.session_state.get("numero_sorteado_atual")

if num_sorteado is not None:
    st.markdown("---")
    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%);
            border-radius: 16px;
            padding: 30px;
            text-align: center;
            color: white;
            box-shadow: 0 10px 25px rgba(30, 58, 138, 0.25);
            margin: 10px 0 20px 0;
        ">
            <div style="font-size: 18px; letter-spacing: 2px; text-transform: uppercase; opacity: 0.9;">
                NÚMERO SORTEADO
            </div>
            <div style="font-size: 84px; font-weight: 900; line-height: 1.1; margin: 10px 0;">
                {num_sorteado}
            </div>
            <div style="font-size: 14px; opacity: 0.85;">
                (Ref. Relatório de Participantes - {data_str})
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Botão para revelar Proprietário, Ave e Espécie do número sorteado
    if not st.session_state.get("revelar_ganhador_atual", False):
        if st.button("👁️ Puxar Informações do Ganhador (Proprietário, Ave e Espécie)", use_container_width=True):
            st.session_state["revelar_ganhador_atual"] = True

            # Registra no histórico assim que os dados são revelados
            linha = df_relatorio[df_relatorio["Nº"] == num_sorteado].iloc[0]
            prop = str(linha.get("Proprietário", "")).strip().upper()
            ave = str(linha.get("Nome da Ave", "")).strip().upper()
            esp = str(linha.get("Espécie", "")).strip().upper()

            if not any(h["Nº"] == num_sorteado for h in st.session_state["historico_sorteios_aro"]):
                st.session_state["historico_sorteios_aro"].insert(0, {
                    "Nº": num_sorteado,
                    "Proprietário": prop,
                    "Ave": ave,
                    "Espécie": esp
                })
            st.rerun()
    else:
        linha_ganhador = df_relatorio[df_relatorio["Nº"] == num_sorteado]
        if not linha_ganhador.empty:
            r = linha_ganhador.iloc[0]
            prop_txt = str(r.get("Proprietário", "")).strip().upper()
            ave_txt = str(r.get("Nome da Ave", "")).strip().upper()
            esp_txt = str(r.get("Espécie", "")).strip().upper()

            st.balloons()
            st.markdown(
                f"""
                <div style="
                    background-color: #DCFCE7;
                    border: 2px solid #16A34A;
                    border-left: 10px solid #16A34A;
                    border-radius: 12px;
                    padding: 22px;
                    color: #14532D;
                    margin-top: 10px;
                ">
                    <h3 style="margin: 0 0 12px 0; color: #15803D;">🏆 DADOS DO PARTICIPANTE Nº {num_sorteado}</h3>
                    <p style="font-size: 20px; margin: 6px 0;"><strong>👤 Proprietário:</strong> {prop_txt}</p>
                    <p style="font-size: 20px; margin: 6px 0;"><strong>🐦 Ave:</strong> {ave_txt}</p>
                    <p style="font-size: 20px; margin: 6px 0;"><strong>🦅 Espécie:</strong> {esp_txt}</p>
                </div>
                """,
                unsafe_allow_html=True
            )

# =========================================================================================
# 6. HISTÓRICO DOS SORTEIOS REALIZADOS NO EVENTO
# =========================================================================================
if st.session_state["historico_sorteios_aro"]:
    st.markdown("---")
    st.markdown("### 📜 Histórico de Números Sorteados e Revelados")
    df_hist = pd.DataFrame(st.session_state["historico_sorteios_aro"])
    st.dataframe(df_hist, hide_index=True, use_container_width=True)

# =========================================================================================
# 7. BOTÃO INFERIOR PARA REINICIAR O SORTEIO E COMEÇAR DE VOLTA
# =========================================================================================
st.markdown("---")
st.markdown("<br>", unsafe_allow_html=True)
if st.button("🔄 Reiniciar Sorteio e Começar de Volta", use_container_width=True):
    st.session_state["numero_sorteado_atual"] = None
    st.session_state["revelar_ganhador_atual"] = False
    st.session_state["historico_sorteios_aro"] = []
    st.rerun()
