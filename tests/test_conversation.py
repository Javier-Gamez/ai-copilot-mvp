from core.conversation import ConversationSession


class FakeLLM:
    """Cliente falso: no usa red ni gasta tokens."""

    def __init__(self, success=True):
        self.success = success
        self.last_messages = None

    def generate_response(self, messages):
        self.last_messages = messages
        return {
            "success": self.success,
            "content": "respuesta de prueba",
            "latency": 0.1,
            "tokens_in": 10,
            "tokens_out": 5,
        }


def usar_cliente(monkeypatch, fake):
    monkeypatch.setattr("core.conversation.get_llm_client", lambda: fake)


def test_exito_actualiza_historial_y_turnos(monkeypatch):
    usar_cliente(monkeypatch, FakeLLM())
    session = ConversationSession()

    response = session.handle_input("Hola")

    assert response["success"] is True
    assert session.turn_count == 1
    assert session.history == [
        {"role": "user", "content": "Hola"},
        {"role": "assistant", "content": "respuesta de prueba"},
    ]


def test_error_del_modelo_no_guarda_historial(monkeypatch):
    usar_cliente(monkeypatch, FakeLLM(success=False))
    session = ConversationSession()

    session.handle_input("Hola")

    assert session.turn_count == 0
    assert session.history == []


def test_lo_guardado_llega_al_modelo(monkeypatch):
    fake = FakeLLM()
    usar_cliente(monkeypatch, fake)
    session = ConversationSession()

    session.handle_input("/nota Comprar leche")
    session.handle_input("¿Qué tengo anotado?")

    assert "Comprar leche" in fake.last_messages[0]["content"]


def test_comando_parecido_no_se_confunde(monkeypatch):
    usar_cliente(monkeypatch, FakeLLM())
    session = ConversationSession()

    session.handle_input("/notas de la clase")

    assert session.items == []


def test_comando_sin_texto_no_guarda_nada():
    session = ConversationSession()

    session.handle_input("/nota   ")

    assert session.items == []


def test_borrar_y_reiniciar_conserva_lo_demas():
    session = ConversationSession()
    session.handle_input("/nota uno")
    session.handle_input("/recordatorio dos")

    session.remove_item(session.items[0]["id"])
    session.reset()

    assert [i["text"] for i in session.items] == ["dos"]
    assert session.history == []


def test_reset_limpia_la_sesion(monkeypatch):
    usar_cliente(monkeypatch, FakeLLM())
    session = ConversationSession()
    session.handle_input("Hola")

    session.reset()

    assert session.history == []
    assert session.turn_count == 0


def test_sin_clave_de_api_devuelve_error_claro(monkeypatch):
    def sin_clave():
        raise ValueError("GROQ_API_KEY no encontrada en variables de entorno.")

    monkeypatch.setattr("core.conversation.get_llm_client", sin_clave)
    session = ConversationSession()

    response = session.handle_input("Hola")

    assert response["success"] is False
    assert "GROQ_API_KEY" in response["content"]
    assert session.turn_count == 0


def test_limite_devuelve_respuesta_completa():
    session = ConversationSession(max_turns=0)

    response = session.handle_input("Hola")

    assert response["success"] is False
    assert response["limit_reached"] is True
