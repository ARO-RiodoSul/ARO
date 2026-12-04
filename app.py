import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import os
import json
import hmac
import hashlib
import base64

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

CHAVE_ASSINATURA_SESSAO = b"ARO_RIO_DO_SUL_SESSAO_SEGURA_2026"

# =========================================================================================
# 🔐 GERENCIAMENTO DE SESSÃO PERSISTENTE (IMUNE A REINICIALIZAÇÃO DO SERVIDOR)
# =========================================================================================
def gerar_token_assinado(role: str, username: str) -> str:
    payload = json.dumps({"r": role, "u": username}, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload).decode("utf-8").rstrip("=")
    assinatura = hmac.new(CHAVE_ASSINATURA_SESSAO, payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{payload_b64}.{assinatura}"

def validar_token_assinado(token: str):
    try:
        if not token or "." not in token:
            return None
        payload_b64, assinatura = token.split(".", 1)
        assinatura_esperada = hmac.new(CHAVE_ASSINATURA_SESSAO, payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
        if not hmac.compare_digest(assinatura, assinatura_esperada):
            return None
        padding = "=" * (-len(payload_b64) % 4)
        dados = json.loads(base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8"))
        return {"user_role": dados["r"], "username": dados["u"]}
    except Exception:
        return None

def registrar_login_persistente(role: str, username: str):
    token = gerar_token_assinado(role, username)
    st.query_params["sessao"] = token
    st.session_state.update({
        "autenticado": True,
        "user_role": role,
        "username": username,
        "token_sessao": token
    })

def encerrar_login_persistente():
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
    st.session_state.update({
        "autenticado": False,
        "user_role": "visitante",
        "username": "",
        "token_sessao": ""
    })

token_url = st.query_params.get("sessao", "")
if not st.session_state["autenticado"] and token_url:
    info = validar_token_assinado(token_url)
    if info:
        st.session_state.update({
            "autenticado": True,
            "user_role": info["user_role"],
            "username": info["username"],
            "token_sessao": token_url
        })

if st.session_state.get("limpar_storage_navegador", False):
    components.html(
        """<script>
        try {
            window.localStorage.removeItem('aro_sessao_token');
            window.parent.localStorage.removeItem('aro_sessao_token');
        } catch(e) {}
        </script>""",
        height=0,
    )
    st.session_state["limpar_storage_navegador"] = False
elif st.session_state["autenticado"] and st.session_state.get("token_sessao"):
    tk = st.session_state["token_sessao"]
    if st.query_params.get("sessao") != tk:
        st.query_params["sessao"] = tk
    components.html(
        f"""<script>
        try {{ window.localStorage.setItem('aro_sessao_token', '{tk}'); }} catch(e) {{}}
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
            const saved = window.parent.localStorage.getItem('aro_sessao_token') || window.localStorage.getItem('aro_sessao_token');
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
# 🔑 TELA DE LOGIN (COM AUTOPREENCHIMENTO DE USUÁRIO E SENHA NO NAVEGADOR/CELULAR)
# =========================================================================================
if not st.session_state["autenticado"]:
    st.markdown("<br>", unsafe_allow_html=True)
    if os.path.exists(LOGO_PATH):
        _, col_img, _ = st.columns(3)
        col_img.image(LOGO_PATH, use_container_width=True)
    else:
        st.markdown("<h1 style='text-align: center; color: #1E3A8A;'>ARO - Rio do Sul</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center; color: #6B7280;'>ARO - Rio do Sul</h3>", unsafe_allow_html=True)

    components.html(
        """
        <script>
        function ativarAutopreenchimento() {
            try {
                const doc = window.parent.document;
                const inputs = doc.querySelectorAll('input');
                inputs.forEach(input => {
                    if (input.type === 'text') {
                        input.setAttribute('name', 'username');
                        input.setAttribute('id', 'aro_username');
                        input.setAttribute('autocomplete', 'username');
                    } else if (input.type === 'password') {
                        input.setAttribute('name', 'password');
                        input.setAttribute('id', 'aro_password');
                        input.setAttribute('autocomplete', 'current-password');
                    }
                });
            } catch(e) {}
        }
        setTimeout(ativarAutopreenchimento, 250);
        setTimeout(ativarAutopreenchimento, 800);
        </script>
        """,
        height=0,
    )

    with st.form("t_login", clear_on_submit=False):
        u_input = st.text_input("Usuário", placeholder="Digite seu usuário").strip()
        s_input = st.text_input("Senha", type="password", placeholder="Digite sua senha").strip()

        if st.form_submit_button("Entrar", use_container_width=True):
            u_f = u_input.lower()

            if u_input == "Junior Rebelo" and s_input == "05090411":
                registrar_login_persistente("master", "Junior Rebelo")
                st.rerun()
            elif u_f == "kleven" and s_input == "091196":
                registrar_login_persistente("diretoria", "Kleven")
                st.rerun()
            elif u_f in ["valter", "peterson", "mauro"] and s_input == {
                "valter": "021277",
                "peterson": "100693",
                "mauro": "120660"
            }[u_f]:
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
