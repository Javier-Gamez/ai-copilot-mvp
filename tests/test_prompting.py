from core.prompting import SYSTEM_PROMPT, build_messages, sanitize_input


def historial_falso(turnos):
    historial = []
    for i in range(turnos):
        historial.append({"role": "user", "content": f"Pregunta {i}"})
        historial.append({"role": "assistant", "content": f"Respuesta {i}"})
    return historial


def test_solo_se_envian_los_ultimos_5_turnos():
    mensajes = build_messages(historial_falso(20), "Nueva pregunta")

    # 1 system + 10 del historial (5 turnos) + 1 mensaje nuevo
    assert len(mensajes) == 12
    assert mensajes[0] == {"role": "system", "content": SYSTEM_PROMPT}
    assert mensajes[1]["content"] == "Pregunta 15"
    assert mensajes[-1] == {"role": "user", "content": "Nueva pregunta"}


def test_historial_corto_se_envia_completo():
    mensajes = build_messages(historial_falso(2), "Hola")

    assert len(mensajes) == 6


def test_sanitize_quita_caracteres_invisibles():
    assert sanitize_input("​Hola‍ mundo﻿ ") == "Hola mundo"


def test_sanitize_acepta_vacio_y_none():
    assert sanitize_input("") == ""
    assert sanitize_input(None) == ""
