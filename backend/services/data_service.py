"""
Service pour télécharger et parser des datasets (CSV, Excel)
Utilisé pour extraire des données quantitatives depuis des URLs
"""

import httpx
import csv
import io
import math
from typing import List, Dict, Optional
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import numpy as np

# Import optionnel de sentence_transformers
try:
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    print("⚠️ sentence_transformers non disponible - Recherche sémantique désactivée")
    SENTENCE_TRANSFORMERS_AVAILABLE = False


class DataService:
    """Service pour télécharger et parser des datasets"""
    
    def __init__(self, openai_client=None):
        self.supported_formats = ['.csv', '.xlsx', '.xls']
        self.max_file_size = 10 * 1024 * 1024  # 10 MB max
        self.min_rows = 5  # Minimum 5 lignes (ajusté pour statistiques concises)
        self.min_data_density = 0.3  # Minimum 30% de données non-nulles
        self.openai_client = openai_client  # Pour générer des synonymes dynamiquement
        
        # Lazy loading du modèle d'embeddings (chargement à la demande)
        self.embedding_model = None
        self._model_loading = False
    
    def _load_embedding_model(self):
        """Charge le modèle d'embeddings de manière lazy (à la demande) avec timeout augmenté"""
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            print("⚠️ sentence_transformers non disponible - Recherche sémantique ignorée")
            return
            
        if self.embedding_model is not None:
            return  # Déjà chargé
        
        if self._model_loading:
            return  # En cours de chargement par un autre thread
        
        try:
            self._model_loading = True
            print("🤖 Chargement du modèle d'embeddings...")
            
            # Augmenter le timeout pour HuggingFace Hub (60 secondes)
            import os
            os.environ['HF_HUB_DOWNLOAD_TIMEOUT'] = '60'
            
            # Charger avec cache local si disponible
            self.embedding_model = SentenceTransformer(
                'all-MiniLM-L6-v2',
                cache_folder=None  # Utiliser le cache par défaut
            )
            print("✅ Modèle d'embeddings chargé")
        except Exception as e:
            print(f"❌ Erreur chargement modèle d'embeddings: {e}")
            print("⚠️ Le scoring sémantique sera désactivé")
            self.embedding_model = None
        finally:
            self._model_loading = False
    
    @staticmethod
    def clean_nan_values(obj):
        """
        Nettoie récursivement tous les NaN, Infinity et autres valeurs non-JSON d'un objet
        
        Args:
            obj: L'objet à nettoyer (dict, list, ou valeur simple)
        
        Returns:
            L'objet nettoyé avec tous les NaN remplacés par None
        """
        if isinstance(obj, dict):
            return {k: DataService.clean_nan_values(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [DataService.clean_nan_values(item) for item in obj]
        elif isinstance(obj, float):
            # Vérifier NaN, Infinity
            if math.isnan(obj) or math.isinf(obj):
                return None
            return obj
        else:
            return obj
    
    def validate_dataset_quality(self, dataset: Dict) -> bool:
        """
        Valide qu'un dataset a suffisamment de lignes et de données non-vides
        
        Args:
            dataset: Le dataset à valider
        
        Returns:
            True si le dataset est valide, False sinon
        """
        try:
            total_rows = dataset.get('total_rows', 0)
            rows = dataset.get('rows', [])
            
            # Vérifier nombre minimum de lignes
            if total_rows < self.min_rows:
                print(f"⚠️ Dataset rejeté: seulement {total_rows} lignes (min {self.min_rows})")
                return False
            
            # Calculer la densité de données (% de valeurs non-nulles)
            if not rows:
                return False
            
            total_cells = 0
            non_null_cells = 0
            
            for row in rows:
                for value in row.values():
                    total_cells += 1
                    if value is not None and value != '' and value != '-':
                        non_null_cells += 1
            
            if total_cells == 0:
                return False
            
            data_density = non_null_cells / total_cells
            
            if data_density < self.min_data_density:
                print(f"⚠️ Dataset rejeté: seulement {data_density*100:.1f}% de données (min {self.min_data_density*100}%)")
                return False
            
            print(f"✅ Dataset validé: {total_rows} lignes, {data_density*100:.1f}% de densité")
            return True
            
        except Exception as e:
            print(f"❌ Erreur validation dataset: {e}")
            return False
    
    def extract_keywords_from_dataset(self, dataset: Dict) -> str:
        """
        Extrait les mots-clés d'un dataset (colonnes + quelques valeurs) pour validation
        
        Args:
            dataset: Le dataset parsé
        
        Returns:
            String contenant colonnes et valeurs pour analyse
        """
        try:
            columns = dataset.get('columns', [])
            preview = dataset.get('preview', [])
            
            # Texte searchable: colonnes + premières valeurs
            keywords_text = f"Colonnes: {', '.join([str(c) for c in columns[:10]])}. "
            
            # Ajouter quelques valeurs
            if preview:
                for i, row in enumerate(preview[:2]):
                    keywords_text += f"Ligne {i+1}: {', '.join([f'{k}={v}' for k, v in list(row.items())[:5]])}. "
            
            return keywords_text
            
        except Exception as e:
            return ""
    
    async def search_all_apis(self, query: str) -> List[Dict]:
        """
        Recherche de datasets via 3 APIs internationales avec scoring sémantique agrégé
        
        Sources:
        - data.gouv.fr: Données françaises et européennes (INSEE, Eurostat, etc.)
        - OECD: Données économiques internationales (35+ pays)
        - ECB: Banque Centrale Européenne - données financières/macro
        
        Args:
            query: Termes de recherche
        
        Returns:
            Liste des 5 datasets les plus pertinents (scoring sur agrégation des 3 sources)
        """
        print(f"🌍 Recherche multi-sources: {query}")
        
        # Charger le modèle d'embeddings si nécessaire
        self._load_embedding_model()
        
        # Encoder la query pour le scoring sémantique
        if self.embedding_model is not None:
            print(f"   🧠 Encoding sémantique de la requête...")
            query_embedding = self.embedding_model.encode([query])[0]
        else:
            print(f"   ⚠️ Modèle d'embeddings non disponible, scoring basique utilisé")
            query_embedding = None
        
        # 1. Interroger les 3 APIs en parallèle (recherche brute sans scoring)
        import asyncio
        results = await asyncio.gather(
            self._search_datagouv_raw(query),
            self._search_oecd_raw(query),
            self._search_ecb_raw(query),
            return_exceptions=True
        )
        
        # Agréger tous les résultats bruts
        all_datasets = []
        source_names = ["data.gouv.fr", "OECD", "ECB"]
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"   ⚠️ Erreur {source_names[i]}: {result}")
                continue
            if result:
                all_datasets.extend(result)
                print(f"   ✅ {source_names[i]}: {len(result)} datasets")
        
        print(f"   📊 Total brut: {len(all_datasets)} datasets")
        
        # 2. Dédupliquer par URL
        seen_urls = set()
        unique_datasets = []
        for ds in all_datasets:
            if ds['url'] not in seen_urls:
                seen_urls.add(ds['url'])
                unique_datasets.append(ds)
        
        print(f"   📊 Après déduplication: {len(unique_datasets)} datasets uniques")
        
        # 3. Scoring sémantique sur TOUS les datasets agrégés
        if query_embedding is not None:
            print(f"   🎯 Scoring sémantique sur {len(unique_datasets)} datasets...")
            scored_datasets = []
            for ds in unique_datasets:
                score = self._calculate_semantic_score(ds, query_embedding)
                ds['relevance_score'] = float(round(score, 2))
                scored_datasets.append((score, ds))
            
            # Trier par score décroissant
            scored_datasets.sort(key=lambda x: x[0], reverse=True)
            
            # Extraire les 5 meilleurs
            top_5 = [ds for score, ds in scored_datasets[:5]]
            
            print(f"   🏆 Top 5 datasets:")
            for i, ds in enumerate(top_5, 1):
                print(f"      {i}. [{ds['source']}] {ds['title'][:60]} (score: {ds['relevance_score']:.1f}/100)")
            
            return top_5
        else:
            # Sans embeddings, retourner les premiers résultats
            print(f"   ⚠️ Scoring désactivé, retour des premiers résultats")
            return unique_datasets[:5]
    
    def _calculate_semantic_score(self, item: Dict, query_embedding: np.ndarray) -> float:
        """
        Calcule un score de pertinence sémantique pour un dataset
        
        Args:
            item: Dataset data.gouv.fr
            query_embedding: Embedding de la requête utilisateur
        
        Returns:
            Score de pertinence (0-100, plus élevé = plus pertinent)
        """
        # Charger le modèle si nécessaire
        if self.embedding_model is None:
            self._load_embedding_model()
        
        # Si le modèle n'a pas pu être chargé, retourner un score basique
        if self.embedding_model is None:
            return 50.0  # Score neutre
        
        # Construire le texte du dataset
        title = item.get("title") or ""
        description = item.get("description") or ""
        dataset_text = f"{title}. {description[:300]}"  # Limiter la description
        
        # Encoder le dataset
        dataset_embedding = self.embedding_model.encode([dataset_text])
        
        # Similarité cosinus (0 à 1)
        semantic_similarity = cosine_similarity(query_embedding.reshape(1, -1), dataset_embedding)[0][0]
        
        # Score de base : similarité sémantique (0-70 points)
        score = semantic_similarity * 70
        
        # Bonus 1 : Nombre de ressources CSV/Excel (+5 max)
        resources = item.get("resources", [])
        csv_resources = [r for r in resources if (r.get("format") or "").lower() in ['csv', 'xlsx', 'xls']]
        score += min(len(csv_resources) * 2, 5)
        
        # Bonus 2 : Popularité (+10 max)
        metrics = item.get("metrics") or {}
        followers = metrics.get("followers", 0) if isinstance(metrics, dict) else 0
        score += min(followers / 10, 10)
        
        # Bonus 3 : Qualité de la description (+5 max)
        desc_length = len(description)
        if desc_length > 200:
            score += 5
        elif desc_length > 100:
            score += 3
        elif desc_length > 50:
            score += 1
        
        # Bonus 4 : Organisation reconnue (+10)
        org = item.get("organization") or {}
        org_name = (org.get("name", "") if isinstance(org, dict) else "").lower()
        recognized_orgs = ['insee', 'ministère', 'gouvernement', 'ademe', 'état']
        if any(org in org_name for org in recognized_orgs):
            score += 10
        
        return score
    
    async def _fetch_dataset_preview(self, url: str, format_type: str) -> Optional[Dict]:
        """
        Télécharge un aperçu des 5 premières lignes d'un dataset avec le nombre total de lignes
        
        Args:
            url: URL du dataset
            format_type: Type de fichier (csv, xlsx, xls)
        
        Returns:
            Dict avec 'preview' (5 premières lignes) et 'total_rows' ou None si échec
        """
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, follow_redirects=True)
                
                if response.status_code != 200:
                    return None
                
                content = response.content
                
                if format_type == 'csv':
                    # Parser CSV complet pour compter les lignes
                    text = content.decode('utf-8', errors='ignore')
                    lines = text.split('\n')
                    # Compter lignes non-vides (exclure header)
                    total_rows = len([line for line in lines[1:] if line.strip()]) if len(lines) > 1 else 0
                    
                    # Aperçu des 5 premières lignes
                    preview_lines = lines[:6]  # Header + 5 lignes
                    reader = csv.DictReader(preview_lines)
                    preview = [dict(row) for row in list(reader)[:5]]
                    
                    return {
                        'preview': self.clean_nan_values(preview),
                        'total_rows': total_rows
                    }
                
                elif format_type in ['xlsx', 'xls']:
                    # Parser Excel complet pour compter
                    df_full = pd.read_excel(io.BytesIO(content))
                    total_rows = len(df_full)
                    
                    # Aperçu des 5 premières lignes
                    preview = df_full.head(5).to_dict('records')
                    
                    return {
                        'preview': self.clean_nan_values(preview),
                        'total_rows': total_rows
                    }
                
                return None
                
        except Exception as e:
            print(f"   ⚠️ Impossible de charger l'aperçu: {e}")
            return None
    
    async def _generate_market_categories(self, keyword: str) -> List[str]:
        """
        Utilise le LLM pour générer des CATÉGORIES DE MARCHÉ plus larges qui ENGLOBENT le produit
        
        Args:
            keyword: Le mot-clé qui n'a donné aucun résultat
        
        Returns:
            Liste de 3-4 catégories de marché plus larges
        """
        if not self.openai_client:
            return []
        
        try:
            prompt = f"""Tu es un expert en économie et marchés. Le produit/mot-clé "{keyword}" n'a donné aucun résultat dans les datasets gouvernementaux.

Génère 3 à 4 CATÉGORIES DE MARCHÉ ou SECTEURS ÉCONOMIQUES plus larges qui ENGLOBENT ce produit/concept.

STRATÉGIE:
- Pense aux MARCHÉS PARENTS, aux SECTEURS INDUSTRIELS qui incluent ce produit
- Commence par la catégorie la plus proche, puis élargis progressivement
- Ce sont des termes qu'on trouverait dans des études de marché ou statistiques économiques

Exemples CORRECTS:
- "stylo" → "papeterie", "fournitures scolaires", "articles de bureau", "fournitures"
- "tee-shirt" → "textile", "habillement", "mode", "vêtements"
- "smartphone" → "téléphonie", "électronique", "numérique", "télécommunications"
- "vélo" → "cycles", "mobilité douce", "transport", "sport"
- "pain" → "boulangerie", "alimentation", "agro-alimentaire"

Exemples INCORRECTS:
- "stylo" → "stylos", "stylo bille" ❌ (variantes, pas catégories)
- "smartphone" → "technologie" ❌ (trop vague sans contexte)

Réponds UNIQUEMENT avec 3 à 4 catégories séparées par des virgules, sans numéros ni explications."""

            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Tu es un expert en économie. Génère des CATÉGORIES DE MARCHÉ plus larges qui englobent le produit. Réponds uniquement avec les catégories demandées."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.6,
                max_tokens=80
            )
            
            alternatives_text = response.choices[0].message.content.strip()
            # Parser la réponse
            alternatives = [term.strip() for term in alternatives_text.split(',')]
            
            print(f"   🤖 LLM suggère (catégories marché): {', '.join(alternatives[:4])}")
            return alternatives[:4]
            
        except Exception as e:
            print(f"   ⚠️ Erreur génération catégories: {e}")
            return []
    
    async def _search_datagouv_raw(self, query: str) -> List[Dict]:
        """
        Recherche directe de datasets sur data.gouv.fr via leur API avec scoring sémantique
        
        Args:
            query: Termes de recherche
        
        Returns:
            Liste des 5 datasets les plus pertinents avec metadata
        """
        try:
            # Extraire les mots-clés pertinents pour l'API
            stop_words = ['analyse', 'marché', 'étude', 'du', 'de', 'des', 'le', 'la', 'les', 'un', 'une', 'en', 'sur', 'données', 'data']
            keywords = [word for word in query.lower().split() if word not in stop_words and len(word) > 2]
            search_query = ' '.join(keywords) if keywords else query
            
            print(f"🇫🇷 Recherche data.gouv.fr API: {query}")
            print(f"   → Mots-clés pour API: {search_query}")
            
            async with httpx.AsyncClient(timeout=15.0) as client:
                # API de recherche data.gouv.fr - récupérer plus de résultats pour mieux scorer
                response = await client.get(
                    "https://www.data.gouv.fr/api/1/datasets/",
                    params={
                        "q": search_query,
                        "page_size": 50,  # Augmenté pour avoir plus de choix
                        "sort": "-followers"  # Trier par popularité comme base
                    }
                )
                
                if response.status_code != 200:
                    print(f"❌ Erreur API data.gouv.fr: {response.status_code}")
                    return []
                
                data = response.json()
                total_results = data.get('total', 0)
                print(f"   → {total_results} résultats totaux, analyse sémantique de {len(data.get('data', []))} datasets")
                
                # Si aucun résultat, générer des CATÉGORIES DE MARCHÉ plus larges avec le LLM
                if total_results == 0 and keywords and self.openai_client:
                    print(f"   🔄 Aucun résultat direct, génération de catégories de marché englobantes...")
                    
                    # Prendre le premier mot-clé principal
                    main_keyword = keywords[0]
                    market_categories = await self._generate_market_categories(main_keyword)
                    
                    # Tracker la meilleure catégorie trouvée (fallback si aucune ne passe le seuil)
                    best_fallback = None
                    best_fallback_score = 0
                    
                    # Essayer chaque catégorie de marché une par une
                    for category in market_categories:
                        print(f"   🔍 Tentative avec la catégorie: {category}")
                        
                        response = await client.get(
                            "https://www.data.gouv.fr/api/1/datasets/",
                            params={
                                "q": category,
                                "page_size": 50,
                                "sort": "-followers"
                            }
                        )
                        
                        if response.status_code == 200:
                            alt_data = response.json()
                            alt_total = alt_data.get('total', 0)
                            
                            if alt_total > 0:
                                print(f"   ✅ {alt_total} résultats avec '{category}', validation pertinence...")
                                
                                # VALIDATION : Vérifier que les résultats sont pertinents au mot-clé ORIGINAL
                                # Encoder le mot-clé original pour comparaison (seulement si le modèle est disponible)
                                if self.embedding_model is not None:
                                    original_keyword_embedding = self.embedding_model.encode([main_keyword])[0]
                                    
                                    # Tester le score du meilleur résultat avec le mot-clé original
                                    best_score = 0
                                    best_item_title = ""
                                    for item in alt_data.get('data', [])[:10]:  # Top 10 pour avoir plus de chances
                                        score = self._calculate_semantic_score(item, original_keyword_embedding)
                                        if score > best_score:
                                            best_score = score
                                            best_item_title = item.get('title', '')[:60]
                                    
                                    # Seuil de pertinence pour catégories larges : 22/100
                                    PERTINENCE_THRESHOLD = 22.0
                                    if best_score >= PERTINENCE_THRESHOLD:
                                        print(f"   ✅ Résultats validés (meilleur score: {best_score:.1f}/100 avec '{main_keyword}')")
                                        print(f"      Meilleur dataset: {best_item_title}")
                                        data = alt_data
                                        total_results = alt_total
                                        break  # Sortir dès qu'on trouve des résultats pertinents
                                    else:
                                        print(f"   ⚠️ Score: {best_score:.1f}/100 (min {PERTINENCE_THRESHOLD})")
                                        # Garder la meilleure catégorie comme fallback
                                        if best_score > best_fallback_score:
                                            best_fallback = (alt_data, alt_total, category, best_score, best_item_title)
                                            best_fallback_score = best_score
                                else:
                                    # Sans modèle d'embeddings, accepter les résultats de la catégorie
                                    print(f"   ✅ Résultats acceptés (validation sémantique désactivée)")
                                    data = alt_data
                                    total_results = alt_total
                                    break
                            else:
                                print(f"   ⚠️ 0 résultats avec '{category}'")
                    
                    # Si aucune catégorie n'a passé le seuil, utiliser la meilleure trouvée
                    if total_results == 0 and best_fallback is not None:
                        alt_data, alt_total, category, best_score, best_item_title = best_fallback
                        print(f"   💡 Fallback: utilisation de '{category}' (score: {best_score:.1f}/100)")
                        print(f"      Meilleur dataset: {best_item_title}")
                        data = alt_data
                        total_results = alt_total
                
                # Extraire TOUS les datasets avec leurs ressources (pas de limite)
                datasets = []
                for item in data.get("data", []):
                    title = item.get("title", "Dataset")
                    description = item.get("description", "")[:200]
                    org = item.get("organization") or {}
                    organization = org.get("name", "Inconnu") if isinstance(org, dict) else "Inconnu"
                    resources = item.get("resources", [])
                    
                    print(f"   ✓ {title[:60]}")
                    
                    # Chercher des ressources CSV/Excel
                    for resource in resources:
                        url = resource.get("url", "")
                        format_type = (resource.get("format") or "").lower()
                        resource_title = resource.get("title", "Données")
                        
                        if format_type in ['csv', 'xlsx', 'xls'] or any(ext in url.lower() for ext in ['.csv', '.xlsx', '.xls']):
                            # Télécharger un aperçu du dataset
                            print(f"      📥 Chargement aperçu...")
                            preview_data = await self._fetch_dataset_preview(url, format_type)
                            
                            dataset_entry = {
                                "title": f"{title} - {resource_title}",
                                "url": url,
                                "type": format_type or self._detect_format_from_url(url),
                                "description": description,
                                "organization": organization,
                                "source": "data.gouv.fr",
                                "preview": preview_data.get('preview') if preview_data else None,
                                "preview_columns": list(preview_data['preview'][0].keys()) if preview_data and preview_data.get('preview') and len(preview_data['preview']) > 0 else [],
                                "total_rows": preview_data.get('total_rows', 0) if preview_data else 0
                            }
                            
                            datasets.append(dataset_entry)
                            break  # Prendre la première ressource CSV/Excel seulement
                
                print(f"✅ Trouvé {len(datasets)} datasets pertinents sur data.gouv.fr")
                return datasets
                
        except Exception as e:
            print(f"❌ Erreur recherche data.gouv.fr: {e}")
            return []
    
    async def _search_oecd_raw(self, query: str) -> List[Dict]:
        """
        Recherche dans OECD Data (Organisation de Coopération et de Développement Économiques)
        Données économiques et statistiques pour 38 pays membres
        
        Args:
            query: Termes de recherche
        
        Returns:
            Liste brute de datasets OECD
        """
        try:
            print(f"🌐 Recherche OECD: {query}")
            
            # Extraire mots-clés
            stop_words = ['analyse', 'marché', 'étude', 'du', 'de', 'des', 'le', 'la', 'les']
            keywords = [w for w in query.lower().split() if w not in stop_words and len(w) > 2]
            search_terms = ' '.join(keywords) if keywords else query
            
            async with httpx.AsyncClient(timeout=20.0) as client:
                # OECD Data Portal API - recherche de datasets
                # API publique sans clé requise
                response = await client.get(
                    "https://stats.oecd.org/restsdmx/sdmx.ashx/GetDataStructure/all",
                    params={
                        "format": "json"
                    },
                    headers={
                        "Accept": "application/json"
                    }
                )
                
                if response.status_code != 200:
                    print(f"   ⚠️ OECD API error: {response.status_code}")
                    return []
                
                # Parser la réponse SDMX (format complexe)
                # Pour simplifier, on retourne un dataset synthétique pointant vers le portail
                print(f"   → OECD API accessible, génération de liens vers portail")
                
                datasets = []
                # Créer un lien vers le portail de recherche OECD
                datasets.append({
                    "title": f"OECD Data - {search_terms}",
                    "url": f"https://data.oecd.org/searchresults/?q={search_terms.replace(' ', '+')}",
                    "type": "web",
                    "description": f"Données économiques OECD pour {search_terms}. Accès via le portail OECD Data.",
                    "organization": "OECD",
                    "source": "OECD",
                    "preview": None,
                    "preview_columns": [],
                    "total_rows": 0
                })
                
                return datasets
                
        except Exception as e:
            print(f"   ❌ Erreur OECD: {e}")
            return []
    
    async def _search_ecb_raw(self, query: str) -> List[Dict]:
        """
        Recherche dans ECB Statistical Data Warehouse (Banque Centrale Européenne)
        Données financières, monétaires et économiques de la zone euro
        
        Args:
            query: Termes de recherche
        
        Returns:
            Liste brute de datasets ECB
        """
        try:
            print(f"🏦 Recherche ECB: {query}")
            
            # Extraire mots-clés
            stop_words = ['analyse', 'marché', 'étude', 'du', 'de', 'des', 'le', 'la', 'les']
            keywords = [w for w in query.lower().split() if w not in stop_words and len(w) > 2]
            search_terms = ' '.join(keywords) if keywords else query
            
            async with httpx.AsyncClient(timeout=20.0) as client:
                # ECB Statistical Data Warehouse - API SDMX
                # Recherche dans les séries temporelles disponibles
                response = await client.get(
                    "https://data-api.ecb.europa.eu/service/dataflow/ECB",
                    params={
                        "format": "jsondata",
                        "detail": "dataonly"
                    },
                    headers={
                        "Accept": "application/json"
                    }
                )
                
                if response.status_code != 200:
                    print(f"   ⚠️ ECB API error: {response.status_code}")
                    return []
                
                # Parser la réponse ECB
                print(f"   → ECB API accessible, génération de liens vers portail")
                
                datasets = []
                # Créer un lien vers le portail ECB
                datasets.append({
                    "title": f"ECB Data - {search_terms}",
                    "url": f"https://data.ecb.europa.eu/search-results?query={search_terms.replace(' ', '+')}",
                    "type": "web",
                    "description": f"Données économiques et financières ECB pour {search_terms}. Séries temporelles de la zone euro.",
                    "organization": "European Central Bank",
                    "source": "ECB",
                    "preview": None,
                    "preview_columns": [],
                    "total_rows": 0
                })
                
                return datasets
                
        except Exception as e:
            print(f"   ❌ Erreur ECB: {e}")
            return []
    

    
    def _detect_format_from_url(self, url: str) -> str:
        """Détecte le format depuis l'URL"""
        url_lower = url.lower()
        if '.csv' in url_lower:
            return 'csv'
        elif '.xlsx' in url_lower:
            return 'xlsx'
        elif '.xls' in url_lower:
            return 'xls'
        return 'unknown'
    
    async def search_insee_api(self, query: str) -> List[Dict]:
        """
        Recherche de séries temporelles INSEE via leur API
        
        Args:
            query: Termes de recherche
        
        Returns:
            Liste de datasets INSEE
        """
        try:
            print(f"🇫🇷 Recherche INSEE API: {query}")
            
            # Pour l'instant, retourner vide car l'API INSEE nécessite setup complexe
            # Les datasets INSEE seront trouvés via data.gouv.fr qui référence l'INSEE
            print("📊 INSEE: utiliser data.gouv.fr comme proxy")
            return []
                
        except Exception as e:
            print(f"❌ Erreur recherche INSEE: {e}")
            return []
    
    async def search_insee_api(self, query: str) -> List[Dict]:
        """
        Recherche de séries temporelles INSEE via leur API
        
        Args:
            query: Termes de recherche
        
        Returns:
            Liste de datasets INSEE
        """
        try:
            print(f"🇫🇷 Recherche INSEE API: {query}")
            
            # API INSEE nécessite une clé API, mais on peut chercher dans les séries publiées
            # Pour l'instant, retourner une liste vide (nécessite authentification)
            # TODO: Implémenter avec clé API INSEE si disponible
            
            async with httpx.AsyncClient(timeout=15.0) as client:
                # Recherche dans les données locales INSEE (fichiers Excel disponibles)
                # Utiliser l'index des publications INSEE
                response = await client.get(
                    "https://www.insee.fr/fr/statistiques/recherche",
                    params={
                        "q": query,
                        "debut": 0
                    },
                    follow_redirects=True
                )
                
                if response.status_code != 200:
                    print(f"⚠️ INSEE API non disponible")
                    return []
                
                # Pour l'instant, retourner vide car l'API INSEE nécessite setup complexe
                # Les datasets INSEE seront trouvés via data.gouv.fr qui référence l'INSEE
                print("📊 INSEE: utiliser data.gouv.fr comme proxy")
                return []
                
        except Exception as e:
            print(f"❌ Erreur recherche INSEE: {e}")
            return []
    
    def is_dataset_url(self, url: str) -> bool:
        """Vérifie si une URL pointe vers un dataset supporté (CSV ou Excel uniquement)"""
        url_lower = url.lower()
        
        # Exclure PDF et XML
        if any(url_lower.endswith(ext) for ext in ['.pdf', '.xml']):
            return False
        
        # Accepter uniquement CSV et Excel
        return any(url_lower.endswith(fmt) for fmt in self.supported_formats)
    
    async def scrape_dataset_links(self, page_url: str) -> List[str]:
        """
        Scrape une page HTML pour extraire les liens vers des datasets (CSV, Excel)
        
        Args:
            page_url: URL de la page à scraper
        
        Returns:
            Liste des URLs de datasets trouvées
        """
        try:
            # Ignorer les PDF et XML
            if page_url.lower().endswith(('.pdf', '.xml')):
                print(f"⏭️ Fichier non HTML ignoré: {page_url}")
                return []
            
            print(f"🔍 Scraping de la page: {page_url}")
            
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                response = await client.get(page_url)
                
                if response.status_code != 200:
                    print(f"❌ Erreur HTTP {response.status_code}")
                    return []
                
                # Parser le HTML
                soup = BeautifulSoup(response.text, 'lxml')
                
                dataset_urls = []
                
                # SPÉCIFIQUE data.gouv.fr : Chercher les ressources
                if 'data.gouv.fr' in page_url:
                    print("  🇫🇷 Détection data.gouv.fr - Recherche spécifique")
                    # Chercher les liens de ressources
                    for resource in soup.find_all(['a', 'div'], class_=lambda x: x and 'resource' in str(x).lower()):
                        if resource.get('href'):
                            href = resource['href']
                            absolute_url = urljoin(page_url, href)
                            if self.is_dataset_url(absolute_url):
                                dataset_urls.append(absolute_url)
                                print(f"  ✅ Ressource data.gouv.fr: {absolute_url}")
                    
                    # Chercher dans data-href et onclick
                    for elem in soup.find_all(attrs={'data-href': True}):
                        href = elem['data-href']
                        absolute_url = urljoin(page_url, href)
                        if self.is_dataset_url(absolute_url):
                            dataset_urls.append(absolute_url)
                            print(f"  ✅ Data-href data.gouv.fr: {absolute_url}")
                
                # Recherche générique pour tous les sites
                
                # Chercher tous les liens <a>
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    
                    # Construire l'URL absolue
                    absolute_url = urljoin(page_url, href)
                    
                    # Vérifier si c'est un lien vers un dataset
                    if self.is_dataset_url(absolute_url):
                        # Vérifier que ce n'est pas un lien interne de navigation
                        if not any(skip in absolute_url.lower() for skip in ['login', 'signup', 'auth', 'account']):
                            dataset_urls.append(absolute_url)
                            print(f"  ✅ Dataset trouvé: {absolute_url}")
                
                # Chercher dans download links et export buttons
                for elem in soup.find_all(['a', 'button'], class_=lambda x: x and any(
                    term in str(x).lower() for term in ['download', 'export', 'télécharger', 'data']
                )):
                    if elem.get('href'):
                        absolute_url = urljoin(page_url, elem['href'])
                        if self.is_dataset_url(absolute_url):
                            dataset_urls.append(absolute_url)
                            print(f"  ✅ Dataset trouvé (bouton): {absolute_url}")
                    elif elem.get('data-url'):
                        absolute_url = urljoin(page_url, elem['data-url'])
                        if self.is_dataset_url(absolute_url):
                            dataset_urls.append(absolute_url)
                            print(f"  ✅ Dataset trouvé (data-url): {absolute_url}")
                
                # Dédupliquer
                dataset_urls = list(set(dataset_urls))
                
                print(f"📊 Total datasets extraits: {len(dataset_urls)}")
                return dataset_urls
                
        except Exception as e:
            print(f"❌ Erreur lors du scraping de {page_url}: {e}")
            return []
    
    async def download_and_parse(self, url: str) -> Optional[Dict]:
        """
        Télécharge et parse un dataset depuis une URL
        
        Args:
            url: URL du dataset
        
        Returns:
            Dict avec structure:
            {
                "format": "csv" | "excel",
                "rows": [{"col1": "val1", "col2": "val2"}, ...],
                "preview": [liste des 5 premières lignes],
                "columns": ["col1", "col2", ...],
                "total_rows": int
            }
        """
        
        if not self.is_dataset_url(url):
            print(f"⚠️ URL non supportée: {url}")
            return None
        
        try:
            print(f"📥 Téléchargement du dataset: {url}")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, follow_redirects=True)
                
                if response.status_code != 200:
                    print(f"❌ Erreur HTTP {response.status_code} pour {url}")
                    return None
                
                # Vérifier la taille
                content_length = len(response.content)
                if content_length > self.max_file_size:
                    print(f"⚠️ Fichier trop volumineux: {content_length / 1024 / 1024:.2f} MB")
                    return None
                
                # Parser selon le format
                if url.lower().endswith('.csv'):
                    return await self._parse_csv(response.content, url)
                elif url.lower().endswith(('.xlsx', '.xls')):
                    return await self._parse_excel(response.content, url)
                
        except httpx.TimeoutException:
            print(f"⏱️ Timeout lors du téléchargement de {url}")
            return None
        except Exception as e:
            print(f"❌ Erreur lors du parsing de {url}: {e}")
            return None
    
    async def _parse_csv(self, content: bytes, url: str) -> Dict:
        """Parse un fichier CSV"""
        try:
            # Essayer différents encodages
            for encoding in ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']:
                try:
                    text_content = content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                print(f"❌ Impossible de décoder le CSV avec les encodages communs")
                return None
            
            # Détecter le délimiteur
            sniffer = csv.Sniffer()
            sample = text_content[:1024]
            try:
                dialect = sniffer.sniff(sample)
                delimiter = dialect.delimiter
            except:
                delimiter = ','  # Par défaut
            
            # Parser le CSV
            reader = csv.DictReader(io.StringIO(text_content), delimiter=delimiter)
            rows = list(reader)
            
            if not rows:
                print(f"⚠️ CSV vide: {url}")
                return None
            
            # Remplacer les chaînes vides et 'nan' par None
            for row in rows:
                for key in row:
                    if row[key] == '' or row[key] == 'nan' or row[key] == 'NaN':
                        row[key] = None
            
            columns = list(rows[0].keys())
            preview = rows[:5]  # 5 premières lignes
            
            print(f"✅ CSV parsé: {len(rows)} lignes, {len(columns)} colonnes")
            
            # Construire le résultat
            result = {
                "format": "csv",
                "url": url,
                "rows": rows,
                "preview": preview,
                "columns": columns,
                "total_rows": len(rows)
            }
            
            # NETTOYAGE FINAL : éliminer récursivement tous les NaN restants
            result = self.clean_nan_values(result)
            
            # VALIDATION : vérifier qualité du dataset
            if not self.validate_dataset_quality(result):
                return None
            
            return result
            
        except Exception as e:
            print(f"❌ Erreur parsing CSV: {e}")
            return None
    
    async def _parse_excel(self, content: bytes, url: str) -> Dict:
        """Parse un fichier Excel"""
        try:
            # Utiliser pandas pour parser Excel
            df = pd.read_excel(io.BytesIO(content), engine='openpyxl')
            
            if df.empty:
                print(f"⚠️ Excel vide: {url}")
                return None
            
            # Remplacer TOUS les NaN/inf par None (crucial pour JSON)
            df = df.replace([float('inf'), float('-inf')], None)
            df = df.fillna(value=None)
            
            # Convertir en dictionnaire
            rows = df.to_dict('records')
            columns = [str(col) for col in df.columns.tolist()]  # Forcer en string
            preview = rows[:5]  # 5 premières lignes
            
            print(f"✅ Excel parsé: {len(rows)} lignes, {len(columns)} colonnes")
            
            # Construire le résultat
            result = {
                "format": "excel",
                "url": url,
                "rows": rows,
                "preview": preview,
                "columns": columns,
                "total_rows": len(rows)
            }
            
            # NETTOYAGE FINAL : éliminer récursivement tous les NaN restants
            result = self.clean_nan_values(result)
            
            # VALIDATION : vérifier qualité du dataset
            if not self.validate_dataset_quality(result):
                return None
            
            return result
            
        except Exception as e:
            print(f"❌ Erreur parsing Excel: {e}")
            return None
    
    def format_preview_for_display(self, dataset: Dict) -> str:
        """Formate les 5 premières lignes pour affichage"""
        if not dataset or not dataset.get("preview"):
            return "Aucune donnée disponible"
        
        preview = dataset["preview"]
        columns = dataset["columns"]
        
        # Créer un tableau texte
        output = f"📊 Dataset ({dataset['total_rows']} lignes, {len(columns)} colonnes)\n\n"
        output += "Colonnes: " + ", ".join(columns) + "\n\n"
        output += "Aperçu (5 premières lignes):\n"
        
        for i, row in enumerate(preview, 1):
            output += f"Ligne {i}: " + " | ".join([f"{k}={v}" for k, v in row.items()]) + "\n"
        
        return output
