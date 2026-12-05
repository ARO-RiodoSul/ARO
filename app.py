import streamlit as st
from streamlit_cookies_controller import CookieController
import pandas as pd
import os
import json
import base64
import time

st.set_page_config(
    page_title="Painel - ARO Rio do Sul",
    page_icon="logo.png" if os.path.exists("logo.png") else "📊",
    layout="wide"
)
st.markdown(
    """<head><title>ARO</title><link rel="apple-touch-icon" href="app/static/logo.png"><link rel="icon" type="image/png" href="app/static/logo.png"></head>""",
    unsafe_allow_html=True
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "logo.png")
PATH_SOCIOS = os.path.join(BASE_DIR, "backup_socios.csv")

controller = CookieController()

# =========================================================================================
# 🍪 MEMÓRIA PERSISTENTE VIA COOKIE INSTANTÂNEO (SOBREVIVE À INATIVIDADE)
# =========================================================================================
def codificar_credenciais(usuario: str, senha: str) -> str:
    dados = json.dumps({"u": usuario, "s": senha}, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(dados).decode("utf-8").rstrip("=")

def decodificar_credenciais(token: str):
    try:
        if not token:
            return "", ""
        padding = "=" * (-len(token) % 4)
        dados = json.loads(base64.urlsafe_b64decode(token + padding).decode("utf-8"))
        return dados.get("u", ""), dados.get("s", "")
    except Exception:
        return "", ""

def ler_cookie_instantaneo(nome_cookie: str):
    # 1. Tenta ler instantaneamente via st.context.cookies (nativo do Streamlit, zero atraso)
    try:
        if hasattr(st, "context") and hasattr(st.context, "cookies"):
            val = st.context.cookies.get(nome_cookie)
            if val:
                return str(val)
    except Exception:
        pass
    # 2. Fallback pelo CookieController
    try:
        val = controller.get(nome_cookie)
        if val:
            return str(val)
    except Exception:
        pass
    return ""

defaults_sessao = {
    "autenticado": False,
    "user_role": "visitante",
    "username": "",
    "ultimo_usuario": "",
    "ultima_senha": ""
}
for chave, valor_padrao in defaults_sessao.items():
    if chave not in st.session_state:
        st.session_state[chave] = valor_padrao

# Carrega imediatamente o cookie salvo assim que o app acorda da inatividade
cookie_salvo = ler_cookie_instantaneo("aro_credenciais_salvas")
if cookie_salvo and not st.session_state.get("ultimo_usuario"):
    u_salvo, s_salva = decodificar_credenciais(cookie_salvo)
    if u_salvo:
        st.session_state["ultimo_usuario"] = u_salvo
        st.session_state["ultima_senha"] = s_salva
# =========================================================================================
# 🔑 TELA DE LOGIN (COM ÚLTIMO USUÁRIO E SENHA JÁ PREENCHIDOS)
# =========================================================================================
if not st.session_state.get("autenticado"):
    st.markdown("<br>", unsafe_allow_html=True)
    if os.path.exists(LOGO_PATH):
        _, col_img, _ = st.columns(3)
        col_img.image(LOGO_PATH, use_container_width=True)
    else:
        st.markdown("<h1 style='text-align: center; color: #1E3A8A;'>ARO - Rio do Sul</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center; color: #6B7280;'>ARO - Rio do Sul</h3>", unsafe_allow_html=True)

    with st.form("t_login", clear_on_submit=False):
        u_input = st.text_input("Usuário", value=st.session_state.get("ultimo_usuario", "")).strip()
        s_input = st.text_input("Senha", value=st.session_state.get("ultima_senha", ""), type="password").strip()
        lembrar_check = st.checkbox("Lembrar usuário e senha neste aparelho", value=True)

        if st.form_submit_button("Entrar", use_container_width=True):
            u_f = u_input.lower()
            role_validada = None
            nome_validado = None

            # 1. PERMISSÃO MASTER (JUNIOR REBELO)
            if u_input == "Junior Rebelo" and s_input == "05090411":
                role_validada = "master"
                nome_validado = "Junior Rebelo"

            # 2. USUÁRIOS FIXOS DA DIRETORIA
            elif u_f == "kleven" and s_input == "091196":
                role_validada = "diretoria"
                nome_validado = "Kleven"
            elif u_f in ["valter", "peterson", "mauro"] and s_input == {
                "valter": "021277",
                "peterson": "100693",
                "mauro": "120660"
            }[u_f]:
                role_validada = "diretoria"
                nome_validado = u_f.capitalize()
            elif u_f == "vanderlei" and s_input == "251073":
                role_validada = "diretoria"
                nome_validado = "Vanderlei"

            if role_validada:
                st.session_state["autenticado"] = True
                st.session_state["user_role"] = role_validada
                st.session_state["username"] = nome_validado

                if lembrar_check:
                    st.session_state["ultimo_usuario"] = u_input
                    st.session_state["ultima_senha"] = s_input
                    token_cookie = codificar_credenciais(u_input, s_input)
                    controller.set("aro_credenciais_salvas", token_cookie, max_age=365 * 24 * 60 * 60)
                    time.sleep(0.6)
                else:
                    st.session_state["ultimo_usuario"] = ""
                    st.session_state["ultima_senha"] = ""
                    if ler_cookie_instantaneo("aro_credenciais_salvas"):
                        controller.remove("aro_credenciais_salvas")
                        time.sleep(0.4)

                st.rerun()
            else:
                st.error("Usuário ou senha incorretos.")

    st.write("<p style='text-align: center; color: gray; margin: 5px 0;'>Ou se você é apenas um visitante do evento:</p>", unsafe_allow_html=True)
    if st.button("🌐 Entrar como Convidado / Visitante", use_container_width=True):
        st.session_state.update({
            "autenticado": True,
            "user_role": "visitante",
            "username": "Visitante Convidado"
        })
        st.rerun()
    st.stop()

# =========================================================================================
# 🏠 PAINEL PRINCIPAL (USUÁRIO AUTENTICADO)
# =========================================================================================
if "dados_socios_internos" not in st.session_state:
    if os.path.exists(PATH_SOCIOS):
        try:
            st.session_state["dados_socios_internos"] = pd.read_csv(PATH_SOCIOS)
        except Exception:
            st.session_state["dados_socios_internos"] = pd.DataFrame(
                columns=["Número", "ID", "Nome", "Telefone", "CPF", "CTF", "Status"]
            )
    else:
        st.session_state["dados_socios_internos"] = pd.DataFrame(
            columns=["Número", "ID", "Nome", "Telefone", "CPF", "CTF", "Status"]
        )

df_socios_global = st.session_state["dados_socios_internos"]

c_l, c_t, c_o = st.columns(3)
try:
    if os.path.exists(LOGO_PATH):
        c_l.image(LOGO_PATH, width=80)
except Exception:
    pass

c_t.markdown("<h1 style='margin: 0; color: #1E3A8A;'>Painel ARO - Rio do Sul</h1>", unsafe_allow_html=True)
if c_o.button("🔒 Sair do Painel", use_container_width=True):
    st.session_state["autenticado"] = False
    st.session_state["user_role"] = "visitante"
    st.session_state["username"] = ""
    st.rerun()

st.markdown("---")
role = st.session_state["user_role"]
st.markdown(f"<h2 style='text-align: center; color: #1E3A8A;'>🦅 Bem-vindo, {st.session_state['username']}!</h2>", unsafe_allow_html=True)

if role in ["master", "diretoria"]:
    st.markdown("<p style='text-align: center; color: #6B7280;'>Utilize o menu lateral à esquerda para navegar entre as planilhas de Sócios, Finanças e Torneios.</p>", unsafe_allow_html=True)
else:
    st.markdown("<p style='text-align: center; color: #6B7280;'>Utilize o menu lateral à esquerda para gerenciar seu plantel de aves e solicitar inscrições em torneios oficiais.</p>", unsafe_allow_html=True)

# --- 🔎 PAINEL SEGRETO DE CONSULTA DE CREDENCIAIS (EXCLUSIVO MASTER) ---
if role == "master":
    st.write("---")
    st.markdown("### 📊 Painel de Controle de Usuários e Senhas")
    st.caption("🔒 Visão exclusiva do Administrador Master. Sócios e Diretores não têm acesso a esta tabela.")

    dados_usuarios_sistema = [
        {"Usuário / Login": "Junior Rebelo", "Senha": "05090411", "Categoria / Nível": "MASTER (ADMINISTRADOR)"},
        {"Usuário / Login": "Kleven", "Senha": "091196", "Categoria / Nível": "DIRETORIA"},
        {"Usuário / Login": "Valter", "Senha": "021277", "Categoria / Nível": "DIRETORIA"},
        {"Usuário / Login": "Peterson", "Senha": "100693", "Categoria / Nível": "DIRETORIA"},
        {"Usuário / Login": "Mauro", "Senha": "120660", "Categoria / Nível": "DIRETORIA"},
        {"Usuário / Login": "Vanderlei", "Senha": "251073", "Categoria / Nível": "DIRETORIA"}
    ]

    df_usuarios_fixos = pd.DataFrame(dados_usuarios_sistema)
    st.dataframe(df_usuarios_fixos, use_container_width=True, hide_index=True)
