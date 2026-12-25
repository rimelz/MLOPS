# MLOps – Prédiction du churn client

Projet du module MLOps (Polytech Sousse) : un modèle qui prédit si un client va
résilier son abonnement (churn), suivi avec MLflow, servi par une API FastAPI,
conteneurisé avec Docker et Docker Compose.

## Branches

| Branche | Rôle |
|---------|------|
| `master` | Version finale du projet |
| `develop` | Dernière version du projet, reçoit la fusion de chaque TP |
| `tp5-docker-compose` | TP5 : conteneurisation de l'API et Docker Compose |

Convention : une branche `tpN-sujet` par TP, créée depuis `develop`, puis fusionnée
dans `develop` ; messages de commit `TPN : ...`.

## Installation

```powershell
git clone https://github.com/rimelz/MLOPS.git
cd MLOPS
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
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

