import React, { useState } from 'react';
import './HistoryPanel.css';

const HistoryPanel = ({ conversations, currentConversationId, onSelectConversation, onNewConversation, onDeleteConversation }) => {
  const [isExpanded, setIsExpanded] = useState(true);

  const formatDate = (timestamp) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));

    if (days === 0) {
      return `Aujourd'hui ${date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}`;
    } else if (days === 1) {
      return 'Hier';
    } else if (days < 7) {
      return `Il y a ${days} jours`;
    } else {
      return date.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' });
    }
  };

  const getConversationTitle = (conversation) => {
    // Utiliser le titre sauvegardé s'il existe
    if (conversation.title) {
      return conversation.title;
    }
    // Sinon, prendre le premier message utilisateur comme titre
    const firstUserMessage = conversation.messages?.find(m => m.sender === 'user');
    if (firstUserMessage) {
      return firstUserMessage.text.length > 60 
        ? firstUserMessage.text.substring(0, 60) + '...' 
        : firstUserMessage.text;
    }
    return 'Nouvelle conversation';
  };

  return (
    <div className={`history-panel ${isExpanded ? 'expanded' : 'collapsed'}`}>
      <div className="history-header">
        <button className="toggle-btn" onClick={() => setIsExpanded(!isExpanded)}>
          {isExpanded ? '◄' : '►'}
        </button>
        {isExpanded && (
          <>
            <h3>Historique</h3>
            <button className="new-chat-btn" onClick={onNewConversation} title="Nouvelle conversation">
              +
            </button>
          </>
        )}
      </div>

      {isExpanded && (
        <div className="history-list">
          {conversations.length === 0 ? (
            <div className="empty-history">
              <p>Aucune conversation</p>
            </div>
          ) : (
            conversations.map(conv => (
              <div
                key={conv.id}
                className={`history-item ${conv.id === currentConversationId ? 'active' : ''}`}
                onClick={() => onSelectConversation(conv.id)}
              >
                <div className="history-item-content">
                  <div className="history-item-title">{getConversationTitle(conv)}</div>
                  <div className="history-item-date">{formatDate(conv.createdAt)}</div>
                </div>
                <button
                  className="delete-btn"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteConversation(conv.id);
                  }}
                  title="Supprimer"
                >
                  ×
                </button>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default HistoryPanel;
