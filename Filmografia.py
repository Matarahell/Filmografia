import sqlite3
import requests
import streamlit as st

# 1. LA TUA CHIAVE API OMDb (Già configurata!)
OMDB_API_KEY = "82303f7b"

# 2. Connessione al database SQLite (versione v2 aggiornata)
conn = sqlite3.connect("cinemateca_v2.db", check_same_thread=False)
cursor = conn.cursor()

# Crea la tabella completa con tutti i campi necessari
cursor.execute('''
    CREATE TABLE IF NOT EXISTS film (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titolo TEXT NOT NULL,
        regista TEXT,
        genere TEXT,
        posizione TEXT NOT NULL,
        url_locandina TEXT
    )
''')
conn.commit()

# Configurazione della pagina grafica
st.set_page_config(page_title="Cinemateca Personale", page_icon="🎬", layout="wide")
st.title("🎬 Il Mio Database dei Film")
st.markdown("Gestisci, cerca, modifica ed elimina i film della tua collezione fisica.")

# Recuperiamo la lista aggiornata di tutti i film per i menu a tendina
cursor.execute("SELECT id, titolo FROM film ORDER BY titolo ASC")
lista_film_db = cursor.fetchall()
dizionario_film = {f"{f[1]} (ID: {f[0]})": f[0] for f in lista_film_db}

# --- BARRA LATERALE: AZIONI ---
azione = st.sidebar.selectbox("Cosa vuoi fare?", ["➕ Aggiungi Film", "✏️ Modifica Film", "❌ Elimina Film"])

# --- AZIONE: AGGIUNGI FILM ---
if azione == "➕ Aggiungi Film":
    st.sidebar.subheader("Aggiungi un Nuovo Film")
    nuovo_titolo = st.sidebar.text_input("Titolo del Film")
    nuova_posizione = st.sidebar.text_input("Posizione (es. Scaffale A, Ripiano 2)")
    modalita = st.sidebar.radio("Modalità dati:", ["Automatica (OMDb API)", "Manuale"])
    
    regista_da_salvare, genere_da_salvare, locandina_da_salvare = "", "", ""
    if modalita == "Manuale":
        regista_da_salvare = st.sidebar.text_input("Regista")
        genere_da_salvare = st.sidebar.text_input("Genere")
        locandina_da_salvare = st.sidebar.text_input("URL Immagine Locandina")

    if st.sidebar.button("Salva Film"):
        if nuovo_titolo and nuova_posizione:
            if modalita == "Automatica (OMDb API)":
                # Sostituiamo gli spazi con %20 per internet
                titolo_formattato = nuovo_titolo.replace(" ", "%20")
                url_api = f"http://www.omdbapi.com/?t={titolo_formattato}&apikey={OMDB_API_KEY}"
                try:
                    risposta = requests.get(url_api).json()
                    if risposta.get("Response") == "True":
                        nuovo_titolo = risposta.get("Title", nuovo_titolo)
                        regista_da_salvare = risposta.get("Director", "Sconosciuto")
                        genere_da_salvare = risposta.get("Genre", "Sconosciuto")
                        locandina_da_salvare = risposta.get("Poster", "")
                    else:
                        errore_api = risposta.get("Error", "Film non trovato")
                        st.sidebar.warning(f"OMDb dice: {errore_api}. Salvato con dati vuoti.")
                        regista_da_salvare, genere_da_salvare, locandina_da_salvare = "Sconosciuto", "Sconosciuto", ""
                except Exception as e:
                    st.sidebar.error(f"Errore di rete: {e}")
            
            cursor.execute(
                "INSERT INTO film (titolo, regista, genere, posizione, url_locandina) VALUES (?, ?, ?, ?, ?)",
                (nuovo_titolo, regista_da_salvare, genere_da_salvare, nuova_posizione, locandina_da_salvare)
            )
            conn.commit()
            st.sidebar.success(f"🍿 '{nuovo_titolo}' salvato!")
            st.rerun()
        else:
            st.sidebar.error("Inserisci Titolo e Posizione!")

# --- AZIONE: MODIFICA FILM ---
elif azione == "✏️ Modifica Film":
    st.sidebar.subheader("Modifica le info di un Film")
    if dizionario_film:
        film_selezionato = st.sidebar.selectbox("Scegli il film da correggere:", list(dizionario_film.keys()))
        id_film = dizionario_film[film_selezionato]
        
        cursor.execute("SELECT titolo, regista, genere, posizione, url_locandina FROM film WHERE id = ?", (id_film,))
        dati_attuali = cursor.fetchone()
        
        mod_titolo = st.sidebar.text_input("Titolo", value=dati_attuali[0])
        mod_regista = st.sidebar.text_input("Regista", value=dati_attuali[1])
        mod_genere = st.sidebar.text_input("Genere", value=dati_attuali[2])
        mod_posizione = st.sidebar.text_input("Posizione sullo Scaffale", value=dati_attuali[3])
        mod_locandina = st.sidebar.text_input("URL Locandina", value=dati_attuali[4])
        
        if st.sidebar.button("Aggiorna Informazioni"):
            cursor.execute(
                "UPDATE film SET titolo=?, regista=?, genere=?, posizione=?, url_locandina=? WHERE id=?",
                (mod_titolo, mod_regista, mod_genere, mod_posizione, mod_locandina, id_film)
            )
            conn.commit()
            st.sidebar.success("Dati aggiornati correttamente!")
            st.rerun()
    else:
        st.sidebar.info("Il database è vuoto.")

# --- AZIONE: ELIMINA FILM ---
elif azione == "❌ Elimina Film":
    st.sidebar.subheader("Elimina un Film dal Database")
    if dizionario_film:
        film_da_cancellare = st.sidebar.selectbox("Scegli il film da rimuovere:", list(dizionario_film.keys()))
        id_canc = dizionario_film[film_da_cancellare]
        
        if st.sidebar.button("⚠️ Elimina Definitivamente"):
            cursor.execute("DELETE FROM film WHERE id = ?", (id_canc,))
            conn.commit()
            st.sidebar.success("Film rimosso dal catalogo.")
            st.rerun()
    else:
        st.sidebar.info("Il database è vuoto.")


# --- SEZIONE CENTRALE: RICERCA E VISUALIZZAZIONE ---
st.header("🔍 Cerca un Film nello Scaffale")
chiave_ricerca = st.text_input("Digita il titolo del film che stai cercando...")

if chiave_ricerca:
    cursor.execute(
        "SELECT titolo, regista, genere, posizione, url_locandina FROM film WHERE titolo LIKE ?",
        (f"%{chiave_ricerca}%",)
    )
    risultati = cursor.fetchall()

    if risultati:
        st.write(f"Trovati {len(risultati)} elementi:")
        for film in risultati:
            titolo, regista, genere, posizione, url_locandina = film
            
            col1, col2 = st.columns([3, 1])
            with col1:
                st.subheader(titolo)
                st.markdown(f"🎬 **Regista:** {regista if regista else 'Non specificato'}")
                st.markdown(f"🎭 **Genere:** {genere if genere else 'Non specificato'}")
                st.info(f"📍 **Posizione:** {posizione}")
            with col2:
                if url_locandina and url_locandina != "N/A" and url_locandina != "":
                    st.image(url_locandina, width=150)
                else:
                    st.markdown("<div style='border:1px dashed gray; padding:30px 10px; text-align:center; color:gray;'>🖼️<br>Nessuna Locandina</div>", unsafe_allow_html=True)
            st.markdown("---")
    else:
        st.warning("Nessun film trovato.")
else:
    st.write("Catalogo rapido delle posizioni:")
    for nome_film, _ in dizionario_film.items():
        cursor.execute("SELECT posizione FROM film WHERE titolo = ?", (nome_film.split(" (ID:")[0],))
        pos = cursor.fetchone()
        st.write(f"• **{nome_film.split(' (ID:')[0]}** ➔ situato in: `{pos[0] if pos else 'N/D'}`")