import time
import os
import json
import pickle
from typing import List, Dict
from datetime import datetime
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()


class LatamScraper:
    """Scraper para buscar ofertas de milhas no site da LATAM."""

    BASE_URL = "https://www.latamairlines.com/br/pt/oferta-voos"
    SSO_URL = "https://www.latam.com"
    COOKIES_FILE = ".latam_session_cookies.pkl"

    def __init__(self):
        """Inicializa o scraper com configurações do Selenium."""
        options = webdriver.ChromeOptions()
        # Descomente a linha abaixo para rodar em modo headless
        # options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        # Define um user data dir para manter sessão
        user_data_dir = os.path.join(os.getcwd(), '.chrome_profile')
        options.add_argument(f'--user-data-dir={user_data_dir}')

        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 20)
        self.authenticated = False

        # Tenta carregar cookies salvos
        self._load_cookies()

    def _build_search_url(
        self,
        origin: str,
        destination: str,
        outbound: str,
        inbound: str,
        adults: int = 1,
        children: int = 0,
        infants: int = 0,
        cabin: str = 'Economy'
    ) -> str:
        """Constrói a URL de busca da LATAM."""
        # Converte datas para formato ISO com timezone
        outbound_dt = datetime.strptime(outbound, "%Y-%m-%d")
        inbound_dt = datetime.strptime(inbound, "%Y-%m-%d")

        outbound_iso = outbound_dt.strftime("%Y-%m-%dT17:00:00.000Z")
        inbound_iso = inbound_dt.strftime("%Y-%m-%dT17:00:00.000Z")

        url = (
            f"{self.BASE_URL}"
            f"?origin={origin.upper()}"
            f"&outbound={outbound_iso}"
            f"&destination={destination.upper()}"
            f"&inbound={inbound_iso}"
            f"&adt={adults}"
            f"&chd={children}"
            f"&inf={infants}"
            f"&trip=RT"
            f"&cabin={cabin}"
            f"&redemption=true"
        )
        return url

    def _load_cookies(self):
        """Carrega cookies salvos de uma sessão anterior."""
        if os.path.exists(self.COOKIES_FILE):
            try:
                self.driver.get("https://www.latamairlines.com")
                time.sleep(2)

                self._accept_cookies()

                with open(self.COOKIES_FILE, 'rb') as f:
                    cookies = pickle.load(f)
                    for cookie in cookies:
                        try:
                            self.driver.add_cookie(cookie)
                        except Exception as e:
                            # Ignora cookies inválidos
                            pass

                print("✓ Sessão anterior carregada")
                self.authenticated = True
            except Exception as e:
                print(f"Aviso: Não foi possível carregar sessão anterior: {e}")
                self.authenticated = False

    def _save_cookies(self):
        """Salva os cookies da sessão atual."""
        try:
            cookies = self.driver.get_cookies()
            with open(self.COOKIES_FILE, 'wb') as f:
                pickle.dump(cookies, f)
            print("✓ Sessão salva para uso futuro")
        except Exception as e:
            print(f"Aviso: Não foi possível salvar sessão: {e}")

    def _is_logged_in(self) -> bool:
        """Verifica se o usuário está logado."""
        try:
            # Verifica se está na página de login
            current_url = self.driver.current_url
            if "accounts.latamairlines.com" in current_url or "login" in current_url.lower():
                return False

            # Tenta encontrar elementos que indicam que está logado
            # Ajuste esses seletores conforme necessário
            time.sleep(2)

            # Se não foi redirecionado para login, provavelmente está logado
            return True
        except Exception as e:
            return False

    def _find_element_by_multiple_selectors(self, selectors, timeout=5):
        """Tenta encontrar um elemento usando múltiplos seletores."""
        for selector_type, selector_value in selectors:
            try:
                wait = WebDriverWait(self.driver, timeout)
                element = wait.until(
                    EC.presence_of_element_located((selector_type, selector_value))
                )
                print(f"  ✓ Elemento encontrado com: {selector_type}='{selector_value}'")
                return element
            except TimeoutException:
                continue
        return None

    def _authenticate(self):
        """Realiza a autenticação no SSO da LATAM."""
        if self.authenticated:
            return

        print("\n=== Autenticação LATAM ===")
        print(f"URL atual: {self.driver.current_url}")

        # Obtém credenciais do usuário ou variáveis de ambiente
        username = os.getenv('LATAM_USERNAME')
        password = os.getenv('LATAM_PASSWORD')

        if not username:
            username = input("Digite seu e-mail/CPF da LATAM: ")
        if not password:
            password = input("Digite sua senha: ")

        try:
            # Aguarda a página carregar completamente
            print("Aguardando página de login carregar...")
            time.sleep(3)

            # === STEP 1: Encontrar campo de usuário ===
            print("\nProcurando campo de e-mail/usuário...")
            username_selectors = [
                (By.NAME, "alias"),  # Campo específico da LATAM
                (By.ID, "form-input--alias"),  # ID específico da LATAM
                (By.CSS_SELECTOR, "input[name='alias']"),
                (By.ID, "username"),
                (By.NAME, "username"),
                (By.NAME, "email"),
                (By.CSS_SELECTOR, "input[type='email']"),
                (By.CSS_SELECTOR, "input[type='text']"),
            ]

            email_field = self._find_element_by_multiple_selectors(username_selectors)

            if not email_field:
                print("\n❌ ERRO: Não foi possível encontrar o campo de e-mail/usuário")
                print("Salvando HTML para debug...")
                with open(f"login_page_{int(time.time())}.html", "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source)
                raise Exception("Campo de usuário não encontrado")

            # Preenche o campo de usuário
            email_field.clear()
            time.sleep(0.5)
            email_field.send_keys(username)
            print(f"✓ E-mail/CPF inserido: {username[:3]}***")

            # === STEP 2: Clicar no botão de continuar ===
            print("\nProcurando botão de continuar...")
            time.sleep(1)

            continue_selectors = [
                (By.ID, "primary-button"),  # Botão específico da LATAM
                (By.CSS_SELECTOR, "button#primary-button"),
                (By.XPATH, "//button[@id='primary-button']"),
                (By.XPATH, "//button[contains(., 'Continuar')]"),
                (By.CSS_SELECTOR, "button[type='submit']"),
            ]

            continue_button = self._find_element_by_multiple_selectors(continue_selectors, timeout=10)

            if continue_button:
                continue_button.click()
                print("✓ Botão de continuar clicado")
                time.sleep(3)
            else:
                print("⚠ Botão de continuar não encontrado, tentando avançar com Enter...")
                email_field.send_keys("\n")
                time.sleep(3)

            # === STEP 3: Encontrar campo de senha ===
            print("\nProcurando campo de senha...")

            password_selectors = [
                (By.NAME, "password"),  # Campo específico da LATAM
                (By.ID, "form-input--password"),  # ID específico da LATAM
                (By.CSS_SELECTOR, "input[name='password']"),
                (By.CSS_SELECTOR, "input[type='password']"),
                (By.ID, "password"),
                (By.ID, "pass"),
            ]

            password_field = self._find_element_by_multiple_selectors(password_selectors)

            if not password_field:
                print("\n❌ ERRO: Não foi possível encontrar o campo de senha")
                self.driver.save_screenshot(f"login_password_not_found_{int(time.time())}.png")
                raise Exception("Campo de senha não encontrado")

            # Preenche a senha
            password_field.clear()
            time.sleep(0.5)
            password_field.send_keys(password)
            print("✓ Senha inserida")

            # === STEP 4: Clicar no botão de login ===
            print("\nProcurando botão de login...")
            time.sleep(1)

            login_selectors = [
                (By.ID, "primary-button"),  # Mesmo ID na segunda página
                (By.CSS_SELECTOR, "button#primary-button"),
                (By.XPATH, "//button[@id='primary-button']"),
                (By.XPATH, "//button[contains(., 'Fazer login')]"),
                (By.CSS_SELECTOR, "button[type='submit']"),
            ]

            login_button = self._find_element_by_multiple_selectors(login_selectors, timeout=10)

            if login_button:
                login_button.click()
                print("✓ Botão de login clicado")
            else:
                print("⚠ Botão de login não encontrado, tentando Enter...")
                password_field.send_keys("\n")

            print("\nAguardando resposta do login...")
            time.sleep(3)

            # Verifica se aparece a tela de MFA
            self._handle_mfa()

            # Aguarda redirecionamento após login
            print("Aguardando redirecionamento...")
            time.sleep(2)

            # Salva os cookies para sessão futura
            self._save_cookies()

            self.authenticated = True
            print("✓ Autenticação concluída com sucesso!")

        except TimeoutException as e:
            print(f"\n❌ Erro: Timeout ao tentar autenticar")
            print(f"URL atual: {self.driver.current_url}")
            error_screenshot = f"auth_error_{int(time.time())}.png"
            self.driver.save_screenshot(error_screenshot)
            print(f"Screenshot de erro salvo: {error_screenshot}")
            raise
        except Exception as e:
            print(f"\n❌ Erro durante autenticação: {e}")
            print(f"URL atual: {self.driver.current_url}")
            error_screenshot = f"auth_error_{int(time.time())}.png"
            self.driver.save_screenshot(error_screenshot)
            print(f"Screenshot de erro salvo: {error_screenshot}")
            raise

    def _accept_cookies(self):
        """Aceita os cookies se o modal aparecer."""
        try:
            print("Verificando modal de cookies...")
            time.sleep(1)

            # Procura pelo botão de aceitar cookies com timeout reduzido
            cookie_button_selectors = [
                (By.XPATH, "//button[contains(text(), 'Aceite todos os cookies')]"),
                (By.XPATH, "//button[contains(., 'Aceite todos os cookies')]"),
                (By.XPATH, "//button[contains(text(), 'Aceitar cookies')]"),
                (By.XPATH, "//button[contains(., 'Aceitar cookies')]"),
                (By.CSS_SELECTOR, "button[id*='cookie']"),
                (By.CSS_SELECTOR, "button[class*='cookie']"),
            ]

            cookie_button = self._find_element_by_multiple_selectors(cookie_button_selectors, timeout=2)

            if cookie_button:
                cookie_button.click()
                print("✓ Cookies aceitos")
                time.sleep(0.5)
            else:
                print("✓ Modal de cookies não encontrado (já aceito)")

        except Exception as e:
            print(f"✓ Cookies já aceitos ou modal não presente")
            # Não levanta exceção, pois o modal pode não aparecer

    def _handle_mfa(self):
        """Trata a autenticação de dois fatores (MFA)."""
        try:
            print("\nVerificando autenticação em duas etapas...")

            # Aguarda a página de MFA aparecer (se houver)
            time.sleep(3)

            # Verifica se há opção de WhatsApp
            try:
                # Procura pelo botão de WhatsApp
                whatsapp_button = self.driver.find_element(
                    By.XPATH,
                    "//button[contains(text(), 'WhatsApp') or contains(., 'WhatsApp')]"
                )
                print("Opção WhatsApp encontrada, clicando...")
                whatsapp_button.click()
                time.sleep(2)
            except NoSuchElementException:
                print("Opção WhatsApp não encontrada, tentando SMS como fallback...")
                try:
                    sms_button = self.driver.find_element(
                        By.XPATH,
                        "//button[contains(text(), 'SMS') or contains(., 'SMS')]"
                    )
                    sms_button.click()
                    time.sleep(2)
                except NoSuchElementException:
                    print("Nenhuma opção de envio encontrada, prosseguindo...")

            # Aguarda o campo de código MFA
            try:
                code_field = self.wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "input[type='text'], input[name='code'], input[id*='code']")
                    )
                )

                # Solicita o código ao usuário
                mfa_code = input("\nDigite o código MFA recebido no WhatsApp: ")

                code_field.clear()
                code_field.send_keys(mfa_code)

                # Procura e clica no botão de confirmar
                confirm_button = self.wait.until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "button[type='submit']")
                    )
                )
                confirm_button.click()

                print("Código MFA enviado, aguardando confirmação...")
                time.sleep(5)

            except TimeoutException:
                print("Campo de código MFA não encontrado - prosseguindo...")

        except Exception as e:
            print(f"Aviso durante MFA: {e}")
            # Não levanta exceção, pois MFA pode não ser obrigatório

    def search(
        self,
        origin: str,
        destination: str,
        outbound: str,
        inbound: str,
        adults: int = 1,
        children: int = 0,
        infants: int = 0,
        cabin: str = 'Economy'
    ) -> List[Dict]:
        """
        Realiza a busca de voos no site da LATAM.

        Args:
            origin: Código IATA do aeroporto de origem
            destination: Código IATA do aeroporto de destino
            outbound: Data de ida (formato: YYYY-MM-DD)
            inbound: Data de volta (formato: YYYY-MM-DD)
            adults: Número de adultos
            children: Número de crianças
            infants: Número de bebês
            cabin: Classe da cabine

        Returns:
            Lista de ofertas de voos
        """
        search_url = self._build_search_url(
            origin, destination, outbound, inbound,
            adults, children, infants, cabin
        )

        print(f"\nAcessando URL de busca: {search_url}")
        self.driver.get(search_url)

        # Aguarda a página carregar
        print("Aguardando página carregar...")
        time.sleep(5)
        print("✓ Página carregada")

        self._accept_cookies()

        # Verifica se foi redirecionado para login
        current_url = self.driver.current_url
        print(f"URL após carregamento: {current_url}")

        if "accounts.latamairlines.com" in current_url or "login" in current_url.lower():
            print("\n→ Redirecionado para página de login")
            self._authenticate()

            # Após autenticação, tenta acessar a URL de busca novamente
            print(f"\nRetornando para a busca: {search_url}")
            self.driver.get(search_url)
            time.sleep(5)
            self._accept_cookies()
            print(f"URL final: {self.driver.current_url}")
        elif not self._is_logged_in():
            print("\n→ Não está logado, iniciando autenticação...")
            # Vai para página de login
            self.driver.get("https://www.latamairlines.com/br/pt/minha-conta")
            time.sleep(3)
            self._accept_cookies()
            self._authenticate()

            # Retorna para busca
            print(f"\nRetornando para a busca: {search_url}")
            self.driver.get(search_url)
            time.sleep(5)
            self._accept_cookies()
        else:
            print("✓ Usuário já está autenticado")

        # Extrai as ofertas
        offers = self._extract_offers()
        return offers

    def _extract_offers(self) -> List[Dict]:
        """Extrai as ofertas de voos da página de resultados."""
        print("\n=== Extraindo ofertas da página ===")

        # Aguarda a página de resultados carregar
        print("Aguardando resultados carregarem...")
        time.sleep(5)
        print("✓ Tempo de espera concluído")

        offers = []

        try:
            # Primeiro verifica se há uma mensagem de "nenhum voo encontrado"
            print("Verificando se há mensagem de 'nenhum voo encontrado'...")
            no_results_selectors = [
                "//p[contains(text(), 'Não encontramos voos')]",
                "//span[contains(text(), 'Não encontramos voos')]",
                "//div[contains(text(), 'Não encontramos voos')]",
                "//p[contains(text(), 'não encontramos')]",
                "//span[contains(text(), 'não encontramos')]",
                "//*[contains(text(), 'Nenhum voo disponível')]",
                "//*[contains(text(), 'nenhum voo disponível')]",
            ]

            for selector in no_results_selectors:
                try:
                    no_results_element = self.driver.find_element(By.XPATH, selector)
                    if no_results_element and no_results_element.is_displayed():
                        print("✓ Mensagem de 'nenhum voo encontrado' detectada")
                        print(f"  Mensagem: {no_results_element.text}")
                        return []
                except NoSuchElementException:
                    continue

            print("Nenhuma mensagem de erro encontrada, procurando voos...")

            # Aguarda os cards de voos aparecerem usando o seletor correto da LATAM
            print("Aguardando cards de voos aparecerem...")
            self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid^='wrapper-card-header-']"))
            )
            print("✓ Cards de voos encontrados")

            # Encontra todos os cards de voos usando o seletor correto
            flight_cards = self.driver.find_elements(By.CSS_SELECTOR, "[data-testid^='wrapper-card-header-']")

            print(f"\n✓ Encontrados {len(flight_cards)} voos")
            print("Extraindo informações dos voos...\n")

            for idx, card in enumerate(flight_cards):
                try:
                    offer = self._parse_flight_card(card, idx)
                    if offer:
                        offers.append(offer)
                except Exception as e:
                    print(f"Erro ao processar card {idx}: {e}")
                    continue

        except TimeoutException:
            print("Timeout ao aguardar resultados de voos")

            # Verifica novamente se há mensagem de "nenhum voo" antes de considerar erro
            try:
                no_results = self.driver.find_element(
                    By.XPATH,
                    "//*[contains(text(), 'Não encontramos') or contains(text(), 'não encontramos') or contains(text(), 'Nenhum voo')]"
                )
                if no_results:
                    print("✓ Confirmado: Nenhum voo disponível para estas datas")
                    return []
            except NoSuchElementException:
                pass

            # Se não encontrou mensagem de "nenhum voo", captura screenshot para debug
            self.driver.save_screenshot(f"screenshot_timeout_{int(time.time())}.png")
        except Exception as e:
            print(f"Erro ao extrair ofertas: {e}")

        return offers

    def _parse_flight_card(self, card, idx: int) -> Dict:
        """Extrai informações de um card de voo."""
        try:
            # Extrai as tags do voo (Recomendado, Mais rápido, Mais cedo, Mais econômico, etc.)
            tags = []
            try:
                tag_elements = card.find_elements(By.CSS_SELECTOR, "[class*='FlightSummaryTagItem'] span")
                tags = [tag.text.strip() for tag in tag_elements if tag.text.strip()]
            except (NoSuchElementException, Exception):
                pass

            # Extrai informações de origem
            origin_data = {}
            try:
                origin_container = card.find_element(By.CSS_SELECTOR, "[data-testid='flight-info-{}-origin']".format(idx))
                origin_data = {
                    "time": origin_container.find_element(By.CSS_SELECTOR, "[class*='TextHourFlight']").text.strip(),
                    "airport": origin_container.find_element(By.CSS_SELECTOR, "[class*='TextIATA']").text.strip()
                }
            except (NoSuchElementException, Exception) as e:
                print(f"    Aviso: Não foi possível extrair dados de origem: {e}")

            # Extrai informações de destino
            destination_data = {}
            try:
                dest_container = card.find_element(By.CSS_SELECTOR, "[data-testid='flight-info-{}-destination']".format(idx))
                dest_time_elem = dest_container.find_element(By.CSS_SELECTOR, "[class*='TextHourFlight']")

                # Extrai o texto completo do horário (pode incluir +1, +2, etc.)
                full_time_text = dest_time_elem.text.strip()

                destination_data = {
                    "time": full_time_text,
                    "airport": dest_container.find_element(By.CSS_SELECTOR, "[class*='TextIATA']").text.strip()
                }

                # Verifica se há diferença de dias (+1, +2, etc.) como elemento separado
                try:
                    day_diff = dest_time_elem.find_element(By.CSS_SELECTOR, "[class*='TextDaysDifference']").text.strip()
                    if day_diff:
                        destination_data["day_difference"] = day_diff
                except (NoSuchElementException, Exception):
                    destination_data["day_difference"] = None

            except (NoSuchElementException, Exception) as e:
                print(f"    Aviso: Não foi possível extrair dados de destino: {e}")

            # Extrai duração do voo
            duration = "N/A"
            try:
                duration_elem = card.find_element(By.CSS_SELECTOR, "[class*='Duration-sc'][class*='iMnihw']")
                duration = duration_elem.text.strip()
            except (NoSuchElementException, Exception):
                pass

            # Extrai informações de preço - busca por TODOS os elementos de milhas e pega o primeiro válido
            price_data = {}
            try:
                # Extrai milhas
                miles_elements = card.find_elements(By.CSS_SELECTOR, "span[class*='displayCurrencystyle__CurrencyAmount']")
                for miles_elem in miles_elements:
                    miles_text = miles_elem.text.strip()
                    if miles_text and "milhas" in miles_text.lower():
                        price_data["miles"] = miles_text
                        break

                # Extrai taxas em BRL
                fees_elements = card.find_elements(By.CSS_SELECTOR, "span[class*='displayCurrencystyle__Description']")
                for fees_elem in fees_elements:
                    fees_text = fees_elem.text.strip()
                    if fees_text and "BRL" in fees_text:
                        price_data["fees"] = fees_text
                        break

            except Exception as e:
                print(f"    Aviso: Não foi possível extrair dados de preço: {e}")

            # Extrai tipo de voo (Direto, 1 parada, 2 paradas, etc.)
            flight_type = "N/A"
            try:
                # Procura no footer do card
                flight_type_elem = card.find_element(By.CSS_SELECTOR, "[data-testid='footer-card-{}'] a span".format(idx))
                flight_type = flight_type_elem.text.strip()
            except (NoSuchElementException, Exception):
                try:
                    # Fallback: procura qualquer link no footer
                    flight_type_elem = card.find_element(By.CSS_SELECTOR, "[class*='ContainerFooterCard'] a span")
                    flight_type = flight_type_elem.text.strip()
                except (NoSuchElementException, Exception):
                    pass

            # Extrai operadora
            operator = "N/A"
            try:
                operator_elem = card.find_element(By.CSS_SELECTOR, "[class*='OperatorName']")
                operator = operator_elem.text.strip()
            except (NoSuchElementException, Exception):
                pass

            # Monta o objeto de oferta
            offer = {
                "index": idx,
                "tags": tags,
                "origin": origin_data,
                "destination": destination_data,
                "duration": duration,
                "price": price_data,
                "flight_type": flight_type,
                "operator": operator
            }

            print(f"  ✓ Voo {idx}: {origin_data.get('airport', 'N/A')} → {destination_data.get('airport', 'N/A')} | {price_data.get('miles', 'N/A')} {price_data.get('fees', '')}")

            return offer

        except Exception as e:
            print(f"  ✗ Erro ao processar card {idx}: {e}")
            return None

    def close(self):
        """Fecha o navegador."""
        if self.driver:
            self.driver.quit()
            print("\nNavegador fechado")
