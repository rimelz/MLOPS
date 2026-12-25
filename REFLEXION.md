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

## TP6 — CI/CD : GitHub Actions puis Jenkins

1. **Différence entre CI et CD ?**
   La CI vérifie automatiquement chaque modification (installation, entraînement,
   tests, construction). La CD produit automatiquement ce qui est livré : ici l'image
   Docker publiée dans GHCR.

2. **Pourquoi le pipeline entraîne-t-il le modèle au lieu de le prendre dans Git ?**
   `model/` est dans le `.gitignore` : le runner ne reçoit que le contenu du dépôt.
   `entrainer_ci.py` (avec `random_state=42`) recrée un modèle identique à chaque
   exécution et prouve que le projet se reconstruit de zéro.

3. **À quoi sert `needs: tests` ?**
   Le job `image` ne démarre que si le job `tests` est vert : aucune image cassée
   n'est construite ni publiée.

4. **Pourquoi publier uniquement depuis `develop` ?**
   `develop` contient la version validée. Les branches de TP servent à essayer : on y
   teste et on construit, sans remplir le registre ni écraser l'étiquette `latest`.

5. **Pourquoi GitHub ne peut-il pas appeler `http://localhost:8080` ? Rôle de ngrok ?**
   `localhost`, pour GitHub, c'est GitHub lui-même ; notre poste n'a pas d'adresse
   publique. ngrok ouvre un tunnel sortant et donne une adresse https publique qui
   renvoie vers le port 8080 du poste.

6. **Qu'est-ce qu'un webhook ?**
   Un appel HTTP que GitHub envoie à une adresse quand un événement se produit (un
   push). Jenkins est prévenu tout de suite, sans interroger GitHub toutes les cinq
   minutes pour rien.

7. **Pourquoi le jeton est-il dans Credentials et pas dans le Jenkinsfile ?**
   Le Jenkinsfile est versionné et public : le jeton y serait lisible et resterait dans
   l'historique. Dans Credentials il est chiffré, injecté seulement pendant l'étape qui
   en a besoin et masqué dans les journaux.

8. **Pourquoi monter le socket Docker dans Jenkins ? Quel risque ?**
   Le conteneur n'a que le client Docker : le socket lui permet de piloter le moteur du
   poste pour `docker build`. Mais tout pipeline obtient alors le contrôle complet de
   Docker sur le poste : à réserver à un poste personnel et à nos propres dépôts.

9. **Deux différences entre GitHub Actions et Jenkins ?**
   GitHub Actions tourne dans le cloud de GitHub sans rien installer, Jenkins
   s'installe et se maintient soi-même. Actions se déclenche nativement sur un push,
   Jenkins a besoin d'une adresse joignable (webhook + ngrok). Le pipeline est un YAML
   d'un côté, un Jenkinsfile (Groovy) de l'autre.

## TP7 — Kubernetes

1. **Pod ou Deployment ?**
   Un Pod est une unité d'exécution (un ou plusieurs conteneurs, une adresse IP). Un
   Deployment est un contrôleur qui crée les Pods à partir d'un modèle, garde le nombre
   voulu, les remplace en cas de panne et gère les mises à jour. Un Pod seul supprimé
   n'est jamais recréé (vérifié avec `k8s/demo/pod.yaml`), d'où l'usage du Deployment.

2. **Sonde readiness ou liveness ?**
   readiness décide si le Pod reçoit du trafic : en cas d'échec il est retiré du
   Service mais pas redémarré (Pod `Running` mais `READY 0/1`). liveness décide si le
   conteneur est vivant : après plusieurs échecs, le kubelet le redémarre.

3. **Pourquoi un Service alors que chaque Pod a une IP ?**
   L'IP d'un Pod change à chaque recréation et il y a plusieurs Pods. Le Service donne
   une adresse et un nom stables et répartit les requêtes entre les Pods prêts (les 20
   requêtes de `client_k8s.py` se répartissent entre les deux Pods).

4. **Comment le Service choisit-il les Pods ?**
   Par son selector (`app: churn-api`) : il envoie le trafic aux Pods qui portent ce
   label et dont la sonde readiness est bonne. Si aucun label ne correspond, le Service
   n'a aucun endpoint et les requêtes échouent.

5. **On modifie `MODEL_URI` dans le ConfigMap puis on l'applique : effet ?**
   Aucun sur les Pods déjà lancés : ils lisent leurs variables au démarrage. Il faut
   les recréer avec `kubectl rollout restart deployment/churn-api` (c'est ainsi que la
   panne `modele_inexistant` est apparue en CrashLoopBackOff).

6. **Que garantit `maxUnavailable: 0` ? Cas de l'image `churn-api:9.9` ?**
   Le nombre de Pods prêts ne descend jamais sous le nombre de réplicas : un ancien Pod
   n'est arrêté que lorsqu'un nouveau est prêt. Avec 9.9 le nouveau Pod est resté en
   ImagePullBackOff, aucun ancien n'a été arrêté, le service a continué, et
   `kubectl rollout undo` a suffi.

7. **Après un `rollout undo`, quel fichier vérifier ?**
   `k8s/deployment.yaml` : `rollout undo` change le cluster, pas le fichier. Si le
   fichier contenait l'erreur, le prochain `kubectl apply` la redéploierait.

8. **`kubectl scale --replicas=4` puis `kubectl apply -f k8s/` : combien de Pods ?**
   Deux : le fichier dit `replicas: 2` et `apply` remet le cluster conforme au fichier.
   Pour en garder 4, il faut modifier le fichier.

9. **Trois apports de Kubernetes par rapport à Docker Compose ?**
   Plusieurs copies de l'API avec répartition de charge ; remplacement automatique d'un
   Pod défaillant ; mise à jour progressive sans coupure avec retour arrière (et aussi :
   sondes de santé, ressources contrôlées, plusieurs machines).

10. **requests ou limits ?**
    requests est réservé et sert au scheduler pour placer le Pod ; limits est le
    plafond. Au-delà de la limite mémoire le conteneur est arrêté (OOMKilled) puis
    redémarré ; au-delà de la limite CPU il est seulement ralenti.
