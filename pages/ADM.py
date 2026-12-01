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
ARQUIVO_PENDENTES = "inscricoes_pendentes.pkl"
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

    if os.path.exists(ARQUIVO_PENDENTES):
        with open(ARQUIVO_PENDENTES, "rb") as f:
            st.session_state["inscricoes_pendentes_aro"] = pickle.load(f)
    elif "inscricoes_pendentes_aro" not in st.session_state:
        st.session_state["inscricoes_pendentes_aro"] = pd.DataFrame(
            columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Valor", "Clube"]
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

def salvar_tudo_adm():
    with open(ARQUIVO_CONFIRMADOS, "wb") as f:
        pickle.dump(st.session_state["dados_torneios_internos"], f)
    with open(ARQUIVO_PENDENTES, "wb") as f:
        pickle.dump(st.session_state["inscricoes_pendentes_aro"], f)
    if st.session_state["torneio_ativo_data"] is not None:
        with open(ARQUIVO_EVENTO, "wb") as f:
            pickle.dump(st.session_state["torneio_ativo_data"], f)
    elif os.path.exists(ARQUIVO_EVENTO):
        os.remove(ARQUIVO_EVENTO)
    salvar_dados_gta()

carregar_dados_adm()

df_confirmados = st.session_state["dados_torneios_internos"]
df_pendentes = st.session_state["inscricoes_pendentes_aro"]
torneio_data = st.session_state["torneio_ativo_data"]
gta_dict = st.session_state["controle_gta_dados"]

# =========================================================================================
# 3. FUNÇÕES GERADORAS DE RELATÓRIOS EM PDF
# =========================================================================================
def gerar_pdf_relatorio_participantes(df_inscritos, data_torneio):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    largura_a4, altura_a4 = A4
    data_str = data_torneio.strftime('%d/%m/%Y') if data_torneio else ""
    titulo_doc = f"Relatório de participantes torneio ARO Rio do Sul - {data_str}"

    margem_x = 1.5 * cm
    largura_util = largura_a4 - (2 * margem_x)

    col_num_w = largura_util * 0.08
    col_prop_w = largura_util * 0.31
    col_ave_w = largura_util * 0.22
    col_esp_w = largura_util * 0.20
    col_ani_w = largura_util * 0.19

    x_num = margem_x
    x_prop = x_num + col_num_w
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
        c.drawCentredString(x_num + (col_num_w / 2.0), y_cab + 0.24 * cm, "Nº")
        c.drawString(x_prop + 0.2 * cm, y_cab + 0.24 * cm, "PROPRIETÁRIO")
        c.drawString(x_ave + 0.2 * cm, y_cab + 0.24 * cm, "AVE")
        c.drawString(x_esp + 0.2 * cm, y_cab + 0.24 * cm, "ESPÉCIE")
        c.drawString(x_ani + 0.2 * cm, y_cab + 0.24 * cm, "ANILHA")

        return y_cab

    # Mantém a ordem exata de inscrição (1, 2, 3...)
    df_ord = df_inscritos.reset_index(drop=True)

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

        num_txt = str(idx + 1)
        prop_txt = str(r.get("Proprietário", "")).strip().upper()[:26]
        ave_txt = str(r.get("Nome da Ave", "")).strip().upper()[:19]
        esp_txt = str(r.get("Espécie", "")).strip().upper()[:17]
        ani_txt = str(r.get("Anilha", "")).strip().upper()[:17]

        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(x_num + (col_num_w / 2.0), y_atual + 0.20 * cm, num_txt)
        c.setFont("Helvetica", 8.5)
        c.drawString(x_prop + 0.2 * cm, y_atual + 0.20 * cm, prop_txt)
        c.drawString(x_ave + 0.2 * cm, y_atual + 0.20 * cm, ave_txt)
        c.drawString(x_esp + 0.2 * cm, y_atual + 0.20 * cm, esp_txt)
        c.drawString(x_ani + 0.2 * cm, y_atual + 0.20 * cm, ani_txt)

    c.save()
    buf.seek(0)
    return buf
def gerar_pdf_sem_gta(lista_sem_gta, df_inscritos, data_torneio):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    largura_a4, altura_a4 = A4
    data_str = data_torneio.strftime('%d/%m/%Y') if data_torneio else ""
    titulo_doc = f"Relatório de Proprietários SEM GTA - ARO Rio do Sul ({data_str})"

    margem_x = 1.5 * cm
    largura_util = largura_a4 - (2 * margem_x)

    col_prop_w = largura_util * 0.60
    col_qtd_w = largura_util * 0.20
    col_st_w = largura_util * 0.20

    x_prop = margem_x
    x_qtd = x_prop + col_prop_w
    x_st = x_qtd + col_qtd_w

    def desenhar_cabecalho_gta(num_pag):
        c.setFillColor(colors.HexColor("#991B1B"))
        c.setFont("Helvetica-Bold", 13)
        c.drawCentredString(largura_a4 / 2.0, altura_a4 - 1.8 * cm, titulo_doc)

        c.setFillColor(colors.HexColor("#4B5563"))
        c.setFont("Helvetica", 9)
        c.drawRightString(largura_a4 - margem_x, altura_a4 - 2.3 * cm, f"Página {num_pag} | Pendentes de GTA: {len(lista_sem_gta)}")

        y_cab = altura_a4 - 3.1 * cm
        alt_cab = 0.75 * cm

        c.setFillColor(colors.HexColor("#DC2626"))
        c.rect(margem_x, y_cab, largura_util, alt_cab, stroke=0, fill=1)

        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(x_prop + 0.25 * cm, y_cab + 0.24 * cm, "PROPRIETÁRIO")
        c.drawCentredString(x_qtd + (col_qtd_w / 2.0), y_cab + 0.24 * cm, "QTD. AVES")
        c.drawCentredString(x_st + (col_st_w / 2.0), y_cab + 0.24 * cm, "STATUS GTA")

        return y_cab

    pagina_atual = 1
    y_atual = desenhar_cabecalho_gta(pagina_atual)
    alt_linha = 0.68 * cm

    for idx, prop in enumerate(sorted(lista_sem_gta)):
        y_atual -= alt_linha
        if y_atual < 1.8 * cm:
            c.showPage()
            pagina_atual += 1
            y_atual = desenhar_cabecalho_gta(pagina_atual) - alt_linha

        qtd_aves = len(df_inscritos[df_inscritos["Proprietário"].astype(str).str.strip().str.upper() == prop])

        c.setFillColor(colors.HexColor("#FEE2E2") if idx % 2 == 0 else colors.HexColor("#FECACA"))
        c.rect(margem_x, y_atual, largura_util, alt_linha, stroke=0, fill=1)

        c.setStrokeColor(colors.HexColor("#FCA5A5"))
        c.setLineWidth(0.5)
        c.rect(margem_x, y_atual, largura_util, alt_linha, stroke=1, fill=0)

        c.setFillColor(colors.HexColor("#7F1D1D"))
        c.setFont("Helvetica-Bold", 9)
        c.drawString(x_prop + 0.25 * cm, y_atual + 0.22 * cm, prop[:45])
        c.setFont("Helvetica", 9)
        c.drawCentredString(x_qtd + (col_qtd_w / 2.0), y_atual + 0.22 * cm, str(qtd_aves))
        c.setFont("Helvetica-Bold", 9)
        c.drawCentredString(x_st + (col_st_w / 2.0), y_atual + 0.22 * cm, "NÃO ENTREGUE")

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
else:
    data_formatada = torneio_data.strftime('%d/%m/%Y')
    st.markdown(f"### 📅 Torneio Ativo: **{data_formatada}**")

    if df_confirmados.empty:
        st.info("ℹ️ Nenhuma inscrição confirmada no torneio até o momento.")
    else:
        st.markdown("---")

        # =========================================================================================
        # FUNÇÃO 1: RELATÓRIO DE PARTICIPANTES DO TORNEIO (TODAS AS AVES NUMERADAS)
        # =========================================================================================
        st.markdown("### 📄 1. Relatório de Participantes do Torneio")
        st.caption("Gera o documento oficial contendo todas as aves confirmadas por ordem de inscrição (Nº, Proprietário, Ave, Espécie e Anilha).")

        col_r1, col_r2 = st.columns([3, 1.5])
        with col_r1:
            st.info(f"**Título do documento:** Relatório de participantes torneio ARO Rio do Sul - {data_formatada} ({len(df_confirmados)} aves)")

        with col_r2:
            pdf_relatorio = gerar_pdf_relatorio_participantes(df_confirmados, torneio_data)
            st.download_button(
                label="📥 Baixar Relatório Geral (PDF)",
                data=pdf_relatorio,
                file_name=f"Relatorio_Participantes_ARO_{torneio_data.strftime('%d_%m_%Y')}.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary"
            )

        with st.expander("👁️ Visualizar Prévia da Lista de Participantes"):
            df_previa = df_confirmados[["Proprietário", "Nome da Ave", "Espécie", "Anilha"]].reset_index(drop=True).copy()
            df_previa.insert(0, "Nº", range(1, len(df_previa) + 1))
            df_previa.columns = ["Nº", "Proprietário", "Ave", "Espécie", "Anilha"]
            st.dataframe(df_previa, hide_index=True, use_container_width=True)

        st.markdown("---")

        # =========================================================================================
        # FUNÇÃO 2: TABELA DE CONTROLE DE GTA (VERMELHO = NÃO | VERDE = SIM) + RELATÓRIO SEM GTA
        # =========================================================================================
        st.markdown("### 📋 2. Tabela de Controle de GTA")
        st.caption("Cada proprietário aparece apenas uma vez na lista. A alteração salva automaticamente.")

        proprietarios_unicos = sorted(
            df_confirmados["Proprietário"].dropna().astype(str).str.strip().str.upper().unique().tolist()
        )

        alterou_novo = False
        for prop in proprietarios_unicos:
            if prop not in gta_dict:
                gta_dict[prop] = "Não"
                alterou_novo = True
        if alterou_novo:
            salvar_dados_gta()

        lista_sem_gta = [p for p in proprietarios_unicos if gta_dict.get(p, "Não") != "Sim"]
        total_props = len(proprietarios_unicos)
        qtd_sem_gta = len(lista_sem_gta)
        qtd_com_gta = total_props - qtd_sem_gta

        cg1, cg2, cg3 = st.columns(3)
        cg1.metric("👥 Total de Proprietários", total_props)
        cg2.metric("🟢 Com GTA (Sim)", qtd_com_gta)
        cg3.metric("🔴 Sem GTA (Não)", qtd_sem_gta)

        if qtd_sem_gta > 0:
            pdf_sem_gta = gerar_pdf_sem_gta(lista_sem_gta, df_confirmados, torneio_data)
            st.download_button(
                label=f"🚨 Baixar Relatório de Pessoas SEM GTA ({qtd_sem_gta} proprietário(s) em vermelho)",
                data=pdf_sem_gta,
                file_name=f"Relatorio_SEM_GTA_ARO_{torneio_data.strftime('%d_%m_%Y')}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        else:
            st.success("🎉 Todos os proprietários inscritos já estão com a GTA confirmada (Verde)!")
        st.write("")

        if "versao_gta_ui" not in st.session_state:
            st.session_state["versao_gta_ui"] = 0
        v_gta = st.session_state["versao_gta_ui"]

        h1, h2 = st.columns([5.5, 2])
        h1.markdown("**PROPRIETÁRIO (ÚNICO)**")
        h2.markdown("**GTA**")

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
                    key=f"sel_gta_{v_gta}_{i}_{prop}",
                    label_visibility="collapsed"
                )
                if nova_opcao != status_atual:
                    st.session_state["controle_gta_dados"][prop] = nova_opcao
                    salvar_dados_gta()
                    st.rerun()
# =========================================================================================
# 5. CENTRAL DE BACKUP COMPLETO DA PÁGINA ADM E TORNEIO (EXCLUSIVO MASTER)
# =========================================================================================
if role_atual == "master":
    st.markdown("---")
    st.markdown("### 💾 3. Backup Completo da Administração (Torneio + GTA)")
    st.caption("Salva uma cópia de segurança completa de toda a página ADM: inscrições confirmadas, pendentes, data do evento e controle de GTA.")

    if "reset_up_adm" not in st.session_state:
        st.session_state["reset_up_adm"] = 0

    if st.session_state.get("msg_backup_adm_ok", False):
        st.success("✅ Backup restaurado com sucesso! Todos os dados (Inscrições + GTA) foram carregados.")
        st.session_state["msg_backup_adm_ok"] = False

    col_b1, col_b2 = st.columns(2)

    with col_b1:
        st.markdown("**Exportar Backup Completo**")
        pacote_backup_completo = {
            "confirmados": st.session_state["dados_torneios_internos"],
            "pendentes": st.session_state["inscricoes_pendentes_aro"],
            "data_evento": st.session_state["torneio_ativo_data"],
            "controle_gta": dict(st.session_state["controle_gta_dados"])
        }
        buffer_pkl_completo = pickle.dumps(pacote_backup_completo)
        nome_data = torneio_data.strftime('%d_%m_%Y') if torneio_data else "geral"
        st.download_button(
            label="📥 Baixar Backup Completo ADM (.PKL)",
            data=buffer_pkl_completo,
            file_name=f"backup_completo_adm_aro_{nome_data}.pkl",
            mime="application/octet-stream",
            use_container_width=True
        )

    with col_b2:
        st.markdown("**Restaurar Backup Completo**")
        arq_adm_up = st.file_uploader(
            "Selecione o arquivo '.pkl' de backup completo:",
            type=["pkl"],
            key=f"uploader_backup_adm_{st.session_state['reset_up_adm']}"
        )

        if arq_adm_up is not None:
            try:
                bytes_arquivo = arq_adm_up.getvalue()
                dados_imp = pickle.loads(bytes_arquivo)

                if isinstance(dados_imp, dict) and ("confirmados" in dados_imp or "controle_gta" in dados_imp):
                    qtd_conf = len(dados_imp.get("confirmados", []))
                    gta_lido = dados_imp.get("controle_gta", {})
                    qtd_sim = sum(1 for v in gta_lido.values() if v == "Sim")
                    st.info(f"📦 Arquivo válido: **{qtd_conf} ave(s)** | **{qtd_sim} proprietário(s) com GTA (Sim)**.")

                    if st.button("🔄 Confirmar Restauração Completa", use_container_width=True, type="primary"):
                        st.session_state["dados_torneios_internos"] = dados_imp.get(
                            "confirmados",
                            pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Estaca", "Valor", "Clube"])
                        )
                        st.session_state["inscricoes_pendentes_aro"] = dados_imp.get(
                            "pendentes",
                            pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Valor", "Clube"])
                        )
                        st.session_state["torneio_ativo_data"] = dados_imp.get("data_evento", None)
                        
                        # Normaliza os nomes em maiúsculo para bater 100% com a tabela
                        gta_normalizado = {
                            str(k).strip().upper(): v for k, v in gta_lido.items()
                        }
                        st.session_state["controle_gta_dados"] = gta_normalizado

                        salvar_tudo_adm()

                        st.session_state["versao_gta_ui"] = st.session_state.get("versao_gta_ui", 0) + 1
                        st.session_state["reset_up_adm"] += 1
                        st.session_state["msg_backup_adm_ok"] = True
                        st.rerun()
                else:
                    st.error("❌ Arquivo inválido! Este arquivo não corresponde a um backup completo da página ADM.")
            except Exception as e:
                st.error(f"❌ Erro ao ler o arquivo de backup: {e}")
