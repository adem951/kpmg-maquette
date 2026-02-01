# 📊 KPMG Market Analysis - Guide de Test de l'Historique

## ✅ Checklist de Test

### 1. Démarrage du Backend

```powershell
cd backend
.\env_market\Scripts\activate
python main.py
```

**Vérifications:**
- [ ] Le serveur démarre sur http://localhost:8000
- [ ] Message MongoDB visible (✅ connecté OU ⚠️ mode mémoire)
- [ ] Endpoint accessible: http://localhost:8000/health

### 2. Démarrage du Frontend

```powershell
cd ..
npm start
```

**Vérifications:**
- [ ] Application ouvre sur http://localhost:3000
- [ ] ChatBox s'affiche correctement
- [ ] Aucune erreur console

### 3. Test des Conversations

#### Test 1: Créer des conversations

1. Dans le ChatBox, envoyez: `"Analyse du marché des véhicules électriques"`
2. Attendez la réponse complète
3. Vérifiez les logs backend: `💾 Conversation sauvegardée`
4. Envoyez 2-3 autres questions

**Questions suggérées:**
- "Marché du e-commerce en France"
- "Tendances du secteur de la santé digitale"
- "Analyse du marché des énergies renouvelables"

**Vérifications:**
- [ ] Chaque conversation affiche une confirmation
- [ ] Les sources/datasets sont affichés
- [ ] Backend log confirme la sauvegarde

#### Test 2: Consulter l'historique

1. Cliquez sur le bouton "Historique" dans la navigation
2. L'historique doit s'afficher

**Vérifications:**
- [ ] Les conversations apparaissent (plus récente en premier)
- [ ] Timestamp correct (format "Il y a X jours" ou heure)
- [ ] Aperçu du message et de la réponse visible
- [ ] Badges de métadonnées (sources, datasets, charts)
- [ ] Statistiques affichées en haut

#### Test 3: Recherche dans l'historique

1. Dans la barre de recherche, tapez un mot-clé (ex: "véhicules")
2. Les résultats se filtrent en temps réel

**Vérifications:**
- [ ] Filtre instantané (sans appuyer sur Entrée)
- [ ] Résultats pertinents
- [ ] Message "Aucune conversation trouvée" si rien ne correspond

#### Test 4: Filtres

1. Cliquez sur "Avec sources"
2. Seules les conversations avec sources s'affichent
3. Testez "Avec datasets"

**Vérifications:**
- [ ] Filtre "Tout" affiche toutes les conversations
- [ ] Filtre "Avec sources" n'affiche que celles avec sources > 0
- [ ] Filtre "Avec datasets" n'affiche que celles avec datasets > 0
- [ ] Bouton actif est visuellement distinct

#### Test 5: Restaurer une conversation

1. Cliquez sur une conversation dans l'historique
2. L'application doit revenir au Dashboard
3. L'analyse s'affiche dans le panneau de droite

**Vérifications:**
- [ ] Vue bascule de Historique → Dashboard
- [ ] Analyse qualitative affichée
- [ ] Sources visibles
- [ ] Datasets affichés dans l'onglet Quantitative
- [ ] Graphiques présents si disponibles

#### Test 6: Suppression

1. Dans l'historique, cliquez sur l'icône 🗑️ d'une conversation
2. Confirmez la suppression

**Vérifications:**
- [ ] Popup de confirmation s'affiche
- [ ] Conversation disparaît après confirmation
- [ ] Statistiques mises à jour
- [ ] Pas d'erreur console

#### Test 7: Chargement progressif

1. Créez plus de 10 conversations (si pas déjà fait)
2. Vérifiez si le bouton "Charger plus" apparaît
3. Cliquez dessus

**Vérifications:**
- [ ] Bouton "Charger plus" visible si > 10 conversations
- [ ] 10 conversations supplémentaires se chargent
- [ ] Pas de doublons

### 4. Test Session ID

Ouvrez la console navigateur (F12) et vérifiez:

```javascript
localStorage.getItem('kpmg_session_id')
```

**Vérifications:**
- [ ] Un session_id est présent
- [ ] Format: `session_1738452000000_abc123`
- [ ] Persiste après rechargement de la page
- [ ] Toutes les nouvelles conversations utilisent le même session_id

### 5. Test Persistance (MongoDB uniquement)

Si MongoDB est configuré:

1. Créez quelques conversations
2. Redémarrez le backend (`Ctrl+C` puis relancer)
3. Rechargez le frontend
4. Consultez l'historique

**Vérifications:**
- [ ] Les conversations sont toujours présentes
- [ ] Aucune perte de données
- [ ] Statistiques correctes

### 6. Test Mode Mémoire (Sans MongoDB)

Si MongoDB N'EST PAS configuré:

1. Vérifiez les logs backend: `⚠️ MongoDB non disponible - Mode mémoire`
2. Créez des conversations
3. Consultez l'historique (fonctionne normalement)
4. Redémarrez le backend
5. Rechargez le frontend

**Vérifications:**
- [ ] Message de warning au démarrage
- [ ] Historique fonctionne pendant la session
- [ ] Historique vide après redémarrage (normal en mode mémoire)

### 7. Test des API Endpoints

Avec un outil comme Postman ou curl:

```powershell
# Récupérer l'historique
curl http://localhost:8000/api/conversations/recent?limit=5

# Rechercher
curl "http://localhost:8000/api/conversations/search?q=marché&limit=10"

# Statistiques
curl http://localhost:8000/api/conversations/stats
```

**Vérifications:**
- [ ] Endpoints répondent avec 200 OK
- [ ] JSON valide retourné
- [ ] Données cohérentes

## 🐛 Résolution de Problèmes Courants

### Problème: "Impossible de charger l'historique"

**Solution:**
1. Vérifier que le backend tourne
2. Vérifier la console navigateur pour erreurs CORS
3. Vérifier les logs backend

### Problème: Les conversations ne se sauvegardent pas

**Solution:**
1. Vérifier que `session_id` est bien envoyé (console réseau)
2. Vérifier les logs backend pour erreurs MongoDB
3. Mode mémoire devrait fonctionner même sans MongoDB

### Problème: Statistiques à zéro

**Solution:**
1. Créer au moins une conversation
2. Attendre la sauvegarde complète (message ✅)
3. Rafraîchir l'historique

### Problème: Erreur CORS

**Solution:**
1. Vérifier `FRONTEND_URL` dans `.env` backend
2. Redémarrer le backend
3. Vérifier que le frontend tourne sur http://localhost:3000

## 📊 Résultats Attendus

Après tous les tests:

- ✅ Au moins 5-10 conversations dans l'historique
- ✅ Recherche et filtres fonctionnels
- ✅ Restauration de conversations OK
- ✅ Suppression fonctionne
- ✅ Statistiques correctes
- ✅ Aucune erreur console
- ✅ Performance fluide

## 📝 Notes

- Les tests en mode mémoire sont suffisants pour valider la fonctionnalité
- MongoDB apporte la persistance mais n'est pas obligatoire pour tester
- Le session_id permet de grouper les conversations d'un utilisateur
- L'interface doit rester responsive même avec beaucoup de conversations

## ✅ Validation Finale

Si tous les tests passent:
- L'historique des conversations est **pleinement fonctionnel** ✨
- Prêt pour démonstration et utilisation en production
