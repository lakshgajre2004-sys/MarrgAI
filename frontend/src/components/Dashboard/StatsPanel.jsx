import React, { useState } from 'react';
import { BarChart3, ChevronDown, ChevronUp, Clock, ShieldAlert, AlertTriangle, Gauge } from 'lucide-react';

export const StatsPanel = ({ activePotholesCount = 42, activeConstructionCount = 8 }) => {
  const [collapsed, setCollapsed] = useState(false);

  // Simulated metrics based on typical Bengaluru trends
  const avgSpeedOrr = 18; // km/h
  const bestTimeToTravel = "11:30 AM - 3:30 PM";

  if (collapsed) {
    return (
      <button
        onClick={() => setCollapsed(false)}
        className="absolute bottom-4 right-4 z-[1000] w-12 h-12 bg-bg-1 border border-border text-blue hover:text-white rounded-full flex items-center justify-center shadow-2xl transition-hover active:scale-95"
        title="Open stats panel"
      >
        <BarChart3 size={20} className="animate-pulse" />
      </button>
    );
  }

  return (
    <div className="absolute bottom-4 right-4 z-[1000] w-[240px] bg-bg-1 border border-border rounded-xl shadow-2xl overflow-hidden transition-all duration-300">
      {/* Header */}
      <div
        onClick={() => setCollapsed(true)}
        className="flex items-center justify-between px-3.5 py-2.5 bg-bg-2 cursor-pointer border-b border-border hover:bg-bg-3/50 select-none"
      >
        <div className="flex items-center gap-1.5 font-bold text-[10px] uppercase tracking-wider text-text-1">
          <BarChart3 size={14} className="text-blue" />
          <span>Live Bengaluru Stats</span>
        </div>
        <button className="text-text-3 hover:text-text-1 transition-colors">
          <ChevronDown size={14} />
        </button>
      </div>

      {/* Body */}
      <div className="p-3.5 flex flex-col gap-3.5 bg-bg-1/80">
        {/* Metric rows */}
        <div className="flex flex-col gap-2">
          {/* Construction Zones */}
          <div className="flex items-center justify-between bg-bg-2/40 border border-border/80 px-2.5 py-2 rounded-lg text-xs">
            <span className="flex items-center gap-1.5 text-text-2">
              <AlertTriangle size={13} className="text-orange" />
              Work Zones
            </span>
            <span className="font-extrabold text-text-1 tabular-nums">{activeConstructionCount}</span>
          </div>

          {/* Potholes */}
          <div className="flex items-center justify-between bg-bg-2/40 border border-border/80 px-2.5 py-2 rounded-lg text-xs">
            <span className="flex items-center gap-1.5 text-text-2">
              <ShieldAlert size={13} className="text-amber" />
              Potholes
            </span>
            <span className="font-extrabold text-text-1 tabular-nums">{activePotholesCount}</span>
          </div>

          {/* Avg Speed on ORR */}
          <div className="flex items-center justify-between bg-bg-2/40 border border-border/80 px-2.5 py-2 rounded-lg text-xs">
            <span className="flex items-center gap-1.5 text-text-2">
              <Gauge size={13} className="text-green" />
              Avg Speed (ORR)
            </span>
            <span className="font-extrabold text-text-1 tabular-nums text-green">{avgSpeedOrr} km/h</span>
          </div>
        </div>

        {/* Suggestion Card */}
        <div className="border border-border bg-bg-2/30 rounded-lg p-2.5 flex flex-col gap-1">
          <span className="text-[9px] font-bold uppercase tracking-wider text-text-3 flex items-center gap-1">
            <Clock size={10} className="text-blue" /> Best Time to Travel
          </span>
          <p className="text-xs font-bold text-text-1 leading-tight">{bestTimeToTravel}</p>
          <span className="text-[8.5px] text-text-3 font-medium">Avoids Outer Ring Road blockages.</span>
        </div>

        {/* Muted footer info */}
        <div className="text-[8px] text-text-3 font-semibold text-center uppercase tracking-wider">
          Live feed updated: Just now
        </div>
      </div>
    </div>
  );
};

export default StatsPanel;
