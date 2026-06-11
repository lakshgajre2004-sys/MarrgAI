import React from 'react';
import { Navigation, AlertTriangle, ShieldAlert, Check } from 'lucide-react';
import HealthRing from '../Dashboard/HealthRing';

const CongestionBadge = ({ level }) => {
  const lvl = (level || 'low').toLowerCase();
  if (lvl === 'high') {
    return (
      <span style={{
        fontSize: '9px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em',
        padding: '2px 7px', borderRadius: '999px',
        background: 'rgba(239,68,68,0.12)', color: '#f87171',
        border: '1px solid rgba(239,68,68,0.25)',
      }}>Heavy</span>
    );
  }
  if (lvl === 'medium') {
    return (
      <span style={{
        fontSize: '9px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em',
        padding: '2px 7px', borderRadius: '999px',
        background: 'rgba(245,158,11,0.12)', color: '#fbbf24',
        border: '1px solid rgba(245,158,11,0.25)',
      }}>Moderate</span>
    );
  }
  return (
    <span style={{
      fontSize: '9px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em',
      padding: '2px 7px', borderRadius: '999px',
      background: 'rgba(34,197,94,0.12)', color: '#4ade80',
      border: '1px solid rgba(34,197,94,0.25)',
    }}>Free Flow</span>
  );
};

export const RouteCard = ({ route, isActive, onSelect, onHover }) => {
  const {
    label = 'Route',
    mode = 'fastest',
    distance_km,
    estimated_time_min,
    road_health_score = 75,
    pothole_count = 0,
    construction_blocks = 0,
    congestion_level = 'low',
  } = route;

  const isRecommended = label === 'Recommended';

  // Map mode to its accent colour
  const modeColor =
    mode === 'smoothest' ? 'var(--green)'
    : mode === 'safest'  ? 'var(--purple)'
    : 'var(--blue)';

  return (
    <div
      onClick={onSelect}
      onMouseEnter={() => onHover && onHover(route.route_id)}
      onMouseLeave={() => onHover && onHover(null)}
      style={{
        position: 'relative',
        display: 'flex',
        flexDirection: 'column',
        padding: '14px',
        borderRadius: '12px',
        border: `1px solid ${isActive ? 'var(--blue)' : 'var(--border)'}`,
        background: isActive ? 'var(--bg-2)' : 'var(--bg-1)',
        cursor: 'pointer',
        transition: 'all 150ms ease',
        boxShadow: isActive ? '0 4px 20px rgba(59,130,246,0.08)' : 'none',
        userSelect: 'none',
      }}
      onMouseEnter_={(e) => { if (!isActive) e.currentTarget.style.background = 'var(--bg-2)'; }}
      onMouseLeave_={(e) => { if (!isActive) e.currentTarget.style.background = 'var(--bg-1)'; }}
    >
      {/* Route Badge Row */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
        <span style={{
          fontSize: '9px', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em',
          padding: '2px 7px', borderRadius: '4px',
          background: isRecommended ? 'rgba(59,130,246,0.15)' : 'var(--bg-3)',
          color: isRecommended ? 'var(--blue)' : 'var(--text-2)',
        }}>
          {label}
        </span>
        <CongestionBadge level={congestion_level} />
      </div>

      {/* Time + HealthRing row */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '3px' }}>
            <span style={{ fontSize: '28px', fontWeight: 800, color: 'var(--text-1)', fontVariantNumeric: 'tabular-nums', lineHeight: 1 }}>
              {estimated_time_min ?? '—'}
            </span>
            <span style={{ fontSize: '13px', color: 'var(--text-2)', fontWeight: 500 }}>min</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11px', color: 'var(--text-2)', marginTop: '4px' }}>
            <Navigation size={11} style={{ transform: 'rotate(45deg)', color: 'var(--text-3)' }} />
            <span>{distance_km != null ? `${distance_km} km` : '—'}</span>
            <span>•</span>
            <span style={{ textTransform: 'capitalize' }}>{mode}</span>
          </div>
        </div>

        <div style={{ flexShrink: 0 }}>
          <HealthRing score={road_health_score ?? 75} size={52} strokeWidth={4.5} />
        </div>
      </div>

      {/* Hazards row */}
      <div style={{
        display: 'flex', gap: '14px', paddingTop: '10px',
        borderTop: '1px solid var(--border)', marginBottom: '10px',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11px', color: 'var(--text-2)' }}>
          <ShieldAlert size={13} style={{ color: pothole_count > 0 ? 'var(--amber)' : 'var(--text-3)' }} />
          <span>
            <strong style={{ fontVariantNumeric: 'tabular-nums' }}>{pothole_count}</strong>{' '}
            {pothole_count === 1 ? 'Pothole' : 'Potholes'}
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11px', color: 'var(--text-2)' }}>
          <AlertTriangle size={13} style={{ color: construction_blocks > 0 ? 'var(--orange)' : 'var(--text-3)' }} />
          <span>
            <strong style={{ fontVariantNumeric: 'tabular-nums' }}>{construction_blocks}</strong>{' '}
            {construction_blocks === 1 ? 'Work Zone' : 'Work Zones'}
          </span>
        </div>
      </div>

      {/* CTA button */}
      <button
        onClick={(e) => { e.stopPropagation(); onSelect(); }}
        style={{
          width: '100%', padding: '7px 0', borderRadius: '8px',
          fontWeight: 700, fontSize: '11px', textTransform: 'uppercase',
          letterSpacing: '0.07em', textAlign: 'center', color: '#fff',
          background: isRecommended ? 'var(--blue)' : 'var(--bg-3)',
          border: 'none', cursor: 'pointer', transition: 'background 150ms',
          fontFamily: 'inherit',
        }}
      >
        Use this route
      </button>

      {/* Active tick */}
      {isActive && (
        <div style={{
          position: 'absolute', top: '10px', right: '10px',
          width: '18px', height: '18px', borderRadius: '50%',
          background: 'var(--blue)', display: 'flex', alignItems: 'center',
          justifyContent: 'center', border: '1px solid rgba(255,255,255,0.15)',
        }}>
          <Check size={11} color="#fff" strokeWidth={3} />
        </div>
      )}
    </div>
  );
};

export default RouteCard;
