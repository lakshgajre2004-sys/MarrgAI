import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { MapPin, Navigation, Loader2, X } from 'lucide-react';

/**
 * Single-field geocoder search box.
 * Props:
 *   label       — "From" | "To"
 *   placeholder — placeholder text
 *   value       — { lat, lng, name } or null
 *   onChange    — (coord | null) => void
 *   onClear     — () => void
 */
export const SearchBox = ({ label, placeholder, value, onChange, onClear }) => {
  const [query, setQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef(null);

  const isFrom = label?.toLowerCase() === 'from';

  // Sync display text when external value changes (e.g. map click, swap)
  useEffect(() => {
    setQuery(value?.name || '');
  }, [value]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClick = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  // Debounced Nominatim fetch
  useEffect(() => {
    if (query.length < 3 || (value && value.name === query)) {
      setSuggestions([]);
      return;
    }

    const handler = setTimeout(async () => {
      setIsLoading(true);
      try {
        const response = await axios.get('https://nominatim.openstreetmap.org/search', {
          params: {
            q: `${query}, Bengaluru`,
            format: 'json',
            addressdetails: 1,
            limit: 5,
            viewbox: '77.34,13.14,77.84,12.80',
            bounded: 1,
          },
          headers: { 'Accept-Language': 'en' },
        });
        setSuggestions(response.data);
        setIsOpen(true);
      } catch (err) {
        console.error('[SearchBox] Nominatim error:', err);
      } finally {
        setIsLoading(false);
      }
    }, 400);

    return () => clearTimeout(handler);
  }, [query, value]);

  const handleSelect = (item) => {
    const name = item.display_name.split(',').slice(0, 3).join(',').trim();
    const coord = { lat: parseFloat(item.lat), lng: parseFloat(item.lon), name };
    setQuery(name);
    setSuggestions([]);
    setIsOpen(false);
    onChange(coord);
  };

  const handleClear = () => {
    setQuery('');
    setSuggestions([]);
    setIsOpen(false);
    if (onClear) onClear();
    else onChange(null);
  };

  return (
    <div ref={containerRef} className="relative w-full">
      <label className="block text-[11px] font-semibold uppercase tracking-wider mb-1"
             style={{ color: 'var(--text-3)' }}>
        {label}
      </label>

      <div className="relative">
        {/* Icon */}
        <div className="absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"
             style={{ color: isFrom ? 'var(--blue)' : 'var(--red)' }}>
          {isFrom ? <Navigation size={15} className="rotate-45" /> : <MapPin size={15} />}
        </div>

        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={placeholder || (isFrom ? 'Choose starting point...' : 'Enter destination...')}
          onFocus={() => query.length >= 3 && setIsOpen(true)}
          style={{
            width: '100%',
            height: '40px',
            paddingLeft: '36px',
            paddingRight: '32px',
            backgroundColor: 'var(--bg-2)',
            color: '#f2f2f2',
            border: `1px solid var(--border)`,
            borderLeft: `4px solid ${isFrom ? 'var(--blue)' : 'var(--red)'}`,
            borderRadius: '8px',
            fontSize: '12px',
            fontFamily: 'inherit',
            fontWeight: 500,
            outline: 'none',
            transition: 'border-color 150ms',
            boxSizing: 'border-box',
          }}
          onFocus_={(e) => { e.target.style.borderColor = 'var(--blue)'; }}
        />

        {/* Right icon: spinner or clear */}
        {isLoading ? (
          <div className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none"
               style={{ color: 'var(--text-3)' }}>
            <Loader2 size={14} className="animate-spin" />
          </div>
        ) : query ? (
          <button
            type="button"
            onClick={handleClear}
            className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors"
            style={{ color: 'var(--text-3)', background: 'none', border: 'none', cursor: 'pointer', padding: 0 }}
            onMouseEnter={(e) => e.currentTarget.style.color = 'var(--text-1)'}
            onMouseLeave={(e) => e.currentTarget.style.color = 'var(--text-3)'}
          >
            <X size={14} />
          </button>
        ) : null}
      </div>

      {/* Suggestions dropdown */}
      {isOpen && suggestions.length > 0 && (
        <ul
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: '100%',
            marginTop: '4px',
            maxHeight: '208px',
            overflowY: 'auto',
            backgroundColor: '#1e1e1e',
            border: '1px solid var(--border)',
            borderRadius: '8px',
            boxShadow: '0 20px 40px rgba(0,0,0,0.6)',
            zIndex: 9999,
            listStyle: 'none',
            padding: 0,
            margin: '4px 0 0 0',
          }}
        >
          {suggestions.map((item, idx) => (
            <li
              key={idx}
              onClick={() => handleSelect(item)}
              style={{
                padding: '10px 14px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'flex-start',
                gap: '8px',
                borderBottom: idx < suggestions.length - 1 ? '1px solid rgba(51,51,51,0.6)' : 'none',
                transition: 'background-color 150ms',
              }}
              onMouseEnter={(e) => e.currentTarget.style.backgroundColor = 'var(--bg-3)'}
              onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
            >
              <MapPin size={13} style={{ marginTop: '2px', flexShrink: 0, color: 'var(--text-3)' }} />
              <div>
                <p style={{ fontSize: '12px', fontWeight: 600, color: '#f2f2f2', margin: 0 }}>
                  {item.display_name.split(',')[0]}
                </p>
                <p style={{ fontSize: '10px', color: 'var(--text-2)', marginTop: '2px', overflow: 'hidden',
                            textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '230px' }}>
                  {item.display_name.split(',').slice(1).join(',')}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default SearchBox;
