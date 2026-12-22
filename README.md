# E-commerce-site-with-AI-recommandations-

Aplicație web de tip e-commerce dezvoltată pe o arhitectură XAMPP (Apache, MySQL, PHP) și integrată cu un backend de Machine Learning în Python, care oferă căutare vizuală de produse (recunoaștere de imagine) și recomandări personalizate bazate pe comportamentul utilizatorilor.

Funcționalități Principale

• Căutare Vizuală AI (find_similar_images.py, trendyol.py): Utilizatorii pot căuta articole vestimentare similare încărcând o imagine. Motorul folosește PyTorch și Similaritatea Cosinus (Cosine Similarity) pe vectori de trăsături (embeddings) cu 512 dimensiuni.
• Motor Hibrid de Recomandări (generate_recommendations.py, precompute_similarities.py): Combină istoricul interacțiunilor utilizatorului (click-uri și achiziții ponderate cu o funcție de scădere exponențială în timp / time-decay) și propagă scorul de relevanță către produsele similare vizual.
• Pipeline ETL și Normalizare Date (generate_processed_products.py): Ingestie automată a cataloagelor multilingve de produse (Zara și Mango), incluzând conversie valutară live în USD prin API REST, traducere automată în engleză și validarea anomaliilor de preț sau categorie.
• Server API ML și Testare Automată (server_ml.py, test_api.py): Expune endpoint-urile de căutare vizuală și recomandări în format JSON pentru aplicația web PHP, însoțite de scripturi de validare a răspunsurilor API.

Tehnologii Utilizate

• Mediu Web & Bază de Date: XAMPP (Apache Web Server, MySQL, phpMyAdmin), PHP, HTML/CSS, JavaScript
• Machine Learning & Procesare Date: Python, PyTorch, Tensori, Matplotlib, Pillow (PIL)
• Integrări și API-uri: REST APIs (JSON), API curs valutar live, Traducere automată (deep-translator)

Arhitectura și Fluxul Proiectului

1. Ingestia și Preprocesarea Datelor:
	• download_*_images.py și generate_processed_products.py curăță metadatele brute ale produselor, normalizează prețurile, traduc descrierile și filtrează categoriile valide.
	• populate_products.py încarcă catalogul curățat în baza de date MySQL (administrată prin phpMyAdmin).
2. Extragerea Trăsăturilor și Precalcularea Offline:
	• create_*_embeddings.py extrage vectorii vizuali folosind un model pre-antrenat pentru modă (trendyol.py).
	• precompute_similarities.py precalculează în batch scorurile de similaritate vizuală pentru a reduce latența în timpul utilizării aplicației.
3. Servire în Timp Real și Recomandări:
	• Aplicația web găzduită pe Apache (XAMPP) comunică cu serverul Python (server_ml.py) prin cereri HTTP/JSON.
	• test_api.py verifică disponibilitatea endpoint-urilor, structura răspunsurilor și gestionarea erorilor.
