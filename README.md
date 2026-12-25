# MLOps – Prédiction du churn client

Projet du module MLOps (Polytech Sousse) : un modèle qui prédit si un client va
résilier son abonnement (churn), suivi avec MLflow, servi par une API FastAPI,
conteneurisé avec Docker, testé et publié par CI/CD, puis déployé sur Kubernetes.

## Branches

| Branche | Rôle |
|---------|------|
| `master` | Version finale du projet |
| `develop` | Dernière version du projet, reçoit la fusion de chaque TP |
| `tp5-docker-compose` | TP5 : conteneurisation de l'API et Docker Compose |
| `tp6-ci-cd` | TP6 : GitHub Actions et Jenkins |
| `tp7-kubernetes` | TP7 : manifestes Kubernetes |

Convention : une branche `tpN-sujet` par TP, créée depuis `develop`, puis fusionnée
dans `develop` ; messages de commit `TPN : ...`.

## Installation

```powershell
git clone https://github.com/rimelz/MLOPS.git
cd MLOPS
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
pip install requests jupyter
```

## TP1 – Données et modèle

`generate_data.py` génère 500 clients fictifs dans `churn_data.csv` (graine 42) :
`age`, `salaire`, `abonnement` (Basique / Standard / Premium), `anciennete`,
`consommation`, et la cible `churn` = 1 si consommation < 30 et anciennete < 2.

```powershell
python generate_data.py      # Fichier cree : (500, 6) - taux de churn : 3.8 %
jupyter notebook churn_model.ipynb
```

Le notebook entraîne un `RandomForestClassifier` (découpage 80/20) et le sauvegarde
dans `model.pkl` (hors de Git).

## TP2 – Git et GitHub

Un commit par essai, `model.pkl` et `venv/` exclus par le `.gitignore`, réponses aux
questions dans [REFLEXION.md](REFLEXION.md).

## TP3 – Suivi des expériences avec MLflow

```powershell
python train_mlflow.py       # 3 runs : essai-1, essai-2, essai-3
mlflow ui                    # http://localhost:5000
python lire_runs.py          # runs triés par f1
python charger_modele.py     # recharge le meilleur modèle depuis son run
python train_autolog.py      # bonus : autolog
```

| Run | Réglages | Colonnes | Accuracy | F1 |
|-----|----------|----------|----------|----|
| essai-1 | 100 arbres, profondeur 5 | toutes | 0.99 | 0.889 |
| essai-2 | 50 arbres, profondeur 3 | toutes | 0.96 | 0.333 |
| essai-3 | 100 arbres, profondeur 5 | sans salaire | 0.99 | 0.889 |

## TP4 – Registry de modèles et API FastAPI

```powershell
python register_model.py     # meilleur run -> churn-model v1, alias champion
python load_champion.py      # charge models:/churn-model@champion
python deplacer_alias.py     # v2 (essai-2), alias déplacé puis remis sur v1
uvicorn app:app --port 8000  # Swagger : http://localhost:8000/docs
python test_api.py           # dans un second terminal
```

| Route | Méthode | Réponse |
|-------|---------|---------|
| `/health` | GET | `{"status": "ok"}` |
| `/predict` | POST | `{"churn": 1, "message": "Le client va partir"}` |

Exemple de corps pour `/predict` :
`{"age": 35, "salaire": 2500, "abonnement": "Standard", "anciennete": 1, "consommation": 10}`.
Une donnée invalide (âge `"abc"`, abonnement `"Gold"`) est refusée avec le code 422.

## TP5 – Docker et Docker Compose

L'API lit `MLFLOW_TRACKING_URI` (défaut `sqlite:///mlflow.db`) et `MODEL_URI`
(défaut `models:/churn-model@champion`).

Image seule :

```powershell
python exporter_modele.py    # champion -> dossier model/
docker build -t churn-api:1.0 .
docker run -d -p 8000:8000 --name api churn-api:1.0
python test_api.py
docker logs api              # Modèle chargé depuis : model
docker stop api; docker rm api
```

Docker Compose (serveur MLflow + API) :

```powershell
docker compose config
docker compose up -d mlflow
python enregistrer_modele.py # modèle enregistré dans le MLflow du conteneur
docker compose up -d --build
python test_api.py
docker compose down          # down -v supprime aussi le volume mlflow-data
```

## TP6 – CI/CD : GitHub Actions puis Jenkins

Le pipeline entraîne lui-même le modèle (`entrainer_ci.py`, `random_state=42`) puis
lance les tests automatiques (`test_ci.py`, avec `TestClient`, sans serveur) :

```powershell
pip install -r requirements-dev.txt
python entrainer_ci.py
pytest test_ci.py -v         # 4 passed
```

**GitHub Actions** (`.github/workflows/ci.yml`) : à chaque push sur `develop` ou `tp*`,
job `tests` (installation, entraînement, pytest, artefact `modele`) puis job `image`
(`needs: tests`) qui construit l'image ; sur `develop`, elle est publiée dans GHCR
(`ghcr.io/rimelz/churn-api:latest` et `:<sha>`).

```powershell
docker pull ghcr.io/rimelz/churn-api:latest
docker run --rm -d -p 8000:8000 --name api-ghcr ghcr.io/rimelz/churn-api:latest
python test_api.py
docker stop api-ghcr
```

**Jenkins** (`jenkins/` et `Jenkinsfile`) : serveur Jenkins dans Docker avec Python,
client Docker et plugins (Pipeline, GitHub, Docker Pipeline, Blue Ocean) ; job
multibranche `churn-api` (filtre `develop tp*`), identifiant `github-pat` dans
Credentials, webhook GitHub via ngrok (`https://<adresse>.ngrok-free.app/github-webhook/`).
Stages : Installer, Entrainer, Tests, Image Docker, Publier sur GHCR (sur `develop`,
étiquette `jenkins-<n>`).

```powershell
cd jenkins
docker compose up -d --build # http://localhost:8080
ngrok http 8080              # dans un second terminal
```

## TP7 – Kubernetes

Manifestes dans `k8s/` (le Pod d'essai est dans `k8s/demo/`, hors de `kubectl apply -f k8s/`) :

| Fichier | Objet |
|---------|-------|
| `k8s/demo/pod.yaml` | Pod seul `churn-pod` (non recréé après suppression) |
| `k8s/configmap.yaml` | ConfigMap `churn-config` (`MODEL_URI=model`) |
| `k8s/deployment.yaml` | Deployment `churn-api` : 2 réplicas, RollingUpdate, sondes readiness/liveness, requests/limits |
| `k8s/service.yaml` | Service `churn-api` NodePort 30080 |

```powershell
minikube start --driver=docker --cpus=2 --memory=2200
kubectl create namespace churn
kubectl config set-context --current --namespace=churn
docker tag churn-api:1.0 churn-api:2.0
minikube image load churn-api:1.0
minikube image load churn-api:2.0
kubectl apply -f k8s/
kubectl rollout status deployment/churn-api
minikube service churn-api -n churn --url      # terminal 1, laisser ouvert
python client_k8s.py http://127.0.0.1:<port>   # terminal 2 : 20 requêtes
kubectl logs -l app=churn-api --prefix --tail=-1 | Select-String "POST /predict" | Group-Object { $_.Line.Split(" ")[0] } | Format-Table Name,Count
```

Mise à jour et retour arrière, mise à l'échelle :

```powershell
kubectl set image deployment/churn-api api=churn-api:9.9   # mise à jour ratée
kubectl rollout undo deployment/churn-api                  # retour à 2.0
kubectl scale deployment/churn-api --replicas=4
kubectl apply -f k8s/                                      # retour à 2 (le fichier fait foi)
kubectl delete namespace churn; minikube stop              # nettoyage
```
