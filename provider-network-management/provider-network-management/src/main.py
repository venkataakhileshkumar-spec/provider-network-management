"""
main.py
-------
Entry point for the Provider Network Management base project.

Usage:
    python -m src.main                  # interactive menu
    python -m src.main --report         # print network adequacy report and exit
    python -m src.main --expiring 90    # list contracts expiring in next N days
    python -m src.main --reset          # reset & reseed the database, then open menu
"""

import sys
from src import database, provider_repository as repo, network_adequacy as adequacy
from src.logger import get_logger

log = get_logger("main")


def print_providers(providers: list) -> None:
    if not providers:
        print("No matching providers found.")
        return

    header = f"{'ID':<8} {'Name':<20} {'Specialty':<15} {'County':<8} {'Network':<15} {'Credentialing':<12} {'Term Date'}"
    print(header)
    print("-" * len(header))
    for p in providers:
        print(
            f"{p['provider_id']:<8} {p['provider_name']:<20} {p['specialty']:<15} "
            f"{p['county']:<8} {p['network_status']:<15} {p['credentialing_status']:<12} "
            f"{p['contract_termination_date'] or '-'}"
        )


def menu_search():
    print("\nLeave any field blank to skip that filter.")
    specialty = input("Specialty: ").strip() or None
    county = input("County: ").strip() or None
    network_status = input("Network status (IN_NETWORK/OUT_OF_NETWORK/TERMINATED): ").strip() or None
    credentialing_status = input("Credentialing status (ACTIVE/PENDING/EXPIRED/REVOKED): ").strip() or None

    results = repo.search_providers(
        specialty=specialty, county=county,
        network_status=network_status, credentialing_status=credentialing_status,
    )
    print()
    print_providers(results)


def menu_add():
    print("\nAdd a new provider:")
    try:
        provider_id = input("Provider ID (e.g. PRV013): ").strip()
        provider_name = input("Provider name: ").strip()
        npi = input("NPI: ").strip()
        specialty = input("Specialty: ").strip()
        county = input("County: ").strip()
        network_status = input("Network status [IN_NETWORK]: ").strip() or "IN_NETWORK"
        credentialing_status = input("Credentialing status [PENDING]: ").strip() or "PENDING"
        contract_effective_date = input("Contract effective date (YYYY-MM-DD, optional): ").strip() or None

        repo.add_provider(
            provider_id=provider_id, provider_name=provider_name, npi=npi,
            specialty=specialty, county=county, network_status=network_status,
            credentialing_status=credentialing_status,
            contract_effective_date=contract_effective_date,
        )
        print(f"Provider {provider_id} added.")
    except repo.ValidationError as e:
        print(f"Error: {e}")


def menu_update_status():
    provider_id = input("\nProvider ID to update: ").strip()
    existing = repo.get_provider(provider_id)
    if not existing:
        print(f"Provider '{provider_id}' not found.")
        return

    print(f"Current: network_status={existing['network_status']}, "
          f"credentialing_status={existing['credentialing_status']}")
    network_status = input("New network status (blank = no change): ").strip() or None
    credentialing_status = input("New credentialing status (blank = no change): ").strip() or None

    try:
        repo.update_status(provider_id, network_status, credentialing_status)
        print("Updated.")
    except repo.ValidationError as e:
        print(f"Error: {e}")


def menu_terminate():
    provider_id = input("\nProvider ID to terminate: ").strip()
    termination_date = input("Termination date (YYYY-MM-DD, blank = today): ").strip() or None
    try:
        repo.terminate_provider(provider_id, termination_date)
        print("Provider terminated.")
    except repo.ValidationError as e:
        print(f"Error: {e}")


def menu_expiring():
    days = input("\nShow contracts expiring within how many days? [60]: ").strip()
    days = int(days) if days else 60
    results = repo.expiring_credentials(days)
    print()
    print_providers(results)


def menu_adequacy():
    print()
    adequacy.print_report()


def main_menu():
    while True:
        print("""
=== Provider Network Management ===
1. List all providers
2. Search / filter providers
3. Add a new provider
4. Update network / credentialing status
5. Terminate a provider
6. Contracts expiring soon
7. Network adequacy report
0. Exit
""")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            print_providers(repo.list_all_providers())
        elif choice == "2":
            menu_search()
        elif choice == "3":
            menu_add()
        elif choice == "4":
            menu_update_status()
        elif choice == "5":
            menu_terminate()
        elif choice == "6":
            menu_expiring()
        elif choice == "7":
            menu_adequacy()
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("Invalid option, try again.")


def main():
    reset = "--reset" in sys.argv
    database.init_db(reset=reset)

    if "--report" in sys.argv:
        adequacy.print_report()
        return

    if "--expiring" in sys.argv:
        idx = sys.argv.index("--expiring")
        days = int(sys.argv[idx + 1]) if len(sys.argv) > idx + 1 else 60
        print_providers(repo.expiring_credentials(days))
        return

    main_menu()


if __name__ == "__main__":
    main()
