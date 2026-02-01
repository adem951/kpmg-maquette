# Historique des Conversations - Guide d'Implémentation

## 📋 Vue d'ensemble

Ce système d'historique permet de sauvegarder et de consulter toutes les conversations entre l'utilisateur et le chatbot KPMG Market Analysis.

## 🏗️ Architecture

### Backend (Python/FastAPI)

#### 1. **Service de Conversation** (`conversation_service.py`)
- Gestion de la persistance MongoDB
- Mode dégradé (mémoire) si MongoDB indisponible
- Fonctionnalités:
  - Sauvegarde automatique des conversations
  - Récupération de l'historique
  - Recherche textuelle
  - Statistiques
  - Suppression

#### 2. **Endpoints API** (ajoutés dans `main.py`)
- `GET /api/conversations/history` - Historique filtré par session
- `GET /api/conversations/recent` - Conversations récentes
- `GET /api/conversations/search?q=query` - Recherche
- `DELETE /api/conversations/{id}` - Suppression
- `GET /api/conversations/stats` - Statistiques

### Frontend (React)

#### 1. **Service API** (`conversationService.js`)
- Appels HTTP vers les endpoints backend
- Gestion des erreurs
- Fonctions exportées:
  - `getConversationHistory()`
  - `getRecentConversations()`
  - `searchConversations()`
  - `deleteConversation()`
  - `getConversationStats()`

#### 2. **Composant ConversationHistory** 
- Interface utilisateur pour l'historique
- Fonctionnalités:
  - Affichage des conversations passées
  - Recherche en temps réel
  - Filtres (toutes, avec sources, avec datasets)
  - Suppression de conversations
  - Chargement progressif (load more)
  - Sélection pour restaurer une conversation

#### 3. **Intégration dans ChatBox**
- Génération d'un `session_id` unique par utilisateur
- Sauvegarde automatique à chaque conversation
- Stockage du session_id dans localStorage

#### 4. **Intégration dans App.js**
- Bouton "Historique" dans la navigation
- Bascule entre vue Dashboard et Historique
- Restauration des conversations sélectionnées

## 🔧 Configuration

### Variables d'environnement Backend

Ajoutez dans `backend/.env`:

```env
# MongoDB (optionnel - mode mémoire si non configuré)
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=kpmg_market_analysis
```

### Installation MongoDB (Optionnel)

Si vous voulez activer la persistance complète:

```bash
# Windows
# Télécharger depuis: https://www.mongodb.com/try/download/community
# Ou utiliser MongoDB Atlas (cloud gratuit)

# Linux
sudo apt-get install mongodb

# macOS
brew install mongodb-community
```

Si MongoDB n'est pas installé, le système fonctionnera en mode mémoire (données perdues au redémarrage).

## 📦 Structure des Données

### Format d'une conversation sauvegardée:

```json
{
  "_id": "507f1f77bcf86cd799439011",
  "session_id": "session_1738452000000_abc123",
  "user_message": "Analyse du marché des VE",
  "bot_response": "Voici l'analyse...",
  "sources": [
    {
      "title": "...",
      "url": "...",
      "snippet": "..."
    }
  ],
  "datasets": [...],
  "charts": [...],
  "created_at": "2026-02-01T10:30:00",
  "metadata": {
    "sources_count": 5,
    "datasets_count": 3,
    "charts_count": 2
  }
}
```

## 🎯 Fonctionnalités Implémentées

### ✅ Sauvegarde Automatique
- Chaque conversation est automatiquement sauvegardée après traitement
- Inclut message utilisateur, réponse bot, sources, datasets et graphiques

### ✅ Affichage de l'Historique
- Liste chronologique des conversations (plus récentes en premier)
- Aperçu du message et de la réponse
- Badges indiquant le nombre de sources/datasets/graphiques

### ✅ Recherche
- Recherche textuelle en temps réel
- Recherche dans les messages utilisateur ET réponses bot

### ✅ Filtres
- Tout afficher
- Seulement avec sources
- Seulement avec datasets

### ✅ Statistiques
- Nombre total de conversations
- Nombre total de sources consultées
- Nombre total de datasets analysés

### ✅ Gestion
- Suppression de conversations
- Chargement progressif (pagination)
- Restauration d'une conversation passée

## 🚀 Utilisation

### Pour l'utilisateur:

1. **Consulter l'historique**: Cliquer sur "Historique" dans la navigation
2. **Rechercher**: Utiliser la barre de recherche
3. **Filtrer**: Cliquer sur les boutons de filtre
4. **Restaurer**: Cliquer sur une conversation pour la revoir
5. **Supprimer**: Cliquer sur l'icône 🗑️

### Session Utilisateur:

- Un `session_id` unique est généré automatiquement
- Stocké dans localStorage du navigateur
- Permet de regrouper les conversations d'un même utilisateur

## 🔄 Flux de Données

```
Utilisateur envoie message
    ↓
ChatBox (+ session_id)
    ↓
API /api/chat
    ↓
Traitement LLM + Recherche
    ↓
Sauvegarde dans MongoDB via ConversationService
    ↓
Réponse à l'utilisateur
    ↓
Historique mis à jour
```

## 📝 Notes Techniques

- **Fallback automatique**: Si MongoDB échoue, le système bascule en mode mémoire
- **Session persistante**: Le session_id survit au rechargement de la page
- **Optimisation**: Index MongoDB sur `created_at` et `session_id` pour performance
- **Format de date**: ISO 8601 pour compatibilité totale

## 🛠️ Améliorations Futures Possibles

- [ ] Export de l'historique en PDF/CSV
- [ ] Catégorisation automatique des conversations
- [ ] Favoris/épingler des conversations
- [ ] Partage de conversations
- [ ] Analytics avancées
- [ ] Multi-utilisateurs avec authentification

## 📞 Support

En cas de problème:
1. Vérifier les logs backend pour MongoDB
2. Vérifier la console navigateur pour erreurs API
3. Le mode mémoire fonctionne toujours sans MongoDB
