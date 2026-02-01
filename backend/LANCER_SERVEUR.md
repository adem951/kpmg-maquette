## 🚀 Démarrage du Serveur Backend

Ouvrez PowerShell dans le dossier `backend` et exécutez :

```powershell
.\env_market\Scripts\python.exe main.py
```

Ou double-cliquez sur `start_server.bat`

Le serveur démarrera sur **http://localhost:8000**

### Vérification

Une fois démarré, vous devriez voir :
```
⚠️ TAVILY_API_KEY non définie - Mode mock activé
⚠️ OPENAI_API_KEY non définie - Mode mock activé
⚠️ MongoDB non disponible - Mode mémoire
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Test Rapide

Dans un autre terminal :
```powershell
curl http://localhost:8000/health
```

Vous devriez obtenir une réponse JSON avec le statut du serveur.
