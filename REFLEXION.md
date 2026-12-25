# Réflexion

## TP2 — Git et GitHub

1. **Quel est le meilleur des 3 modèles ? Peut-on le prouver ?**
   On peut au moins retrouver chaque essai : `git log --oneline` montre trois commits
   distincts (Essai 1, Essai 2, Essai 3), chacun avec un message qui dit ce qui a changé.
   En revanche Git ne garde pas les scores : la preuve chiffrée viendra avec MLflow.

2. **Peut-on redonner exactement le modèle de l'Essai 1 ?**
   Oui, en revenant au code de ce commit : `git checkout <commit> -- churn_model.ipynb`,
   puis en relançant le notebook. `model.pkl` n'est pas versionné (il est dans le
   `.gitignore`), il faut donc le régénérer.

3. **Un camarade peut-il reproduire notre travail sur une autre machine ?**
   Oui pour le code et les données : `git clone` donne une copie identique du dépôt,
   avec tout l'historique. L'environnement (versions de Python et des bibliothèques)
   n'est pas encore garanti.

## TP3 — Suivi des expériences avec MLflow

1. **Quel est le meilleur modèle ? Peut-on le prouver ?**
   Oui. Chaque essai est un run MLflow avec ses paramètres et ses quatre métriques.
   En triant les runs par f1 (dans l'interface ou avec `lire_runs.py`), on voit que
   `essai-1` et `essai-3` sont à égalité (f1 = 0.889) et que `essai-2` est le plus
   faible (f1 = 0.333). À performance égale on garde le plus simple : `essai-3`,
   qui n'utilise pas la colonne salaire.

2. **Peut-on redonner exactement le modèle de l'Essai 1 ?**
   Oui. Chaque run conserve son propre modèle :
   `mlflow.sklearn.load_model("runs:/<run_id>/model")` le recharge sans réentraîner
   (c'est ce que fait `charger_modele.py`).

3. **Un camarade peut-il reproduire notre travail sur une autre machine ?**
   En partie. Le code est dans Git, et chaque run garde ses paramètres et les versions
   des bibliothèques (requirements.txt du run). Mais `mlflow.db` et `mlruns/` restent
   sur notre poste, et l'environnement identique n'est pas encore garanti : c'est le
   rôle de Docker.

## TP4 — Registry de modèles et API FastAPI

1. **Comment désigner officiellement le modèle à utiliser ?**
   Avec l'alias `champion` du Registry : `models:/churn-model@champion` pointe vers la
   version choisie, et on peut le déplacer en une ligne (`deplacer_alias.py`).

2. **Comment une application peut-elle utiliser le modèle ?**
   En envoyant une requête web à l'API : `POST /predict` avec le client en JSON.
   La réponse contient la prédiction (`churn`) et un message. L'application n'a besoin
   de connaître ni scikit-learn, ni MLflow.

3. **Que se passe-t-il quand on change de champion ?**
   On déplace l'alias puis on redémarre l'API : ni le code de l'API, ni celui des
   applications clientes ne change.

## TP5 — Docker et Docker Compose

1. **Différence entre une image et un conteneur ?**
   L'image est un modèle figé (système, Python, bibliothèques, code, modèle). Le
   conteneur est une instance de cette image qui tourne. On peut lancer plusieurs
   conteneurs à partir de la même image.

2. **Pourquoi copier `requirements.txt` et installer les bibliothèques avant `app.py` ?**
   Pour profiter du cache de Docker : les bibliothèques changent rarement, le code
   souvent. Modifier `app.py` ne relance donc pas le `pip install`.

3. **Que se passe-t-il si on oublie `-p` dans `docker run` ?**
   L'API tourne dans le conteneur mais aucun port n'est publié sur le poste :
   `http://localhost:8000` ne répond pas.

4. **Pourquoi `http://mlflow:5000` et pas `http://localhost:5000` dans Compose ?**
   Dans un conteneur, `localhost` est le conteneur lui-même. Compose crée un réseau où
   chaque service est joignable par son nom (d'où aussi `--allowed-hosts` côté MLflow).

5. **`docker compose down` ou `docker compose down -v` ?**
   `down` supprime conteneurs et réseau mais garde le volume `mlflow-data` (runs et
   Registry conservés). `down -v` supprime aussi le volume : il faut réenregistrer le
   modèle.

6. **Pourquoi le modèle est hors de Git alors que le Dockerfile y est ?**
   Le Dockerfile est du code source texte. Le modèle est un binaire régénérable
   (`exporter_modele.py`) : il se gère dans le Registry MLflow, pas dans Git.

7. **Pourquoi travailler sur `tp5-docker-compose` plutôt que sur `develop` ?**
   `develop` doit rester stable : la branche du TP isole les essais et on ne fusionne
   dans `develop` qu'un travail terminé et vérifié.
