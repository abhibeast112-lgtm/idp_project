import { useState, useEffect, useRef } from 'react';
import './BubbleButton.css';

function createRandomBubble(id) {
  const roll = Math.random();
  let left;
  let top;
  let dx;
  let dy;

  if (roll < 0.35) {
    // Top edge
    left = 8 + Math.random() * 84;
    top = 4;
    dx = (Math.random() - 0.5) * 34;
    dy = -(22 + Math.random() * 26);
  } else if (roll < 0.7) {
    // Bottom edge
    left = 8 + Math.random() * 84;
    top = 96;
    dx = (Math.random() - 0.5) * 34;
    dy = 20 + Math.random() * 24;
  } else if (roll < 0.85) {
    // Left edge
    left = 4;
    top = 15 + Math.random() * 70;
    dx = -(22 + Math.random() * 24);
    dy = (Math.random() - 0.5) * 28;
  } else {
    // Right edge
    left = 96;
    top = 15 + Math.random() * 70;
    dx = 22 + Math.random() * 24;
    dy = (Math.random() - 0.5) * 28;
  }

  return {
    id,
    left,
    top,
    dx,
    dy,
    size: 4 + Math.random() * 5,
    duration: 0.95 + Math.random() * 0.75,
  };
}

export function BubbleButton({
  as = 'button',
  children,
  className = '',
  onClick,
  onMouseEnter,
  onMouseLeave,
  ...props
}) {
  const [bubbles, setBubbles] = useState([]);
  const [isHovered, setIsHovered] = useState(false);
  const idCounter = useRef(0);

  useEffect(() => {
    if (!isHovered) return;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;

    let timerId;
    let active = true;

    const scheduleNext = (delay) => {
      timerId = setTimeout(() => {
        if (!active) return;

        const nextBubble = createRandomBubble(idCounter.current++);
        setBubbles((prev) => [...prev, nextBubble]);

        // Randomized interval keeps the stream organic and continuous while hovered
        scheduleNext(65 + Math.random() * 75);
      }, delay);
    };

    scheduleNext(20);

    return () => {
      active = false;
      clearTimeout(timerId);
    };
  }, [isHovered]);

  const Component = as;
  const resolvedClassName =
    typeof className === 'function'
      ? (state) => `bubble-btn ${className(state)}`
      : `bubble-btn ${className}`.trim();

  const handleMouseEnter = (event) => {
    setIsHovered(true);
    onMouseEnter?.(event);
  };

  const handleMouseLeave = (event) => {
    setIsHovered(false);
    onMouseLeave?.(event);
  };

  const removeBubble = (id) => {
    setBubbles((prev) => prev.filter((b) => b.id !== id));
  };

  return (
    <Component
      {...(Component === 'button' ? { type: 'button' } : {})}
      className={resolvedClassName}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      onClick={onClick}
      {...props}
    >
      {children}
      <span className="bubble-container" aria-hidden="true">
        {bubbles.map((b) => (
          <span
            key={b.id}
            className="golden-bubble"
            onAnimationEnd={() => removeBubble(b.id)}
            style={{
              left: `${b.left}%`,
              top: `${b.top}%`,
              width: `${b.size}px`,
              height: `${b.size}px`,
              '--dx': `${b.dx}px`,
              '--dy': `${b.dy}px`,
              animationDuration: `${b.duration}s`,
            }}
          />
        ))}
      </span>
    </Component>
  );
}
