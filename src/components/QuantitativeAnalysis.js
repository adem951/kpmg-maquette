import React, { useState } from 'react';
import { downloadDataset } from '../services/datasetService';
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import './QuantitativeAnalysis.css';

const COLORS = ['#0055B8', '#00A3E0', '#00C853', '#FF6B6B', '#FFA726', '#AB47BC', '#26C6DA', '#66BB6A'];

const QuantitativeAnalysis = ({ datasets = [], charts = [] }) => {
  const [downloadedDatasets, setDownloadedDatasets] = useState({});
  const [loadingDatasets, setLoadingDatasets] = useState({});
  
  console.log('📊 QuantitativeAnalysis - Datasets:', datasets);
  console.log('📈 QuantitativeAnalysis - Charts:', charts);
  
  const renderChart = (chart, index) => {
    const chartData = chart.data;
    
    if (chart.type === 'bar' || chart.type === 'histogram') {
      const data = chartData.labels.map((label, i) => ({
        name: label,
        value: chartData.values[i]
      }));
      
      return (
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="value" fill="#0055B8" name={chartData.y_label || 'Valeur'} />
          </BarChart>
        </ResponsiveContainer>
      );
    }
    
    if (chart.type === 'line') {
      const data = chartData.labels.map((label, i) => ({
        name: label,
        value: chartData.values[i]
      }));
      
      return (
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="value" stroke="#0055B8" strokeWidth={2} name={chartData.y_label || 'Valeur'} />
          </LineChart>
        </ResponsiveContainer>
      );
    }
    
    if (chart.type === 'pie') {
      const data = chartData.labels.map((label, i) => ({
        name: label,
        value: chartData.values[i]
      }));
      
      return (
        <ResponsiveContainer width="100%" height={300}>
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              labelLine={false}
              label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
              outerRadius={80}
              fill="#8884d8"
              dataKey="value"
            >
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
          </PieChart>
        </ResponsiveContainer>
      );
    }
    
    return null;
  };
  
  const handleDownload = async (dataset) => {
    setLoadingDatasets(prev => ({ ...prev, [dataset.url]: true }));
    
    try {
      const parsedData = await downloadDataset(dataset.url);
      setDownloadedDatasets(prev => ({
        ...prev,
        [dataset.url]: parsedData
      }));
    } catch (error) {
      console.error('Erreur lors du téléchargement:', error);
      alert('Erreur lors du téléchargement du dataset');
    } finally {
      setLoadingDatasets(prev => ({ ...prev, [dataset.url]: false }));
    }
  };
  
  return (
    <div className="quantitative-analysis">
      {/* Section Graphiques */}
      {charts && charts.length > 0 && (
        <div className="charts-section">
          <h3>📈 Visualisations des données</h3>
          <div className="charts-grid">
            {charts.map((chart, index) => (
              <div key={index} className="chart-card">
                <div className="chart-header">
                  <h4>{chart.title}</h4>
                  {chart.reason && (
                    <p className="chart-reason">💡 {chart.reason}</p>
                  )}
                </div>
                <div className="chart-container">
                  {renderChart(chart, index)}
                </div>
                <div className="chart-footer">
                  <span className="chart-source">Source: {chart.dataset_title}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Section Datasets */}
      {datasets && datasets.length > 0 && (
        <div className="datasets-section">
          <h3>📊 Datasets disponibles</h3>
          {datasets.map((dataset, index) => {
            const downloaded = downloadedDatasets[dataset.url];
            const isLoading = loadingDatasets[dataset.url];
            
            return (
              <div key={index} className="dataset-card">
                <div className="dataset-header">
                  <h4>{dataset.title}</h4>
                  {dataset.source && (
                    <span className="dataset-source-badge">{dataset.source}</span>
                  )}
                </div>
                
                <div className="dataset-info">
                  {dataset.description && (
                    <p className="dataset-description">{dataset.description}</p>
                  )}
                  {dataset.organization && (
                    <p><strong>Organisation:</strong> {dataset.organization}</p>
                  )}
                  {dataset.total_rows !== undefined && dataset.total_rows > 0 && (
                    <p><strong>Nombre de lignes:</strong> {dataset.total_rows.toLocaleString()}</p>
                  )}
                  
                  {/* Aperçu automatique si disponible */}
                  {dataset.preview && dataset.preview.length > 0 && (
                    <div className="dataset-quick-preview">
                      <h5>📋 Aperçu (5 premières lignes)</h5>
                      <div className="table-wrapper">
                        <table className="preview-table-compact">
                          <thead>
                            <tr>
                              {dataset.preview_columns.slice(0, 5).map((col, colIndex) => (
                                <th key={colIndex}>{col}</th>
                              ))}
                              {dataset.preview_columns.length > 5 && <th>...</th>}
                            </tr>
                          </thead>
                          <tbody>
                            {dataset.preview.map((row, rowIndex) => (
                              <tr key={rowIndex}>
                                {dataset.preview_columns.slice(0, 5).map((col, colIndex) => (
                                  <td key={colIndex} title={String(row[col] || '-')}>
                                    {row[col] !== null && row[col] !== undefined 
                                      ? String(row[col]).substring(0, 50) + (String(row[col]).length > 50 ? '...' : '')
                                      : '-'}
                                  </td>
                                ))}
                                {dataset.preview_columns.length > 5 && <td>...</td>}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                  
                  <a 
                    href={dataset.url} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="dataset-link-external"
                  >
                    Voir sur {dataset.source || 'le site'} →
                  </a>
                  
                  {!downloaded && (
                    <button 
                      className="download-btn"
                      onClick={() => handleDownload(dataset)}
                      disabled={isLoading}
                    >
                      {isLoading ? '⏳ Téléchargement...' : '📥 Télécharger le dataset complet'}
                    </button>
                  )}
                </div>
                
                {downloaded && (
                  <div className="dataset-preview">
                    <div className="preview-header">
                      <h5>Aperçu du dataset</h5>
                      <div className="preview-stats">
                        <span>Total: {downloaded.total_rows} lignes</span>
                        <span>Colonnes: {downloaded.columns.length}</span>
                        <span>Format: {downloaded.format.toUpperCase()}</span>
                      </div>
                    </div>
                    <div className="table-wrapper">
                      <table className="preview-table">
                        <thead>
                          <tr>
                            {downloaded.columns.map((col, colIndex) => (
                              <th key={colIndex}>{col}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {downloaded.preview.map((row, rowIndex) => (
                            <tr key={rowIndex}>
                              {downloaded.columns.map((col, colIndex) => (
                                <td key={colIndex}>
                                  {row[col] !== null && row[col] !== undefined ? String(row[col]) : '-'}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default QuantitativeAnalysis;
