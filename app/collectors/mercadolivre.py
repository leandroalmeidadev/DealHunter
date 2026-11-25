import os
import requests

from dotenv import load_dotenv

def buscar_produtos(termo, limite = 10):
    """
    Pesquisar produtos no Mercado Livre.
    Args:
        termo: Nome ou palavra-chave do produto.
        limite: Quantidade maxima de resultados.
    Returns:
        Lista de produtos encontrados."""
    url = "https://api.mercadolibre.com/products/search"

    token = os.getenv("MERCADOLIVRE_ACCESS_TOKEN")

    if not token:
        print("Token do Mercado Livre não configurado")
        return []

    parametros = {
        "status": "active",
        "site_id": "MBL",
        "q": termo,
        "limit": limite
    }

    cabecalhos = {
        "Authorization": f"Bearer {token}"
    }

    try:
        resposta = requests.get(
            url,
            params = parametros,
            headers=cabecalhos,
            timeout = 20
        )

        resposta.raise_for_status()

        dados = resposta.json()

        print("Conexão realizada com sucesso")
        print("Dados recebidos")
        print(dados)
        return dados.get("results", [])

    except requests.exceptions.RequestException as erro:
        print(f"Erro na consulta: {erro}")

        if erro.response is not None:
            print(erro.response.text)
        return []
    
    #     produtos = []

    #     for item in dados.get("results", []):
    #         produto = {
    #             "id": item.get("id"),
    #             "nome": item.get("title"),
    #             "preco": item.get("price"),
    #             "preco_original": item.get("original_price"),
    #             "link": item.get("permalink"),
    #             "imagem": item.get("thumbnail")
    #         }

    #         produtos.append(produto)

    #     return produtos
    # except requests.exceptions.HTTPError as erro:
    #     print(f"Erro HTTP: {erro}")
    #     print(f"Resposta da API: {erro.response.text}")
    #     return []

    # except requests.exceptions.RequestException as erro:
    #     print(f"Erro ao consultar Mercado Livre: {erro}")
    #     return []

    # except ValueError:
    #     print(f"Erro ao interpretar a resposta da API")
    #     return []
