# ===== client_k8s.py : envoyer des requêtes à l'API et afficher les réponses =====
import sys          # lire l'adresse donnée dans la commande
import requests     # envoyer des requêtes HTTP

# 1. Adresse de l'API : premier argument de la commande (ex. http://127.0.0.1:53712)
url = sys.argv[1]

# 2. Un client fictif, avec les mêmes champs que dans app.py
customer = {"age": 35, "salaire": 2500, "abonnement": "Standard",
            "anciennete": 1, "consommation": 10}

# 3. Envoyer 20 requêtes. Chaque requests.post ouvre une nouvelle connexion :
#    le Service peut donc choisir un Pod différent à chaque fois.
for i in range(20):
    r = requests.post(url + "/predict", json=customer)
    print(i + 1, r.status_code, r.json())
