#!/usr/bin/env python3
"""
CLI para buscar ofertas de milhas em sites de companhias aéreas.
"""
import argparse
import json
import sys
from api import FlightSearchAPI


def main():
    parser = argparse.ArgumentParser(
        description='Busca ofertas de passagens com milhas em sites de companhias aéreas',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  %(prog)s --origin FOR --destination SAO --outbound 2025-10-20 --inbound 2025-10-25 --airline latam
  %(prog)s -o GRU -d RIO -ob 2025-11-15 -ib 2025-11-20 -a latam --adults 2
  %(prog)s -o FOR -d SAO -ob 2025-10-20 -ib 2025-10-25 -a latam --json
        """
    )

    # Argumentos obrigatórios
    parser.add_argument(
        '-o', '--origin',
        required=True,
        help='Código IATA do aeroporto de origem (ex: FOR, GRU, GIG)'
    )
    parser.add_argument(
        '-d', '--destination',
        required=True,
        help='Código IATA do aeroporto de destino (ex: SAO, RIO, BSB)'
    )
    parser.add_argument(
        '-ob', '--outbound',
        required=True,
        help='Data de ida no formato YYYY-MM-DD (ex: 2025-10-20)'
    )
    parser.add_argument(
        '-ib', '--inbound',
        required=True,
        help='Data de volta no formato YYYY-MM-DD (ex: 2025-10-25)'
    )
    parser.add_argument(
        '-a', '--airline',
        required=True,
        choices=['latam'],
        help='Companhia aérea (atualmente: latam)'
    )

    # Argumentos opcionais
    parser.add_argument(
        '--adults',
        type=int,
        default=1,
        help='Número de adultos (padrão: 1)'
    )
    parser.add_argument(
        '--children',
        type=int,
        default=0,
        help='Número de crianças (padrão: 0)'
    )
    parser.add_argument(
        '--infants',
        type=int,
        default=0,
        help='Número de bebês (padrão: 0)'
    )
    parser.add_argument(
        '--cabin',
        default='Economy',
        choices=['Economy', 'Premium_Economy', 'Business', 'First'],
        help='Classe da cabine (padrão: Economy)'
    )

    # Opções de output
    parser.add_argument(
        '--json',
        action='store_true',
        help='Retorna o resultado em formato JSON'
    )
    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Modo verbose - mostra mais detalhes'
    )

    args = parser.parse_args()

    # Validação de datas
    try:
        from datetime import datetime
        outbound_date = datetime.strptime(args.outbound, '%Y-%m-%d')
        inbound_date = datetime.strptime(args.inbound, '%Y-%m-%d')

        if inbound_date <= outbound_date:
            print("Erro: A data de volta deve ser posterior à data de ida", file=sys.stderr)
            sys.exit(1)

    except ValueError as e:
        print(f"Erro: Formato de data inválido. Use YYYY-MM-DD. {e}", file=sys.stderr)
        sys.exit(1)

    # Mostra parâmetros da busca
    if not args.json:
        print("\n" + "="*60)
        print("BUSCA DE OFERTAS DE MILHAS")
        print("="*60)
        print(f"Origem:      {args.origin.upper()}")
        print(f"Destino:     {args.destination.upper()}")
        print(f"Ida:         {args.outbound}")
        print(f"Volta:       {args.inbound}")
        print(f"Passageiros: {args.adults} adulto(s), {args.children} criança(s), {args.infants} bebê(s)")
        print(f"Classe:      {args.cabin}")
        print(f"Companhia:   {args.airline.upper()}")
        print("="*60 + "\n")

    try:
        # Inicializa a API
        api = FlightSearchAPI()

        # Realiza a busca
        offers = api.search_flights(
            origin=args.origin,
            destination=args.destination,
            outbound=args.outbound,
            inbound=args.inbound,
            airline=args.airline,
            adults=args.adults,
            children=args.children,
            infants=args.infants,
            cabin=args.cabin
        )

        # Exibe resultados
        if args.json:
            print(json.dumps(offers, indent=2, ensure_ascii=False))
        else:
            print(f"\n{'='*60}")
            print(f"RESULTADOS: {len(offers)} oferta(s) encontrada(s)")
            print("="*60 + "\n")

            if not offers:
                print("❌ Nenhuma oferta encontrada para estas datas.")
                print("\nSugestões:")
                print("  • Tente datas diferentes")
                print("  • Verifique se os códigos de aeroporto estão corretos")
                print("  • Tente buscar em outra classe de cabine")
            else:
                for idx, offer in enumerate(offers, 1):
                    print(f"\n--- Oferta #{idx} ---")
                    for key, value in offer.items():
                        if key != 'raw_html' or args.verbose:
                            print(f"  {key}: {value}")

            print("\n" + "="*60 + "\n")

        sys.exit(0)

    except Exception as e:
        if args.json:
            error_response = {
                "error": str(e),
                "success": False
            }
            print(json.dumps(error_response, indent=2), file=sys.stderr)
        else:
            print(f"\nErro ao buscar ofertas: {e}", file=sys.stderr)

        sys.exit(1)


if __name__ == "__main__":
    main()
