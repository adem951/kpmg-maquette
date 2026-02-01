"""
Service de gestion de l'historique des conversations
Stockage MongoDB pour la persistance des conversations utilisateur-chatbot
"""

from typing import List, Dict, Optional
from datetime import datetime
from pymongo import MongoClient, DESCENDING
from pymongo.errors import ConnectionFailure
import os
from dotenv import load_dotenv

load_dotenv()


class ConversationService:
    """Service pour gérer l'historique des conversations"""
    
    def __init__(self):
        """Initialise la connexion MongoDB"""
        mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        database_name = os.getenv("MONGODB_DATABASE", "kpmg_market_analysis")
        
        try:
            self.client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
            # Test de connexion
            self.client.admin.command('ping')
            self.db = self.client[database_name]
            self.conversations = self.db.conversations
            
            # Créer un index sur la date pour tri et recherche rapide
            self.conversations.create_index([("created_at", DESCENDING)])
            self.conversations.create_index([("session_id", 1)])
            
            print(f"✅ MongoDB connecté: {database_name}")
            self.is_available = True
            
        except ConnectionFailure as e:
            print(f"⚠️ MongoDB non disponible: {e}")
            print("📝 L'historique sera stocké en mémoire (non persistant)")
            self.is_available = False
            self.memory_storage = []  # Stockage en mémoire de secours
    
    async def save_conversation(
        self,
        session_id: str,
        user_message: str,
        bot_response: str,
        sources: List[Dict] = None,
        datasets: List[Dict] = None,
        charts: List[Dict] = None
    ) -> Dict:
        """
        Sauvegarde une conversation
        
        Args:
            session_id: Identifiant de la session utilisateur
            user_message: Message de l'utilisateur
            bot_response: Réponse du chatbot
            sources: Sources utilisées pour la réponse
            datasets: Datasets trouvés
            charts: Graphiques générés
            
        Returns:
            Dict contenant l'ID de la conversation sauvegardée
        """
        conversation = {
            "session_id": session_id,
            "user_message": user_message,
            "bot_response": bot_response,
            "sources": sources or [],
            "datasets": datasets or [],
            "charts": charts or [],
            "created_at": datetime.now(),
            "metadata": {
                "sources_count": len(sources) if sources else 0,
                "datasets_count": len(datasets) if datasets else 0,
                "charts_count": len(charts) if charts else 0
            }
        }
        
        if self.is_available:
            result = self.conversations.insert_one(conversation)
            conversation["_id"] = str(result.inserted_id)
            print(f"💾 Conversation sauvegardée: {result.inserted_id}")
        else:
            # Stockage en mémoire
            conversation["_id"] = f"mem_{len(self.memory_storage)}"
            self.memory_storage.append(conversation)
            print(f"💾 Conversation en mémoire: {conversation['_id']}")
        
        return conversation
    
    async def get_conversation_history(
        self,
        session_id: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict]:
        """
        Récupère l'historique des conversations
        
        Args:
            session_id: Filtre par session (optionnel)
            limit: Nombre maximum de conversations à retourner
            
        Returns:
            Liste des conversations triées par date (plus récentes en premier)
        """
        if self.is_available:
            query = {"session_id": session_id} if session_id else {}
            cursor = self.conversations.find(query).sort("created_at", DESCENDING).limit(limit)
            
            conversations = []
            for conv in cursor:
                conv["_id"] = str(conv["_id"])
                # Convertir datetime en ISO string pour JSON
                conv["created_at"] = conv["created_at"].isoformat()
                conversations.append(conv)
            
            print(f"📚 {len(conversations)} conversations récupérées")
            return conversations
        else:
            # Retourner depuis mémoire
            filtered = [c for c in self.memory_storage if not session_id or c["session_id"] == session_id]
            sorted_convs = sorted(filtered, key=lambda x: x["created_at"], reverse=True)[:limit]
            
            # Convertir datetime en ISO string si nécessaire
            result = []
            for conv in sorted_convs:
                conv_copy = conv.copy()
                if isinstance(conv_copy["created_at"], datetime):
                    conv_copy["created_at"] = conv_copy["created_at"].isoformat()
                result.append(conv_copy)
            
            return result
    
    async def get_recent_conversations(self, limit: int = 10) -> List[Dict]:
        """
        Récupère les conversations les plus récentes (toutes sessions confondues)
        
        Args:
            limit: Nombre de conversations à retourner
            
        Returns:
            Liste des conversations récentes
        """
        return await self.get_conversation_history(limit=limit)
    
    async def search_conversations(
        self,
        search_query: str,
        limit: int = 20
    ) -> List[Dict]:
        """
        Recherche dans l'historique des conversations
        
        Args:
            search_query: Texte à rechercher
            limit: Nombre maximum de résultats
            
        Returns:
            Liste des conversations correspondantes
        """
        if self.is_available:
            # Recherche texte dans user_message et bot_response
            query = {
                "$or": [
                    {"user_message": {"$regex": search_query, "$options": "i"}},
                    {"bot_response": {"$regex": search_query, "$options": "i"}}
                ]
            }
            
            cursor = self.conversations.find(query).sort("created_at", DESCENDING).limit(limit)
            
            conversations = []
            for conv in cursor:
                conv["_id"] = str(conv["_id"])
                conv["created_at"] = conv["created_at"].isoformat()
                conversations.append(conv)
            
            print(f"🔍 {len(conversations)} conversations trouvées pour '{search_query}'")
            return conversations
        else:
            # Recherche en mémoire
            results = [
                c for c in self.memory_storage
                if search_query.lower() in c["user_message"].lower()
                or search_query.lower() in c["bot_response"].lower()
            ]
            sorted_results = sorted(results, key=lambda x: x["created_at"], reverse=True)[:limit]
            
            # Convertir datetime en ISO string si nécessaire
            result = []
            for conv in sorted_results:
                conv_copy = conv.copy()
                if isinstance(conv_copy["created_at"], datetime):
                    conv_copy["created_at"] = conv_copy["created_at"].isoformat()
                result.append(conv_copy)
            
            return result
    
    async def delete_conversation(self, conversation_id: str) -> bool:
        """
        Supprime une conversation
        
        Args:
            conversation_id: ID de la conversation à supprimer
            
        Returns:
            True si la suppression a réussi
        """
        if self.is_available:
            from bson.objectid import ObjectId
            result = self.conversations.delete_one({"_id": ObjectId(conversation_id)})
            print(f"🗑️ Conversation {conversation_id} supprimée: {result.deleted_count > 0}")
            return result.deleted_count > 0
        else:
            # Suppression en mémoire
            initial_len = len(self.memory_storage)
            self.memory_storage = [c for c in self.memory_storage if c["_id"] != conversation_id]
            return len(self.memory_storage) < initial_len
    
    async def get_statistics(self, session_id: Optional[str] = None) -> Dict:
        """
        Récupère des statistiques sur les conversations
        
        Args:
            session_id: Filtre par session (optionnel)
            
        Returns:
            Dictionnaire avec statistiques
        """
        if self.is_available:
            query = {"session_id": session_id} if session_id else {}
            
            total_conversations = self.conversations.count_documents(query)
            
            # Agrégation pour statistiques
            pipeline = [
                {"$match": query} if session_id else {"$match": {}},
                {
                    "$group": {
                        "_id": None,
                        "total_sources": {"$sum": "$metadata.sources_count"},
                        "total_datasets": {"$sum": "$metadata.datasets_count"},
                        "total_charts": {"$sum": "$metadata.charts_count"}
                    }
                }
            ]
            
            result = list(self.conversations.aggregate(pipeline))
            stats = result[0] if result else {
                "total_sources": 0,
                "total_datasets": 0,
                "total_charts": 0
            }
            
            return {
                "total_conversations": total_conversations,
                "total_sources": stats["total_sources"],
                "total_datasets": stats["total_datasets"],
                "total_charts": stats["total_charts"]
            }
        else:
            # Statistiques en mémoire
            filtered = [c for c in self.memory_storage if not session_id or c["session_id"] == session_id]
            
            return {
                "total_conversations": len(filtered),
                "total_sources": sum(c["metadata"]["sources_count"] for c in filtered),
                "total_datasets": sum(c["metadata"]["datasets_count"] for c in filtered),
                "total_charts": sum(c["metadata"]["charts_count"] for c in filtered)
            }
