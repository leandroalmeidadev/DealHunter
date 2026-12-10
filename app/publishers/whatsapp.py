import os
import requests
import base64
from dotenv import load_dotenv

from app.database.connection import SessionLocal
from app.database.models import Oferta, Publicacao
from app.database.operations import (
    registrar_publicacao,
    marcar_publicacao,
    pode_enviar_agora,
    marcar_tentativa_publicacao
)

load_dotenv()

EVOLUTION_API_URL = os.getenv("EVOLUTION_API_URL")
EVOLUTION_API_KEY = os.getenv("EVOLUTION_API_KEY")
EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE")
EVOLUTION_GROUP_ID = os.getenv("EVOLUTION_GROUP_ID")


def enviar_mensagem_whatsapp(mensagem, imagem):
    if not all([
        EVOLUTION_API_URL,
        EVOLUTION_API_KEY,
        EVOLUTION_INSTANCE,
        EVOLUTION_GROUP_ID
    ]):
        print("Configuração da Evolution API incompleta.")
        return False

    if not imagem:
        print("Oferta sem imagem. Envio cancelado.")
        return False

    try:
        print("Baixando imagem do produto...")

        resposta_imagem = requests.get(
            imagem,
            headers={
                "User-Agent": "Mozilla/5.0"
            },
            timeout=30
        )

        resposta_imagem.raise_for_status()

        mimetype = resposta_imagem.headers.get(
            "Content-Type", ""
        ).split(";")[0].strip()

        if not mimetype.startswith("image/"):
            print(f"Conteúdo recebido não é imagem: {mimetype}")
            return False

        if len(resposta_imagem.content) > 8 * 1024 * 1024:
            print("Imagem excede o limite de 8 MB.")
            return False

        imagem_base64 = base64.b64encode(
            resposta_imagem.content
        ).decode("ascii")

        print(
            f"Imagem baixada: {len(resposta_imagem.content)} bytes."
        )

        url = (
            f"{EVOLUTION_API_URL}/message/sendMedia/"
            f"{EVOLUTION_INSTANCE}"
        )

        headers = {
            "apikey": EVOLUTION_API_KEY,
            "Content-Type": "application/json"
        }

        dados = {
            "number": EVOLUTION_GROUP_ID,
            "mediatype": "image",
            "mimetype": mimetype,
            "caption": mensagem,
            "media": imagem_base64,
            "fileName": "produto.jpg"
        }

        resposta = requests.post(
            url,
            json=dados,
            headers=headers,
            timeout=90
        )

        resposta.raise_for_status()

        print("Imagem e legenda enviadas à Evolution API.")
        return True

    except requests.exceptions.Timeout:
        print("Tempo esgotado. O envio pode ter sido processado.")
        print("Verifique o grupo antes de tentar novamente.")
        return False

    except requests.exceptions.RequestException as erro:
        print(f"Erro na comunicação: {erro}")

        if erro.response is not None:
            print(f"Resposta da API: {erro.response.text[:500]}")

        return False

    except Exception as erro:
        print(f"Erro ao preparar imagem: {erro}")
        return False


def publicar_mensagem(produto, mensagem):
    if not pode_enviar_agora():
        print("Intervalo de 10 minutos ainda não concluído.")
        print("Envio adiado.")
        return False

    db = SessionLocal()
    try:
        oferta = db.query(Oferta).filter_by(
            id_produto=str(produto.get("id")),
            marketplace=produto.get("marketplace", "shopee")
        ).first()

        if oferta is None:
            raise ValueError("Oferta não encontrada no banco.")

        oferta_id = oferta.id
        imagem = oferta.imagem

    finally:
        db.close()

    publicacao = registrar_publicacao(oferta_id, mensagem)

    if publicacao is None:
        print("Oferta ainda não está elegível para publicação.")
        return False

    if not pode_enviar_agora():
        print("Intervalo de envio não disponível.")
        return False

    if not marcar_tentativa_publicacao(publicacao.id):
        print("Não foi possível registrar a tentativa.")
        return False

    print("\nTentativa de envio registrada.")

    if not enviar_mensagem_whatsapp(publicacao.mensagem, imagem):
        print("Envio não confirmado. Publicação mantida como pendente.")
        print("Ela não será reenviada automaticamente.")
        return False

    return marcar_publicacao(publicacao.id)


def marcar_como_publicada(id_produto):
    db = SessionLocal()

    try:
        oferta = db.query(Oferta).filter_by(
            id_produto=str(id_produto),
            marketplace="shopee"
        ).first()

        if oferta is None:
            print("\nProduto não encontrado.")
            return False

        publicacao = (
            db.query(Publicacao)
            .filter_by(
                oferta_id=oferta.id,
                status="pendente"
            )
            .order_by(Publicacao.id.asc())
            .first()
        )

        if publicacao is None:
            print("\nNenhuma publicação pendente encontrada.")
            return False

        publicacao_id = publicacao.id

    finally:
        db.close()

    return marcar_publicacao(publicacao_id)


def solicitar_marcacao_publicacao():
    id_produto = input(
        "\nDigite o ID do produto publicado (ou Enter para pular): "
    ).strip()

    if not id_produto:
        print("\nNenhuma alteração realizada.")
        return

    marcar_como_publicada(id_produto)


def listar_publicacoes():
    db = SessionLocal()

    try:
        publicacoes = (
            db.query(Publicacao)
            .filter_by(status="pendente")
            .order_by(Publicacao.data_criacao.asc())
            .all()
        )

        print("\n========== FILA DE PUBLICAÇÕES ==========\n")

        if not publicacoes:
            print("Nenhuma oferta pendente.")
            return

        for i, publicacao in enumerate(publicacoes, start=1):
            oferta = publicacao.oferta

            print(f"\nOFERTA {i}")
            print(f"ID da publicação: {publicacao.id}")
            print(f"ID do produto: {oferta.id_produto}")
            print(f"Marketplace: {oferta.marketplace}")
            print(f"Produto: {oferta.nome}")
            print(f"Desconto: {oferta.desconto}%")
            print(f"Preço registrado: {publicacao.preco_publicado}")
            print(f"Link: {oferta.link}")
            print(f"Imagem cadastrada: {'Sim' if oferta.imagem else 'Não'}")
            print(f"Adicionada em: {publicacao.data_criacao}")
            print(publicacao.mensagem)
            print("-" * 50)

    finally:
        db.close()