"""
Service pour générer des graphiques pertinents à partir des datasets
Utilise une approche hybride : LLM + règles heuristiques
"""

import pandas as pd
import json
from typing import List, Dict, Any, Optional
from openai import OpenAI

class ChartService:
    def __init__(self, api_key: str = None):
        self.api_key = api_key
        self.client = OpenAI(api_key=api_key) if api_key else None
        
    def is_configured(self) -> bool:
        """Vérifie si le service est configuré"""
        return self.client is not None
    
    def analyze_dataset_for_charts(self, dataset: Dict[str, Any], user_query: str) -> List[Dict[str, Any]]:
        """
        Analyse un dataset et retourne les graphiques pertinents à générer
        """
        try:
            preview = dataset.get("preview", [])
            if not preview or len(preview) == 0:
                return []
            
            # Extraire les colonnes et leurs types
            columns_info = self._analyze_columns(preview)
            
            # Si LLM disponible, utiliser l'analyse intelligente
            if self.client:
                chart_suggestions = self._llm_analysis(columns_info, user_query, dataset.get("title", ""))
            else:
                # Sinon, utiliser les règles heuristiques
                chart_suggestions = self._heuristic_analysis(columns_info)
            
            # Générer les données des graphiques
            charts = []
            for suggestion in chart_suggestions[:3]:  # Limite à 3 graphiques max
                chart_data = self._generate_chart_data(preview, suggestion)
                if chart_data:
                    charts.append(chart_data)
            
            return charts
        
        except Exception as e:
            print(f"❌ Erreur analyse graphiques: {e}")
            return []
    
    def _analyze_columns(self, preview: List[Dict]) -> Dict[str, Dict]:
        """Analyse les colonnes du dataset"""
        if not preview:
            return {}
        
        columns_info = {}
        df = pd.DataFrame(preview)
        
        for col in df.columns:
            col_type = "unknown"
            sample_values = df[col].dropna().head(5).tolist()
            
            # Détecter le type
            try:
                pd.to_numeric(df[col])
                col_type = "numeric"
            except:
                try:
                    pd.to_datetime(df[col])
                    col_type = "temporal"
                except:
                    unique_count = df[col].nunique()
                    if unique_count < 20:
                        col_type = "categorical"
                    else:
                        col_type = "text"
            
            columns_info[col] = {
                "type": col_type,
                "sample_values": sample_values,
                "unique_count": df[col].nunique(),
                "null_count": df[col].isna().sum()
            }
        
        return columns_info
    
    def _llm_analysis(self, columns_info: Dict, user_query: str, dataset_title: str) -> List[Dict]:
        """Utilise le LLM pour suggérer des graphiques pertinents"""
        try:
            # Préparer le prompt
            columns_summary = "\n".join([
                f"- {col}: {info['type']} (exemples: {info['sample_values'][:3]})"
                for col, info in columns_info.items()
            ])
            
            prompt = f"""Tu es un expert en visualisation de données pour l'analyse de marché.

Contexte utilisateur: "{user_query}"
Dataset: "{dataset_title}"

Colonnes disponibles:
{columns_summary}

Suggère les 3 graphiques les plus pertinents pour analyser ce marché. Pour chaque graphique, retourne un JSON avec:
- type: "bar", "line", "pie", "scatter", ou "histogram"
- x_column: nom de la colonne pour l'axe X
- y_column: nom de la colonne pour l'axe Y (ou null si histogramme/pie)
- title: titre du graphique
- reason: pourquoi ce graphique est pertinent (1 phrase)

Format de réponse (JSON array uniquement):
[{{"type": "bar", "x_column": "...", "y_column": "...", "title": "...", "reason": "..."}}]"""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Tu es un expert en visualisation de données. Réponds uniquement en JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=800
            )
            
            # Parser la réponse
            content = response.choices[0].message.content.strip()
            # Nettoyer les balises markdown si présentes
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            suggestions = json.loads(content)
            return suggestions if isinstance(suggestions, list) else []
        
        except Exception as e:
            print(f"❌ Erreur LLM analysis: {e}")
            return self._heuristic_analysis(columns_info)
    
    def _heuristic_analysis(self, columns_info: Dict) -> List[Dict]:
        """Règles heuristiques pour suggérer des graphiques"""
        suggestions = []
        
        numeric_cols = [col for col, info in columns_info.items() if info["type"] == "numeric"]
        categorical_cols = [col for col, info in columns_info.items() if info["type"] == "categorical"]
        temporal_cols = [col for col, info in columns_info.items() if info["type"] == "temporal"]
        
        # Graphique temporel si disponible
        if temporal_cols and numeric_cols:
            suggestions.append({
                "type": "line",
                "x_column": temporal_cols[0],
                "y_column": numeric_cols[0],
                "title": f"Évolution de {numeric_cols[0]} dans le temps",
                "reason": "Analyse de tendance temporelle"
            })
        
        # Graphique en barres si catégoriel + numérique
        if categorical_cols and numeric_cols:
            suggestions.append({
                "type": "bar",
                "x_column": categorical_cols[0],
                "y_column": numeric_cols[0],
                "title": f"{numeric_cols[0]} par {categorical_cols[0]}",
                "reason": "Comparaison entre catégories"
            })
        
        # Pie chart si peu de catégories
        if categorical_cols:
            cat_col = categorical_cols[0]
            if columns_info[cat_col]["unique_count"] <= 8:
                suggestions.append({
                    "type": "pie",
                    "x_column": cat_col,
                    "y_column": None,
                    "title": f"Répartition par {cat_col}",
                    "reason": "Distribution des catégories"
                })
        
        return suggestions[:3]
    
    def _generate_chart_data(self, preview: List[Dict], suggestion: Dict) -> Optional[Dict]:
        """Génère les données du graphique selon la suggestion"""
        try:
            df = pd.DataFrame(preview)
            chart_type = suggestion["type"]
            x_col = suggestion["x_column"]
            y_col = suggestion.get("y_column")
            
            # Nettoyer les données
            if y_col:
                df = df[[x_col, y_col]].dropna()
            else:
                df = df[[x_col]].dropna()
            
            chart_data = {
                "type": chart_type,
                "title": suggestion["title"],
                "reason": suggestion.get("reason", ""),
                "data": {}
            }
            
            if chart_type == "bar":
                # Agréger par catégorie
                aggregated = df.groupby(x_col)[y_col].sum().reset_index()
                chart_data["data"] = {
                    "labels": aggregated[x_col].astype(str).tolist()[:15],  # Limite à 15
                    "values": aggregated[y_col].tolist()[:15],
                    "x_label": x_col,
                    "y_label": y_col
                }
            
            elif chart_type == "line":
                # Trier par X (temporel généralement)
                df_sorted = df.sort_values(x_col)
                chart_data["data"] = {
                    "labels": df_sorted[x_col].astype(str).tolist()[:50],  # Limite à 50 points
                    "values": df_sorted[y_col].tolist()[:50],
                    "x_label": x_col,
                    "y_label": y_col
                }
            
            elif chart_type == "pie":
                # Compter les occurrences
                value_counts = df[x_col].value_counts().head(8)  # Top 8
                chart_data["data"] = {
                    "labels": value_counts.index.astype(str).tolist(),
                    "values": value_counts.values.tolist(),
                    "x_label": x_col
                }
            
            elif chart_type == "scatter":
                chart_data["data"] = {
                    "x": df[x_col].tolist()[:100],  # Limite à 100 points
                    "y": df[y_col].tolist()[:100],
                    "x_label": x_col,
                    "y_label": y_col
                }
            
            elif chart_type == "histogram":
                # Créer des bins
                hist, bin_edges = pd.cut(df[x_col], bins=10, retbins=True)
                counts = hist.value_counts().sort_index()
                chart_data["data"] = {
                    "labels": [f"{int(interval.left)}-{int(interval.right)}" for interval in counts.index],
                    "values": counts.values.tolist(),
                    "x_label": x_col
                }
            
            return chart_data
        
        except Exception as e:
            print(f"❌ Erreur génération graphique {suggestion.get('type')}: {e}")
            return None
