import React, { useState, useEffect } from 'react';
import { ShieldAlert, AlertTriangle, AlertCircle, Camera, Check, MapPin, X, Loader2 } from 'lucide-react';

export const ReportForm = ({ clickedLocation, onSubmitReport, onCancel, isLoading }) => {
  const [hazardType, setHazardType] = useState('pothole'); // pothole / construction
  const [severity, setSeverity] = useState(3);
  const [description, setDescription] = useState('');
  const [reportedBy, setReportedBy] = useState('');
  const [photoBase64, setPhotoBase64] = useState('');
  const [photoPreview, setPhotoPreview] = useState(null);

  // Construction specific parameters
  const [constName, setConstName] = useState('');
  const [radiusM, setRadiusM] = useState(50);
  const [constSeverity, setConstSeverity] = useState('minor'); // minor, major, road_closed
  const [daysDuration, setDaysDuration] = useState(30);

  const handlePhotoUpload = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    // Preview
    const readerForPreview = new FileReader();
    readerForPreview.onloadend = () => {
      setPhotoPreview(readerForPreview.result);
    };
    readerForPreview.readAsDataURL(file);

    // Encode to base64
    const readerForBase64 = new FileReader();
    readerForBase64.onloadend = () => {
      setPhotoBase64(readerForBase64.result);
    };
    readerForBase64.readAsDataURL(file);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!clickedLocation) return;

    if (hazardType === 'pothole') {
      onSubmitReport({
        type: 'pothole',
        lat: clickedLocation.lat,
        lng: clickedLocation.lng,
        severity,
        description,
        photo_url: photoBase64,
        reported_by: reportedBy || 'Citizen'
      });
    } else {
      // Create construction zone
      const startDate = new Date();
      const endDate = new Date();
      endDate.setDate(startDate.getDate() + parseInt(daysDuration));
      
      onSubmitReport({
        type: 'construction',
        name: constName || 'Road Maintenance Works',
        lat: clickedLocation.lat,
        lng: clickedLocation.lng,
        radius_m: parseFloat(radiusM),
        start_date: startDate.toISOString(),
        end_date: endDate.toISOString(),
        severity: constSeverity,
        description
      });
    }
  };

  return (
    <div className="flex flex-col gap-4 bg-bg-card p-4 rounded-xl border border-border shadow-2xl animate-fade-in text-sm">
      <div className="flex justify-between items-center pb-2 border-b border-border">
        <h3 className="font-bold text-white flex items-center gap-1.5">
          <ShieldAlert size={16} className="text-accent-amber" />
          <span>Report Hazard</span>
        </h3>
        <button
          onClick={onCancel}
          className="text-text-secondary hover:text-white transition-colors"
        >
          <X size={16} />
        </button>
      </div>

      {/* Map Click Instructions */}
      {!clickedLocation ? (
        <div className="bg-accent-blue/10 border border-accent-blue/20 rounded-lg p-3 flex items-start gap-2.5 text-accent-blue">
          <MapPin size={18} className="shrink-0 mt-0.5 animate-bounce" />
          <p className="text-xs font-medium leading-relaxed">
            Click anywhere on the map to pin the exact hazard location, then fill in details.
          </p>
        </div>
      ) : (
        <div className="bg-zinc-800/40 border border-border rounded-lg p-2 flex items-center justify-between text-xs text-text-secondary">
          <span className="flex items-center gap-1">
            <MapPin size={14} className="text-accent-green" />
            Location selected: {clickedLocation.lat.toFixed(5)}, {clickedLocation.lng.toFixed(5)}
          </span>
          <span className="text-[10px] bg-green-500/20 text-green-400 px-1.5 py-0.5 rounded uppercase font-semibold">
            Pinned
          </span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex flex-col gap-3.5">
        {/* Hazard Type Selector */}
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1.5">
            Hazard Type
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setHazardType('pothole')}
              className={`py-2 px-3 rounded-lg border font-semibold text-xs transition-colors flex items-center justify-center gap-1.5 ${
                hazardType === 'pothole'
                  ? 'border-accent-amber bg-accent-amber/10 text-accent-amber'
                  : 'border-border bg-bg-secondary/40 text-text-secondary hover:border-zinc-700'
              }`}
            >
              <AlertCircle size={14} />
              Pothole
            </button>
            
            <button
              type="button"
              onClick={() => setHazardType('construction')}
              className={`py-2 px-3 rounded-lg border font-semibold text-xs transition-colors flex items-center justify-center gap-1.5 ${
                hazardType === 'construction'
                  ? 'border-accent-purple bg-accent-purple/10 text-accent-purple'
                  : 'border-border bg-bg-secondary/40 text-text-secondary hover:border-zinc-700'
              }`}
            >
              <AlertTriangle size={14} />
              Work Zone
            </button>
          </div>
        </div>

        {/* Pothole Specific Fields */}
        {hazardType === 'pothole' ? (
          <>
            {/* Pothole Severity */}
            <div>
              <div className="flex justify-between items-center mb-1">
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
                  Pothole Severity
                </label>
                <span className="text-xs font-bold text-white">
                  {severity} / 5
                </span>
              </div>
              <input
                type="range"
                min="1"
                max="5"
                value={severity}
                onChange={(e) => setSeverity(parseInt(e.target.value))}
                className="w-full h-1 bg-zinc-800 rounded-lg appearance-none cursor-pointer accent-accent-amber"
              />
              <div className="flex justify-between text-[10px] text-text-secondary mt-1 font-semibold">
                <span>1 (Minor crack)</span>
                <span>5 (Axle breaker)</span>
              </div>
            </div>

            {/* Reported By */}
            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1">
                Your Name
              </label>
              <input
                type="text"
                value={reportedBy}
                onChange={(e) => setReportedBy(e.target.value)}
                placeholder="Citizen Reporter"
                className="w-full h-9 px-3 bg-bg-secondary border border-border rounded-lg text-xs text-text-primary placeholder-zinc-600 focus:outline-none focus:border-accent-blue transition-colors"
              />
            </div>
          </>
        ) : (
          <>
            {/* Construction Specific Fields */}
            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1">
                Project Name
              </label>
              <input
                type="text"
                required
                value={constName}
                onChange={(e) => setConstName(e.target.value)}
                placeholder="e.g. Metro Line Extension"
                className="w-full h-9 px-3 bg-bg-secondary border border-border rounded-lg text-xs text-text-primary placeholder-zinc-600 focus:outline-none focus:border-accent-blue transition-colors"
              />
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1">
                  Radius (meters)
                </label>
                <input
                  type="number"
                  min="10"
                  max="500"
                  value={radiusM}
                  onChange={(e) => setRadiusM(e.target.value)}
                  className="w-full h-9 px-3 bg-bg-secondary border border-border rounded-lg text-xs text-text-primary focus:outline-none focus:border-accent-blue transition-colors"
                />
              </div>

              <div>
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1">
                  Duration (days)
                </label>
                <input
                  type="number"
                  min="1"
                  max="365"
                  value={daysDuration}
                  onChange={(e) => setDaysDuration(e.target.value)}
                  className="w-full h-9 px-3 bg-bg-secondary border border-border rounded-lg text-xs text-text-primary focus:outline-none focus:border-accent-blue transition-colors"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1">
                Work Severity
              </label>
              <select
                value={constSeverity}
                onChange={(e) => setConstSeverity(e.target.value)}
                className="w-full h-9 px-2 bg-bg-secondary border border-border rounded-lg text-xs text-text-primary focus:outline-none focus:border-accent-blue transition-colors"
              >
                <option value="minor">Minor delay</option>
                <option value="major">Major congestion</option>
                <option value="road_closed">Road Fully Closed</option>
              </select>
            </div>
          </>
        )}

        {/* Hazard Description */}
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1">
            Description & Details
          </label>
          <textarea
            required
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder={hazardType === 'pothole' ? "Describe location details, depth, lane blocked..." : "Describe the diversions, work scope, alternative routes..."}
            rows="2"
            className="w-full px-3 py-2 bg-bg-secondary border border-border rounded-lg text-xs text-text-primary placeholder-zinc-600 focus:outline-none focus:border-accent-blue resize-none transition-colors"
          />
        </div>

        {/* Image Attachment (For Potholes) */}
        {hazardType === 'pothole' && (
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-text-secondary mb-1.5">
              Photo Evidence
            </label>
            <div className="flex items-center gap-3">
              <label className="cursor-pointer flex items-center justify-center w-12 h-12 bg-bg-secondary hover:bg-zinc-800 border border-border border-dashed rounded-lg text-text-secondary hover:text-white transition-all shrink-0">
                <Camera size={18} />
                <input
                  type="file"
                  accept="image/*"
                  onChange={handlePhotoUpload}
                  className="hidden"
                />
              </label>
              
              {photoPreview ? (
                <div className="relative w-12 h-12 rounded overflow-hidden border border-border shrink-0">
                  <img src={photoPreview} alt="Preview" className="w-full h-full object-cover" />
                  <button
                    type="button"
                    onClick={() => { setPhotoPreview(null); setPhotoBase64(''); }}
                    className="absolute -top-1 -right-1 bg-red-500 text-white rounded-full p-0.5 scale-75"
                  >
                    <X size={12} />
                  </button>
                </div>
              ) : (
                <span className="text-[10px] text-zinc-500 leading-tight">
                  Upload photos to help verify speed limits & comfort ratings
                </span>
              )}
            </div>
          </div>
        )}

        {/* Submit Actions */}
        <div className="flex gap-2 pt-2">
          <button
            type="button"
            onClick={onCancel}
            className="flex-1 py-2 rounded-lg border border-border text-xs font-semibold text-text-secondary hover:bg-zinc-800 hover:text-white transition-colors"
          >
            Cancel
          </button>
          
          <button
            type="submit"
            disabled={!clickedLocation || isLoading}
            className="flex-1 py-2 rounded-lg bg-accent-blue hover:bg-blue-600 disabled:bg-zinc-800 disabled:text-zinc-600 disabled:cursor-not-allowed text-xs font-bold text-white transition-colors flex items-center justify-center gap-1.5"
          >
            {isLoading ? (
              <>
                <Loader2 size={14} className="animate-spin" />
                Submitting
              </>
            ) : (
              <>
                <Check size={14} />
                Submit Report
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
};

export default ReportForm;
