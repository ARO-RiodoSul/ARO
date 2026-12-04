import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import os
import json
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

# =========================================================================================
# 💾 MEMÓRIA DO ÚLTIMO LOGIN (MANTÉM USUÁRIO E SENHA PREENCHIDOS NA TELA DE ENTRADA)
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

# Inicializa cada chave individualmente para nunca dar KeyError em sessões já abertas
defaults_sessao = {
    "autenticado": False,
    "user_role": "visitante",
    "username": "",
    "ultimo_usuario": "",
    "ultima_senha": "",
    "salvar_no_aparelho": False,
    "limpar_aparelho": False
}
for chave, valor_padrao in defaults_sessao.items():
    if chave not in st.session_state:
        st.session_state[chave] = valor_padrao

# Recupera o último usuário e senha da URL caso o app tenha reiniciado
lembrar_url = st.query_params.get("lembrar", "")
if lembrar_url and not st.session_state.get("ultimo_usuario"):
    u_salvo, s_salva = decodificar_credenciais(lembrar_url)
    if u_salvo:
        st.session_state["ultimo_usuario"] = u_salvo
        st.session_state["ultima_senha"] = s_salva

# Sincroniza a memória com o navegador/celular (localStorage)
if st.session_state.get("salvar_no_aparelho"):
    token_salvo = codificar_credenciais(
        st.session_state.get("ultimo_usuario", ""),
        st.session_state.get("ultima_senha", "")
    )
    st.query_params["lembrar"] = token_salvo
    components.html(
        f"""<script>
        try {{ window.localStorage.setItem('aro_ultimo_login', '{token_salvo}'); }} catch(e) {{}}
        try {{
            window.parent.localStorage.setItem('aro_ultimo_login', '{token_salvo}');
            const url = new URL(window.parent.location.href);
            url.searchParams.set('lembrar', '{token_salvo}');
            window.parent.history.replaceState({{}}, '', url);
        }} catch(e) {{}}
        </script>""",
        height=0,
    )
    st.session_state["salvar_no_aparelho"] = False

elif st.session_state.get("limpar_aparelho"):
    if "lembrar" in st.query_params:
        del st.query_params["lembrar"]
    components.html(
        """<script>
        try { window.localStorage.removeItem('aro_ultimo_login'); } catch(e) {}
        try {
            window.parent.localStorage.removeItem('aro_ultimo_login');
            const url = new URL(window.parent.location.href);
            url.searchParams.delete('lembrar');
            window.parent.history.replaceState({}, '', url);
        } catch(e) {}
        </script>""",
        height=0,
    )
    st.session_state["limpar_aparelho"] = False

elif not st.session_state.get("autenticado") and not lembrar_url:
    components.html(
        """<script>
        try {
            const saved = window.parent.localStorage.getItem('aro_ultimo_login') || window.localStorage.getItem('aro_ultimo_login');
            if (saved) {
                const url = new URL(window.parent.location.href);
                if (!url.searchParams.get('lembrar')) {
                    url.searchParams.set('lembrar', saved);
                    window.parent.location.replace(url.toString());
                }
            }
        } catch(e) {}
        </script>""",
        height=0,
    )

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
                    st.session_state["salvar_no_aparelho"] = True
                else:
                    st.session_state["ultimo_usuario"] = ""
                    st.session_state["ultima_senha"] = ""
                    st.session_state["limpar_aparelho"] = True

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

