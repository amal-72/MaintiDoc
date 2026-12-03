from ingestion.extract import extract_pdf

texts, tables, images = extract_pdf("data/attention.pdf")
print("pages de texte :", len(texts))
print("tableaux       :", len(tables))
print("images/figures :", len(images))

if tables:
    print("\n--- premier tableau ---")
    print(tables[0].metadata)
    print(tables[0].text[:500])

print("\n--- images ---")
for im in images:
    print(im)