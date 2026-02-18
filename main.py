import os
import csv

from serpapi import GoogleSearch


def construire_requete(
    poste: str, zone: str, experience: str, mots_cles: str, site: str
) -> str:
    poste = poste.strip()
    zone = zone.strip()
    experience = experience.strip()
    mots_cles = mots_cles.strip()
    site = site.strip().lower()

    # Valeurs par défaut simples
    if not zone:
        zone = "Paris"

    morceaux = []

    if poste:
        morceaux.append(f'"{poste}"')

    if experience:
        morceaux.append(f'"{experience}"')

    if mots_cles:
        # Permet d'écrire "blockchain, web3, crypto"
        # et de transformer en "blockchain" "web3" "crypto"
        for mot in [m.strip() for m in mots_cles.split(",") if m.strip()]:
            morceaux.append(f'"{mot}"')

    # La zone est toujours ajoutée (dernière)
    morceaux.append(f'"{zone}"')

    if site == "github":
        # Exemple : site:github.com "location:Paris" "data engineer" "5 ans" "blockchain"
        return "site:github.com " + " ".join(
            [f'"location:{zone}"'] + [m for m in morceaux if m != f'"{zone}"']
        )
    elif site == "twitter":
        # Exemple : site:twitter.com "data engineer" "5 ans" "blockchain" "Paris"
        return "site:twitter.com " + " ".join(morceaux)
    else:
        raise ValueError("Le site doit être 'GitHub' ou 'Twitter'.")


def rechercher_candidats(poste: str, zone: str, experience: str, mots_cles: str, site: str):
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "La variable d'environnement SERPAPI_API_KEY n'est pas définie. "
            "Crée une clé sur SerpApi puis exporte-la avant de lancer le script."
        )

    requete = construire_requete(poste, zone, experience, mots_cles, site)

    print("\n--- Requête Google utilisée ---")
    print(requete)
    print("-------------------------------\n")

    params = {
        "engine": "google",
        "q": requete,
        "num": 10,
        "api_key": api_key,
        "hl": "fr",
    }

    search = GoogleSearch(params)
    results = search.get_dict()

    # Afficher un éventuel message d'erreur retourné par SerpApi
    if "error" in results:
        print(f"Erreur SerpApi : {results['error']}")
        return

    organic_results = results.get("organic_results", [])

    if not organic_results:
        print("Aucun résultat trouvé.")
        return

    print("\n=== Résultats trouvés ===\n")
    lignes_csv = []

    for index, result in enumerate(organic_results[:10], start=1):
        titre = result.get("title", "Sans titre")
        lien = result.get("link", "Sans lien")
        resume = result.get("snippet", "Pas de résumé disponible.")

        print(f"{index}. {titre}")
        print(f"   Lien   : {lien}")
        print(f"   Résumé : {resume}\n")

        lignes_csv.append(
            {
                "rang": index,
                "titre": titre,
                "lien": lien,
                "resume": resume,
                "poste": poste,
                "zone": zone,
                "experience": experience,
                "site": site,
                "mots_cles": mots_cles,
            }
        )

    # Sauvegarde dans un fichier CSV simple
    nom_fichier = "resultats_serpapi.csv"
    with open(nom_fichier, mode="w", newline="", encoding="utf-8") as f:
        champs = [
            "rang",
            "titre",
            "lien",
            "resume",
            "poste",
            "zone",
            "experience",
            "mots_cles",
            "site",
        ]
        writer = csv.DictWriter(f, fieldnames=champs)
        writer.writeheader()
        writer.writerows(lignes_csv)

    print(f"Les résultats ont aussi été enregistrés dans le fichier '{nom_fichier}'.")


def main():
    print("=== Script de sourcing candidats (SerpApi) ===\n")
    poste = input("Quel poste cherches-tu ? (ex: data engineer senior) ")
    zone = input("Dans quelle zone / ville ? (ex: Paris, Europe, remote) ")
    experience = input("Quel niveau d'expérience ? (ex: 3 ans, senior, junior) ")
    mots_cles = input(
        "Ajoute des mots-clés (séparés par des virgules, ex: blockchain, web3, crypto) : "
    )

    print('\nSur quel site souhaites-tu chercher ?')
    print('1) GitHub')
    print('2) Twitter')
    choix = input("Tape 1 pour GitHub ou 2 pour Twitter : ").strip()

    if choix == "1":
        site = "GitHub"
    elif choix == "2":
        site = "Twitter"
    else:
        print("Choix invalide. Merci de relancer le script et de choisir 1 ou 2.")
        return

    try:
        rechercher_candidats(poste, zone, experience, mots_cles, site)
    except Exception as e:
        print(f"Erreur lors de la recherche : {e}")


if __name__ == "__main__":
    main()

