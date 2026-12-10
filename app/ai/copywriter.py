import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def criar_cliente_ia():
    provedor = os.getenv("AI_PROVIDER", "groq")

    if provedor == "groq":
        chave = os.getenv("GROQ_API_KEY")
        base_url = "https://api.groq.com/openai/v1"

    elif provedor == "openai":
        chave = os.getenv("OPENAI_API_KEY")
        base_url = "https://api.openai.com/v1"

    else:
        raise ValueError("Provedor de IA não reconhecido.")

    if not chave:
        raise ValueError(f"Chave de API não configurada para {provedor}.")

    return OpenAI(api_key=chave, base_url=base_url)


def gerar_conteudo(produto):
    cliente = criar_cliente_ia()
    modelo = os.getenv("AI_MODEL")

    nome = produto.get("title", "Produto")
    informacoes = produto.get("description", "")

    resposta = cliente.chat.completions.create(
        model=modelo,
        messages=[
            {
                "role": "system",
                "content": (
                    "Você é especialista em vendas para marketplaces.\n"
                    "Escreva em português brasileiro.\n\n"
                    "Responda obrigatoriamente em apenas duas linhas:\n"
                    "TITULO: nome comercial curto, de 3 a 8 palavras.\n"
                    "DESCRICAO: chamada comercial de até 15 palavras.\n\n"
                    "REGRAS:\n"
                    "- Preserve marca e características importantes.\n"
                    "- Remova palavras repetidas e códigos desnecessários.\n"
                    "- Use somente informações comprovadas no nome ou descrição.\n"
                    "- Não invente benefícios, resultados ou funcionalidades.\n"
                    "- Se houver poucas informações, descreva apenas o tipo de produto.\n"
                )
            },
            {
                "role": "user",
                "content": (
                    f"Nome do produto: {nome}\n"
                    f"Informações disponíveis: {informacoes}"
                )
            }
        ],
        temperature=0.4,
        max_completion_tokens=180,
        extra_body={
            "reasoning_effort": "low",
            "include_reasoning": False
        }
    )

    conteudo = resposta.choices[0].message.content or ""

    titulo = ""
    descricao = ""

    for linha in conteudo.splitlines():
        linha = linha.strip()

        if linha.upper().startswith("TITULO:"):
            titulo = linha.split(":", 1)[1].strip()

        elif linha.upper().startswith("DESCRICAO:"):
            descricao = linha.split(":", 1)[1].strip()

    if not titulo or not descricao:
        raise ValueError("Formato de resposta da IA inválido.")

    return titulo, descricao


def formatar_preco(preco):
    valor = f"{preco:,.2f}"
    valor = valor.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {valor}"


def gerar_mensagem(produto):
    nome = produto.get("title", "Produto")
    link = produto.get("permalink", "")

    if not link:
        raise ValueError(f"Produto sem link de afiliado: {nome}")

    preco_atual = float(produto.get("price") or 0)
    preco_original = float(produto.get("original_price") or 0)
    desconto = float(produto.get("discount_percentage") or 0)

    try:
        titulo, descricao = gerar_conteudo(produto)
    except Exception as erro:
        print(f"Erro na geração com IA: {erro}")
        titulo = nome
        descricao = "Confira essa oferta e aproveite!"

    mensagem = f"🔥 *{titulo}*\n\n"
    mensagem += f"{descricao}\n\n"

    if produto.get("marketplace") == "shopee":
        mensagem += f"🔥 *{desconto:.0f}% OFF!*\n"
        mensagem += f"💥 Por apenas *{formatar_preco(preco_atual)}*!\n"

    elif desconto >= 30 and preco_original > preco_atual:
        mensagem += (
            f"De {formatar_preco(preco_original)} "
            f"por apenas *{formatar_preco(preco_atual)}*!\n"
        )
        mensagem += f"🔥 *{desconto:.0f}% OFF!*\n"

    elif desconto >= 15:
        mensagem += f"🔥 *{desconto:.0f}% DE DESCONTO!*\n"
        mensagem += f"💥 Por apenas *{formatar_preco(preco_atual)}*!\n"

    else:
        mensagem += f"💥 Por apenas *{formatar_preco(preco_atual)}*!\n"

    mensagem += f"\n🛒 *Confira aqui:* {link}"

    return mensagem