from lawsearch.data import load_sections
from lawsearch.search import INDEX_FILE, Embedder, LawSearch, save_vectors


def main():
    sections = load_sections()
    engine = LawSearch(sections, embedder=Embedder())
    save_vectors(engine.vectors)
    print(f"Indexed {len(sections)} sections as {len(engine.chunks)} passages in {INDEX_FILE}")


if __name__ == "__main__":
    main()
