# 🚀 Guide de Démarrage Rapide - Historique des Conversations

## ⚡ Installation Express (5 minutes)

### 1️⃣ Installation (optionnel si déjà fait)

```powershell
# Installer les dépendances frontend (si pas déjà fait)
npm install

# Aucune nouvelle dépendance Python requise (pymongo déjà dans requirements.txt)
```

### 2️⃣ Configuration MongoDB (OPTIONNEL)

**Option A: Sans MongoDB (Mode Mémoire)**
- ✅ Aucune configuration nécessaire
- ✅ Fonctionne immédiatement
- ⚠️ Données perdues au redémarrage

**Option B: Avec MongoDB Local**
```powershell
# Télécharger MongoDB Community: https://www.mongodb.com/try/download/community
# Ou utiliser chocolatey:
choco install mongodb

# Ajouter dans backend/.env:
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=kpmg_market_analysis
```

**Option C: MongoDB Atlas (Cloud Gratuit)**
1. Créer compte sur https://www.mongodb.com/cloud/atlas
2. Créer un cluster gratuit
3. Obtenir la connection string
4. Ajouter dans `backend/.env`:
```
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority
MONGODB_DATABASE=kpmg_market_analysis
```

### 3️⃣ Démarrage

**Terminal 1 - Backend:**
```powershell
cd backend
.\env_market\Scripts\activate
python main.py
```

Vous devriez voir:
```
✅ MongoDB connecté: kpmg_market_analysis
# OU
⚠️ MongoDB non disponible - Mode mémoire
```

**Terminal 2 - Frontend:**
```powershell
npm start
```

L'application s'ouvre sur http://localhost:3000

### 4️⃣ Test Rapide (2 minutes)

1. **Créer une conversation:**
   - Tapez: "Analyse du marché des véhicules électriques"
   - Attendez la réponse
   - ✅ Backend affiche: `💾 Conversation sauvegardée`

2. **Voir l'historique:**
   - Cliquez sur "Historique" dans la navigation
   - Votre conversation apparaît!

3. **Tester la recherche:**
   - Tapez "véhicules" dans la barre de recherche
   - Les résultats se filtrent instantanément

4. **Restaurer une conversation:**
   - Cliquez sur une conversation dans l'historique
   - L'analyse complète s'affiche à droite

**🎉 C'est tout ! L'historique fonctionne !**

---

## 🎯 Utilisation Rapide

### Créer des Conversations
- Utilisez le ChatBox normalement
- Chaque conversation est automatiquement sauvegardée

### Consulter l'Historique
- Cliquez sur **"Historique"** en haut
- Toutes vos conversations s'affichent

### Rechercher
- Tapez dans la barre de recherche
- Recherche en temps réel (pas besoin d'Entrée)

### Filtrer
- **Tout**: Toutes les conversations
- **Avec sources**: Seulement avec sources web
- **Avec datasets**: Seulement avec données quantitatives

### Restaurer
- Clic sur une conversation
- Revient au Dashboard avec l'analyse complète

### Supprimer
- Clic sur 🗑️
- Confirmer

---

## 📊 Vérifications

### Backend OK si:
- ✅ Serveur démarre sans erreur
- ✅ Message MongoDB (connecté OU mode mémoire)
- ✅ http://localhost:8000/health répond

### Frontend OK si:
- ✅ Application s'ouvre
- ✅ ChatBox fonctionne
- ✅ Bouton "Historique" visible
- ✅ Aucune erreur console (F12)

### Historique OK si:
- ✅ Conversations apparaissent après création
- ✅ Recherche fonctionne
- ✅ Filtres fonctionnent
- ✅ Statistiques affichées
- ✅ Restauration fonctionne

---

## 🐛 Problèmes Courants

### "Impossible de charger l'historique"
➡️ Vérifier que le backend tourne (http://localhost:8000/health)

### Les conversations ne se sauvegardent pas
➡️ Vérifier les logs backend pour messages d'erreur
➡️ Mode mémoire devrait fonctionner même sans MongoDB

### Historique vide après redémarrage
➡️ Normal en mode mémoire (sans MongoDB)
➡️ Configurer MongoDB pour persistance

### Erreur CORS
➡️ Vérifier que frontend = http://localhost:3000
➡️ Vérifier FRONTEND_URL dans backend/.env

---

## 📚 Documentation Complète

- **Architecture & Détails**: `HISTORIQUE_README.md`
- **Tests Complets**: `TESTS_HISTORIQUE.md`  
- **Résumé d'Implémentation**: `IMPLEMENTATION_SUMMARY.md`

---

## ✨ Fonctionnalités Disponibles

- ✅ Sauvegarde automatique
- ✅ Historique chronologique
- ✅ Recherche en temps réel
- ✅ Filtres intelligents
- ✅ Statistiques
- ✅ Restauration complète
- ✅ Suppression
- ✅ Chargement progressif
- ✅ Session utilisateur
- ✅ Persistance (avec MongoDB)

---

**🎉 Profitez de votre nouvel historique de conversations !**
