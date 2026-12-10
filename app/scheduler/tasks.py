import json

from app.collectors.shopee import buscar_produtos_shopee
from app.ai.copywriter import gerar_mensagem
from app.publishers.whatsapp import publicar_mensagem, listar_publicacoes
from app.database.connection import criar_tabelas, SessionLocal
from app.database.models import Oferta, Publicacao
from app.database.operations import (
    sincronizar_coleta_completa,
    pode_gerar_publicacao,
    pode_enviar_agora,
    obter_mensagem_reutilizavel
)

DESCONTO_MINIMO = 15


def executar_coleta():
    print("\n========== COLETA SHOPEE ==========\n")

    produtos = buscar_produtos_shopee(
        max_paginas=1,
        limite=20
    )

    try:
        with open("data/coleta_shopee.json", "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)

        coleta_completa = (
            dados.get("coleta_completa") is True
            and dados.get("coleta_em_andamento") is False
            and not dados.get("categorias_com_erro")
        )

    except Exception as erro:
        print(f"Não foi possível verificar a coleta: {erro}")
        return False

    if not coleta_completa:
        print("Coleta incompleta. Banco não será sincronizado.")
        print("As ofertas existentes serão preservadas.")
        return False

    sincronizar_coleta_completa(produtos)
    print("Coleta completa sincronizada com o banco.")
    return True


def obter_proxima_oferta():
    db = SessionLocal()

    try:
        ofertas = (
            db.query(Oferta)
            .filter(
                Oferta.ativa.is_(True),
                Oferta.desconto >= DESCONTO_MINIMO
            )
            .order_by(Oferta.data_criacao.asc())
            .all()
        )

        candidatas_novas = []
        candidatas_republicacao = []

        for oferta in ofertas:

            pendente = db.query(Publicacao).filter_by(
                oferta_id=oferta.id,
                status="pendente"
            ).first()

            if pendente:
                continue

            ultima = (
                db.query(Publicacao)
                .filter_by(oferta_id=oferta.id, status="publicada")
                .order_by(Publicacao.data_publicacao.desc())
                .first()
            )

            produto = {
                "id": oferta.id_produto,
                "marketplace": oferta.marketplace,
                "title": oferta.nome,
                "price": oferta.preco_atual,
                "original_price": oferta.preco_original,
                "discount_percentage": oferta.desconto,
                "permalink": oferta.link
            }

            if ultima is None:
                candidatas_novas.append((oferta.id, produto))
            else:
                candidatas_republicacao.append((oferta.id, produto))

    finally:
        db.close()

    # Prioridade absoluta para ofertas nunca publicadas.
    for oferta_id, produto in candidatas_novas:
        if pode_gerar_publicacao(oferta_id):
            return oferta_id, produto, "nova"

    # Republicações somente quando estiverem elegíveis.
    for oferta_id, produto in candidatas_republicacao:
        if pode_gerar_publicacao(oferta_id):
            return oferta_id, produto, "republicacao"

    return None


def publicar_proxima_oferta(simulacao=True):

    print("\n========== PUBLICAÇÃO ==========\n")

    if not pode_enviar_agora():
        print("Intervalo de 10 minutos ainda não concluído.")
        print("Nenhuma mensagem será enviada.")
        return False

    candidata = obter_proxima_oferta()

    if candidata is None:
        print("Nenhuma oferta elegível para publicação.")
        return False

    oferta_id, produto, tipo = candidata

    print(f"Tipo: {tipo}")
    print(f"Produto: {produto['title']}")

    if simulacao:
        print("SIMULAÇÃO: nenhuma mensagem será enviada.")
        return True

    if tipo == "republicacao":
        mensagem = obter_mensagem_reutilizavel(oferta_id)
    else:
        mensagem = gerar_mensagem(produto)

    if not mensagem:
        print("Não foi possível obter a mensagem.")
        return False

    return publicar_mensagem(produto, mensagem)


def executar_ciclo(simulacao=True, coletar=True):

    print("\n========== DEALHUNTER ==========\n")

    criar_tabelas()

    if coletar:
        executar_coleta()

    publicar_proxima_oferta(simulacao=simulacao)

    listar_publicacoes()

    print("\nCiclo concluído.")