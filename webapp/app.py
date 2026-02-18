import os
import re
from datetime import datetime

import pandas as pd
import streamlit as st
from serpapi import GoogleSearch


def _split_keywords_csv(value: str) -> list[str]:
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def _extract_keywords_from_jd(text: str, limit: int = 15) -> list[str]:
    if not text:
        return []

    stop = {
        # FR
        "avec",
        "pour",
        "dans",
        "chez",
        "vous",
        "nous",
        "votre",
        "notre",
        "sur",
        "des",
        "les",
        "une",
        "un",
        "et",
        "ou",
        "de",
        "du",
        "la",
        "le",
        "au",
        "aux",
        "en",
        "par",
        "plus",
        "moins",
        "sans",
        "afin",
        "être",
        "etre",
        "a",
        "à",
        "d",
        "l",
        # EN
        "the",
        "and",
        "or",
        "to",
        "for",
        "with",
        "in",
        "on",
        "of",
        "a",
        "an",
        "as",
        "is",
        "are",
        "be",
        "will",
        "you",
        "we",
        "our",
        "your",
        "from",
        "by",
    }

    words = re.findall(r"[A-Za-z0-9#+.-]{2,}", text.lower())
    keep = []
    for w in words:
        if len(w) < 3:
            continue
        if w in stop:
            continue
        if w.isdigit():
            continue
        keep.append(w)

    if not keep:
        return []

    freq: dict[str, int] = {}
    for w in keep:
        freq[w] = freq.get(w, 0) + 1

    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for (w, _c) in ranked[:limit]]


def build_google_query(
    site: str,
    role: str,
    location: str,
    experience: str,
    keywords: list[str],
    extra_keywords: list[str],
    exclude: list[str],
) -> str:
    site = site.lower().strip()
    role = (role or "").strip()
    location = (location or "").strip() or "Paris"
    experience = (experience or "").strip()

    terms: list[str] = []
    if role:
        terms.append(f'"{role}"')
    if experience:
        terms.append(f'"{experience}"')

    all_keywords = []
    for k in keywords + extra_keywords:
        kk = (k or "").strip()
        if not kk:
            continue
        all_keywords.append(kk)

    # Dédoublonnage simple en conservant l'ordre
    seen = set()
    dedup_keywords = []
    for k in all_keywords:
        lk = k.lower()
        if lk in seen:
            continue
        seen.add(lk)
        dedup_keywords.append(k)

    if dedup_keywords:
        # Groupe OR : ( "blockchain" OR "web3" OR "crypto" )
        or_group = " OR ".join([f'"{k}"' for k in dedup_keywords])
        terms.append(f"({or_group})")

    if site == "github":
        # X-Ray GitHub : location dans le profil
        base = f'site:github.com "location:{location}"'
        query = " ".join([base] + terms)
    elif site == "twitter":
        base = "site:twitter.com"
        query = " ".join([base] + terms + [f'"{location}"'])
    else:
        raise ValueError("Site invalide (github/twitter).")

    exclude_terms = []
    for e in exclude:
        ee = (e or "").strip()
        if not ee:
            continue
        exclude_terms.append(f'-"{ee}"')

    if exclude_terms:
        query = " ".join([query] + exclude_terms)

    return query.strip()


@st.cache_data(show_spinner=False, ttl=60 * 10)
def serpapi_google_search(api_key: str, query: str, num: int, hl: str) -> dict:
    params = {
        "engine": "google",
        "q": query,
        "num": num,
        "api_key": api_key,
        "hl": hl,
    }
    return GoogleSearch(params).get_dict()


def normalize_results(results: dict, source: str) -> list[dict]:
    organic = results.get("organic_results", []) or []
    out = []
    for r in organic:
        out.append(
            {
                "source": source,
                "titre": r.get("title", ""),
                "lien": r.get("link", ""),
                "resume": r.get("snippet", ""),
                "position": r.get("position"),
            }
        )
    return out


def main():
    st.set_page_config(page_title="Sourcing Web3 (SerpApi)", layout="wide")
    st.title("Sourcing candidats (Google X-Ray via SerpApi)")

    st.markdown(
        "Cette app construit une requête Google X-Ray (GitHub/Twitter) et affiche les résultats. "
        "**Aucun scraping direct** : on passe par SerpApi."
    )

    env_key = os.getenv("SERPAPI_API_KEY", "").strip()
    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input(
            "SerpApi API key",
            value=env_key,
            type="password",
            help="Idéalement, configure-la via la variable d’environnement SERPAPI_API_KEY.",
        ).strip()

        st.divider()
        st.subheader("Ciblage")
        role = st.text_input("Poste / rôle", placeholder="ex: Smart Contract Engineer")
        location = st.text_input("Zone / ville", value="Paris")
        experience = st.text_input("Expérience (optionnel)", placeholder="ex: 3 ans / senior")

        platform = st.selectbox("Plateforme", ["GitHub", "Twitter", "GitHub + Twitter"])
        num = st.slider("Nombre de résultats (max)", min_value=10, max_value=100, value=10, step=10)
        hl = st.selectbox("Langue (hl)", ["fr", "en"], index=0)

        st.divider()
        st.subheader("Mots-clés")
        extra_keywords_csv = st.text_input(
            "Mots-clés (séparés par des virgules)",
            placeholder="ex: blockchain, web3, crypto, solidity, defi, ethereum",
        )
        exclude_csv = st.text_input(
            "Exclure (séparés par des virgules)",
            placeholder='ex: "airdrop", "giveaway"',
        )

    st.subheader("Job description (optionnel)")
    jd = st.text_area(
        "Colle ici une job description pour suggérer des mots-clés automatiquement.",
        height=180,
        placeholder="Ex: Nous recherchons un(e) ingénieur(e) smart contracts Solidity sur Ethereum/DeFi...",
    )

    suggested = _extract_keywords_from_jd(jd, limit=20)
    default_suggested = [k for k in suggested if k in {"web3", "blockchain", "crypto", "solidity", "defi", "ethereum"}]

    colA, colB = st.columns([2, 1])
    with colA:
        selected_suggested = st.multiselect(
            "Suggestions (depuis la job description)",
            options=suggested,
            default=default_suggested,
            help="Tu peux en sélectionner plusieurs : elles seront ajoutées à la requête.",
        )
    with colB:
        st.caption("Astuce : laisse le rôle simple, et mets la spécialisation dans les mots-clés.")

    extra_keywords = _split_keywords_csv(extra_keywords_csv)
    exclude = _split_keywords_csv(exclude_csv)

    if not api_key:
        st.warning(
            "Ajoute ta clé SerpApi (sidebar) ou définis `SERPAPI_API_KEY` dans ton environnement, sinon la recherche ne peut pas fonctionner."
        )

    run = st.button("Rechercher", type="primary", disabled=not bool(api_key))

    if not run:
        return

    targets = []
    if platform == "GitHub":
        targets = ["github"]
    elif platform == "Twitter":
        targets = ["twitter"]
    else:
        targets = ["github", "twitter"]

    rows = []
    queries = {}
    with st.spinner("Recherche en cours..."):
        for t in targets:
            q = build_google_query(
                site=t,
                role=role,
                location=location,
                experience=experience,
                keywords=selected_suggested,
                extra_keywords=extra_keywords,
                exclude=exclude,
            )
            queries[t] = q

            results = serpapi_google_search(api_key=api_key, query=q, num=num, hl=hl)
            if "error" in results:
                st.error(f"Erreur SerpApi ({t}) : {results['error']}")
                continue

            rows.extend(normalize_results(results, source=t))

    st.subheader("Requêtes utilisées")
    for t, q in queries.items():
        st.code(q)

    if not rows:
        st.info("Aucun résultat. Essaie de retirer des mots-clés, ou de passer la langue en 'en'.")
        return

    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["lien"]).reset_index(drop=True)

    st.subheader("Résultats")
    st.dataframe(
        df[["source", "titre", "lien", "resume"]],
        use_container_width=True,
        hide_index=True,
    )

    csv_bytes = df.to_csv(index=False).encode("utf-8")
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    st.download_button(
        "Télécharger en CSV",
        data=csv_bytes,
        file_name=f"resultats_serpapi_{ts}.csv",
        mime="text/csv",
    )

    st.subheader("Liens (cliquables)")
    for i, r in enumerate(rows[: min(len(rows), 30)], start=1):
        titre = r.get("titre") or r.get("lien") or "Lien"
        st.markdown(f'{i}. [{titre}]({r.get("lien","")})  \n{r.get("resume","")}')


if __name__ == "__main__":
    main()

