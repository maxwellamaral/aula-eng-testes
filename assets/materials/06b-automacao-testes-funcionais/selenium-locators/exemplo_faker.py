"""Demonstra preenchimento de formulários com Selenium, Faker (pt_BR) e unittest."""

import argparse
import sys
import unittest
from pathlib import Path

from faker import Faker
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

HTML = Path(__file__).with_name("locators.html").resolve()


class FormularioComFakerTest(unittest.TestCase):
    """Submete perfis sintéticos reproduzíveis e verifica o resultado na interface."""

    headless = False
    seed = 2026

    def setUp(self):
        options = webdriver.ChromeOptions()
        if self.headless:
            options.add_argument("--headless=new")
        self.driver = webdriver.Chrome(options=options)
        self.addCleanup(self.driver.quit)

    def test_submissoes_com_dados_sinteticos(self):
        # seed_instance isola a semente nesta instância, mantendo o teste determinístico.
        fake = Faker("pt_BR")
        fake.seed_instance(self.seed)

        cenarios = [
            ("f", True),
            ("m", False),
            ("f", True),
        ]

        for indice, (genero, assinar_newsletter) in enumerate(cenarios, start=1):
            nome = fake.first_name()
            sobrenome = fake.last_name()

            with self.subTest(caso=indice, nome=nome, sobrenome=sobrenome, genero=genero):
                self.driver.get(HTML.as_uri())

                campo_nome = self.driver.find_element(By.ID, "fname")
                campo_nome.clear()
                campo_nome.send_keys(nome)

                campo_sobrenome = self.driver.find_element(By.NAME, "lname")
                campo_sobrenome.clear()
                campo_sobrenome.send_keys(sobrenome)

                self.driver.find_element(
                    By.CSS_SELECTOR,
                    f"input[name='gender'][value='{genero}']",
                ).click()

                if assinar_newsletter:
                    self.driver.find_element(
                        By.XPATH,
                        "//label[normalize-space()='Newsletter:']/following-sibling::input",
                    ).click()

                self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

                resultado = WebDriverWait(self.driver, 5).until(
                    lambda d: (
                        d.find_element(By.ID, "resultado").text
                        if d.find_element(By.ID, "resultado").text.startswith("Enviado:")
                        else False
                    )
                )
                esperado = (
                    f"Enviado: {nome} {sobrenome}; "
                    f"gênero: {genero}; "
                    f"newsletter: {'sim' if assinar_newsletter else 'não'}."
                )
                print(f"[Caso {indice} | seed={self.seed}] {resultado}")
                self.assertEqual(resultado, esperado)

        if not self.headless:
            input("Pressione Enter para encerrar o navegador...")


def main():
    parser = argparse.ArgumentParser(
        description="Executa testes funcionais em locators.html com dados sintéticos do Faker"
    )
    parser.add_argument(
        "--headless", action="store_true", help="executa sem abrir janela gráfica"
    )
    parser.add_argument(
        "--seed", type=int, default=2026, help="semente inicial do gerador Faker"
    )
    args = parser.parse_args()

    FormularioComFakerTest.headless = args.headless
    FormularioComFakerTest.seed = args.seed

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(FormularioComFakerTest)
    resultado = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if resultado.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
