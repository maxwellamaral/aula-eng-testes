"""Demonstra estratégias de localização de elementos com Selenium WebDriver."""

# argparse permite receber opções digitadas ao iniciar o programa pelo terminal.
import argparse

# Path ajuda a construir caminhos de arquivos locais de forma independente do sistema.
from pathlib import Path

# webdriver controla o navegador; By reúne os tipos de localizadores disponíveis.
from selenium import webdriver
from selenium.webdriver.common.by import By

# WebDriverWait permite esperar por uma condição sem usar pausas fixas (time.sleep).
from selenium.webdriver.support.ui import WebDriverWait

# Encontra locators.html na mesma pasta deste script e converte o caminho em absoluto.
HTML = Path(__file__).with_name("locators.html").resolve()


def main():
    """Abre a página de exemplo, localiza elementos e interage com o formulário."""

    # Define a interface de linha de comando e documenta a opção --headless.
    parser = argparse.ArgumentParser(description="Demonstra localizadores do Selenium")

    # store_true faz args.headless ser True se a opção for informada; caso contrário, False.
    parser.add_argument(
        "--headless", action="store_true", help="executa sem abrir janela"
    )

    # Lê as opções enviadas pelo usuário, por exemplo: --headless.
    args = parser.parse_args()

    # ChromeOptions reúne configurações que serão passadas ao navegador Chrome.
    options = webdriver.ChromeOptions()

    # No modo headless o navegador funciona sem exibir uma janela gráfica.
    if args.headless:
        options.add_argument("--headless=new")

    # Inicia uma sessão WebDriver; Selenium Manager ajuda a obter o driver compatível.
    # -->> Aqui começa o mais importante
    driver = webdriver.Chrome(options=options)

    try:
        # Abre o arquivo HTML local no navegador usando seu endereço file://.
        # Aqui estou abrindo um arquivo local, mas em muitos casos você usará
        # `http://localhost:porta` ou `https://endereço-da-web-aqui`
        driver.get(HTML.as_uri())

        # Cria espera explícita de até 5 segundos para condições que ainda não ocorreram.
        wait = WebDriverWait(driver, 5)

        # By.ID localiza o elemento cujo atributo id é exatamente "fname".
        first_name = driver.find_element(By.ID, "fname")

        # Limpa o valor inicial que já está preenchido no campo.
        first_name.clear()

        # Digita um novo nome no campo localizado.
        first_name.send_keys("Ada")

        # By.NAME localiza um elemento pelo atributo name; aqui limpamos o sobrenome.
        driver.find_element(By.NAME, "lname").clear()

        # Digita o sobrenome no campo identificado por name="lname".
        driver.find_element(By.NAME, "lname").send_keys("Lovelace")

        # By.CSS_SELECTOR aceita a mesma sintaxe de seletores CSS usada em páginas web.
        # Este seletor busca o radio input com name="gender" e value="f"; click o marca.

        # CSS não é só para procurar ou aplicar estilos. A sigla significa Cascading Style Sheets — folhas de estilo em cascata —, mas os seletores CSS também formam uma linguagem para identificar elementos de uma página pelo tipo, classe, ID e atributos.

        # O Selenium aproveita essa linguagem para localizar elementos no HTML. Por exemplo:

        # input[name='gender'][value='f']

        # Esse seletor identifica um <input> com name="gender" e value="f". Ele não altera nenhum estilo; apenas encontra o elemento correspondente.

        driver.find_element(By.CSS_SELECTOR, "input[name='gender'][value='f']").click()

        # By.XPATH permite navegar na estrutura HTML; normalize-space ignora espaços extras.
        # O XPath parte do label com o texto indicado e segue ao input irmão seguinte.

        # Esse XPath procura o campo <input> que aparece logo depois do rótulo “Newsletter:”.

        # xpath
        # //label[normalize-space()='Newsletter:']/following-sibling::input

        # - // — procura em qualquer ponto da página, sem exigir um caminho específico desde a raiz.
        # - label — restringe a busca a elementos <label>.
        # - [ ... ] — aplica uma condição ao elemento.
        # - normalize-space() — remove espaços no início e no fim do texto e reduz sequências de espaços internos.
        # - ='Newsletter:' — exige que o texto normalizado do rótulo seja exatamente Newsletter:.
        # - / — continua a busca a partir do label encontrado.
        # - following-sibling:: — seleciona elementos irmãos que aparecem depois dele no HTML.
        # - input — entre esses irmãos seguintes, seleciona os elementos <input>.

        # No HTML do exercício, o <input type="checkbox"> é irmão do <label> e vem logo depois dele. Portanto, o XPath seleciona a caixa de seleção da newsletter.

        driver.find_element(
            By.XPATH,
            "//label[normalize-space()='Newsletter:']/following-sibling::input",
        ).click()

        # By.CLASS_NAME busca pela classe; find_elements retorna todos os resultados numa lista.
        information_fields = driver.find_elements(By.CLASS_NAME, "information")

        # len informa quantos campos com essa classe existem na página.
        print(f"Campos com classe 'information': {len(information_fields)}")

        # By.TAG_NAME busca elementos pela tag HTML; aqui encontra todos os links <a>.

        # Veja como o `find_elements` é bem sutil, pois tem um `s` no final, se comparado ao `find_element`
        links = driver.find_elements(By.TAG_NAME, "a")

        # Imprime o texto visível de cada link encontrado.
        print("Links encontrados:", [link.text for link in links])

        # By.LINK_TEXT procura um link pelo texto visível completo e exato.
        selenium_link = driver.find_element(By.LINK_TEXT, "Selenium Official Page")

        # get_attribute lê o atributo href, sem clicar nem sair da página de demonstração.
        print("URL do link:", selenium_link.get_attribute("href"))

        # By.PARTIAL_LINK_TEXT procura pelo trecho informado do texto visível do link.
        partial_link = driver.find_element(By.PARTIAL_LINK_TEXT, "Official")

        # Mostra o texto completo do link encontrado pela busca parcial.
        print("Texto via busca parcial:", partial_link.text)

        # Localiza o botão Submit por CSS e clica para executar o comportamento local do HTML.
        driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        # Espera até que o parágrafo de resultado mostre o texto atualizado após o envio.
        result = wait.until(
            lambda d: (
                d.find_element(By.ID, "resultado").text
                if d.find_element(By.ID, "resultado").text.startswith("Enviado:")
                else False
            )
        )

        # Exibe o resultado para que a turma observe os valores preenchidos e selecionados.
        print("Resultado do formulário:", result)

        # Mantém a janela visível até Enter; headless não precisa dessa pausa interativa.
        if not args.headless:
            input("Pressione Enter para encerrar o navegador...")
    finally:
        # Garante o encerramento do navegador mesmo se uma busca ou interação falhar.
        driver.quit()


# Este teste é verdadeiro ao executar este arquivo diretamente, não ao importá-lo.
if __name__ == "__main__":
    # Inicia o fluxo principal do exemplo.
    main()
