import streamlit as st
import os

st.set_page_config(
    page_title="Sorteios - ARO Rio do Sul",
    page_icon="🎲",
    layout="wide"
)

# =========================================================================================
# 🔒 VERIFICAÇÃO DE ACESSO (INTEGRADA COM O APP.PY)
# =========================================================================================
if not st.session_state.get("autenticado", False):
    st.warning("⚠️ Você precisa fazer login na página principal antes de acessar os Sorteios.")
    st.stop()

role = st.session_state.get("user_role", "visitante")
username = st.session_state.get("username", "Visitante")

# =========================================================================================
# 🎲 CABEÇALHO DA PÁGINA DE SORTEIOS
# =========================================================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO_PATH = os.path.join(BASE_DIR, "logo.png")

col_logo, col_titulo = st.columns([1, 5])
with col_logo:
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, width=80)

with col_titulo:
    st.markdown("<h1 style='margin: 0; color: #1E3A8A;'>🎲 Sorteios Oficiais - ARO</h1>", unsafe_allow_html=True)
    st.caption(f"Usuário conectado: **{username}** | Nível: **{role.upper()}**")

st.markdown("---")

# =========================================================================================
# 🛠️ ÁREA DE SORTEIO (VAMOS CONSTRUIR AQUI NO PRÓXIMO PASSO)
# =========================================================================================
st.info("🚧 Estrutura da página de Sorteios criada com sucesso! Vamos configurar as regras do sorteio agora.")
