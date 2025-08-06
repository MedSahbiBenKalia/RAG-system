import re
import sqlite3

def split_with_overlap_adaptive(text, soft_limit=350, hard_split=250, min_tail_words=100, overlap=50):
    words = text.split()
    n = len(words)

    if n <= soft_limit:
        return [" ".join(words)]

    chunks = []
    start = 0
    while start < n:
        end = start + hard_split
        if end >= n:
            if chunks and (n - start) < min_tail_words:
                chunks[-1] += " " + " ".join(words[start:])
                break
            else:
                chunks.append(" ".join(words[start:]))
                break
        chunks.append(" ".join(words[start:end]))
        start += hard_split - overlap
    return chunks

def chunk_structured_txt_with_overlap(text, max_words=350, overlap=50):
    lines = text.split('\n')

    current_titre = ""
    current_sous_titre = ""
    current_paragraphe = ""
    current_sous_paragraphe = ""
    current_source = ""
    buffer = []
    chunks = []

    def save_chunk():
        content = " ".join(buffer).strip()
        if not content:
            return

        split_contents = split_with_overlap_adaptive(
            content,
            soft_limit=max_words,
            hard_split=250,
            min_tail_words=100,
            overlap=overlap
        )

        #Determine the current section
        section = ""
        if current_sous_paragraphe:
            section = current_sous_paragraphe
        elif current_paragraphe:
            section = current_paragraphe
        elif current_sous_titre:
            section = current_sous_titre
        elif current_titre:
            section = current_titre

        for part in split_contents:
            chunk_text = "\n".join(filter(None, [
                current_source,
                current_titre,
                current_sous_titre,
                current_paragraphe,
                current_sous_paragraphe,
                f"contenu : {part.strip()}"
            ])).strip()

            source = current_source if current_source.startswith("source :") else ""
            titre = current_titre
            contenu = part.strip()

            chunks.append({
                'source': source,
                'titre': titre,
                'section': section,
                'contenu': contenu
            })

    for line in lines:
        line = line.strip()

        if re.match(r"^source :", line, re.IGNORECASE):
            save_chunk()
            current_source = line
            current_titre = current_sous_titre = current_paragraphe = current_sous_paragraphe = ""
            buffer = []

        elif re.match(r"^titre ", line, re.IGNORECASE):
            save_chunk()
            current_titre = line
            current_sous_titre = current_paragraphe = current_sous_paragraphe = ""
            buffer = []

        elif re.match(r"^sous-titre ", line, re.IGNORECASE):
            save_chunk()
            current_sous_titre = line
            current_paragraphe = current_sous_paragraphe = ""
            buffer = []

        elif re.match(r"^paragraphe ", line, re.IGNORECASE):
            save_chunk()
            current_paragraphe = line
            current_sous_paragraphe = ""
            buffer = []

        elif re.match(r"^sous-paragraphe ", line, re.IGNORECASE) or re.match(r"^sous-sous-paragraphe ", line, re.IGNORECASE):
            save_chunk()
            current_sous_paragraphe = line
            buffer = []

        else:
            buffer.append(line)

    save_chunk()
    return chunks

def process_documents():
    source_conn = sqlite3.connect('documents.db')
    source_cursor = source_conn.cursor()

    chunks_conn = sqlite3.connect('chunks.db')
    chunks_cursor = chunks_conn.cursor()

    # Add 'section' column
    chunks_cursor.execute('''
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT,
            titre TEXT,
            section TEXT,
            contenu TEXT
        )
    ''')
    chunks_conn.commit()

    source_cursor.execute('SELECT id, nom_du_document, contenu FROM documents')
    documents = source_cursor.fetchall()

    total_chunks = 0

    for doc_id, doc_name, doc_content in documents:
        print(f"Traitement du document: {doc_name} (ID: {doc_id})")

        default_source = f"source : {doc_name}"
        document_chunks = chunk_structured_txt_with_overlap(doc_content)

        for chunk in document_chunks:
            source = chunk['source'] if chunk['source'] else default_source
            chunks_cursor.execute(
                'INSERT INTO chunks (source, titre, section, contenu) VALUES (?, ?, ?, ?)',
                (source, chunk['titre'], chunk['section'], chunk['contenu'])
            )

        chunks_conn.commit()
        print(f"  {len(document_chunks)} chunks créés pour ce document")
        total_chunks += len(document_chunks)

    source_conn.close()
    chunks_conn.close()

    print(f"\nTraitement terminé. Total de chunks créés: {total_chunks}")
    print("Les chunks ont été sauvegardés dans la base de données: chunks.db")

if __name__ == "__main__":
    process_documents()
