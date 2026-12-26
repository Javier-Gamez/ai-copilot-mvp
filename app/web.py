import os
import sys

import streamlit as st

# Agrega la carpeta raíz del proyecto para encontrar 'core' y 'services'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.conversation import ConversationSession, HELP_TEXT  # noqa: E402

AVATARS = {"user": ":material/person:", "assistant": ":material/smart_toy:"}

SUGGESTIONS = [
    (":material/calendar_month:", "Organizar mi semana", "Ayúdame a organizar mi semana de estudio y pendientes."),
    (":material/school:", "Explicar un tema", "Explícame qué es una API REST con un ejemplo sencillo."),
    (":material/edit_note:", "Redactar un correo", "Redacta un correo breve para pedir una prórroga de entrega."),
    (":material/lightbulb:", "Técnicas de estudio", "Dame 5 técnicas de estudio para prepararme un examen."),
]

st.set_page_config(page_title="AI Copilot", page_icon=":material/smart_toy:", layout="centered")

if "chat_session" not in st.session_state:
    st.session_state.chat_session = ConversationSession()
st.session_state.setdefault("last_response", None)
st.session_state.setdefault("last_error", None)

session: ConversationSession = st.session_state.chat_session


def new_chat():
    session.reset()
    st.session_state.last_response = None
    st.session_state.last_error = None


def use_suggestion(text):
    st.session_state.pending_prompt = text


# Se lee antes de dibujar para ocultar la bienvenida en cuanto llega un mensaje
prompt = st.chat_input("Escribe un mensaje o /ayuda") or st.session_state.pop("pending_prompt", None)

# --- Encabezado ---
st.title("AI Copilot")
st.caption("Tu asistente para tareas, búsquedas rápidas y estudio")

# --- Bienvenida ---
if not session.history and not prompt and not st.session_state.last_error:
    st.markdown("#### ¿En qué te ayudo hoy?")
    columns = st.columns(2)
    for index, (icon, label, text) in enumerate(SUGGESTIONS):
        columns[index % 2].button(
            label, icon=icon, on_click=use_suggestion, args=(text,), width="stretch"
        )

# --- Historial ---
for msg in session.history:
    with st.chat_message(msg["role"], avatar=AVATARS[msg["role"]]):
        st.markdown(msg["content"])

# --- Mensaje nuevo ---
if prompt:
    with st.chat_message("user", avatar=AVATARS["user"]):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=AVATARS["assistant"]):
        placeholder = st.empty()
        placeholder.markdown("_Pensando..._")
        response = session.handle_input(prompt, on_text=lambda partial: placeholder.markdown(partial + " ▌"))

    if response["success"]:
        st.session_state.last_error = None
        if not response.get("local"):
            st.session_state.last_response = response
    else:
        # Se conserva el mensaje para poder reintentarlo
        st.session_state.last_error = {
            "prompt": prompt,
            "content": response["content"],
            "can_retry": not response.get("limit_reached"),
        }
    # Redibuja para que la barra lateral muestre los datos de este turno
    st.rerun()

# --- Error del último intento ---
error = st.session_state.last_error
if error:
    with st.chat_message("user", avatar=AVATARS["user"]):
        st.markdown(error["prompt"])
    st.error(error["content"], icon=":material/error:")
    if error["can_retry"]:
        st.button("Reintentar", icon=":material/refresh:", on_click=use_suggestion, args=(error["prompt"],))

# --- Barra lateral (al final, para reflejar el estado actual) ---
with st.sidebar:
    st.button("Nueva conversación", icon=":material/add_comment:", on_click=new_chat,
              type="primary", width="stretch")

    st.subheader("Notas y pendientes")
    if not session.items:
        st.caption("Guarda algo con /nota o /recordatorio.")
    for item in session.items:
        text_column, button_column = st.columns([5, 1], vertical_alignment="center")
        icon = ":material/sticky_note_2:" if item["kind"] == "Nota" else ":material/check_circle:"
        text_column.markdown(f"{icon} {item['text']}")
        button_column.button(
            "", icon=":material/delete:", key=f"delete_{item['id']}", help="Eliminar",
            on_click=session.remove_item, args=(item["id"],),
        )

    st.divider()
    st.progress(
        min(session.turn_count / session.max_turns, 1.0),
        text=f"Mensajes: {session.turn_count} de {session.max_turns}",
    )
    if session.limit_reached:
        st.warning("Límite de sesión alcanzado. Inicia una conversación nueva.")

    if session.history or session.items:
        st.download_button(
            "Descargar conversación", session.export_markdown(), "conversacion.md",
            "text/markdown", icon=":material/download:", width="stretch",
        )

    with st.expander("Comandos"):
        st.markdown(HELP_TEXT)

    last = st.session_state.last_response
    if last:
        with st.expander("Detalles técnicos"):
            st.caption(f"Modelo: {last.get('model')}")
            st.caption(f"Latencia: {last['latency']} s")
            st.caption(f"Tokens: {last['tokens_in']} de entrada, {last['tokens_out']} de salida")
