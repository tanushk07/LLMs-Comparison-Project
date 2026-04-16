import { useState } from 'react';

/**
 * Star Rating Component — allows 1-5 star ratings.
 * 
 * Props:
 *   value: current rating (0 for unrated)
 *   onChange: callback when rating changes
 *   disabled: if true, shows read-only
 */
export default function StarRating({ value = 0, onChange, disabled = false }) {
  const [hovered, setHovered] = useState(0);

  return (
    <div className="star-rating">
      {[1, 2, 3, 4, 5].map((star) => (
        <button
          key={star}
          type="button"
          className={`star-btn ${star <= value ? 'filled' : ''} ${star <= hovered && !disabled ? 'hovered' : ''}`}
          onClick={() => !disabled && onChange?.(star)}
          onMouseEnter={() => !disabled && setHovered(star)}
          onMouseLeave={() => setHovered(0)}
          disabled={disabled}
          aria-label={`Rate ${star} star${star > 1 ? 's' : ''}`}
        >
          {star <= (hovered || value) ? '\u2605' : '\u2606'}
        </button>
      ))}
    </div>
  );
}
