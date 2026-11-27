/**
 * Ponte didática entre Pyodide e o fixture HTML `locators.html` incorporado na página.
 * Permite executar exemplos de Selenium WebDriver diretamente no navegador sobre o DOM
 * real de `locators.html`, mantendo compatibilidade de API com `exemplo_locators.py`.
 */
(function () {
  'use strict';

  const FALLBACK_LOCATORS_HTML = `<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Prática Selenium: localizadores</title>
  <style>
    body { max-width: 48rem; margin: 2rem auto; padding: 0 1rem; font: 1rem/1.5 system-ui, sans-serif; }
    .information { background: #fff; color: #111; padding: 10px; border: 1px solid #777; }
    fieldset { margin: 1rem 0; }
    input, button { margin: .25rem; }
    #resultado { padding: .75rem; background: #eef6ff; }
  </style>
</head>
<body>
  <main>
    <h1>Contact Selenium</h1>
    <form id="contact-form" action="#resultado" method="get">
      <fieldset>
        <legend>Gender</legend>
        <label><input type="radio" name="gender" value="m"> Male</label>
        <label><input type="radio" name="gender" value="f"> Female</label>
      </fieldset>
      <label for="fname">First name:</label><br>
      <input class="information" type="text" id="fname" name="fname" value="Jane"><br>
      <label for="lname">Last name:</label><br>
      <input class="information" type="text" id="lname" name="lname" value="Doe"><br>
      <label for="newsletter">Newsletter:</label>
      <input type="checkbox" id="newsletter" name="newsletter" value="1"><br>
      <button type="submit">Submit</button>
    </form>
    <p>To know more about Selenium, visit the official page<br>
      <a href="https://www.selenium.dev/">Selenium Official Page</a>
    </p>
    <p id="resultado" aria-live="polite">Resultado e interações aparecerão aqui.</p>
  </main>
  <script>
    document.querySelector("#contact-form").addEventListener("submit", (event) => {
      event.preventDefault();
      const data = new FormData(event.currentTarget);
      document.querySelector("#resultado").textContent =
        \`Enviado: \${data.get("fname")} \${data.get("lname")}; gênero: \${data.get("gender") || "não selecionado"}; newsletter: \${data.has("newsletter") ? "sim" : "não"}.\`;
    });
  </script>
</body>
</html>`;

  let locatorsHtml = FALLBACK_LOCATORS_HTML;
  let activeUrl = 'file:///home/pyodide/locators.html';
  let pyodideInstalled = false;

  function getElements() {
    return {
      workbench: document.getElementById('selenium-live-workbench'),
      frame: document.getElementById('selenium-target-frame'),
      urlLabel: document.getElementById('selenium-preview-url'),
      statusLabel: document.getElementById('selenium-preview-status'),
      resetBtn: document.getElementById('selenium-preview-reset'),
      pinBtn: document.getElementById('selenium-preview-pin')
    };
  }

  function setStatus(text, state) {
    const { statusLabel } = getElements();
    if (!statusLabel) return;
    statusLabel.textContent = text;
    if (state) statusLabel.setAttribute('data-state', state);
  }

  function setUrlDisplay(url) {
    activeUrl = url;
    const { urlLabel } = getElements();
    if (urlLabel) urlLabel.textContent = url;
  }

  function ensureHighlightStyle(doc) {
    if (!doc || !doc.head || doc.getElementById('vvts-highlight-style')) return;
    const style = doc.createElement('style');
    style.id = 'vvts-highlight-style';
    style.textContent =
      '[data-vvts-highlight="true"] { outline: 3px solid #0284c7 !important; outline-offset: 2px !important; background-color: rgba(56, 189, 248, 0.14) !important; transition: outline-color 0.2s ease; }';
    doc.head.appendChild(style);
  }

  function highlightElement(el) {
    if (!el || typeof el.setAttribute !== 'function') return;
    el.setAttribute('data-vvts-highlight', 'true');
    if (el.__vvtsTimer) clearTimeout(el.__vvtsTimer);
    el.__vvtsTimer = setTimeout(() => {
      if (el.isConnected) el.removeAttribute('data-vvts-highlight');
    }, 900);
  }

  function loadLocatorsSync(url) {
    const { frame } = getElements();
    if (!frame) {
      throw new Error('Quadro visual #selenium-target-frame não encontrado na página.');
    }
    const doc = frame.contentDocument || (frame.contentWindow && frame.contentWindow.document);
    if (!doc) {
      throw new Error('Documento do iframe de demonstração indisponível.');
    }
    doc.open();
    doc.write(locatorsHtml);
    doc.close();
    ensureHighlightStyle(doc);
    setUrlDisplay(url || 'file:///home/pyodide/locators.html');
    setStatus('Sessão pronta — locators.html carregado', 'ready');
    return doc;
  }

  function getDoc() {
    const { frame } = getElements();
    if (!frame) throw new Error('Quadro visual #selenium-target-frame não encontrado na página.');
    const doc = frame.contentDocument || (frame.contentWindow && frame.contentWindow.document);
    if (!doc || !doc.getElementById('contact-form')) {
      return loadLocatorsSync(activeUrl);
    }
    ensureHighlightStyle(doc);
    return doc;
  }

  function elementText(el) {
    if (!el) return '';
    const raw = typeof el.innerText === 'string' ? el.innerText : el.textContent;
    return (raw || '').trim();
  }

  function findNodes(root, by, value) {
    const doc = getDoc();
    const scope = root || doc;

    switch (by) {
      case 'id':
        return Array.from(scope.querySelectorAll('*')).filter((el) => el.id === value);
      case 'name':
        return Array.from(scope.querySelectorAll('*')).filter((el) => el.getAttribute('name') === value);
      case 'class name':
        return Array.from(scope.getElementsByClassName(value));
      case 'tag name':
        return Array.from(scope.getElementsByTagName(value));
      case 'css selector':
        try {
          return Array.from(scope.querySelectorAll(value));
        } catch (err) {
          throw new Error('INVALID_SELECTOR:' + err.message);
        }
      case 'xpath': {
        const contextNode = scope === doc ? doc : scope;
        try {
          const snapshot = doc.evaluate(
            value,
            contextNode,
            null,
            XPathResult.ORDERED_NODE_SNAPSHOT_TYPE,
            null
          );
          const result = [];
          for (let i = 0; i < snapshot.snapshotLength; i += 1) {
            const item = snapshot.snapshotItem(i);
            if (item && item.nodeType === Node.ELEMENT_NODE) result.push(item);
          }
          return result;
        } catch (err) {
          throw new Error('INVALID_SELECTOR:' + err.message);
        }
      }
      case 'link text':
        return Array.from(scope.querySelectorAll('a')).filter((a) => elementText(a) === value);
      case 'partial link text':
        return Array.from(scope.querySelectorAll('a')).filter((a) => elementText(a).includes(value));
      default:
        throw new Error('INVALID_SELECTOR: Estratégia desconhecida: ' + by);
    }
  }

  function clickElement(el) {
    if (!el) return;
    highlightElement(el);
    el.click();
  }

  function submitElement(el) {
    if (!el) return;
    highlightElement(el);
    const form = el.tagName === 'FORM' ? el : el.form;
    if (!form) return;
    if (typeof form.requestSubmit === 'function') {
      form.requestSubmit();
    } else {
      form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
    }
  }

  function clearElement(el) {
    if (!el) return;
    highlightElement(el);
    if ('value' in el) {
      el.value = '';
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    }
  }

  function sendKeysToElement(el, text) {
    if (!el) return;
    highlightElement(el);
    if ('value' in el) {
      el.value = (el.value || '') + text;
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    }
  }

  function getAttributeValue(el, name) {
    if (!el) return null;
    const booleanAttrs = new Set(['checked', 'disabled', 'selected', 'readonly', 'required', 'multiple', 'hidden']);
    if (booleanAttrs.has(name)) {
      if (name === 'checked') return el.checked ? 'true' : null;
      if (name === 'selected') return el.selected ? 'true' : null;
      if (name === 'disabled') return el.disabled ? 'true' : null;
      return el.hasAttribute(name) ? 'true' : null;
    }
    if (name === 'href' && el.tagName === 'A' && el.href) {
      return el.href;
    }
    if (name === 'value' && 'value' in el) {
      return el.value;
    }
    return el.getAttribute(name);
  }

  function isDisplayed(el) {
    if (!el || !el.isConnected) return false;
    if (el.closest('[hidden]')) return false;
    const doc = el.ownerDocument;
    const win = doc && doc.defaultView;
    if (win) {
      const style = win.getComputedStyle(el);
      if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
        return false;
      }
    }
    return el.getClientRects().length > 0;
  }

  window.__vvtsSeleniumBridge = {
    getHtml: function () {
      return locatorsHtml;
    },
    openUrl: function (url) {
      const normalized = String(url || '');
      if (
        normalized === '' ||
        normalized.endsWith('/locators.html') ||
        normalized === 'locators.html' ||
        normalized.startsWith('file://')
      ) {
        loadLocatorsSync(normalized || 'file:///home/pyodide/locators.html');
        setStatus('Sessão ativa — página aberta pelo WebDriver', 'active');
        return activeUrl;
      }
      throw new Error(
        'WEBDRIVER_ERR:A demonstração interativa na página opera sobre o fixture local locators.html. Para endereços externos ou localhost, execute o script no terminal com uv.'
      );
    },
    reset: function () {
      loadLocatorsSync('file:///home/pyodide/locators.html');
    },
    quit: function () {
      setStatus('Sessão encerrada (driver.quit) — estado final preservado', 'closed');
    },
    getTitle: function () {
      return getDoc().title || '';
    },
    getCurrentUrl: function () {
      return activeUrl;
    },
    findNodes: function (root, by, value) {
      const nodes = findNodes(root, by, value);
      nodes.forEach((node) => highlightElement(node));
      return nodes;
    },
    elementTagName: function (el) {
      return el.tagName.toLowerCase();
    },
    elementText: elementText,
    clearElement: clearElement,
    sendKeysToElement: sendKeysToElement,
    clickElement: clickElement,
    submitElement: submitElement,
    getAttributeValue: getAttributeValue,
    getDomAttributeValue: function (el, name) {
      return el.getAttribute(name);
    },
    getPropertyValue: function (el, name) {
      const val = el[name];
      return val === undefined ? null : val;
    },
    isDisplayed: isDisplayed,
    isEnabled: function (el) {
      return !el.disabled;
    },
    isSelected: function (el) {
      return Boolean(el.checked || el.selected);
    }
  };

  const PYTHON_BOOTSTRAP = `
import sys
import time
import types
from pathlib import Path
from js import window as _vvts_js_window

_bridge = _vvts_js_window.__vvtsSeleniumBridge

Path("/home/pyodide/locators.html").write_text(_bridge.getHtml(), encoding="utf-8")
__file__ = "/home/pyodide/exemplo_locators.py"
if "--headless" not in sys.argv:
    sys.argv = ["exemplo_locators.py", "--headless"]


class WebDriverException(Exception):
    def __init__(self, msg=None, screen=None, stacktrace=None):
        super().__init__(msg or "")
        self.msg = msg
        self.screen = screen
        self.stacktrace = stacktrace


class InvalidSessionIdException(WebDriverException):
    pass


class NoSuchElementException(WebDriverException):
    pass


class TimeoutException(WebDriverException):
    pass


class InvalidSelectorException(WebDriverException):
    pass


class By:
    ID = "id"
    NAME = "name"
    XPATH = "xpath"
    LINK_TEXT = "link text"
    PARTIAL_LINK_TEXT = "partial link text"
    TAG_NAME = "tag name"
    CLASS_NAME = "class name"
    CSS_SELECTOR = "css selector"


class ChromeOptions:
    def __init__(self):
        self._arguments = []

    @property
    def arguments(self):
        return list(self._arguments)

    def add_argument(self, argument):
        self._arguments.append(argument)


class WebElement:
    def __init__(self, node, driver):
        self._node = node
        self._driver = driver

    @property
    def tag_name(self):
        self._driver._ensure_active()
        return _bridge.elementTagName(self._node)

    @property
    def text(self):
        self._driver._ensure_active()
        return _bridge.elementText(self._node)

    def clear(self):
        self._driver._ensure_active()
        _bridge.clearElement(self._node)

    def send_keys(self, *value):
        self._driver._ensure_active()
        text = "".join(str(v) for v in value)
        _bridge.sendKeysToElement(self._node, text)

    def click(self):
        self._driver._ensure_active()
        _bridge.clickElement(self._node)

    def submit(self):
        self._driver._ensure_active()
        _bridge.submitElement(self._node)

    def get_attribute(self, name):
        self._driver._ensure_active()
        return _bridge.getAttributeValue(self._node, name)

    def get_dom_attribute(self, name):
        self._driver._ensure_active()
        return _bridge.getDomAttributeValue(self._node, name)

    def get_property(self, name):
        self._driver._ensure_active()
        return _bridge.getPropertyValue(self._node, name)

    def is_displayed(self):
        self._driver._ensure_active()
        return bool(_bridge.isDisplayed(self._node))

    def is_enabled(self):
        self._driver._ensure_active()
        return bool(_bridge.isEnabled(self._node))

    def is_selected(self):
        self._driver._ensure_active()
        return bool(_bridge.isSelected(self._node))

    def find_elements(self, by=By.ID, value=None):
        self._driver._ensure_active()
        return self._driver._query(self._node, by, value)

    def find_element(self, by=By.ID, value=None):
        elements = self.find_elements(by, value)
        if not elements:
            raise NoSuchElementException(f"Unable to locate element: {{'method': '{by}', 'selector': '{value}'}}")
        return elements[0]

    def __repr__(self):
        return f"<selenium.webdriver.remote.webelement.WebElement tag='{self.tag_name}'>"


class Chrome:
    _is_browser_bridge = True

    def __init__(self, options=None):
        self.options = options
        self._closed = False

    def _ensure_active(self):
        if self._closed:
            raise InvalidSessionIdException("A sessão WebDriver já foi encerrada com driver.quit().")

    def get(self, url):
        self._ensure_active()
        try:
            _bridge.openUrl(str(url))
        except Exception as exc:
            msg = str(exc)
            if "WEBDRIVER_ERR:" in msg:
                raise WebDriverException(msg.split("WEBDRIVER_ERR:", 1)[1]) from exc
            raise WebDriverException(msg) from exc

    @property
    def title(self):
        self._ensure_active()
        return _bridge.getTitle()

    @property
    def current_url(self):
        self._ensure_active()
        return _bridge.getCurrentUrl()

    def _query(self, root, by, value):
        try:
            nodes = _bridge.findNodes(root, str(by), str(value))
        except Exception as exc:
            msg = str(exc)
            if "INVALID_SELECTOR:" in msg:
                raise InvalidSelectorException(msg.split("INVALID_SELECTOR:", 1)[1]) from exc
            raise WebDriverException(msg) from exc
        return [WebElement(node, self) for node in nodes]

    def find_elements(self, by=By.ID, value=None):
        self._ensure_active()
        return self._query(None, by, value)

    def find_element(self, by=By.ID, value=None):
        elements = self.find_elements(by, value)
        if not elements:
            raise NoSuchElementException(f"Unable to locate element: {{'method': '{by}', 'selector': '{value}'}}")
        return elements[0]

    def quit(self):
        if not self._closed:
            self._closed = True
            _bridge.quit()

    def close(self):
        self.quit()


class WebDriverWait:
    def __init__(self, driver, timeout, poll_frequency=0.1, ignored_exceptions=None):
        self._driver = driver
        self._timeout = float(timeout)
        self._poll_frequency = float(poll_frequency)
        self._ignored_exceptions = tuple(ignored_exceptions) if ignored_exceptions else (NoSuchElementException,)

    def until(self, method, message=""):
        deadline = time.monotonic() + self._timeout
        last_exc = None
        while True:
            try:
                value = method(self._driver)
                if value:
                    return value
            except self._ignored_exceptions as exc:
                last_exc = exc
            if getattr(self._driver, "_is_browser_bridge", False) or time.monotonic() >= deadline:
                break
            time.sleep(min(self._poll_frequency, 0.05))
        raise TimeoutException(message or "Condição não satisfeita dentro do tempo limite.", stacktrace=repr(last_exc) if last_exc else None)


selenium_mod = types.ModuleType("selenium")
common_mod = types.ModuleType("selenium.common")
exceptions_mod = types.ModuleType("selenium.common.exceptions")
webdriver_mod = types.ModuleType("selenium.webdriver")
webdriver_common_mod = types.ModuleType("selenium.webdriver.common")
by_mod = types.ModuleType("selenium.webdriver.common.by")
support_mod = types.ModuleType("selenium.webdriver.support")
ui_mod = types.ModuleType("selenium.webdriver.support.ui")

exceptions_mod.WebDriverException = WebDriverException
exceptions_mod.InvalidSessionIdException = InvalidSessionIdException
exceptions_mod.NoSuchElementException = NoSuchElementException
exceptions_mod.TimeoutException = TimeoutException
exceptions_mod.InvalidSelectorException = InvalidSelectorException

by_mod.By = By
ui_mod.WebDriverWait = WebDriverWait

webdriver_mod.Chrome = Chrome
webdriver_mod.ChromeOptions = ChromeOptions
webdriver_mod.common = webdriver_common_mod
webdriver_mod.support = support_mod
webdriver_common_mod.by = by_mod
support_mod.ui = ui_mod

common_mod.exceptions = exceptions_mod
selenium_mod.common = common_mod
selenium_mod.webdriver = webdriver_mod

for _name, _mod in (
    ("selenium", selenium_mod),
    ("selenium.common", common_mod),
    ("selenium.common.exceptions", exceptions_mod),
    ("selenium.webdriver", webdriver_mod),
    ("selenium.webdriver.common", webdriver_common_mod),
    ("selenium.webdriver.common.by", by_mod),
    ("selenium.webdriver.support", support_mod),
    ("selenium.webdriver.support.ui", ui_mod),
):
    sys.modules[_name] = _mod
`;

  async function installInPyodide(pyodide) {
    if (pyodideInstalled || !pyodide) return;
    pyodideInstalled = true;
    try {
      const originalRunPythonAsync = pyodide.runPythonAsync.bind(pyodide);
      let bootstrapDone = false;
      const bootstrapPromise = originalRunPythonAsync(PYTHON_BOOTSTRAP).then(() => {
        bootstrapDone = true;
      });
      pyodide.runPythonAsync = async function (code, options) {
        if (!bootstrapDone) {
          await bootstrapPromise;
        }
        return originalRunPythonAsync(code, options);
      };
      await bootstrapPromise;
    } catch (err) {
      pyodideInstalled = false;
      console.error('Erro ao registrar adaptador Selenium no Pyodide:', err);
    }
  }

  function watchPyodide() {
    if (globalThis.mainPyodide) {
      installInPyodide(globalThis.mainPyodide);
      return;
    }
    if (globalThis.qpyodideInstance && typeof globalThis.qpyodideInstance.then === 'function') {
      globalThis.qpyodideInstance.then((pyodide) => installInPyodide(pyodide));
    }
    const timer = setInterval(() => {
      if (globalThis.mainPyodide) {
        clearInterval(timer);
        installInPyodide(globalThis.mainPyodide);
      }
    }, 50);
  }

  function bindWorkbench() {
    const { workbench, frame, resetBtn, pinBtn } = getElements();
    if (!workbench || !frame) return;

    const src = workbench.getAttribute('data-locators-src');
    if (src && (window.location.protocol === 'http:' || window.location.protocol === 'https:')) {
      fetch(src)
        .then((res) => (res.ok ? res.text() : null))
        .then((text) => {
          if (text && text.includes('contact-form')) {
            locatorsHtml = text;
            loadLocatorsSync(activeUrl);
            if (globalThis.mainPyodide && pyodideInstalled) {
              globalThis.mainPyodide.runPython(
                'from pathlib import Path; from js import window; Path("/home/pyodide/locators.html").write_text(window.__vvtsSeleniumBridge.getHtml(), encoding="utf-8")'
              );
            }
          }
        })
        .catch(() => {});
    }

    loadLocatorsSync('file:///home/pyodide/locators.html');

    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        window.__vvtsSeleniumBridge.reset();
      });
    }

    if (pinBtn) {
      pinBtn.addEventListener('click', () => {
        const pinned = workbench.classList.toggle('is-pinned');
        pinBtn.setAttribute('aria-pressed', String(pinned));
        pinBtn.textContent = pinned ? 'Desafixar prévia' : 'Fixar prévia ao rolar';
      });
    }

    watchPyodide();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bindWorkbench);
  } else {
    bindWorkbench();
  }
})();
