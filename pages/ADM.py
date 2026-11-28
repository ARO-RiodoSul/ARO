import streamlit as st
import pandas as pd
import datetime, os, pickle, io
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors

st.set_page_config(page_title="Administração - ARO Rio do Sul", page_icon="🛡️", layout="wide")

# =========================================================================================
# 1. VERIFICAÇÃO DE ACESSO EXCLUSIVO ADM (MASTER E DIRETORIA)
# =========================================================================================
if not st.session_state.get("autenticado", False):
    st.warning("⚠️ Faça Login antes de acessar esta página.")
    st.stop()

role_atual = str(st.session_state.get("user_role", "")).strip().lower()
usuario_logado = str(st.session_state.get("username", "")).strip()

if role_atual not in ["master", "diretoria", "admin"]:
    st.error("🚫 Acesso restrito! Esta área é exclusiva para a Administração (Master) e Diretoria da ARO.")
    st.stop()

# =========================================================================================
# 2. CONEXÃO COM OS DADOS DA PÁGINA DE TORNEIOS E CONTROLE DE GTA
# =========================================================================================
ARQUIVO_CONFIRMADOS = "inscricoes_confirmadas.pkl"
ARQUIVO_EVENTO = "status_evento.pkl"
ARQUIVO_GTA = "controle_gta.pkl"

def carregar_dados_adm():
    if os.path.exists(ARQUIVO_CONFIRMADOS):
        with open(ARQUIVO_CONFIRMADOS, "rb") as f:
            st.session_state["dados_torneios_internos"] = pickle.load(f)
    elif "dados_torneios_internos" not in st.session_state:
        st.session_state["dados_torneios_internos"] = pd.DataFrame(
            columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Estaca", "Valor", "Clube"]
        )

    if os.path.exists(ARQUIVO_EVENTO):
        with open(ARQUIVO_EVENTO, "rb") as f:
            st.session_state["torneio_ativo_data"] = pickle.load(f)
    elif "torneio_ativo_data" not in st.session_state:
        st.session_state["torneio_ativo_data"] = None

    if os.path.exists(ARQUIVO_GTA):
        with open(ARQUIVO_GTA, "rb") as f:
            st.session_state["controle_gta_dados"] = pickle.load(f)
    elif "controle_gta_dados" not in st.session_state:
        st.session_state["controle_gta_dados"] = {}

def salvar_dados_gta():
    with open(ARQUIVO_GTA, "wb") as f:
        pickle.dump(st.session_state["controle_gta_dados"], f)

carregar_dados_adm()

df_confirmados = st.session_state["dados_torneios_internos"]
torneio_data = st.session_state["torneio_ativo_data"]
gta_dict = st.session_state["controle_gta_dados"]

# =========================================================================================
# 3. FUNÇÃO GERADORA DO RELATÓRIO DE PARTICIPANTES EM PDF (TODAS AS AVES)
# =========================================================================================
def gerar_pdf_relatorio_participantes(df_inscritos, data_torneio):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    largura_a4, altura_a4 = A4
    data_str = data_torneio.strftime('%d/%m/%Y') if data_torneio else ""
    titulo_doc = f"Relatório de participantes torneio ARO Rio do Sul - {data_str}"

    margem_x = 1.5 * cm
    largura_util = largura_a4 - (2 * margem_x)

    col_prop_w = largura_util * 0.34
    col_ave_w = largura_util * 0.24
    col_esp_w = largura_util * 0.22
    col_ani_w = largura_util * 0.20

    x_prop = margem_x
    x_ave = x_prop + col_prop_w
    x_esp = x_ave + col_ave_w
    x_ani = x_esp + col_esp_w

    def desenhar_cabecalho_pagina(num_pag):
        c.setFillColor(colors.HexColor("#1E3A8A"))
        c.setFont("Helvetica-Bold", 13)
        c.drawCentredString(largura_a4 / 2.0, altura_a4 - 1.8 * cm, titulo_doc)

        c.setFillColor(colors.HexColor("#4B5563"))
        c.setFont("Helvetica", 9)
        c.drawRightString(largura_a4 - margem_x, altura_a4 - 2.3 * cm, f"Página {num_pag} | Total de aves: {len(df_inscritos)}")

        y_cab = altura_a4 - 3.1 * cm
        alt_cab = 0.75 * cm

        c.setFillColor(colors.HexColor("#1E3A8A"))
        c.rect(margem_x, y_cab, largura_util, alt_cab, stroke=0, fill=1)

        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(x_prop + 0.2 * cm, y_cab + 0.24 * cm, "PROPRIETÁRIO")
        c.drawString(x_ave + 0.2 * cm, y_cab + 0.24 * cm, "AVE")
        c.drawString(x_esp + 0.2 * cm, y_cab + 0.24 * cm, "ESPÉCIE")
        c.drawString(x_ani + 0.2 * cm, y_cab + 0.24 * cm, "ANILHA")

        return y_cab

    df_ord = df_inscritos.sort_values(by=["Proprietário", "Espécie", "Nome da Ave"]).reset_index(drop=True)

    pagina_atual = 1
    y_atual = desenhar_cabecalho_pagina(pagina_atual)
    alt_linha = 0.65 * cm

    for idx, r in df_ord.iterrows():
        y_atual -= alt_linha
        if y_atual < 1.8 * cm:
            c.showPage()
            pagina_atual += 1
            y_atual = desenhar_cabecalho_pagina(pagina_atual) - alt_linha

        if idx % 2 == 1:
            c.setFillColor(colors.HexColor("#F3F4F6"))
            c.rect(margem_x, y_atual, largura_util, alt_linha, stroke=0, fill=1)

        c.setStrokeColor(colors.HexColor("#D1D5DB"))
        c.setLineWidth(0.4)
        c.rect(margem_x, y_atual, largura_util, alt_linha, stroke=1, fill=0)

        prop_txt = str(r.get("Proprietário", "")).strip().upper()[:28]
        ave_txt = str(r.get("Nome da Ave", "")).strip().upper()[:20]
        esp_txt = str(r.get("Espécie", "")).strip().upper()[:18]
        ani_txt = str(r.get("Anilha", "")).strip().upper()[:18]

        c.setFillColor(colors.black)
        c.setFont("Helvetica", 8.5)
        c.drawString(x_prop + 0.2 * cm, y_atual + 0.20 * cm, prop_txt)
        c.drawString(x_ave + 0.2 * cm, y_atual + 0.20 * cm, ave_txt)
        c.drawString(x_esp + 0.2 * cm, y_atual + 0.20 * cm, esp_txt)
        c.drawString(x_ani + 0.2 * cm, y_atual + 0.20 * cm, ani_txt)

    c.save()
    buf.seek(0)
    return buf
# =========================================================================================
# 4. CABEÇALHO DA PÁGINA ADM
# =========================================================================================
st.title("🛡️ Painel Administrativo - ARO Rio do Sul")
st.caption(f"Logado como: **{usuario_logado}** ({role_atual.upper()})")
st.markdown("---")

if torneio_data is None:
    st.warning("⚠️ Nenhum torneio ativo encontrado no momento. Abra um torneio na página de Torneios primeiro.")
    st.stop()

data_formatada = torneio_data.strftime('%d/%m/%Y')
st.markdown(f"### 📅 Torneio Ativo: **{data_formatada}**")

if df_confirmados.empty:
    st.info("ℹ️ Nenhuma inscrição confirmada no torneio até o momento.")
    st.stop()

st.markdown("---")

# =========================================================================================
# FUNÇÃO 1: RELATÓRIO DE PARTICIPANTES DO TORNEIO (TODAS AS AVES)
# =========================================================================================
st.markdown("### 📄 1. Relatório de Participantes do Torneio")
st.caption("Gera o documento oficial contendo todas as aves confirmadas (uma ave por linha: Proprietário, Ave, Espécie e Anilha).")

col_r1, col_r2 = st.columns([3, 1.5])
with col_r1:
    st.info(f"**Título do documento:** Relatório de participantes torneio ARO Rio do Sul - {data_formatada} ({len(df_confirmados)} aves)")

with col_r2:
    pdf_relatorio = gerar_pdf_relatorio_participantes(df_confirmados, torneio_data)
    st.download_button(
        label="📥 Baixar Relatório em PDF",
        data=pdf_relatorio,
        file_name=f"Relatorio_Participantes_ARO_{torneio_data.strftime('%d_%m_%Y')}.pdf",
        mime="application/pdf",
        use_container_width=True,
        type="primary"
    )

with st.expander("👁️ Visualizar Prévia da Lista de Participantes"):
    df_previa = df_confirmados[["Proprietário", "Nome da Ave", "Espécie", "Anilha"]].copy()
    df_previa.columns = ["Proprietário", "Ave", "Espécie", "Anilha"]
    st.dataframe(df_previa.sort_values(by=["Proprietário", "Espécie"]), hide_index=True, use_container_width=True)

st.markdown("---")

# =========================================================================================
# FUNÇÃO 2: TABELA DE CONTROLE DE GTA (PROPRIETÁRIOS ÚNICOS | VERMELHO = NÃO | VERDE = SIM)
# =========================================================================================
st.markdown("### 📋 2. Tabela de Controle de GTA")
st.caption("Cada proprietário aparece apenas uma vez na lista. A alteração salva automaticamente.")

# Extrai lista única de proprietários confirmados (sem repetições)
proprietarios_unicos = sorted(
    df_confirmados["Proprietário"].dropna().astype(str).str.strip().str.upper().unique().tolist()
)

# Garante que todo proprietário novo comece automaticamente como "Não"
alterou_novo = False
for prop in proprietarios_unicos:
    if prop not in gta_dict:
        gta_dict[prop] = "Não"
        alterou_novo = True
if alterou_novo:
    salvar_dados_gta()

# Contadores rápidos de GTA
total_props = len(proprietarios_unicos)
qtd_com_gta = sum(1 for p in proprietarios_unicos if gta_dict.get(p) == "Sim")
qtd_sem_gta = total_props - qtd_com_gta

cg1, cg2, cg3 = st.columns(3)
cg1.metric("👥 Total de Proprietários", total_props)
cg2.metric("🟢 Com GTA (Sim)", qtd_com_gta)
cg3.metric("🔴 Sem GTA (Não)", qtd_sem_gta)

st.write("")

# Cabeçalho visual da tabela
h1, h2 = st.columns([5.5, 2])
h1.markdown("**PROPRIETÁRIO (ÚNICO)**")
h2.markdown("**GTA**")

# Linhas dinâmicas com cor vermelha ("Não") ou verde ("Sim")
for i, prop in enumerate(proprietarios_unicos):
    qtd_aves_prop = len(df_confirmados[df_confirmados["Proprietário"].astype(str).str.strip().str.upper() == prop])
    status_atual = gta_dict.get(prop, "Não")
    tem_gta = (status_atual == "Sim")

    bg_cor = "#DCFCE7" if tem_gta else "#FEE2E2"
    borda_cor = "#16A34A" if tem_gta else "#DC2626"
    texto_cor = "#14532D" if tem_gta else "#7F1D1D"
    icone_status = "✅" if tem_gta else "❌"

    c_linha, c_sel = st.columns([5.5, 2])

    with c_linha:
        st.markdown(
            f"""
            <div style="
                background-color: {bg_cor};
                border-left: 6px solid {borda_cor};
                border-radius: 6px;
                padding: 10px 14px;
                color: {texto_cor};
                font-weight: bold;
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 4px;
            ">
                <span>{icone_status} {prop}</span>
                <span style="font-size: 13px; opacity: 0.9;">{qtd_aves_prop} ave(s)</span>
            </div>
            """,
            unsafe_allow_html=True
        )

    with c_sel:
        nova_opcao = st.selectbox(
            label=f"GTA_{prop}",
            options=["Não", "Sim"],
            index=1 if tem_gta else 0,
            key=f"sel_gta_{i}_{prop}",
            label_visibility="collapsed"
        )
        if nova_opcao != status_atual:
            st.session_state["controle_gta_dados"][prop] = nova_opcao
            salvar_dados_gta()
            st.rerun()
