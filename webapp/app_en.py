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
        "at",
        "this",
        "that",
        "these",
        "those",
        "into",
        "within",
        "across",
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

    # Deduplicate while preserving order
    seen = set()
    dedup_keywords = []
    for k in all_keywords:
        lk = k.lower()
        if lk in seen:
            continue
        seen.add(lk)
        dedup_keywords.append(k)

    if dedup_keywords:
        # OR group: ( "blockchain" OR "web3" OR "crypto" )
        or_group = " OR ".join([f'"{k}"' for k in dedup_keywords])
        terms.append(f"({or_group})")

    if site == "github":
        base = f'site:github.com "location:{location}"'
        query = " ".join([base] + terms)
    elif site == "twitter":
        base = "site:twitter.com"
        query = " ".join([base] + terms + [f'"{location}"'])
    else:
        raise ValueError("Invalid site (github/twitter).")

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
                "title": r.get("title", ""),
                "link": r.get("link", ""),
                "snippet": r.get("snippet", ""),
                "position": r.get("position"),
            }
        )
    return out


def main():
    st.set_page_config(page_title="Web3 Sourcing (SerpApi)", layout="wide")
    st.title("Web3 / Crypto candidate sourcing (Google X-Ray via SerpApi)")

    st.markdown(
        "This app builds a Google X-Ray query (GitHub/Twitter) and shows the results. "
        "**No direct scraping**: everything goes through SerpApi."
    )

    env_key = os.getenv("SERPAPI_API_KEY", "").strip()
    with st.sidebar:
        st.header("Configuration")
        api_key = st.text_input(
            "SerpApi API key",
            value=env_key,
            type="password",
            help="Ideally set it via the `SERPAPI_API_KEY` environment variable.",
        ).strip()

        st.divider()
        st.subheader("Targeting")
        role = st.text_input("Role / title", placeholder="e.g. Smart Contract Engineer")
        location = st.text_input("Location / region", value="Paris")
        experience = st.text_input("Experience (optional)", placeholder="e.g. 3 years / senior")

        platform = st.selectbox("Platform", ["GitHub", "Twitter", "GitHub + Twitter"])
        num = st.slider("Max results", min_value=10, max_value=100, value=10, step=10)
        hl = st.selectbox("Google language (hl)", ["en", "fr"], index=0)

        st.divider()
        st.subheader("Keywords")
        extra_keywords_csv = st.text_input(
            "Keywords (comma-separated)",
            placeholder="e.g. blockchain, web3, crypto, solidity, defi, ethereum",
        )
        exclude_csv = st.text_input(
            "Exclude (comma-separated)",
            placeholder='e.g. "airdrop", "giveaway"',
        )

    st.subheader("Job description (optional)")
    jd = st.text_area(
        "Paste a JD to auto-suggest technical keywords.",
        height=180,
        placeholder="Example: We’re hiring a Solidity smart contract engineer on Ethereum / DeFi...",
    )

    suggested = _extract_keywords_from_jd(jd, limit=20)
    default_suggested = [k for k in suggested if k in {"web3", "blockchain", "crypto", "solidity", "defi", "ethereum"}]

    colA, colB = st.columns([2, 1])
    with colA:
        selected_suggested = st.multiselect(
            "Suggestions (from job description)",
            options=suggested,
            default=default_suggested,
            help="Select multiple keywords: they’ll be added to the query.",
        )
    with colB:
        st.caption("Tip: keep the role simple, push specialization into keywords.")

    extra_keywords = _split_keywords_csv(extra_keywords_csv)
    exclude = _split_keywords_csv(exclude_csv)

    if not api_key:
        st.warning(
            "Add your SerpApi key in the sidebar or define `SERPAPI_API_KEY` in your environment, "
            "otherwise the search cannot run."
        )

    run = st.button("Search", type="primary", disabled=not bool(api_key))

    if not run:
        return

    if platform == "GitHub":
        targets = ["github"]
    elif platform == "Twitter":
        targets = ["twitter"]
    else:
        targets = ["github", "twitter"]

    rows = []
    queries = {}
    with st.spinner("Running Google X-Ray via SerpApi..."):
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
                st.error(f"SerpApi error ({t}): {results['error']}")
                continue

            rows.extend(normalize_results(results, source=t))

    st.subheader("Queries used")
    for t, q in queries.items():
        st.code(q)

    if not rows:
        st.info("No results. Try removing some keywords or switching the Google language.")
        return

    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["link"]).reset_index(drop=True)

    st.subheader("Results")
    st.dataframe(
        df[["source", "title", "link", "snippet"]],
        use_container_width=True,
        hide_index=True,
    )

    csv_bytes = df.to_csv(index=False).encode("utf-8")
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    st.download_button(
        "Download CSV",
        data=csv_bytes,
        file_name=f"serpapi_results_{ts}.csv",
        mime="text/csv",
    )

    st.subheader("Clickable links")
    for i, r in enumerate(rows[: min(len(rows), 30)], start=1):
        title = r.get("title") or r.get("link") or "Link"
        st.markdown(f'{i}. [{title}]({r.get("link","")})  \n{r.get("snippet","")}')


if __name__ == "__main__":
    main()

