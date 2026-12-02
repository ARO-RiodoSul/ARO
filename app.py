import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import io
import os
import json
import uuid

st.set_page_config(page_title="Painel - ARO Rio do Sul", page_icon="logo.png" if os.path.exists("logo.png") else "📊", layout="wide")
st.markdown("""<head><title>ARO</title><link rel="apple-touch-icon" href="app/static/logo.png"><link rel="icon" type="image/png" href="app/static/logo.png"></head>""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "logo.png")
PATH_SOCIOS = os.path.join(BASE_DIR, "backup_socios.csv")
PATH_SESSOES = os.path.join(BASE_DIR, "sessoes_ativas.json")

# =========================================================================================
# 🔐 GERENCIAMENTO DE SESSÃO PERSISTENTE (NÃO DESLOGA ATÉ CLICAR EM SAIR)
# =========================================================================================
def carregar_sessoes():
    if os.path.exists(PATH_SESSOES):
        try:
            with open(PATH_SESSOES, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def salvar_sessoes(dados):
    try:
        with open(PATH_SESSOES, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
    except:
        pass

def registrar_login_persistente(role, username):
    token = uuid.uuid4().hex
    sessoes = carregar_sessoes()
    sessoes[token] = {"user_role": role, "username": username}
    salvar_sessoes(sessoes)
    st.query_params["sessao"] = token
    st.session_state.update({
        "autenticado": True,
        "user_role": role,
        "username": username,
        "token_sessao": token
    })

def encerrar_login_persistente():
    token = st.query_params.get("sessao", "") or st.session_state.get("token_sessao", "")
    if token:
        sessoes = carregar_sessoes()
        if token in sessoes:
            del sessoes[token]
            salvar_sessoes(sessoes)
    if "sessao" in st.query_params:
        del st.query_params["sessao"]
    st.session_state.update({
        "autenticado": False,
        "user_role": "visitante",
        "username": "",
        "token_sessao": "",
        "limpar_storage_navegador": True
    })

if "autenticado" not in st.session_state:
    st.session_state.update({"autenticado": False, "user_role": "visitante", "username": "", "token_sessao": ""})

# Tenta restaurar sessão automaticamente pelo parâmetro da URL
token_url = st.query_params.get("sessao", "")
if not st.session_state["autenticado"] and token_url:
    sessoes_salvas = carregar_sessoes()
    if token_url in sessoes_salvas:
        info = sessoes_salvas[token_url]
        st.session_state.update({
            "autenticado": True,
            "user_role": info["user_role"],
            "username": info["username"],
            "token_sessao": token_url
        })

# Mantém o token salvo no navegador/celular (localStorage) para não perder ao fechar o app
if st.session_state.get("limpar_storage_navegador", False):
    components.html(
        """<script>
        try { window.parent.localStorage.removeItem('aro_sessao_token'); } catch(e) {}
        </script>""",
        height=0,
    )
    st.session_state["limpar_storage_navegador"] = False
elif st.session_state["autenticado"] and st.session_state.get("token_sessao"):
    tk = st.session_state["token_sessao"]
    components.html(
        f"""<script>
        try {{
            window.parent.localStorage.setItem('aro_sessao_token', '{tk}');
            const url = new URL(window.parent.location.href);
            if (url.searchParams.get('sessao') !== '{tk}') {{
                url.searchParams.set('sessao', '{tk}');
                window.parent.history.replaceState({{}}, '', url);
            }}
        }} catch(e) {{}}
        </script>""",
        height=0,
    )
elif not st.session_state["autenticado"] and not token_url:
    components.html(
        """<script>
        try {
            const saved = window.parent.localStorage.getItem('aro_sessao_token');
            if (saved) {
                const url = new URL(window.parent.location.href);
                if (!url.searchParams.get('sessao')) {
                    url.searchParams.set('sessao', saved);
                    window.parent.location.replace(url.toString());
                }
            }
        } catch(e) {}
        </script>""",
        height=0,
    )

# =========================================================================================
# 🔑 TELA DE LOGIN
# =========================================================================================
if not st.session_state["autenticado"]:
    st.markdown("<br>", unsafe_allow_html=True)
    if os.path.exists(LOGO_PATH):
        _, col_img, _ = st.columns(3)
        col_img.image(LOGO_PATH, use_container_width=True)
    else:
        st.markdown("<h1 style='text-align: center; color: #1E3A8A;'>ARO - Rio do Sul</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center; color: #6B7280;'>ARO - Rio do Sul</h3>", unsafe_allow_html=True)
    
    with st.form("t_login"):
        u_input = st.text_input("Usuário").strip()
        s_input = st.text_input("Senha", type="password").strip()
        
        if st.form_submit_button("Entrar"):
            u_f = u_input.lower()
            
            # 1. PERMISSÃO MASTER (JUNIOR REBELO)
            if u_input == "Junior Rebelo" and s_input == "05090411":
                registrar_login_persistente("master", "Junior Rebelo")
                st.rerun()
                
            # 2. USUÁRIOS FIXOS DA DIRETORIA
            elif u_f == "kleven" and s_input == "091196":
                registrar_login_persistente("diretoria", "Kleven")
                st.rerun()
            elif u_f in ["valter", "peterson", "mauro"] and s_input == {"valter": "021277", "peterson": "100693", "mauro": "120660"}[u_f]:
                registrar_login_persistente("diretoria", u_f.capitalize())
                st.rerun()
            elif u_f == "vanderlei" and s_input == "251073":
                registrar_login_persistente("diretoria", "Vanderlei")
                st.rerun()
            else:
                st.error("Usuário ou senha incorretos.")
                
    st.write("<p style='text-align: center; color: gray; margin: 5px 0;'>Ou se você é apenas um visitante do evento:</p>", unsafe_allow_html=True)
    if st.button("🌐 Entrar como Convidado / Visitante", use_container_width=True):
        registrar_login_persistente("visitante", "Visitante Convidado")
        st.rerun()
    st.stop()

# =========================================================================================
# 🏠 PAINEL PRINCIPAL (USUÁRIO AUTENTICADO)
# =========================================================================================
if "dados_socios_internos" not in st.session_state:
    if os.path.exists(PATH_SOCIOS):
        try: st.session_state["dados_socios_internos"] = pd.read_csv(PATH_SOCIOS)
        except: st.session_state["dados_socios_internos"] = pd.DataFrame(columns=["Número", "ID", "Nome", "Telefone", "CPF", "CTF", "Status"])
    else:
        st.session_state["dados_socios_internos"] = pd.DataFrame(columns=["Número", "ID", "Nome", "Telefone", "CPF", "CTF", "Status"])

df_socios_global = st.session_state["dados_socios_internos"]

c_l, c_t, c_o = st.columns(3)
try:
    if os.path.exists(LOGO_PATH): c_l.image(LOGO_PATH, width=80)
except: pass

c_t.markdown("<h1 style='margin: 0; color: #1E3A8A;'>Painel ARO - Rio do Sul</h1>", unsafe_allow_html=True)
if c_o.button("🔒 Sair do Painel", use_container_width=True):
    encerrar_login_persistente()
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
