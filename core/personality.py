def tratamento_preferido(configuracoes):
    return " ".join(configuracoes.get("tratamento", "").split())[:40] or "senhor"


def saudacao_por_hora(hora):
    if 5 <= hora < 12:
        return "Bom dia"
    if 12 <= hora < 18:
        return "Boa tarde"
    return "Boa noite"


def falha_ia(tratamento):
    return (
        f"Estou com dificuldade de comunicação com meu módulo de inteligência, {tratamento}. "
        "Verifique se o Ollama está em execução e tente novamente."
    )
