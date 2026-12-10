def calcular_desconto(preco_original, preco_atual):
    """
    Calcula a porcentagem de desconto do produto"""

    if preco_original is None or preco_atual is None:
        return 0
    try:
        preco_original = float(preco_original)
        preco_atual = float(preco_atual)
    except (ValueError, TypeError):
        return 0

    if preco_original <= 0 or preco_atual <=0:
        return 0

    if preco_atual >= preco_original:
        return 0

    desconto = (
        (preco_original - preco_atual)
        /preco_original
    ) * 100
    return round(desconto, 2)

def filtrar_ofertas(produtos, desconto_minimo=15):
    ofertas = []

    for produto in produtos:
        if produto.get("marketplace") == "shopee":
            try:
                desconto = float(
                    produto.get("discount_percentage") or 0
                )
            except (ValueError, TypeError):
                desconto = 0
        else:
            preco_atual = produto.get("price")
            preco_original = produto.get("original_price")

            desconto = calcular_desconto(
                preco_original,
                preco_atual
            )

        if desconto >= desconto_minimo:
            oferta = produto.copy()
            oferta["discount_percentage"] = desconto
            ofertas.append(oferta)

    ofertas.sort(
        key=lambda produto: produto["discount_percentage"],
        reverse=True
    )

    return ofertas