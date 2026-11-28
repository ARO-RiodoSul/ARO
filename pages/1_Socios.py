import streamlit as st
import pandas as pd
import io, os, datetime
from PIL import Image, ImageDraw, ImageFont
import reportlab

st.set_page_config(page_title="Sócios - Painel ARO", page_icon="👥", layout="wide")

role_atual = str(st.session_state.get("user_role", "")).strip().lower()
usuario_logado = str(st.session_state.get("username", "")).strip().lower()

if role_atual not in ["master", "diretoria", "admin"] and usuario_logado not in ["master", "admin"]:
    st.error("🔒 Acesso Restrito! Esta página é exclusiva para Master ou Diretoria.")
    st.stop()

st.title("👥 Cadastro de Sócios - ARO Rio do Sul")
is_master = role_atual in ["master", "admin"] or usuario_logado in ["master", "admin"]

ARQUIVO_SOCIOS = "backup_socios_oficial.csv"

# FUNÇÃO NATIVA COMPARTILHADA ENTRE TODOS OS USUÁRIOS E CELULARES
@st.cache_resource
def obter_ponte_banco_socios():
    if os.path.exists(ARQUIVO_SOCIOS):
        try:
            return pd.read_csv(ARQUIVO_SOCIOS)
        except:
            pass
    dados_iniciais = [
        {"Número": 1, "ID": "25151", "Nome": "Carolina Leandro", "Telefone": "47-996331899", "CPF": "7033276907", "CTF": "5455", "Status": "Ativo"},
        {"Número": 2, "ID": "51515", "Nome": "Pedro Paulo", "Telefone": "47-1252", "CPF": "25255", "CTF": "25255", "Status": "Ativo"},
    ]
    df = pd.DataFrame(dados_iniciais)
    df.to_csv(ARQUIVO_SOCIOS, index=False)
    return df

if "df_socios_memoria" not in st.session_state:
    st.session_state["df_socios_memoria"] = obter_ponte_banco_socios()

df_socios = st.session_state["df_socios_memoria"]

if not df_socios.empty:
    df_socios["Número"] = pd.to_numeric(df_socios["Número"], errors='coerce').fillna(1).astype(int)

# =========================================================================================
# FUNÇÃO GERADORA DA CARTEIRINHA ONLINE DO SÓCIO (COM STATUS ATIVO + ANO AUTOMÁTICO)
# =========================================================================================
def gerar_imagem_carteirinha_socio(dados_socio):
    largura, altura = 960, 580
    cartao = Image.new("RGB", (largura, altura), "#FFFFFF")
    draw = ImageDraw.Draw(cartao)

    ano_atual = datetime.date.today().year
    status_raw = str(dados_socio.get("Status", "Ativo")).strip().upper()
    eh_ativo = (status_raw == "ATIVO")

    # Fundo e moldura externa
    draw.rectangle([(12, 12), (largura - 12, altura - 12)], outline="#1E3A8A", width=5)

    # Cabeçalho azul escuro institucional
    draw.rectangle([(12, 12), (largura - 12, 135)], fill="#1E3A8A")

    # Fontes
    rl_dir = os.path.dirname(reportlab.__file__)
    fonte_bold_path = os.path.join(rl_dir, "fonts", "VeraBd.ttf")
    fonte_reg_path = os.path.join(rl_dir, "fonts", "Vera.ttf")

    f_clube = ImageFont.truetype(fonte_bold_path, 32) if os.path.exists(fonte_bold_path) else ImageFont.load_default()
    f_sub = ImageFont.truetype(fonte_reg_path, 20) if os.path.exists(fonte_reg_path) else ImageFont.load_default()
    f_lbl = ImageFont.truetype(fonte_bold_path, 18) if os.path.exists(fonte_bold_path) else ImageFont.load_default()
    f_val = ImageFont.truetype(fonte_bold_path, 26) if os.path.exists(fonte_bold_path) else ImageFont.load_default()
    f_nome = ImageFont.truetype(fonte_bold_path, 30) if os.path.exists(fonte_bold_path) else ImageFont.load_default()
    f_badge = ImageFont.truetype(fonte_bold_path, 24) if os.path.exists(fonte_bold_path) else ImageFont.load_default()

    # Logo ARO (se existir na pasta raiz)
    texto_x_inicio = 45
    if os.path.exists("logo.png"):
        try:
            logo_img = Image.open("logo.png").convert("RGBA")
            logo_img = logo_img.resize((92, 92))
            cartao.paste(logo_img, (38, 28), logo_img)
            texto_x_inicio = 150
        except:
            pass

    draw.text((texto_x_inicio, 52), "ARO - RIO DO SUL", fill="#FFFFFF", font=f_clube, anchor="lm")
    draw.text((texto_x_inicio, 94), "CARTEIRA DIGITAL DE SÓCIO", fill="#DBEAFE", font=f_sub, anchor="lm")

    # Selo superior direito com ATIVO + ANO AUTOMÁTICO
    cor_badge_bg = "#16A34A" if eh_ativo else "#DC2626"
    texto_badge = f"ATIVO • {ano_atual}" if eh_ativo else f"{status_raw} • {ano_atual}"
    draw.rounded_rectangle([(largura - 265, 42), (largura - 38, 104)], radius=12, fill=cor_badge_bg)
    draw.text((largura - 151, 73), texto_badge, fill="#FFFFFF", font=f_badge, anchor="mm")

    # Dados do sócio
    nome_txt = str(dados_socio.get("Nome", "")).strip().upper()[:32]
    id_txt = str(dados_socio.get("ID", "-")).strip().upper()
    cpf_txt = str(dados_socio.get("CPF", "-")).strip().upper()
    ctf_txt = str(dados_socio.get("CTF", "-")).strip().upper()
    tel_txt = str(dados_socio.get("Telefone", "-")).strip().upper()

    # Nome em destaque
    draw.text((45, 175), "NOME DO SÓCIO", fill="#6B7280", font=f_lbl, anchor="lm")
    draw.text((45, 212), nome_txt, fill="#111827", font=f_nome, anchor="lm")
    draw.line([(45, 242), (largura - 45, 242)], fill="#E5E7EB", width=2)

    # Linha 1 de detalhes: ID ARO e CPF
    draw.text((45, 278), "ID ARO", fill="#6B7280", font=f_lbl, anchor="lm")
    draw.text((45, 312), id_txt, fill="#1E3A8A", font=f_val, anchor="lm")

    draw.text((460, 278), "CPF", fill="#6B7280", font=f_lbl, anchor="lm")
    draw.text((460, 312), cpf_txt, fill="#1F2937", font=f_val, anchor="lm")

    # Linha 2 de detalhes: CTF IBAMA e Telefone
    draw.text((45, 378), "CTF IBAMA", fill="#6B7280", font=f_lbl, anchor="lm")
    draw.text((45, 412), ctf_txt, fill="#1F2937", font=f_val, anchor="lm")

    draw.text((460, 378), "CONTATO", fill="#6B7280", font=f_lbl, anchor="lm")
    draw.text((460, 412), tel_txt, fill="#1F2937", font=f_val, anchor="lm")

    # Rodapé de validade anual
    draw.rectangle([(12, altura - 78), (largura - 12, altura - 12)], fill="#EFF6FF")
    draw.line([(12, altura - 78), (largura - 12, altura - 78)], fill="#BFDBFE", width=2)
    draw.text(
        (largura // 2, altura - 45),
        f"ASSOCIAÇÃO RIODOSULENSE DE ORNITOLOGIA • EXERCÍCIO {ano_atual}",
        fill="#1E3A8A",
        font=f_lbl,
        anchor="mm"
    )

    buf = io.BytesIO()
    cartao.save(buf, format="PNG")
    buf.seek(0)
    return buf
# =========================================================================================
# CADASTRO DE NOVO SÓCIO (MASTER)
# =========================================================================================
if is_master:
    st.markdown("### 📝 Registrar Novo Membro (Sincronizado)")
    with st.form("form_novo_socio", clear_on_submit=True):
        col_f1, col_f2, col_f3 = st.columns(3)
        col_f4, col_f5, col_f6 = st.columns(3)
        
        id_aro = col_f1.text_input("ID ARO:")
        nome_socio = col_f2.text_input("Nome Completo:")
        tel_socio = col_f3.text_input("Telefone / Contato:")
        cpf_socio = col_f4.text_input("CPF:")
        ctf_socio = col_f5.text_input("CTF IBAMA:")
        status_socio = col_f6.selectbox("Status Inicial:", ["Ativo", "Inativo", "Pendente"])
        
        if st.form_submit_button("➕ Cadastrar Novo Sócio", use_container_width=True):
            if nome_socio.strip():
                proximo_no = int(df_socios["Número"].max() + 1) if not df_socios.empty else 1
                novo_registro = pd.DataFrame([{
                    "Número": int(proximo_no), "ID": id_aro.strip(), "Nome": nome_socio.strip(),
                    "Telefone": tel_socio.strip(), "CPF": cpf_socio.strip(), "CTF": ctf_socio.strip(), "Status": status_socio
                }])
                df_atualizado = pd.concat([df_socios, novo_registro], ignore_index=True)
                df_atualizado.to_csv(ARQUIVO_SOCIOS, index=False)
                st.session_state["df_socios_memoria"] = df_atualizado
                st.success(f"Sócio '{nome_socio.strip()}' cadastrado com sucesso!")
                st.rerun()
            else:
                st.error("Preencha o campo 'Nome Completo'!")

st.write("---")
st.markdown("### 📊 Listagem de Sócios Cadastrados")

if df_socios.empty:
    st.info("Nenhum sócio registrado no sistema até o momento.")
else:
    st.dataframe(
        df_socios.sort_values(by="Número"),
        hide_index=True,
        column_config={
            "Número": st.column_config.NumberColumn("Nº", format="%d"),
            "ID": "ID ARO", "Nome": "Nome Completo", "Telefone": "Telefone/Contato",
            "CPF": "CPF", "CTF": "CTF IBAMA", "Status": "Status"
        },
        use_container_width=True
    )

# =========================================================================================
# GERADOR DE CARTEIRINHA ONLINE DO SÓCIO
# =========================================================================================
if not df_socios.empty:
    st.write("---")
    st.markdown("### 🪪 Carteirinha Online do Sócio")
    ano_corrente = datetime.date.today().year
    st.caption(f"Gere a carteira digital oficial do sócio com status e exercício automático ({ano_corrente}) para enviar no WhatsApp.")

    opcoes_carteira = [
        f"Nº {r['Número']} - {str(r['Nome']).upper()} (ID: {r['ID']} | {str(r['Status']).upper()})"
        for _, r in df_socios.iterrows()
    ]
    sel_carteira = st.selectbox("Selecione o sócio para gerar a carteirinha:", opcoes_carteira, key="sel_carteirinha_socio")

    idx_escolhido = opcoes_carteira.index(sel_carteira)
    dados_socio_sel = df_socios.iloc[idx_escolhido].to_dict()

    img_carteirinha_buf = gerar_imagem_carteirinha_socio(dados_socio_sel)

    col_c1, col_c2 = st.columns([1.4, 1])
    with col_c1:
        st.image(img_carteirinha_buf, caption=f"Carteira Digital - {str(dados_socio_sel['Nome']).upper()}", use_container_width=True)

    with col_c2:
        st.info(
            f"**Sócio:** {str(dados_socio_sel['Nome']).upper()}\n\n"
            f"**Status na Carteirinha:** `{str(dados_socio_sel['Status']).upper()} • {ano_corrente}`"
        )
        nome_arq_limpo = str(dados_socio_sel["Nome"]).strip().replace(" ", "_")
        st.download_button(
            label="📥 Baixar Carteirinha Online (.PNG)",
            data=img_carteirinha_buf,
            file_name=f"Carteirinha_ARO_{nome_arq_limpo}_{ano_corrente}.png",
            mime="image/png",
            use_container_width=True,
            type="primary"
        )

st.write("---")
st.markdown("### 💾 Central de Backups")
col_back_1, col_back_2 = st.columns(2)

with col_back_1:
    st.markdown("**Exportar Dados Atuais**")
    buffer_csv = io.StringIO()
    df_socios.to_csv(buffer_csv, index=False)
    st.download_button(
        label="📥 Baixar Lista em Planilha (.CSV)",
        data=buffer_csv.getvalue(),
        file_name="backup_socios_aro.csv",
        mime="text/csv",
        use_container_width=True
    )
    
with col_back_2:
    if is_master:
        st.markdown("**Sobrescrever por Cópia Externa**")
        arquivo_enviado = st.file_uploader("Selecione um arquivo CSV para carregar globalmente:", type=["csv"], key="uploader_socios")
        if arquivo_enviado is not None:
            try:
                df_importado = pd.read_csv(arquivo_enviado)
                colunas_obrigatorias = ["Número", "ID", "Nome", "Telefone", "CPF", "CTF", "Status"]
                if all(col in df_importado.columns for col in colunas_obrigatorias):
                    if st.button("🔄 Confirmar Carregamento Global", use_container_width=True, type="primary"):
                        df_importado.to_csv(ARQUIVO_SOCIOS, index=False)
                        st.session_state["df_socios_memoria"] = df_importado
                        st.success("Banco de dados sincronizado e compartilhado!")
                        st.rerun()
                else:
                    st.error("⚠️ Colunas oficiais não encontradas.")
            except:
                st.error("Erro ao ler o arquivo enviado.")

if is_master and not df_socios.empty:
    st.write("---")
    st.markdown("### 🗑️ Remover Membro do Sistema")
    lista_opcoes_del = [f"Nº {r['Número']} - {r['Nome']} (ID: {r['ID']})" for _, r in df_socios.iterrows()]
    socio_para_deletar = st.selectbox("Selecione o sócio que deseja apagar:", lista_opcoes_del)
    confirmar_del_socio = st.checkbox("Confirmo que desejo excluir permanentemente")
    
    if st.button("❌ Deletar Sócio Selecionado", use_container_width=True):
        if confirmar_del_socio:
            posicao = lista_opcoes_del.index(socio_para_deletar)
            df_remanescente = df_socios.drop(df_socios.index[posicao]).reset_index(drop=True)
            if not df_remanescente.empty:
                df_remanescente["Número"] = list(range(1, len(df_remanescente) + 1))
            df_remanescente.to_csv(ARQUIVO_SOCIOS, index=False)
            st.session_state["df_socios_memoria"] = df_remanescente
            st.success("Membro removido com sucesso!")
            st.rerun()
        else:
            st.error("Marque a caixa de confirmação de segurança!")
