from datetime import datetime, timedelta

from app.database.connection import SessionLocal
from app.database.models import Oferta, Publicacao


INTERVALO_REPUBLICACAO = timedelta(hours=5)


def cadastrar_ou_atualizar_oferta(produto):
    db = SessionLocal()

    try:
        id_produto = str(produto.get("id"))
        marketplace = produto.get("marketplace", "shopee")
        link = produto.get("permalink")

        if not link:
            return None

        oferta = db.query(Oferta).filter_by(
            id_produto=id_produto,
            marketplace=marketplace
        ).first()

        if oferta is None:
            oferta = Oferta(
                id_produto=id_produto,
                marketplace=marketplace
            )
            db.add(oferta)

        oferta.nome = produto.get("title")
        oferta.preco_atual = produto.get("price")
        oferta.preco_original = produto.get("original_price")
        oferta.desconto = produto.get("discount_percentage")
        oferta.link = link
        oferta.imagem = produto.get("image")
        oferta.ativa = True
        oferta.ultima_verificacao = datetime.now()

        db.commit()
        db.refresh(oferta)

        return oferta

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def sincronizar_coleta_completa(produtos):
    """
    Atualiza todas as ofertas da Shopee somente após
    uma coleta completa e bem-sucedida.
    """

    db = SessionLocal()

    try:
        agora = datetime.now()

        # Produtos antigos ausentes da coleta ficam inativos.
        db.query(Oferta).filter_by(
            marketplace="shopee"
        ).update(
            {"ativa": False},
            synchronize_session=False
        )

        for produto in produtos:
            id_produto = str(produto.get("id"))
            link = produto.get("permalink")

            if not link:
                continue

            if not id_produto or id_produto == "None":
                continue

            oferta = db.query(Oferta).filter_by(
                id_produto=id_produto,
                marketplace="shopee"
            ).first()

            if oferta is None:
                oferta = Oferta(
                    id_produto=id_produto,
                    marketplace="shopee"
                )
                db.add(oferta)

            oferta.nome = produto.get("title")
            oferta.preco_atual = produto.get("price")
            oferta.preco_original = produto.get("original_price")
            oferta.desconto = produto.get("discount_percentage")
            oferta.link = link
            oferta.imagem = produto.get("image")
            oferta.ativa = True
            oferta.ultima_verificacao = agora

        db.commit()

        print(
            f"Banco sincronizado: {len(produtos)} produtos "
            "da coleta completa."
        )

        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def pode_gerar_publicacao(oferta_id):
    db = SessionLocal()

    try:
        oferta = db.query(Oferta).filter_by(
            id=oferta_id
        ).first()

        if oferta is None or not oferta.ativa:
            return False

        pendente = db.query(Publicacao).filter_by(
            oferta_id=oferta_id,
            status="pendente"
        ).first()

        if pendente:
            return False

        ultima = (
            db.query(Publicacao)
            .filter_by(
                oferta_id=oferta_id,
                status="publicada"
            )
            .order_by(Publicacao.data_publicacao.desc())
            .first()
        )

        if ultima is None:
            return True

        if ultima.data_publicacao is None:
            return False

        # Publicações antigas sem preço registrado não
        # podem ser republicadas automaticamente.
        if ultima.preco_publicado is None:
            return False

        if oferta.preco_atual is None:
            return False

        if oferta.preco_atual > ultima.preco_publicado:
            return False

        return (
            datetime.now() - ultima.data_publicacao
            >= INTERVALO_REPUBLICACAO
        )

    finally:
        db.close()


def obter_mensagem_reutilizavel(oferta_id):
    """
    Retorna a mensagem anterior se a oferta estiver
    elegível para republicação. Não chama a IA.
    """

    if not pode_gerar_publicacao(oferta_id):
        return None

    db = SessionLocal()

    try:
        ultima = (
            db.query(Publicacao)
            .filter_by(
                oferta_id=oferta_id,
                status="publicada"
            )
            .order_by(Publicacao.data_publicacao.desc())
            .first()
        )

        return ultima.mensagem if ultima else None

    finally:
        db.close()


def registrar_publicacao(oferta_id, mensagem=None):
    db = SessionLocal()

    try:
        oferta = db.query(Oferta).filter_by(
            id=oferta_id
        ).first()

        if oferta is None or not oferta.ativa:
            return None

        pendente = db.query(Publicacao).filter_by(
            oferta_id=oferta_id,
            status="pendente"
        ).first()

        # Não reenviar automaticamente uma tentativa pendente.
        if pendente:
            return None

        ultima = (
            db.query(Publicacao)
            .filter_by(
                oferta_id=oferta_id,
                status="publicada"
            )
            .order_by(Publicacao.data_publicacao.desc())
            .first()
        )

        if ultima:
            if ultima.data_publicacao is None:
                return None

            if ultima.preco_publicado is None:
                return None

            if oferta.preco_atual is None:
                return None

            if oferta.preco_atual > ultima.preco_publicado:
                return None

            if (
                datetime.now() - ultima.data_publicacao
                < INTERVALO_REPUBLICACAO
            ):
                return None

            # Reutiliza a descrição anterior.
            mensagem = ultima.mensagem

        if not mensagem:
            return None

        publicacao = Publicacao(
            oferta_id=oferta_id,
            mensagem=mensagem,
            status="pendente",
            preco_publicado=oferta.preco_atual
        )

        db.add(publicacao)
        db.commit()
        db.refresh(publicacao)

        return publicacao

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def marcar_publicacao(publicacao_id):
    db = SessionLocal()

    try:
        publicacao = db.query(Publicacao).filter_by(
            id=publicacao_id,
            status="pendente"
        ).first()

        if publicacao is None:
            print("Publicação pendente não encontrada.")
            return False

        oferta = publicacao.oferta
        agora = datetime.now()

        publicacao.status = "publicada"
        publicacao.data_publicacao = agora

        oferta.ultima_publicacao = agora
        oferta.quantidade_publicacoes = (
            (oferta.quantidade_publicacoes or 0) + 1
        )

        db.commit()

        print("Publicação registrada no banco de dados.")
        return True

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

INTERVALO_ENVIO = timedelta(minutes=10)

def pode_enviar_agora():
    db = SessionLocal()
    try:
        ultima_tentativa = db.query(Publicacao.data_tentativa).filter(
            Publicacao.data_tentativa.isnot(None)
        ).order_by(Publicacao.data_tentativa.desc()).first()

        ultima_publicacao = db.query(Publicacao.data_publicacao).filter(
            Publicacao.data_publicacao.isnot(None)
        ).order_by(Publicacao.data_publicacao.desc()).first()

        horarios = [
            resultado[0]
            for resultado in [ultima_tentativa, ultima_publicacao]
            if resultado is not None and resultado[0] is not None
        ]

        if not horarios:
            return True

        ultimo_envio = max(horarios)
        return datetime.now() - ultimo_envio >= INTERVALO_ENVIO
    finally:
        db.close()


def marcar_tentativa_publicacao(publicacao_id):
    db = SessionLocal()
    try:
        publicacao = db.query(Publicacao).filter_by(
            id=publicacao_id,
            status="pendente"
        ).first()

        if publicacao is None:
            return False

        publicacao.data_tentativa = datetime.now()
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()