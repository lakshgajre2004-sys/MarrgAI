import React, { useEffect, useRef } from 'react';
import { useMap } from 'react-leaflet';
import L from 'leaflet';
import { ShieldAlert, CheckCircle, Calendar, User, AlertTriangle } from 'lucide-react';
import ReactDOMServer from 'react-dom/server';

export const HazardMarkers = ({ potholes, constructionZones, onVerifyPothole }) => {
  const map = useMap();
  const clusterGroupRef = useRef(null);

  // Initialize marker cluster group
  useEffect(() => {
    if (!window.L || !window.L.markerClusterGroup) {
      console.warn('[HazardMarkers] Leaflet.markercluster library not loaded yet.');
      return;
    }
    
    const clusterGroup = window.L.markerClusterGroup({
      showCoverageOnHover: false,
      maxClusterRadius: 50,
      disableClusteringAtZoom: 15,
    });
    
    clusterGroupRef.current = clusterGroup;
    map.addLayer(clusterGroup);

    return () => {
      if (clusterGroup) {
        map.removeLayer(clusterGroup);
      }
    };
  }, [map]);

  // Update markers when hazard data changes
  useEffect(() => {
    const clusterGroup = clusterGroupRef.current;
    if (!clusterGroup) return;

    clusterGroup.clearLayers();

    // 1. Render Potholes
    if (potholes) {
      potholes.forEach((p) => {
        const iconColor = p.verified ? 'var(--amber)' : 'var(--orange)';
        const marker = L.marker([p.lat, p.lng], {
          icon: L.divIcon({
            className: 'custom-pothole-marker-container',
            html: `
              <div class="flex items-center justify-center rounded-full border border-white text-white font-black shadow-md cursor-pointer transition-hover" 
                   style="background-color: ${iconColor}; width: 18px; height: 18px; font-size: 11px; line-height: 18px; text-align: center;">
                !
              </div>
            `,
            iconSize: [18, 18],
            iconAnchor: [9, 9],
          }),
        });

        // Generate popup content
        const popupNode = document.createElement('div');
        popupNode.className = 'p-1.5 min-w-[200px] text-text-1';
        popupNode.innerHTML = `
          <div class="flex items-center justify-between mb-1.5 pb-1 border-b border-border">
            <span class="flex items-center gap-1 font-bold text-orange">
              ⚠️ Pothole (Lvl ${p.severity}/5)
            </span>
            ${p.verified 
              ? '<span class="text-[9px] bg-green/10 text-green px-1.5 py-0.5 rounded font-semibold">Verified</span>' 
              : '<span class="text-[9px] bg-orange/10 text-orange px-1.5 py-0.5 rounded font-semibold">Citizen</span>'
            }
          </div>
          <p class="text-xs text-text-2 mb-2 italic">"${p.description || 'No details'}"</p>
          ${p.photo_url ? `<div class="w-full h-24 mb-2 rounded overflow-hidden bg-bg-3"><img src="${p.photo_url}" class="w-full h-full object-cover" /></div>` : ''}
          <div class="flex flex-col gap-0.5 text-[9px] text-text-3 font-semibold mb-2">
            <span>By: ${p.reported_by}</span>
            <span>Date: ${new Date(p.reported_at).toLocaleDateString()}</span>
          </div>
          ${!p.verified ? `<button class="w-full py-1 text-center bg-blue hover:bg-blue-600 text-white rounded text-[10px] font-bold uppercase tracking-wider transition-colors verify-btn" data-id="${p.id}">Verify Pothole</button>` : ''}
        `;

        // Attach event listener inside popup open
        marker.bindPopup(popupNode);
        
        marker.on('popupopen', () => {
          const btn = popupNode.querySelector('.verify-btn');
          if (btn) {
            btn.onclick = () => {
              onVerifyPothole(p.id);
              marker.closePopup();
            };
          }
        });

        clusterGroup.addLayer(marker);
      });
    }

    // 2. Render Construction Zones
    if (constructionZones) {
      constructionZones.forEach((cz) => {
        const marker = L.marker([cz.lat, cz.lng], {
          icon: L.divIcon({
            className: 'custom-construction-marker-container',
            html: `
              <div class="flex items-center justify-center rounded border border-black shadow-md font-bold text-white cursor-pointer" 
                   style="width: 20px; height: 20px; background: repeating-linear-gradient(45deg, var(--amber), var(--amber) 3px, #000 3px, #000 6px); font-size: 10px;">
                🚧
              </div>
            `,
            iconSize: [20, 20],
            iconAnchor: [10, 10],
          }),
        });

        const popupNode = document.createElement('div');
        popupNode.className = 'p-1.5 min-w-[220px] text-text-1';
        popupNode.innerHTML = `
          <div class="flex items-center gap-1 font-bold text-amber mb-1.5 pb-1 border-b border-border">
            👷 Construction Zone
          </div>
          <h4 class="text-xs font-bold text-white mb-1">${cz.name}</h4>
          <p class="text-xs text-text-2 mb-2 leading-tight">${cz.description || 'Roadworks in progress.'}</p>
          <div class="flex flex-col gap-0.5 text-[9px] text-text-3 font-semibold">
            <span>Severity: <span class="text-orange font-bold uppercase">${cz.severity}</span></span>
            <span>Radius: ${cz.radius_m}m</span>
            <span>End Date: ${new Date(cz.end_date).toLocaleDateString()}</span>
          </div>
        `;

        marker.bindPopup(popupNode);
        clusterGroup.addLayer(marker);
      });
    }
  }, [potholes, constructionZones, onVerifyPothole]);

  return null;
};

export default HazardMarkers;
