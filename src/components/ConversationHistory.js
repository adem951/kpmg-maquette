import React, { useState, useEffect } from 'react';
import './ConversationHistory.css';
import {
  getRecentConversations,
  searchConversations,
  deleteConversation,
  getConversationStats
} from '../services/conversationService';

const formatAnalysisContent = (content) => {
  if (!content) return '';
  
  // Convertir le markdown simple en HTML
  return content
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') // Gras
    .replace(/\*(.*?)\*/g, '<em>$1</em>') // Italique
    .replace(/^- (.*$)/gim, '• $1'); // Puces
};

const ConversationHistory = ({ onSelectConversation }) => {
  const [conversations, setConversations] = useState([]);
  const [filteredConversations, setFilteredConversations] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterMode, setFilterMode] = useState('all'); // all, with-sources, with-datasets
  const [stats, setStats] = useState(null);
  const [limit, setLimit] = useState(10);

  // Charger l'historique au montage du composant
  useEffect(() => {
    loadHistory();
    loadStats();
  }, [limit]);

  // Filtrer les conversations quand le searchQuery ou filterMode change
  useEffect(() => {
    applyFilters();
  }, [searchQuery, filterMode, conversations]);

  const loadHistory = async () => {
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await getRecentConversations(limit);
      setConversations(response.conversations || []);
    } catch (err) {
      console.error('Erreur chargement historique:', err);
      setError('Impossible de charger l\'historique des conversations');
    } finally {
      setIsLoading(false);
    }
  };

  const loadStats = async () => {
    try {
      const response = await getConversationStats();
      setStats(response.statistics || null);
    } catch (err) {
      console.error('Erreur chargement statistiques:', err);
    }
  };

  const applyFilters = () => {
    let filtered = [...conversations];

    // Filtre par recherche
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(conv =>
        conv.user_message.toLowerCase().includes(query) ||
        conv.bot_response.toLowerCase().includes(query)
      );
    }

    // Filtre par mode
    switch (filterMode) {
      case 'with-sources':
        filtered = filtered.filter(conv => 
          conv.metadata && conv.metadata.sources_count > 0
        );
        break;
      case 'with-datasets':
        filtered = filtered.filter(conv => 
          conv.metadata && conv.metadata.datasets_count > 0
        );
        break;
      case 'all':
      default:
        break;
    }

    setFilteredConversations(filtered);
  };

  const handleSearch = async (e) => {
    const query = e.target.value;
    setSearchQuery(query);
  };

  const handleDelete = async (conversationId, e) => {
    e.stopPropagation(); // Éviter de déclencher le clic sur l'item
    
    if (!window.confirm('Voulez-vous vraiment supprimer cette conversation ?')) {
      return;
    }

    try {
      await deleteConversation(conversationId);
      // Recharger l'historique
      loadHistory();
      loadStats();
    } catch (err) {
      console.error('Erreur suppression:', err);
      alert('Erreur lors de la suppression');
    }
  };

  const handleLoadMore = () => {
    setLimit(prev => prev + 10);
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));

    if (days === 0) {
      return date.toLocaleTimeString('fr-FR', { 
        hour: '2-digit', 
        minute: '2-digit' 
      });
    } else if (days === 1) {
      return 'Hier';
    } else if (days < 7) {
      return `Il y a ${days} jours`;
    } else {
      return date.toLocaleDateString('fr-FR', {
        day: '2-digit',
        month: 'short',
        year: date.getFullYear() !== now.getFullYear() ? 'numeric' : undefined
      });
    }
  };

  const truncateText = (text, maxLength = 150) => {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
  };

  return (
    <div className="conversation-history">
      {/* En-tête avec statistiques */}
      <div className="history-header">
        <h2>
          Historique des Conversations
        </h2>
        {stats && (
          <div className="history-stats">
            <div className="stat-item">
              <span className="stat-value">{stats.total_conversations}</span> conversations
            </div>
            <div className="stat-item">
              <span className="stat-value">{stats.total_sources}</span> sources
            </div>
            <div className="stat-item">
              <span className="stat-value">{stats.total_datasets}</span> datasets
            </div>
          </div>
        )}
      </div>

      {/* Contrôles de recherche et filtres */}
      <div className="history-controls">
        <div className="search-box">
          <input
            type="text"
            placeholder="Rechercher dans l'historique..."
            value={searchQuery}
            onChange={handleSearch}
          />
          <span className="search-icon"></span>
        </div>

        <div className="filter-buttons">
          <button
            className={`filter-btn ${filterMode === 'all' ? 'active' : ''}`}
            onClick={() => setFilterMode('all')}
          >
            Tout
          </button>
          <button
            className={`filter-btn ${filterMode === 'with-sources' ? 'active' : ''}`}
            onClick={() => setFilterMode('with-sources')}
          >
            Avec sources
          </button>
          <button
            className={`filter-btn ${filterMode === 'with-datasets' ? 'active' : ''}`}
            onClick={() => setFilterMode('with-datasets')}
          >
            Avec datasets
          </button>
        </div>
      </div>

      {/* Messages d'erreur */}
      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      {/* Liste des conversations */}
      {isLoading ? (
        <div className="loading-history">
          <div className="loading-spinner"></div>
          <p>Chargement de l'historique...</p>
        </div>
      ) : filteredConversations.length === 0 ? (
        <div className="empty-history">
          <div className="empty-history-icon">💭</div>
          <p>
            {searchQuery || filterMode !== 'all' 
              ? 'Aucune conversation trouvée'
              : 'Aucune conversation pour le moment'}
          </p>
        </div>
      ) : (
        <>
          <div className="history-list">
            {filteredConversations.map((conv) => (
              <div
                key={conv._id}
                className="history-item"
                onClick={() => onSelectConversation && onSelectConversation(conv)}
              >
                <div className="history-item-header">
                  <span className="history-timestamp">
                    {formatDate(conv.created_at)}
                  </span>
                  <div className="history-actions">
                    <button
                      className="action-btn delete"
                      onClick={(e) => handleDelete(conv._id, e)}
                      title="Supprimer"
                    >
                      X
                    </button>
                  </div>
                </div>

                <div className="history-content">
                  <div className="history-question">
                    {truncateText(conv.user_message, 100)}
                  </div>
                  <div 
                    className="history-answer" 
                    dangerouslySetInnerHTML={{ __html: truncateText(formatAnalysisContent(conv.bot_response), 120) }}
                  />
                </div>

                {conv.metadata && (
                  <div className="history-metadata">
                    {conv.metadata.sources_count > 0 && (
                      <div className="metadata-item">
                        <span className="metadata-badge sources">
                          {conv.metadata.sources_count} source{conv.metadata.sources_count > 1 ? 's' : ''}
                        </span>
                      </div>
                    )}
                    {conv.metadata.datasets_count > 0 && (
                      <div className="metadata-item">
                        <span className="metadata-badge datasets">
                          {conv.metadata.datasets_count} dataset{conv.metadata.datasets_count > 1 ? 's' : ''}
                        </span>
                      </div>
                    )}
                    {conv.metadata.charts_count > 0 && (
                      <div className="metadata-item">
                        <span className="metadata-badge charts">
                          {conv.metadata.charts_count} graphique{conv.metadata.charts_count > 1 ? 's' : ''}
                        </span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>

          {conversations.length >= limit && (
            <button
              className="load-more-btn"
              onClick={handleLoadMore}
            >
              Charger plus de conversations
            </button>
          )}
        </>
      )}
    </div>
  );
};

export default ConversationHistory;
