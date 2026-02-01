import React, { useState, useEffect } from 'react';
import { downloadDataset } from '../services/datasetService';
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import './QuantitativeAnalysis.css';

const COLORS = ['#0055b8', '#00338d', '#4a90e2', '#7cb5ec', '#a2c4e8', '#c8ddf0'];

const QuantitativeAnalysis = ({ datasets = [] }) => {
  const [downloadedDatasets, setDownloadedDatasets] = useState({});
  const [loadingDatasets, setLoadingDatasets] = useState({});
  const [chartData, setChartData] = useState({});
  
  console.log('📊 QuantitativeAnalysis - Datasets:', datasets);
  
  // Fonction pour générer des données de graphique à partir d'un dataset
  const generateChartData = (data) => {
    if (!data || !data.preview || data.preview.length === 0) return null;
    
    const columns = data.columns || [];
    const rows = data.preview || [];
    
    // Identifier les colonnes numériques
    const numericColumns = columns.filter(col => {
      const values = rows.map(row => row[col]).filter(v => v !== null && v !== undefined);
      return values.length > 0 && values.every(v => !isNaN(parseFloat(v)));
    });
    
    // Identifier les colonnes catégorielles (texte court)
    const categoricalColumns = columns.filter(col => {
      const values = rows.map(row => row[col]).filter(v => v !== null && v !== undefined);
      const uniqueValues = [...new Set(values)];
      return uniqueValues.length > 0 && uniqueValues.length <= 10 && 
             values.every(v => typeof v === 'string' && v.length < 50);
    });
    
    // Identifier les colonnes de date
    const dateColumns = columns.filter(col => {
      const sampleValue = rows[0]?.[col];
      if (!sampleValue) return false;
      const datePatterns = /(\d{4}[-\/]\d{2}[-\/]\d{2})|(\d{2}[-\/]\d{2}[-\/]\d{4})|(année|year|date|time)/i;
      return datePatterns.test(String(sampleValue)) || datePatterns.test(col);
    });
    
    const charts = [];
    
    // 1. Graphique temporel si colonne de date + colonnes numériques
    if (dateColumns.length > 0 && numericColumns.length > 0) {
      const dateCol = dateColumns[0];
      const valueCol = numericColumns[0];
      const chartData = rows
        .map(row => ({
          date: String(row[dateCol] || '').substring(0, 20),
          value: parseFloat(row[valueCol]) || 0
        }))
        .filter(d => d.date && !isNaN(d.value))
        .slice(0, 20);
      
      if (chartData.length > 0) {
        charts.push({
          type: 'line',
          title: `Évolution : ${valueCol}`,
          data: chartData,
          xKey: 'date',
          yKey: 'value'
        });
      }
    }
    
    // 2. Graphique en barres pour colonnes catégorielles
    if (categoricalColumns.length > 0 && numericColumns.length > 0) {
      const catCol = categoricalColumns[0];
      const valueCol = numericColumns[0];
      
      // Agréger les données par catégorie
      const aggregated = {};
      rows.forEach(row => {
        const cat = String(row[catCol] || 'Autre');
        const val = parseFloat(row[valueCol]) || 0;
        aggregated[cat] = (aggregated[cat] || 0) + val;
      });
      
      const chartData = Object.entries(aggregated)
        .map(([name, value]) => ({ name, value }))
        .sort((a, b) => b.value - a.value)
        .slice(0, 10);
      
      if (chartData.length > 0) {
        charts.push({
          type: 'bar',
          title: `${valueCol} par ${catCol}`,
          data: chartData
        });
      }
    }
    
    // 3. Graphique circulaire pour répartition
    if (categoricalColumns.length > 0) {
      const catCol = categoricalColumns[0];
      const distribution = {};
      rows.forEach(row => {
        const cat = String(row[catCol] || 'Autre');
        distribution[cat] = (distribution[cat] || 0) + 1;
      });
      
      const chartData = Object.entries(distribution)
        .map(([name, value]) => ({ name, value }))
        .sort((a, b) => b.value - a.value)
        .slice(0, 6);
      
      if (chartData.length > 1) {
        charts.push({
          type: 'pie',
          title: `Répartition par ${catCol}`,
          data: chartData
        });
      }
    }
    
    return charts.length > 0 ? charts : null;
  };
  
  const handleDownload = async (dataset) => {
    setLoadingDatasets(prev => ({ ...prev, [dataset.url]: true }));
    
    try {
      const parsedData = await downloadDataset(dataset.url);
      setDownloadedDatasets(prev => ({
        ...prev,
        [dataset.url]: parsedData
      }));
      
      // Générer les graphiques automatiquement
      const charts = generateChartData(parsedData);
      if (charts) {
        setChartData(prev => ({
          ...prev,
          [dataset.url]: charts
        }));
      }
    } catch (error) {
      console.error('Erreur lors du téléchargement:', error);
      alert('Erreur lors du téléchargement du dataset');
    } finally {
      setLoadingDatasets(prev => ({ ...prev, [dataset.url]: false }));
    }
  };
  
  // Générer automatiquement les graphiques pour les datasets avec preview
  useEffect(() => {
    datasets.forEach(dataset => {
      if (dataset.preview && dataset.preview.length > 0 && !chartData[dataset.url]) {
        const charts = generateChartData(dataset);
        if (charts) {
          setChartData(prev => ({
            ...prev,
            [dataset.url]: charts
          }));
        }
      }
    });
  }, [datasets]);
  
  return (
    <div className="quantitative-analysis">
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
                  
                  {/* Graphiques automatiques */}
                  {chartData[dataset.url] && chartData[dataset.url].length > 0 && (
                    <div className="charts-section">
                      <h5>📈 Visualisations</h5>
                      <div className="charts-grid">
                        {chartData[dataset.url].map((chart, chartIndex) => (
                          <div key={chartIndex} className="chart-card">
                            <h6>{chart.title}</h6>
                            <ResponsiveContainer width="100%" height={300}>
                              {chart.type === 'line' && (
                                <LineChart data={chart.data}>
                                  <CartesianGrid strokeDasharray="3 3" />
                                  <XAxis dataKey={chart.xKey} angle={-45} textAnchor="end" height={80} />
                                  <YAxis />
                                  <Tooltip />
                                  <Legend />
                                  <Line type="monotone" dataKey={chart.yKey} stroke="#0055b8" strokeWidth={2} />
                                </LineChart>
                              )}
                              {chart.type === 'bar' && (
                                <BarChart data={chart.data}>
                                  <CartesianGrid strokeDasharray="3 3" />
                                  <XAxis dataKey="name" angle={-45} textAnchor="end" height={80} />
                                  <YAxis />
                                  <Tooltip />
                                  <Legend />
                                  <Bar dataKey="value" fill="#0055b8" />
                                </BarChart>
                              )}
                              {chart.type === 'pie' && (
                                <PieChart>
                                  <Pie
                                    data={chart.data}
                                    dataKey="value"
                                    nameKey="name"
                                    cx="50%"
                                    cy="50%"
                                    outerRadius={100}
                                    label={(entry) => `${entry.name}: ${entry.value}`}
                                  >
                                    {chart.data.map((entry, index) => (
                                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                    ))}
                                  </Pie>
                                  <Tooltip />
                                </PieChart>
                              )}
                            </ResponsiveContainer>
                          </div>
                        ))}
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
