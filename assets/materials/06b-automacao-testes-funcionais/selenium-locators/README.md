# Prática: localizadores de elementos com Selenium e Faker

Material independente para explorar os localizadores da documentação do Selenium e a geração de dados sintéticos reproduzíveis com `Faker`.

## Arquivos

- `locators.html`: página de demonstração com formulário e elementos identificáveis por ID, name, classe, tag, CSS, XPath e texto de link.
- `exemplo_locators.py`: abre a página local, encontra elementos por esses localizadores, preenche e envia o formulário, e imprime resultados.
- `exemplo_faker.py`: preenche e valida o mesmo formulário usando `Faker("pt_BR")`, `seed_instance` e `unittest.TestCase`.
- `pyproject.toml` e `uv.lock`: dependências e ambiente reproduzível gerenciados por `uv`.

## Executar

Requer Python 3.11+ e Google Chrome instalado. No terminal, nesta pasta:

```bash
uv sync
uv run python exemplo_locators.py
```

Para executar o exemplo com `Faker` e `unittest`:

```bash
uv run python exemplo_faker.py
```

O Selenium Manager tenta resolver o driver do navegador automaticamente; na primeira execução pode precisar de acesso à internet. O navegador fica aberto até pressionar Enter no terminal. Para verificar sem abrir uma janela, adicione `--headless` (`uv run python exemplo_locators.py --headless` ou `uv run python exemplo_faker.py --headless`); em `exemplo_faker.py`, você também pode variar a semente com `--seed 123`.

## Roteiro de exploração

1. Execute `exemplo_locators.py` e observe no terminal os elementos encontrados e o resultado do formulário.
2. No script, troque um seletor e observe como a localização muda.
3. Experimente um ID inexistente e observe a exceção `NoSuchElementException`.
4. Compare `find_element` (um elemento) com `find_elements` (lista, possivelmente vazia).
5. Execute `exemplo_faker.py --headless` duas vezes com o mesmo `--seed` e depois altere `--seed` para comparar a repetibilidade dos dados gerados.

A página HTML é um fixture local para a prática; não envia dados a um servidor.
