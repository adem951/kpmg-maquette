"""
Backend FastAPI pour l'analyse de marché KPMG
Gère les recherches Tavily, l'orchestration LLM et la préparation des données
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal, Optional, List
from datetime import datetime
import os
from dotenv import load_dotenv

# Charger les variables d'environnement depuis le fichier .env
load_dotenv()

# Import des services
from services.tavily_service import TavilyService
from services.llm_service import LLMService
from services.data_service import DataService
from services.chart_service import ChartService
from services.conversation_service import ConversationService

# Initialisation de l'application
app = FastAPI(
    title="KPMG Market Analysis API",
    description="API pour l'analyse de marché avec recherche web et génération IA",
    version="1.0.0"
)

# Configuration CORS
frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialisation des services avec variables d'environnement système
tavily_api_key = os.getenv("TAVILY_API_KEY")
openai_api_key = os.getenv("OPENAI_API_KEY")

# Avertissement si les clés ne sont pas définies
if not tavily_api_key:
    print("⚠️ TAVILY_API_KEY non définie - Mode mock activé")
if not openai_api_key:
    print("⚠️ OPENAI_API_KEY non définie - Mode mock activé")

# Initialiser les services (LLM reçoit tavily_service pour l'intégration)
from openai import OpenAI

tavily_service = TavilyService(api_key=tavily_api_key)
openai_client = OpenAI(api_key=openai_api_key) if openai_api_key else None
data_service = DataService(openai_client=openai_client)
chart_service = ChartService(api_key=openai_api_key)
llm_service = LLMService(api_key=openai_api_key, tavily_service=tavily_service, data_service=data_service)
conversation_service = ConversationService()

# Modèles Pydantic
class SearchRequest(BaseModel):
    query: str
    mode: Literal["general", "data"] = "general"
    max_results: int = 10

class AnalysisRequest(BaseModel):
    query: str
    include_web_search: bool = True

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    published_at: Optional[datetime] = None
    source_type: Literal["market_report", "news", "gov_data", "other"]
    reliability_score: int

class MarketData(BaseModel):
    labels: List[str]
    data: List[float]
    unit: str
    sources: List[str]

class AnalysisResponse(BaseModel):
    qualitative: dict
    quantitative: dict
    sources: List[SearchResult]
    generated_at: datetime


# Routes de l'API
@app.get("/")
async def root():
    """Route racine pour vérifier l'état de l'API"""
    return {
        "status": "online",
        "service": "KPMG Market Analysis API",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Vérification de l'état de santé de l'API"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "tavily": tavily_service.is_configured(),
            "llm": llm_service.is_configured(),
        }
    }

@app.post("/api/search/general")
async def search_general(request: SearchRequest):
    """
    Recherche web en mode général (contexte, tendances, acteurs)
    """
    try:
        results = await tavily_service.search(
            query=request.query,
            mode="general",
            max_results=request.max_results
        )
        return {"success": True, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/search/data")
async def search_data(request: SearchRequest):
    """
    Recherche web en mode data (chiffres, statistiques, données quantitatives)
    """
    try:
        results = await tavily_service.search(
            query=request.query,
            mode="data",
            max_results=request.max_results
        )
        return {"success": True, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
async def analyze_chat_input(request: ChatRequest):
    """
    Analyse complète : qualitative (LLM + Tavily) + quantitative (datasets + graphiques)
    """
    try:
        import asyncio
        
        # Exécuter les analyses qualitative et quantitative en parallèle
        qualitative_task = llm_service.analyze_user_input(request.message)
        quantitative_task = data_service.search_all_apis(request.message)
        
        qualitative_result, datasets = await asyncio.gather(
            qualitative_task,
            quantitative_task
        )
        
        # Générer les graphiques pour chaque dataset
        all_charts = []
        for dataset in datasets:
            try:
                charts = chart_service.analyze_dataset_for_charts(dataset, request.message)
                if charts:
                    for chart in charts:
                        chart["dataset_title"] = dataset.get("title", "")
                        chart["dataset_url"] = dataset.get("url", "")
                    all_charts.extend(charts)
                    print(f"  📊 {len(charts)} graphiques pour {dataset.get('title', '')[:50]}")
            except Exception as e:
                print(f"  ⚠️ Erreur graphiques: {e}")
                continue
        
        print(f"✅ Total: {len(all_charts)} graphiques générés")
        response_data = {
            "response": qualitative_result.get("response", ""),
            "sources": qualitative_result.get("sources", []),
            "datasets": datasets,
            "charts": all_charts
        }
        
        # Sauvegarder la conversation dans l'historique
        if request.session_id:
            try:
                await conversation_service.save_conversation(
                    session_id=request.session_id,
                    user_message=request.message,
                    bot_response=response_data["response"],
                    sources=response_data["sources"],
                    datasets=datasets,
                    charts=all_charts
                )
            except Exception as e:
                print(f"⚠️ Erreur sauvegarde conversation: {e}")
        
        return {
            "success": True,
            "response": response_data,
            "generated_at": datetime.now().isoformat()
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/datasets/search")
async def search_datasets(request: ChatRequest):
    """
    Recherche de datasets via les APIs officielles (INSEE, data.gouv.fr, etc.)
    """
    try:
        print(f"🔍 Recherche de datasets pour: {request.message}")
        
        # Rechercher via différentes APIs
        datasets_found = await data_service.search_all_apis(request.message)
        
        print(f"✅ {len(datasets_found)} datasets trouvés")
        
        # Générer les graphiques pour chaque dataset
        all_charts = []
        for dataset in datasets_found:
            try:
                charts = chart_service.analyze_dataset_for_charts(dataset, request.message)
                if charts:
                    # Ajouter le dataset_id pour associer les graphiques au dataset
                    for chart in charts:
                        chart["dataset_title"] = dataset.get("title", "")
                        chart["dataset_url"] = dataset.get("url", "")
                    all_charts.extend(charts)
                    print(f"  📊 {len(charts)} graphiques générés pour {dataset.get('title', 'dataset')[:50]}")
            except Exception as e:
                print(f"  ⚠️ Erreur graphiques pour dataset: {e}")
                continue
        
        print(f"✅ Total: {len(all_charts)} graphiques générés")
        
        return {
            "success": True,
            "datasets": datasets_found,
            "charts": all_charts,
            "count": len(datasets_found)
        }
    
    except Exception as e:
        print(f"❌ Erreur recherche datasets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/datasets/download")
async def download_dataset(request: dict):
    """
    Télécharge et parse un dataset spécifique
    """
    try:
        url = request.get("url")
        if not url:
            raise HTTPException(status_code=400, detail="URL manquante")
        
        print(f"📥 Téléchargement: {url}")
        
        # Télécharger et parser
        parsed = await data_service.download_and_parse(url)
        
        if not parsed:
            raise HTTPException(status_code=500, detail="Échec du parsing")
        
        return {
            "success": True,
            "dataset": {
                "format": parsed["format"],
                "columns": parsed["columns"],
                "preview": parsed["preview"],
                "total_rows": parsed["total_rows"],
                "url": parsed["url"]
            }
        }
    
    except Exception as e:
        print(f"❌ Erreur téléchargement: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analysis")
async def generate_analysis(request: AnalysisRequest):
    """
    Génère une analyse de marché complète avec recherche web et LLM
    """
    try:
        # Étape 1: Recherche web si demandée
        sources = []
        web_context = ""
        
        if request.include_web_search:
            # Recherche générale pour le contexte
            general_results = await tavily_service.search(
                query=request.query,
                mode="general",
                max_results=5
            )
            
            
            
            sources = general_results
            web_context = tavily_service.format_context_for_llm(sources)
        
        # Étape 2: Génération de l'analyse par le LLM
        analysis = await llm_service.generate_analysis(
            query=request.query,
            web_context=web_context,
            sources=sources
        )
        
        
        return {
            "success": True,
            "analysis": {
                "qualitative": analysis.get("qualitative", {}),
                "sources": sources,
                "generated_at": datetime.now().isoformat()
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversations/history")
async def get_conversation_history(session_id: Optional[str] = None, limit: int = 20):
    """
    Récupère l'historique des conversations
    """
    try:
        history = await conversation_service.get_conversation_history(
            session_id=session_id,
            limit=limit
        )
        return {
            "success": True,
            "conversations": history,
            "count": len(history)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversations/recent")
async def get_recent_conversations(limit: int = 10):
    """
    Récupère les conversations les plus récentes
    """
    try:
        conversations = await conversation_service.get_recent_conversations(limit=limit)
        return {
            "success": True,
            "conversations": conversations,
            "count": len(conversations)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversations/search")
async def search_conversations(q: str, limit: int = 20):
    """
    Recherche dans l'historique des conversations
    """
    try:
        results = await conversation_service.search_conversations(
            search_query=q,
            limit=limit
        )
        return {
            "success": True,
            "conversations": results,
            "count": len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """
    Supprime une conversation
    """
    try:
        success = await conversation_service.delete_conversation(conversation_id)
        return {
            "success": success,
            "message": "Conversation supprimée" if success else "Conversation introuvable"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/conversations/stats")
async def get_conversation_stats(session_id: Optional[str] = None):
    """
    Récupère les statistiques sur les conversations
    """
    try:
        stats = await conversation_service.get_statistics(session_id=session_id)
        return {
            "success": True,
            "statistics": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("BACKEND_PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
