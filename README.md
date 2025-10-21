# Flight Tracker - API de Busca de Ofertas de Milhas

API para buscar ofertas de passagens com milhas em sites de companhias aéreas.

## Instalação

```bash
# Criar ambiente virtual
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# ou
.venv\Scripts\activate  # Windows

# Instalar dependências
pip install -r requirements.txt
```

## Configuração

Você pode configurar suas credenciais de duas formas:

1. **Variáveis de ambiente** (recomendado):
```bash
cp .env.example .env
# Edite o arquivo .env com suas credenciais
```

2. **Input manual**: Se não configurar as variáveis de ambiente, o sistema solicitará as credenciais no terminal.

## Uso

### Via Command Line (CLI)

```bash
# Busca básica
python cli.py --origin FOR --destination SAO --outbound 2025-10-20 --inbound 2025-10-25 --airline latam

# Usando argumentos curtos
python cli.py -o GRU -d RIO -ob 2025-11-15 -ib 2025-11-20 -a latam

# Com mais passageiros
python cli.py -o FOR -d SAO -ob 2025-10-20 -ib 2025-10-25 -a latam --adults 2 --children 1

# Especificando classe da cabine
python cli.py -o FOR -d SAO -ob 2025-10-20 -ib 2025-10-25 -a latam --cabin Business

# Output em JSON
python cli.py -o FOR -d SAO -ob 2025-10-20 -ib 2025-10-25 -a latam --json

# Modo verbose (mostra mais detalhes)
python cli.py -o FOR -d SAO -ob 2025-10-20 -ib 2025-10-25 -a latam --verbose

# Ver ajuda
python cli.py --help
```

### Via Python (programaticamente)

```python
from api import FlightSearchAPI

api = FlightSearchAPI()

offers = api.search_flights(
    origin="FOR",           # Fortaleza
    destination="SAO",      # São Paulo
    outbound="2025-10-20",  # Data de ida
    inbound="2025-10-25",   # Data de volta
    airline="latam"         # Companhia aérea
)

print(f"Encontradas {len(offers)} ofertas:")
for offer in offers:
    print(offer)
```

### Parâmetros

- `origin` (str): Código IATA do aeroporto de origem (ex: FOR, GRU, GIG)
- `destination` (str): Código IATA do aeroporto de destino
- `outbound` (str): Data de ida no formato YYYY-MM-DD
- `inbound` (str): Data de volta no formato YYYY-MM-DD
- `airline` (str): Nome da companhia aérea (atualmente: 'latam')
- `adults` (int, opcional): Número de adultos (padrão: 1)
- `children` (int, opcional): Número de crianças (padrão: 0)
- `infants` (int, opcional): Número de bebês (padrão: 0)
- `cabin` (str, opcional): Classe da cabine (padrão: 'Economy')

## Autenticação

### LATAM

O scraper da LATAM requer autenticação:

1. Você será solicitado a inserir e-mail/CPF e senha
2. Se houver autenticação em duas etapas (MFA):
   - O sistema tentará usar a opção WhatsApp automaticamente
   - Digite o código recebido quando solicitado

## Companhias Aéreas Suportadas

- [x] LATAM Airlines
- [ ] Azul (em breve)
- [ ] GOL (em breve)

## Estrutura do Projeto

```
flight-tracker/
├── api.py                  # API principal
├── cli.py                  # Interface de linha de comando
├── scrapers/
│   ├── __init__.py
│   └── latam_scraper.py   # Scraper da LATAM
├── requirements.txt
├── .env.example
└── README.md
```

## Notas Importantes

- O Chrome WebDriver precisa estar instalado no sistema
- A primeira execução pode ser mais lenta devido à autenticação
- Screenshots de erro são salvos automaticamente em caso de problemas
- Os seletores CSS podem precisar de atualizações caso o site da LATAM mude

## Troubleshooting

**Problema**: Timeout ao aguardar elementos
- **Solução**: Verifique se sua conexão está estável. O tempo de espera padrão é de 20 segundos.

**Problema**: Erro de autenticação MFA
- **Solução**: Certifique-se de inserir o código MFA correto dentro do tempo limite.

**Problema**: Seletores CSS não encontram elementos
- **Solução**: O site pode ter mudado. Verifique o screenshot salvo e ajuste os seletores em `latam_scraper.py:_parse_flight_card()`.
