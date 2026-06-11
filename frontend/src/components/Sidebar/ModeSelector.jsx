import React from 'react';
import { Clock, Shield, Milestone } from 'lucide-react';

const MODES = [
  {
    id: 'fastest',
    label: 'Fastest',
    icon: Clock,
    color: 'var(--blue)',
    desc: 'Minimises travel time, avoids delay penalties',
  },
  {
    id: 'smoothest',
    label: 'Smoothest',
    icon: Milestone,
    color: 'var(--green)',
    desc: 'Avoids potholes and rough road surfaces',
  },
  {
    id: 'safest',
    label: 'Safest',
    icon: Shield,
    color: 'var(--purple)',
    desc: 'Avoids construction zones and bad roads',
  },
];

export const ModeSelector = ({ selectedMode, onChange }) => {
  return (
    <div style={{ width: '100%' }}>
      <label
        style={{
          display: 'block',
          fontSize: '11px',
          fontWeight: 600,
          textTransform: 'uppercase',
          letterSpacing: '0.08em',
          color: 'var(--text-3)',
          marginBottom: '8px',
        }}
      >
        Optimization Mode
      </label>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px' }}>
        {MODES.map((m) => {
          const Icon = m.icon;
          const isActive = selectedMode === m.id;

          return (
            <button
              key={m.id}
              onClick={() => onChange(m.id)}
              title={m.desc}
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                padding: '10px 4px',
                borderRadius: '12px',
                border: `1px solid ${isActive ? m.color : 'var(--border)'}`,
                background: isActive
                  ? `${m.color}22`   /* 13% opacity tint */
                  : 'var(--bg-2)',
                color: isActive ? m.color : 'var(--text-2)',
                fontSize: '11px',
                fontWeight: 600,
                fontFamily: 'inherit',
                cursor: 'pointer',
                transition: 'all 150ms ease',
                outline: 'none',
                boxShadow: isActive ? `0 0 0 1px ${m.color}55` : 'none',
              }}
              onMouseEnter={(e) => {
                if (!isActive) {
                  e.currentTarget.style.borderColor = `${m.color}88`;
                  e.currentTarget.style.background = `${m.color}11`;
                }
              }}
              onMouseLeave={(e) => {
                if (!isActive) {
                  e.currentTarget.style.borderColor = 'var(--border)';
                  e.currentTarget.style.background = 'var(--bg-2)';
                }
              }}
            >
              <Icon size={18} style={{ marginBottom: '4px' }} />
              <span>{m.label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
};

export default ModeSelector;
