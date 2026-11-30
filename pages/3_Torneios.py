import streamlit as st
import pandas as pd
import datetime, random, io, pickle, os, json
import streamlit.components.v1 as components
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors

st.set_page_config(page_title="Torneios - ARO", page_icon="🦅", layout="wide")

if not st.session_state.get("autenticado", False):
    st.warning("⚠️ Faça Login antes de acessar")
    st.stop()

st.title("🦅 Gestão de Torneios - ARO Rio do Sul")

role_atual = str(st.session_state.get("user_role", "")).strip().lower()
usuario_logado = str(st.session_state.get("username", "")).strip().lower()
is_admin = role_atual in ["master", "diretoria", "admin"] or usuario_logado in ["master", "admin"]

usuarios_dinamicos = st.session_state.get("banco_usuarios_dinamicos", {})
socio_vinculado = "Administração" if is_admin else usuarios_dinamicos.get(st.session_state.get("username"), {}).get("socio_vinculado", st.session_state.get("username"))

ARQUIVO_CONFIRMADOS = "inscricoes_confirmadas.pkl"
ARQUIVO_PENDENTES = "inscricoes_pendentes.pkl"
ARQUIVO_EVENTO = "status_evento.pkl"

def carregar_dados_fisicos():
    if os.path.exists(ARQUIVO_CONFIRMADOS):
        with open(ARQUIVO_CONFIRMADOS, "rb") as f:
            st.session_state["dados_torneios_internos"] = pickle.load(f)
    else:
        st.session_state["dados_torneios_internos"] = pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Estaca", "Valor", "Clube"])

    if os.path.exists(ARQUIVO_PENDENTES):
        with open(ARQUIVO_PENDENTES, "rb") as f:
            st.session_state["inscricoes_pendentes_aro"] = pickle.load(f)
    else:
        st.session_state["inscricoes_pendentes_aro"] = pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Valor", "Clube"])

    if os.path.exists(ARQUIVO_EVENTO):
        with open(ARQUIVO_EVENTO, "rb") as f:
            st.session_state["torneio_ativo_data"] = pickle.load(f)
    else:
        st.session_state["torneio_ativo_data"] = None

def salvar_dados_fisicos():
    with open(ARQUIVO_CONFIRMADOS, "wb") as f:
        pickle.dump(st.session_state["dados_torneios_internos"], f)
    with open(ARQUIVO_PENDENTES, "wb") as f:
        pickle.dump(st.session_state["inscricoes_pendentes_aro"], f)
    if st.session_state["torneio_ativo_data"] is not None:
        with open(ARQUIVO_EVENTO, "wb") as f:
            pickle.dump(st.session_state["torneio_ativo_data"], f)
    elif os.path.exists(ARQUIVO_EVENTO):
        os.remove(ARQUIVO_EVENTO)

carregar_dados_fisicos()
especies_validas = ["Trinca Ferro", "Coleiro", "Bico de Pimenta", "Canário", "Azulão", "Tiziu"]
torneio_data = st.session_state["torneio_ativo_data"]

if torneio_data is None:
    st.warning("⚠️ Nenhum torneio cadastrado no momento.")
else:
    st.markdown(f"### 📅 Torneio Ativo para o Dia: **{torneio_data.strftime('%d/%m/%Y')}**")

df_inscritos_atual = st.session_state["dados_torneios_internos"]
df_pendentes_atual = st.session_state["inscricoes_pendentes_aro"]

# =========================================================================================
# 🌐 ÁREA DO VISITANTE: ESTATÍSTICAS + CONSULTA DE COMPETIDORES (SEM SOLICITAÇÃO ONLINE)
# =========================================================================================
if role_atual == "visitante":
    if torneio_data is None:
        st.warning("⚠️ Nenhum torneio cadastrado no momento.")
    else:
        st.markdown("### 📊 Estatísticas (Confirmadas)")
        contagem = {esp: len(df_inscritos_atual[df_inscritos_atual["Espécie"].str.upper() == esp.upper()]) if not df_inscritos_atual.empty else 0 for esp in especies_validas}
        cols = st.columns(6)
        for i, esp in enumerate(especies_validas): 
            cols[i].metric(label=esp, value=str(contagem[esp]))
        st.info(f"✨ **TOTAL DE GAIOLAS CONFIRMADAS:** {sum(contagem.values())}")

        st.warning("🔒 No momento, as solicitações de inscrição pelo app estão disponíveis apenas para usuários cadastrados. Para realizar sua inscrição, entre em contato com a diretoria da ARO.")

        st.write("---")
        st.markdown("### 🏆 Competidores Confirmados por Categoria")
        abas_v = st.tabs(especies_validas)
        for i, esp in enumerate(especies_validas):
            with abas_v[i]:
                df_f = df_inscritos_atual[df_inscritos_atual["Espécie"].str.upper() == esp.upper()].copy() if not df_inscritos_atual.empty else pd.DataFrame()
                if df_f.empty:
                    st.caption(f"Nenhum competidor confirmado para {esp} até o momento.")
                else:
                    df_f["Estaca"] = pd.to_numeric(df_f["Estaca"], errors="coerce").fillna(0).astype(int)
                    df_f = df_f.sort_values(by="Estaca").reset_index(drop=True)
                    st.dataframe(df_f[["Estaca", "Proprietário", "Nome da Ave", "Anilha", "Clube"]], hide_index=True, use_container_width=True)
                    
    st.stop()

# =========================================================================================
# 🔐 ÁREA LOGADA (SÓCIOS, DIRETORIA E MASTER)
# =========================================================================================
if torneio_data is not None:
    st.markdown("### 📊 Estatísticas (Confirmadas)")
    contagem = {esp: len(df_inscritos_atual[df_inscritos_atual["Espécie"].str.upper() == esp.upper()]) if not df_inscritos_atual.empty else 0 for esp in especies_validas}
    cols = st.columns(6)
    for i, esp in enumerate(especies_validas):
        cols[i].metric(label=esp, value=str(contagem[esp]))
    st.info(f"✨ **TOTAL DE GAIOLAS CONFIRMADAS:** {sum(contagem.values())}")

    if role_atual == "master":
        if st.button("📸 Gerar Imagem das Estatísticas (para WhatsApp)", use_container_width=True):
            from PIL import Image, ImageDraw, ImageFont
            import reportlab
            
            dados_whats = {esp: len(df_inscritos_atual[df_inscritos_atual["Espécie"].str.upper() == esp.upper()]) if not df_inscritos_atual.empty else 0 for esp in especies_validas}
            total_gaiolas_whats = sum(dados_whats.values())
            img_w, img_h = 800, 720
            imagem_stats = Image.new("RGB", (img_w, img_h), "#FFFFFF")
            draw = ImageDraw.Draw(imagem_stats)
            draw.rectangle([(10, 10), (img_w - 10, img_h - 10)], outline="#1E3A8A", width=4)
            
            rl_dir = os.path.dirname(reportlab.__file__)
            fonte_bold = os.path.join(rl_dir, "fonts", "VeraBd.ttf")
            f_titulo = ImageFont.truetype(fonte_bold, 34) if os.path.exists(fonte_bold) else ImageFont.load_default()
            f_sub = ImageFont.truetype(fonte_bold, 24) if os.path.exists(fonte_bold) else ImageFont.load_default()
            f_item = ImageFont.truetype(fonte_bold, 26) if os.path.exists(fonte_bold) else ImageFont.load_default()
            
            draw.text((img_w // 2, 50), "ARO RIO DO SUL", fill="#1E3A8A", font=f_titulo, anchor="mm")
            draw.text((img_w // 2, 95), f"Estatísticas Confirmadas • {torneio_data.strftime('%d/%m/%Y')}", fill="#374151", font=f_sub, anchor="mm")
            draw.line([(45, 130), (img_w - 45, 130)], fill="#1E3A8A", width=2)
            
            y_posicao = 175
            for esp, qtd in dados_whats.items():
                draw.text((65, y_posicao), f"{esp.upper()}", fill="#1F2937", font=f_item, anchor="lm")
                draw.text((img_w - 65, y_posicao), f"{qtd}", fill="#1E3A8A", font=f_item, anchor="rm")
                draw.line([(65, y_posicao + 30), (img_w - 65, y_posicao + 30)], fill="#E5E7EB", width=2)
                y_posicao += 60
                
            draw.rectangle([(45, 570), (img_w - 45, 655)], fill="#EBF5FF", outline="#3B82F6", width=2)
            draw.text((img_w // 2, 612), f"TOTAL DE GAIOLAS CONFIRMADAS: {total_gaiolas_whats}", fill="#1E3A8A", font=f_item, anchor="mm")
            
            buf_whats = io.BytesIO()
            imagem_stats.save(buf_whats, format="PNG")
            buf_whats.seek(0)
            
            st.image(buf_whats, width=380)
            st.download_button(
                label="📥 Baixar Imagem das Estatísticas para o Celular / PC",
                data=buf_whats,
                file_name=f"Estatisticas_ARO_{torneio_data.strftime('%d_%m_%Y')}.png",
                mime="image/png",
                use_container_width=True
            )
if is_admin and torneio_data is not None:
    st.write("---")
    st.markdown("### ⏳ Solicitações Pendentes de Aprovação")

    if st.session_state.get("whats_ultima_aprovacao"):
        dados_w = st.session_state["whats_ultima_aprovacao"]
        st.success(f"✅ Inscrição de **{dados_w['proprietario']}** ({dados_w['ave']} — Estaca **{dados_w['estaca']}**) aprovada!")
        st.code(dados_w["texto"], language=None)
        texto_js = json.dumps(dados_w["texto"])
        components.html(
            f"""
            <button onclick='navigator.clipboard.writeText({texto_js}); this.innerText="✅ COPIADO PARA O WHATSAPP!"; this.style.backgroundColor="#15803D";'
                style="
                    width: 100%;
                    padding: 12px;
                    background-color: #16A34A;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    font-size: 16px;
                    font-weight: bold;
                    cursor: pointer;
                ">📋 COPIAR MENSAGEM DA INSCRIÇÃO</button>
            """,
            height=62
        )

        if st.button("✖️ Fechar Aviso", key="fechar_aviso_whats", use_container_width=True):
            st.session_state["whats_ultima_aprovacao"] = None
            st.rerun()

    if df_pendentes_atual.empty:
        st.caption("Nenhuma solicitação pendente no momento.")
    else:
        for idx, row in df_pendentes_atual.iterrows():
            with st.container():
                c_inf, c_b1, c_b2 = st.columns(3)
                prop_up = str(row['Proprietário']).strip().upper()
                ave_up = str(row['Nome da Ave']).strip().upper()
                esp_up = str(row['Espécie']).strip().upper()
                ani_up = str(row['Anilha']).strip().upper()
                clube_up = str(row.get('Clube', 'OUTRO')).strip().upper()

                c_inf.write(f"👤 **{prop_up}** | 🦜 {ave_up} ({esp_up}) | 🏷️ {ani_up} | 🏛️ {clube_up}")
                if c_b1.button("✅ Aprovar", key=f"ap_{idx}", use_container_width=True):
                    ocupadas = []
                    estacas_mesmo_prop = []
                    if not df_inscritos_atual.empty and "Estaca" in df_inscritos_atual.columns:
                        df_esp = df_inscritos_atual[df_inscritos_atual["Espécie"].str.upper() == esp_up]
                        ocupadas = pd.to_numeric(df_esp["Estaca"], errors='coerce').dropna().astype(int).tolist()
                        df_mesmo_prop = df_esp[df_esp["Proprietário"].str.upper() == prop_up]
                        estacas_mesmo_prop = pd.to_numeric(df_mesmo_prop["Estaca"], errors='coerce').dropna().astype(int).tolist()

                    def estaca_valida_distancia(num_estaca):
                        return all(abs(num_estaca - e_prop) >= 3 for e_prop in estacas_mesmo_prop)

                    lim = 50 if esp_up in ["TRINCA FERRO", "COLEIRO", "BICO DE PIMENTA"] else (25 if esp_up in ["CANÁRIO", "AZULÃO"] else 5)
                    livres_seguras = [x for x in range(1, lim + 1) if x not in ocupadas and estaca_valida_distancia(x)]
                    if livres_seguras:
                        sorteio = random.choice(livres_seguras)
                    else:
                        candidato = lim + 1
                        while candidato in ocupadas or not estaca_valida_distancia(candidato):
                            candidato += 1
                        sorteio = candidato
                    
                    valor_num = float(row["Valor"])
                    valor_fmt = f"R$ {valor_num:.2f}".replace(".", ",")
                    
                    nova_c = pd.DataFrame([{
                        "Proprietário": prop_up,
                        "Nome da Ave": ave_up,
                        "Espécie": esp_up,
                        "Anilha": ani_up,
                        "Estaca": int(sorteio),
                        "Valor": valor_num,
                        "Clube": clube_up
                    }])
                    st.session_state["dados_torneios_internos"] = pd.concat([df_inscritos_atual, nova_c], ignore_index=True)
                    st.session_state["inscricoes_pendentes_aro"] = df_pendentes_atual.drop(idx).reset_index(drop=True)
                    salvar_dados_fisicos()

                    texto_msg = (
                        f"🦅 *ARO RIO DO SUL - TORNEIO {torneio_data.strftime('%d/%m/%Y')}*\n\n"
                        f"✅ *SUA INSCRIÇÃO FOI CONFIRMADA!*\n\n"
                        f"👤 *PROPRIETÁRIO:* {prop_up}\n"
                        f"🦜 *NOME DA AVE:* {ave_up}\n"
                        f"📋 *ESPÉCIE:* {esp_up}\n"
                        f"🏷️ *ANILHA:* {ani_up}\n"
                        f"📍 *ESTACA:* {int(sorteio)}\n"
                        f"💰 *VALOR:* {valor_fmt}\n\n"
                        f"⚠️ *ATENÇÃO:* NA HORA DA RETIRADA DA FICHA NO DIA DO EVENTO INFORME A ESPÉCIE E O NÚMERO DA SUA ESTACA *\"{int(sorteio)}\"*"
                    )
                    st.session_state["whats_ultima_aprovacao"] = {
                        "proprietario": prop_up,
                        "ave": ave_up,
                        "estaca": int(sorteio),
                        "texto": texto_msg
                    }
                    st.rerun()
                if c_b2.button("❌ Recusar", key=f"re_{idx}", use_container_width=True):
                    st.session_state["inscricoes_pendentes_aro"] = df_pendentes_atual.drop(idx).reset_index(drop=True)
                    salvar_dados_fisicos()
                    st.warning("Recusada!")
                    st.rerun()

if torneio_data is not None:
    st.write("---")
    st.markdown("### 📋 Minhas Inscrições")
    lista_status = []
    if not df_pendentes_atual.empty:
        filtrado_p = df_pendentes_atual[df_pendentes_atual["Proprietário"].str.upper() == str(socio_vinculado).strip().upper()]
        for _, r in filtrado_p.iterrows():
            lista_status.append({"Ave": str(r["Nome da Ave"]).upper(), "Espécie": str(r["Espécie"]).upper(), "Anilha": str(r["Anilha"]).upper(), "Estaca": "⏳ AGUARDANDO...", "Status": "FILA DE APROVAÇÃO"})
    if not df_inscritos_atual.empty:
        filtrado_i = df_inscritos_atual[df_inscritos_atual["Proprietário"].str.upper() == str(socio_vinculado).strip().upper()]
        for _, r in filtrado_i.iterrows():
            lista_status.append({"Ave": str(r["Nome da Ave"]).upper(), "Espécie": str(r["Espécie"]).upper(), "Anilha": str(r["Anilha"]).upper(), "Estaca": str(int(r["Estaca"])), "Status": "✅ INSCRITO CONFIRMADO"})
    if len(lista_status) == 0:
        st.caption("Você não possui nenhuma ave cadastrada neste torneio.")
    else:
        st.dataframe(pd.DataFrame(lista_status), hide_index=True, use_container_width=True)

    st.write("---")
    st.markdown("### 📝 Solicitar Inscrição")
    if st.session_state.get("sucesso_inscricao_socio", False):
        st.success("✅ Solicitação enviada! Aguarde a aprovação da diretoria.")
        if st.button("➕ Nova Solicitação", key="btn_nova_sol_socio"):
            st.session_state["sucesso_inscricao_socio"] = False
            st.rerun()
    else:
        s_categoria_socio = st.radio(
            "Categoria do Participante:",
            ["Sócio ARO", "Não Sócio"],
            horizontal=True,
            key="s_cat_socio_radio"
        )
        valor_calc_s = 25.0 if s_categoria_socio == "Sócio ARO" else 35.0
        clube_calc_s = "ARO" if s_categoria_socio == "Sócio ARO" else "OUTRO"

        with st.form("form_sol_insc_simplificado", clear_on_submit=True):
            s_proprietario = st.text_input("Nome do Proprietário:", value="" if is_admin else str(socio_vinculado).upper())
            s_ave = st.text_input("Nome da Ave:")
            s_especie = st.selectbox("Espécie:", especies_validas)
            s_anilha = st.text_input("Número da Anilha:")

            st.markdown(f"**Valor da Inscrição ({s_categoria_socio}):** `R$ {valor_calc_s:.2f}`".replace(".", ","))

            if st.form_submit_button("📩 Solicitar Inscrição", use_container_width=True):
                if not s_proprietario.strip() or not s_ave.strip() or not s_anilha.strip():
                    st.error("❌ Por favor, preencha todos os campos antes de enviar.")
                else:
                    nova_s = pd.DataFrame([{
                        "Proprietário": s_proprietario.strip().upper(),
                        "Nome da Ave": s_ave.strip().upper(),
                        "Espécie": s_especie.strip().upper(),
                        "Anilha": s_anilha.strip().upper(),
                        "Valor": valor_calc_s,
                        "Clube": clube_calc_s
                    }])
                    st.session_state["inscricoes_pendentes_aro"] = pd.concat([df_pendentes_atual, nova_s], ignore_index=True)
                    salvar_dados_fisicos()
                    st.session_state["sucesso_inscricao_socio"] = True
                    st.rerun()
    st.write("---")
    st.markdown("### 🏆 Competidores Confirmados por Categoria")
    abas = st.tabs(especies_validas)
    for i, esp in enumerate(especies_validas):
        with abas[i]:
            df_f = df_inscritos_atual[df_inscritos_atual["Espécie"].str.upper() == esp.upper()].copy() if not df_inscritos_atual.empty else pd.DataFrame()
            if df_f.empty:
                st.caption("Sem inscritos nesta modalidade.")
            else:
                df_f["Estaca"] = pd.to_numeric(df_f["Estaca"], errors="coerce").fillna(0).astype(int)
                df_f = df_f.sort_values(by="Estaca").reset_index(drop=True)
                cols_mostrar = ["Estaca", "Proprietário", "Nome da Ave", "Anilha", "Clube"]
                if is_admin and "Valor" in df_f.columns:
                    cols_mostrar.append("Valor")
                st.dataframe(df_f[cols_mostrar], hide_index=True, use_container_width=True)

                if is_admin:
                    with st.expander(f"🗑️ Remover inscrição em {esp}"):
                        opcoes_rem = [
                            f"Estaca {int(r['Estaca'])} - {r['Proprietário']} ({r['Nome da Ave']})"
                            for _, r in df_f.iterrows()
                        ]
                        esc_rem = st.selectbox("Selecione para remover:", opcoes_rem, key=f"sel_rem_{esp}")
                        if st.button("Confirmar Remoção", key=f"btn_rem_{esp}", type="primary"):
                            idx_rem = opcoes_rem.index(esc_rem)
                            row_alvo = df_f.iloc[idx_rem]
                            mask_manter = ~(
                                (df_inscritos_atual["Espécie"].str.upper() == esp.upper()) &
                                (pd.to_numeric(df_inscritos_atual["Estaca"], errors="coerce") == int(row_alvo["Estaca"])) &
                                (df_inscritos_atual["Anilha"].str.upper() == str(row_alvo["Anilha"]).upper())
                            )
                            st.session_state["dados_torneios_internos"] = df_inscritos_atual[mask_manter].reset_index(drop=True)
                            salvar_dados_fisicos()
                            st.success("Inscrição removida!")
                            st.rerun()

# =========================================================================================
# 🖨️ FUNÇÃO GERADORA DE FICHAS EM PDF (16 POR FOLHA A4 - 10,1 x 3,2 CM)
# =========================================================================================
def gerar_pdf_fichas_canvas(df_dados, data_evento):
    buf = io.BytesIO()
    canvas_obj = canvas.Canvas(buf, pagesize=A4)
    largura_a4, altura_a4 = A4

    f_w = 10.1 * cm
    f_h = 3.2 * cm
    pad_x = 0.28 * cm

    margem_x = (largura_a4 - (2 * f_w)) / 2.0
    margem_y = (altura_a4 - (8 * f_h)) / 2.0
    data_str = data_evento.strftime("%d/%m/%Y") if data_evento else ""

    for i, (_, r) in enumerate(df_dados.iterrows()):
        pos_na_pagina = i % 16
        if i > 0 and pos_na_pagina == 0:
            canvas_obj.showPage()

        col = pos_na_pagina % 2
        lin = pos_na_pagina // 2

        x = margem_x + (col * f_w)
        y = altura_a4 - margem_y - ((lin + 1) * f_h)

        canvas_obj.setStrokeColor(colors.black)
        canvas_obj.setLineWidth(0.8)
        canvas_obj.rect(x, y, f_w, f_h, stroke=1, fill=0)

        especie_str = str(r.get("Espécie", "")).strip().upper()[:22]
        prop_str = str(r.get("Proprietário", "")).strip().upper()[:26]
        anel_str = str(r.get("Anilha", "")).strip().upper()[:24]
        ave_str = str(r.get("Nome da Ave", "")).strip().upper()[:16]
        clube_ficha = str(r.get("Clube", "")).strip().upper()[:10]
        est_str = str(int(r.get("Estaca", 0)))
        val_num = float(r.get("Valor", 0.0))
        v_str = f"R$ {val_num:.2f}".replace(".", ",")

        # 1. TOPO: Espécie automática + Valor (100% CAIXA ALTA)
        y_esp = y + 2.75 * cm
        canvas_obj.setFont("Helvetica-Bold", 8.5)
        canvas_obj.drawString(x + pad_x, y_esp, f"ESPÉCIE: {especie_str}")
        canvas_obj.setFont("Helvetica-Bold", 8)
        canvas_obj.drawRightString(x + f_w - pad_x, y_esp, f"VALOR: {v_str}")

        # 2. LINHA PROPRIETÁRIO (100% CAIXA ALTA)
        y_prop = y + 2.15 * cm
        canvas_obj.setFont("Helvetica-BoldOblique", 10)
        lbl_prop = "PROPRIETÁRIO: "
        w_lbl_prop = canvas_obj.stringWidth(lbl_prop, "Helvetica-BoldOblique", 10)
        canvas_obj.drawString(x + pad_x, y_prop, lbl_prop)
        canvas_obj.setLineWidth(0.5)
        canvas_obj.line(x + pad_x + w_lbl_prop, y_prop - 0.05 * cm, x + f_w - pad_x, y_prop - 0.05 * cm)
        canvas_obj.setFont("Helvetica-Bold", 9.5)
        canvas_obj.drawString(x + pad_x + w_lbl_prop + 0.1 * cm, y_prop, prop_str)
        # 3. LINHA Nº. ANEL COMPLETO (100% CAIXA ALTA)
        y_anel = y + 1.55 * cm
        canvas_obj.setFont("Helvetica-BoldOblique", 9.5)
        lbl_anel = "Nº. ANEL COMPLETO: "
        w_lbl_anel = canvas_obj.stringWidth(lbl_anel, "Helvetica-BoldOblique", 9.5)
        canvas_obj.drawString(x + pad_x, y_anel, lbl_anel)
        canvas_obj.line(x + pad_x + w_lbl_anel, y_anel - 0.05 * cm, x + f_w - pad_x, y_anel - 0.05 * cm)
        canvas_obj.setFont("Helvetica-Bold", 9)
        canvas_obj.drawString(x + pad_x + w_lbl_anel + 0.1 * cm, y_anel, anel_str)

        # 4. TABELA INFERIOR (4 colunas - 100% CAIXA ALTA)
        tab_x = x + pad_x
        tab_w = f_w - (2 * pad_x)
        tab_y_bot = y + 0.18 * cm
        tab_h_dados = 0.62 * cm
        tab_h_cab = 0.42 * cm
        tab_y_mid = tab_y_bot + tab_h_dados
        tab_y_top = tab_y_mid + tab_h_cab

        c1_w = tab_w * 0.38
        c2_w = tab_w * 0.24
        c3_w = tab_w * 0.21
        c4_w = tab_w * 0.17

        div_1 = tab_x + c1_w
        div_2 = div_1 + c2_w
        div_3 = div_2 + c3_w

        x_centro_1 = tab_x + (c1_w / 2.0)
        x_centro_2 = div_1 + (c2_w / 2.0)
        x_centro_3 = div_2 + (c3_w / 2.0)
        x_centro_4 = div_3 + (c4_w / 2.0)

        canvas_obj.setLineWidth(0.7)
        canvas_obj.rect(tab_x, tab_y_bot, tab_w, tab_h_dados + tab_h_cab, stroke=1, fill=0)
        canvas_obj.line(tab_x, tab_y_mid, tab_x + tab_w, tab_y_mid)

        canvas_obj.line(div_1, tab_y_bot, div_1, tab_y_top)
        canvas_obj.line(div_2, tab_y_bot, div_2, tab_y_top)
        canvas_obj.line(div_3, tab_y_bot, div_3, tab_y_top)

        # Cabeçalhos da tabela
        canvas_obj.setFont("Helvetica-BoldOblique", 7.5)
        canvas_obj.drawCentredString(x_centro_1, tab_y_mid + 0.12 * cm, "NOME PÁSSARO")
        canvas_obj.drawCentredString(x_centro_2, tab_y_mid + 0.12 * cm, "CLUBE")
        canvas_obj.drawCentredString(x_centro_3, tab_y_mid + 0.12 * cm, "DATA")
        canvas_obj.drawCentredString(x_centro_4, tab_y_mid + 0.12 * cm, "Nº ESTACA")

        # Valores preenchidos na tabela
        canvas_obj.setFont("Helvetica-Bold", 8.5)
        canvas_obj.drawCentredString(x_centro_1, tab_y_bot + 0.20 * cm, ave_str)
        canvas_obj.drawCentredString(x_centro_2, tab_y_bot + 0.20 * cm, clube_ficha)
        canvas_obj.drawCentredString(x_centro_3, tab_y_bot + 0.20 * cm, data_str)
        canvas_obj.setFont("Helvetica-Bold", 10)
        canvas_obj.drawCentredString(x_centro_4, tab_y_bot + 0.18 * cm, est_str)

    canvas_obj.save()
    buf.seek(0)
    return buf

if role_atual == "master":
    st.write("---")
    st.markdown("### ⚙️ Painel de Controle de Eventos (Master)")
    if torneio_data is None:
        st.markdown("#### 🟢 Abrir Nova Temporada / Torneio")
        data_nova_criar = st.date_input("Escolha a data do novo Torneio:", value=datetime.date(2026, 11, 15), format="DD/MM/YYYY")
        if st.button("🚀 ABRIR E LIBERAR INSCRIÇÕES", use_container_width=True, type="primary"):
            st.session_state["torneio_ativo_data"] = data_nova_criar
            st.session_state["dados_torneios_internos"] = pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Estaca", "Valor", "Clube"])
            st.session_state["inscricoes_pendentes_aro"] = pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Valor", "Clube"])
            st.session_state["controle_gta_dados"] = {}
            if os.path.exists("controle_gta.pkl"):
                os.remove("controle_gta.pkl")
            salvar_dados_fisicos()
            st.success("Torneio liberado!")
            st.rerun()
    else:
        cbt1, cbt2 = st.columns(2)
        with cbt1:
            st.markdown("**🖨️ Impressão de Fichas (16 por folha A4)**")
            if not df_inscritos_atual.empty:
                opcoes_fichas = [
                    f"Estaca {int(r['Estaca'])} | {str(r['Espécie']).upper()} - {str(r['Nome da Ave']).upper()} ({str(r['Proprietário']).upper()})"
                    for _, r in df_inscritos_atual.iterrows()
                ]

                if "fichas_selecionadas_box" not in st.session_state:
                    st.session_state["fichas_selecionadas_box"] = list(opcoes_fichas)
                else:
                    atual_sel = [item for item in st.session_state["fichas_selecionadas_box"] if item in opcoes_fichas]
                    if "ultima_lista_opcoes_fichas" in st.session_state:
                        novas_entradas = [item for item in opcoes_fichas if item not in st.session_state["ultima_lista_opcoes_fichas"]]
                        atual_sel.extend(novas_entradas)
                    st.session_state["fichas_selecionadas_box"] = atual_sel
                st.session_state["ultima_lista_opcoes_fichas"] = list(opcoes_fichas)

                todas_marcadas = len(st.session_state["fichas_selecionadas_box"]) == len(opcoes_fichas)
                texto_botao_toggle = "🔲 Desmarcar Todas" if todas_marcadas else "☑️ Selecionar Todas"

                if st.button(texto_botao_toggle, key="btn_toggle_todas_fichas", use_container_width=True):
                    if todas_marcadas:
                        st.session_state["fichas_selecionadas_box"] = []
                    else:
                        st.session_state["fichas_selecionadas_box"] = list(opcoes_fichas)
                    st.rerun()

                selecionadas = st.multiselect(
                    "Fichas selecionadas (clique no 'x' para remover alguma):",
                    options=opcoes_fichas,
                    key="fichas_selecionadas_box"
                )

                if selecionadas:
                    indices_escolhidos = [opcoes_fichas.index(item) for item in selecionadas]
                    df_para_imprimir = df_inscritos_atual.iloc[indices_escolhidos].copy()
                    pdf_p = gerar_pdf_fichas_canvas(df_para_imprimir, torneio_data)
                    st.download_button(
                        label=f"📥 Baixar PDF ({len(df_para_imprimir)} ficha(s) - 10,1x3,2cm)",
                        data=pdf_p,
                        file_name="fichas_selecionadas_aro.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        type="primary"
                    )
                else:
                    st.info("Nenhuma ficha selecionada. Clique em 'Selecionar Todas' ou escolha acima.")
            else:
                st.caption("Nenhuma ave confirmada.")

        with cbt2:
            st.markdown("**🚨 Encerrar Evento Atual**")
            if st.checkbox("Habilitar botão de fechamento definitivo"):
                if st.button("💥 EXCLUIR E FECHAR TORNEIO", use_container_width=True, type="primary"):
                    st.session_state["torneio_ativo_data"] = None
                    st.session_state["dados_torneios_internos"] = pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Estaca", "Valor", "Clube"])
                    st.session_state["inscricoes_pendentes_aro"] = pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Valor", "Clube"])
                    st.session_state["controle_gta_dados"] = {}
                    if os.path.exists("controle_gta.pkl"):
                        os.remove("controle_gta.pkl")
                    salvar_dados_fisicos()
                    st.warning("Torneio encerrado!")
                    st.rerun()
    st.write("---")
    st.markdown("### 💾 Central de Backup do Torneio (Master)")
    st.caption("Exporte ou restaure uma cópia de segurança das inscrições confirmadas, pendentes e da data do torneio.")

    if "reset_up_torneio" not in st.session_state:
        st.session_state["reset_up_torneio"] = 0

    if st.session_state.get("msg_backup_torneio_ok", False):
        st.success("✅ Backup do torneio restaurado com sucesso!")
        st.session_state["msg_backup_torneio_ok"] = False

    cbk1, cbk2 = st.columns(2)

    with cbk1:
        st.markdown("**Exportar Backup do Torneio**")
        pacote_bkp_torneio = {
            "confirmados": st.session_state["dados_torneios_internos"],
            "pendentes": st.session_state["inscricoes_pendentes_aro"],
            "data_evento": st.session_state["torneio_ativo_data"],
            "controle_gta": dict(st.session_state.get("controle_gta_dados", {}))
        }
        buf_bkp_t = pickle.dumps(pacote_bkp_torneio)
        nome_dt_t = torneio_data.strftime("%d_%m_%Y") if torneio_data else "geral"
        st.download_button(
            label="📥 Baixar Backup do Torneio (.PKL)",
            data=buf_bkp_t,
            file_name=f"backup_torneio_aro_{nome_dt_t}.pkl",
            mime="application/octet-stream",
            use_container_width=True
        )

    with cbk2:
        st.markdown("**Restaurar Backup do Torneio**")
        arq_up_t = st.file_uploader(
            "Selecione o arquivo '.pkl' de backup:",
            type=["pkl"],
            key=f"uploader_bkp_torneio_{st.session_state['reset_up_torneio']}"
        )

        if arq_up_t is not None:
            try:
                dados_lidos_t = pickle.loads(arq_up_t.getvalue())
                if isinstance(dados_lidos_t, dict) and ("confirmados" in dados_lidos_t or "data_evento" in dados_lidos_t):
                    qtd_c_t = len(dados_lidos_t.get("confirmados", []))
                    st.info(f"📦 Backup válido: **{qtd_c_t} ave(s)** confirmada(s).")

                    if st.button("🔄 Restaurar Dados do Torneio", key="btn_restaurar_bkp_t", use_container_width=True, type="primary"):
                        st.session_state["dados_torneios_internos"] = dados_lidos_t.get(
                            "confirmados",
                            pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Estaca", "Valor", "Clube"])
                        )
                        st.session_state["inscricoes_pendentes_aro"] = dados_lidos_t.get(
                            "pendentes",
                            pd.DataFrame(columns=["Proprietário", "Nome da Ave", "Espécie", "Anilha", "Valor", "Clube"])
                        )
                        st.session_state["torneio_ativo_data"] = dados_lidos_t.get("data_evento", None)

                        if "controle_gta" in dados_lidos_t:
                            st.session_state["controle_gta_dados"] = dict(dados_lidos_t["controle_gta"])
                            with open("controle_gta.pkl", "wb") as f_gta:
                                pickle.dump(st.session_state["controle_gta_dados"], f_gta)

                        salvar_dados_fisicos()
                        st.session_state["reset_up_torneio"] += 1
                        st.session_state["msg_backup_torneio_ok"] = True
                        st.rerun()
                else:
                    st.error("❌ Arquivo de backup inválido.")
            except Exception as e:
                st.error(f"❌ Erro ao ler o arquivo: {e}")
