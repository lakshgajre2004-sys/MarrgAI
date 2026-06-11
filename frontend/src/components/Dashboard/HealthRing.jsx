import React, { useEffect, useState } from 'react';

export const HealthRing = ({ score = 100, size = 64, strokeWidth = 5 }) => {
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  // Initialize offset at circumference (0% progress) for mount animation
  const [offset, setOffset] = useState(circumference);
  
  useEffect(() => {
    const targetOffset = circumference - (score / 100) * circumference;
    const timer = setTimeout(() => {
      setOffset(targetOffset);
    }, 50); // slight delay to trigger transition
    return () => clearTimeout(timer);
  }, [score, circumference]);

  let strokeColor = 'var(--green)';
  if (score < 50) {
    strokeColor = 'var(--red)';
  } else if (score < 80) {
    strokeColor = 'var(--amber)';
  }

  return (
    <div className="relative flex flex-col items-center justify-center select-none" style={{ width: size, height: size }}>
      <svg className="transform -rotate-90" width={size} height={size}>
        {/* Track circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="transparent"
          stroke="var(--border)"
          strokeWidth={strokeWidth}
        />
        {/* Progress circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="transparent"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-500 ease-out"
        />
      </svg>
      {/* Score inside center */}
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-sm font-extrabold text-white leading-none tabular-nums">
          {score}
        </span>
        <span className="text-[7.5px] text-text-3 font-semibold uppercase tracking-wider scale-90 leading-none mt-0.5">
          health
        </span>
      </div>
    </div>
  );
};

export default HealthRing;
