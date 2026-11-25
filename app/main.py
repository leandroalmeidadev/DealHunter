from app.collectors.mercadolivre import buscar_produtos

produtos = buscar_produtos("notebook", 5)

for produto in produtos:
    print("-"* 50)

    print(f"Produto: {produto['nome']}")
    print(f"Preço: R$ {produto['preco']}")
    print(f"Preço original: R$ {produto['preco_original']}")
    print(f"Link: {produto['link']}")