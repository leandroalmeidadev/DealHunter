import os
import json
import time
import hashlib
import requests

from datetime import datetime
from app.collectors.shopee_categories import CATEGORIAS_BELEZA
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"


def gerar_assinatura(payload_json, timestamp):
    app_id = os.getenv("SHOPEE_APP_ID")
    secret = os.getenv("SHOPEE_SECRET")

    if not app_id or not secret:
        raise ValueError("Credenciais da Shopee não configuradas.")

    fator = f"{app_id}{timestamp}{payload_json}{secret}"

    return hashlib.sha256(
        fator.encode("utf-8")
    ).hexdigest()


def consultar_api_shopee(query, variables=None):
    app_id = os.getenv("SHOPEE_APP_ID")

    payload = {"query": query}

    if variables is not None:
        payload["variables"] = variables

    payload_json = json.dumps(
        payload,
        ensure_ascii=False,
        separators=(",", ":")
    )

    for tentativa in range(3):
        timestamp = int(time.time())

        assinatura = gerar_assinatura(
            payload_json,
            timestamp
        )

        headers = {
            "Authorization": (
                f"SHA256 Credential={app_id}, "
                f"Timestamp={timestamp}, "
                f"Signature={assinatura}"
            ),
            "Content-Type": "application/json"
        }

        resposta = requests.post(
            ENDPOINT,
            headers=headers,
            data=payload_json.encode("utf-8"),
            timeout=30
        )

        resposta.raise_for_status()

        dados = resposta.json()

        if dados.get("errors"):
            raise Exception(
                f"Erro na API Shopee: {dados['errors']}"
            )

        return dados.get("data", {})


def buscar_produtos_shopee_categoria(
    categoria_id,
    limite=20,
    max_paginas=3
):
    produtos = []

    for pagina in range(1, max_paginas + 1):

        query = f"""
        {{
            productOfferV2(
                productCatId: {categoria_id},
                sortType: 2,
                page: {pagina},
                limit: {limite}
            ) {{
                nodes {{
                    itemId
                    productName
                    priceMin
                    priceMax
                    priceDiscountRate
                    imageUrl
                    productLink
                    offerLink
                    commissionRate
                    sales
                }}
                pageInfo {{
                    page
                    limit
                    hasNextPage
                }}
            }}
        }}
        """

        dados = consultar_api_shopee(query)

        resultado = dados.get("productOfferV2", {})
        produtos_api = resultado.get("nodes", [])

        for item in produtos_api:
            offer_link = item.get("offerLink")

            if not offer_link:
                continue

            produto = {
                "id": str(item.get("itemId")),
                "marketplace": "shopee",
                "title": item.get("productName"),
                "price": float(item.get("priceMin") or 0),
                "original_price": None,
                "discount_percentage": float(
                    item.get("priceDiscountRate") or 0
                ),
                "permalink": offer_link,
                "image": item.get("imageUrl"),
                "description": "",
                "commission_rate": item.get("commissionRate"),
                "sales": item.get("sales")
            }

            produtos.append(produto)

        page_info = resultado.get("pageInfo", {})

        if not page_info.get("hasNextPage", False):
            break

    return produtos


def buscar_produtos_shopee(max_paginas=3, limite=20, categorias=None):
    arquivo_progresso = "data/coleta_shopee.json"

    os.makedirs("data", exist_ok=True)

    if categorias is None:
        categorias = CATEGORIAS_BELEZA

    categorias = list(categorias)
    categorias_necessarias = set(categorias)

    if os.path.exists(arquivo_progresso):
        with open(arquivo_progresso, "r", encoding="utf-8") as arquivo:
            progresso = json.load(arquivo)
    else:
        progresso = {}

    produtos_anteriores = progresso.get("produtos", [])

    produtos_unicos = {
        produto["id"]: produto
        for produto in produtos_anteriores
    }

    categorias_concluidas = set(
        progresso.get("categorias_concluidas", [])
    )

    produtos_ultima_coleta = progresso.get(
        "produtos_ultima_coleta",
        []
    )

    # Se o ciclo anterior terminou, preserva seu resultado
    # e inicia um novo ciclo.
    if categorias_necessarias.issubset(categorias_concluidas):

        if not produtos_ultima_coleta:
            produtos_ultima_coleta = list(produtos_unicos.values())

        print("\nCiclo anterior concluído!")
        print("Preservando o resultado anterior.")
        print("Iniciando uma nova coleta...\n")

        produtos_unicos = {}
        categorias_concluidas = set()

    inicio_coleta = datetime.now().isoformat()

    progresso.update({
        "produtos": list(produtos_unicos.values()),
        "categorias_concluidas": list(categorias_concluidas),
        "produtos_ultima_coleta": produtos_ultima_coleta,
        "coleta_completa": False,
        "coleta_em_andamento": True,
        "inicio_coleta": inicio_coleta,
        "categorias_com_erro": []
    })

    def salvar_progresso():
        progresso["produtos"] = list(produtos_unicos.values())
        progresso["categorias_concluidas"] = list(
            categorias_concluidas
        )

        with open(
            arquivo_progresso,
            "w",
            encoding="utf-8"
        ) as arquivo:
            json.dump(
                progresso,
                arquivo,
                ensure_ascii=False,
                indent=4
            )

    salvar_progresso()

    categorias_com_erro = []

    for categoria_id in categorias:

        if categoria_id in categorias_concluidas:
            print(
                f"\nCategoria {categoria_id} já concluída. Pulando..."
            )
            continue

        print(f"\nConsultando categoria {categoria_id}...")

        produtos = []
        sucesso = False

        for tentativa in range(3):
            try:
                produtos = buscar_produtos_shopee_categoria(
                    categoria_id,
                    limite=limite,
                    max_paginas=max_paginas
                )

                sucesso = True
                break

            except Exception as erro:
                if tentativa < 2:
                    espera = 5 * (tentativa + 1)

                    print(
                        f"Erro na categoria {categoria_id}. "
                        f"Nova tentativa em {espera} segundos..."
                    )

                    time.sleep(espera)

                else:
                    print(
                        f"Categoria {categoria_id} não concluída: {erro}"
                    )

        if sucesso:
            for produto in produtos:
                produtos_unicos[produto["id"]] = produto

            categorias_concluidas.add(categoria_id)

        else:
            categorias_com_erro.append(categoria_id)

        progresso["categorias_com_erro"] = categorias_com_erro

        salvar_progresso()

        print(f"Produtos acumulados: {len(produtos_unicos)}")

        time.sleep(10)

    coleta_completa = (
        categorias_necessarias.issubset(categorias_concluidas)
        and not categorias_com_erro
    )

    if coleta_completa:
        produtos_ultima_coleta = list(produtos_unicos.values())

        progresso["produtos_ultima_coleta"] = produtos_ultima_coleta
        progresso["coleta_completa"] = True
        progresso["coleta_em_andamento"] = False
        progresso["fim_coleta"] = datetime.now().isoformat()

        print("\nCOLETA COMPLETA COM SUCESSO!")

    else:
        progresso["coleta_completa"] = False
        progresso["coleta_em_andamento"] = True

        print("\nCOLETA INCOMPLETA.")
        print("Nenhum produto será considerado indisponível.")

    progresso["categorias_com_erro"] = categorias_com_erro

    salvar_progresso()

    print("\n===== RESULTADO DA COLETA =====")
    print(f"Produtos únicos: {len(produtos_unicos)}")
    print(f"Categorias concluídas: {len(categorias_concluidas)}")
    print(f"Categorias com erro: {categorias_com_erro}")
    print(f"Coleta completa: {coleta_completa}")

    return list(produtos_unicos.values())