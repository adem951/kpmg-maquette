import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8000';

/**
 * Récupère l'historique des conversations
 */
export const getConversationHistory = async (sessionId = null, limit = 20) => {
  try {
    const params = new URLSearchParams();
    if (sessionId) params.append('session_id', sessionId);
    params.append('limit', limit.toString());
    
    const response = await axios.get(
      `${API_BASE_URL}/api/conversations/history?${params.toString()}`
    );
    
    return response.data;
  } catch (error) {
    console.error('Erreur lors de la récupération de l\'historique:', error);
    throw error;
  }
};

/**
 * Récupère les conversations récentes
 */
export const getRecentConversations = async (limit = 10) => {
  try {
    const response = await axios.get(
      `${API_BASE_URL}/api/conversations/recent?limit=${limit}`
    );
    
    return response.data;
  } catch (error) {
    console.error('Erreur lors de la récupération des conversations récentes:', error);
    throw error;
  }
};

/**
 * Recherche dans l'historique des conversations
 */
export const searchConversations = async (query, limit = 20) => {
  try {
    const response = await axios.get(
      `${API_BASE_URL}/api/conversations/search?q=${encodeURIComponent(query)}&limit=${limit}`
    );
    
    return response.data;
  } catch (error) {
    console.error('Erreur lors de la recherche de conversations:', error);
    throw error;
  }
};

/**
 * Supprime une conversation
 */
export const deleteConversation = async (conversationId) => {
  try {
    const response = await axios.delete(
      `${API_BASE_URL}/api/conversations/${conversationId}`
    );
    
    return response.data;
  } catch (error) {
    console.error('Erreur lors de la suppression de la conversation:', error);
    throw error;
  }
};

/**
 * Récupère les statistiques des conversations
 */
export const getConversationStats = async (sessionId = null) => {
  try {
    const params = sessionId ? `?session_id=${sessionId}` : '';
    const response = await axios.get(
      `${API_BASE_URL}/api/conversations/stats${params}`
    );
    
    return response.data;
  } catch (error) {
    console.error('Erreur lors de la récupération des statistiques:', error);
    throw error;
  }
};
