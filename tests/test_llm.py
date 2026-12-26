from types import SimpleNamespace

from services.llm import LLMService


def fragmento(texto, usage=None):
    return SimpleNamespace(
        model="modelo-de-prueba",
        x_groq=SimpleNamespace(usage=usage) if usage else None,
        choices=[SimpleNamespace(delta=SimpleNamespace(content=texto))],
    )


def servicio(monkeypatch, fragmentos):
    monkeypatch.setenv("GROQ_API_KEY", "clave-falsa")
    llm = LLMService()
    monkeypatch.setattr(llm, "_make_api_call", lambda messages: iter(fragmentos))
    return llm


def test_junta_los_fragmentos_y_avisa_cada_avance(monkeypatch):
    usage = SimpleNamespace(prompt_tokens=7, completion_tokens=3)
    llm = servicio(monkeypatch, [fragmento("Ho"), fragmento("la"), fragmento(None, usage)])
    avances = []

    response = llm.generate_response([], on_text=avances.append)

    assert response["content"] == "Hola"
    assert avances == ["Ho", "Hola"]
    assert response["tokens_in"] == 7


def test_respuesta_vacia_cuenta_como_error(monkeypatch):
    llm = servicio(monkeypatch, [fragmento(None)])

    assert llm.generate_response([])["success"] is False
