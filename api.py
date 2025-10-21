from typing import List, Dict
from scrapers.latam_scraper import LatamScraper


class FlightSearchAPI:
    """API para buscar ofertas de milhas em sites de companhias aéreas."""

    def __init__(self):
        self.scrapers = {
            'latam': LatamScraper
        }

    def search_flights(
        self,
        origin: str,
        destination: str,
        outbound: str,  # formato: 2025-10-20
        inbound: str,   # formato: 2025-10-25
        airline: str,
        adults: int = 1,
        children: int = 0,
        infants: int = 0,
        cabin: str = 'Economy'
    ) -> List[Dict]:
        """
        Busca ofertas de voos com milhas.

        Args:
            origin: Código IATA do aeroporto de origem (ex: FOR)
            destination: Código IATA do aeroporto de destino (ex: SAO)
            outbound: Data de ida (formato: YYYY-MM-DD)
            inbound: Data de volta (formato: YYYY-MM-DD)
            airline: Nome da companhia aérea (ex: latam)
            adults: Número de adultos (padrão: 1)
            children: Número de crianças (padrão: 0)
            infants: Número de bebês (padrão: 0)
            cabin: Classe da cabine (padrão: Economy)

        Returns:
            Lista de ofertas de voos
        """
        airline_lower = airline.lower()

        if airline_lower not in self.scrapers:
            raise ValueError(f"Airline '{airline}' não suportada. Airlines disponíveis: {list(self.scrapers.keys())}")

        # Inicializa o scraper da companhia aérea
        scraper_class = self.scrapers[airline_lower]
        scraper = scraper_class()

        try:
            # Realiza a busca
            offers = scraper.search(
                origin=origin,
                destination=destination,
                outbound=outbound,
                inbound=inbound,
                adults=adults,
                children=children,
                infants=infants,
                cabin=cabin
            )
            return offers
        finally:
            # Garante que o scraper seja fechado
            scraper.close()


if __name__ == "__main__":
    # Exemplo de uso
    api = FlightSearchAPI()

    offers = api.search_flights(
        origin="FOR",
        destination="SAO",
        outbound="2025-10-20",
        inbound="2025-10-25",
        airline="latam"
    )

    print(f"Encontradas {len(offers)} ofertas:")
    for offer in offers:
        print(offer)
