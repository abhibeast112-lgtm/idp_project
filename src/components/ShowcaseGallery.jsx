import { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import './ShowcaseGallery.css';

const TITLE_PREFIXES = [
  'NOCTURNE',
  'MONOLITH',
  'OBSIDIAN',
  'VELVET',
  'SOLARIS',
  'ECLIPSE',
  'CRIMSON',
  'PHANTOM',
  'STATIC',
  'VALKYRIE',
];

const TITLE_SUFFIXES = [
  'REDUX',
  'ZERO',
  'ARCHIVE',
  'SIGNAL',
  'PULSE',
  'DRIFT',
  'VOID',
  'APEX',
  'ECHO',
  'NOIR',
];

const SUBTITLES = [
  'ANALOG FILM STUDY',
  'EDITORIAL FRAME',
  'SONIC ARCHIVE',
  'LIGHT & SHADOW',
  'MONOCHROME CUT',
  'ARCHITECTURAL STILL',
  'AFTER HOURS EDITION',
  'CINEMA PLATE',
];

const META_COLLECTIONS = [
  'COLLECTION 2026',
  'ARCHIVE // VOL. I',
  'SERIES 04 — TOKYO',
  'EDITION NOIR 26',
  'BERLIN PRESS',
  'MASTER PRINT',
];

function padNumber(num, digits = 2) {
  return String(num).padStart(digits, '0');
}

function generateFallbackImages(count = 100) {
  return Array.from({ length: count }, (_, idx) => {
    const number = idx + 1;
    const prefix = TITLE_PREFIXES[idx % TITLE_PREFIXES.length];
    const suffix = TITLE_SUFFIXES[Math.floor(idx / TITLE_PREFIXES.length) % TITLE_SUFFIXES.length];
    const subtitle = SUBTITLES[idx % SUBTITLES.length];
    const meta = META_COLLECTIONS[idx % META_COLLECTIONS.length];
    const seed = `bessinski-editorial-${padNumber(number, 3)}`;

    return {
      id: `item-${padNumber(number, 3)}`,
      url: `https://picsum.photos/seed/${seed}/1600/1060`,
      thumbUrl: `https://picsum.photos/seed/${seed}/220/280`,
      title: `${prefix} ${suffix}`,
      subtitle,
      meta,
    };
  });
}

const DEFAULT_FALLBACK_IMAGES = generateFallbackImages(100);

export default function ShowcaseGallery({ images, initialIndex = 0, className = '' }) {
  const galleryImages = useMemo(() => {
    if (Array.isArray(images) && images.length > 0) {
      return images;
    }
    return DEFAULT_FALLBACK_IMAGES;
  }, [images]);

  const total = galleryImages.length;
  const safeInitial = ((initialIndex % total) + total) % total;

  const [activeIndex, setActiveIndex] = useState(safeInitial);
  const [bgState, setBgState] = useState(() => {
    const firstUrl = galleryImages[safeInitial]?.url || '';
    return {
      slotA: firstUrl,
      slotB: firstUrl,
      activeSlot: 'A',
    };
  });

  // Lightbox inspection state
  const [isLightboxOpen, setIsLightboxOpen] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isDraggingPan, setIsDraggingPan] = useState(false);

  const dockStripRef = useRef(null);
  const thumbRefs = useRef([]);
  const navSourceRef = useRef('nav');
  const preloadedUrlsRef = useRef(new Set());
  const panStartRef = useRef({ x: 0, y: 0, originX: 0, originY: 0 });
  const wheelTargetScrollRef = useRef(null);
  const wheelRafRef = useRef(null);

  const clampedIndex = ((activeIndex % total) + total) % total;
  const activeItem = galleryImages[clampedIndex];

  const selectIndex = useCallback(
    (nextIndex, source = 'nav') => {
      const wrapped = ((nextIndex % total) + total) % total;
      navSourceRef.current = source;
      setActiveIndex(wrapped);
      setZoom(1);
      setPan({ x: 0, y: 0 });

      const nextUrl = galleryImages[wrapped]?.url || '';
      setBgState((prev) => {
        const currentUrl = prev.activeSlot === 'A' ? prev.slotA : prev.slotB;
        if (currentUrl === nextUrl) return prev;
        if (prev.activeSlot === 'A') {
          return { slotA: prev.slotA, slotB: nextUrl, activeSlot: 'B' };
        }
        return { slotA: nextUrl, slotB: prev.slotB, activeSlot: 'A' };
      });
    },
    [galleryImages, total]
  );

  const stepPrev = useCallback(() => {
    selectIndex(clampedIndex - 1, 'nav');
  }, [clampedIndex, selectIndex]);

  const stepNext = useCallback(() => {
    selectIndex(clampedIndex + 1, 'nav');
  }, [clampedIndex, selectIndex]);

  const openLightbox = useCallback(() => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
    setIsLightboxOpen(true);
  }, []);

  const closeLightbox = useCallback(() => {
    setIsLightboxOpen(false);
    setZoom(1);
    setPan({ x: 0, y: 0 });
    setIsDraggingPan(false);
  }, []);

  // Preload activeIndex - 1, activeIndex, activeIndex + 1 in the background
  useEffect(() => {
    const indicesToPreload = [
      (clampedIndex - 1 + total) % total,
      clampedIndex,
      (clampedIndex + 1) % total,
    ];

    indicesToPreload.forEach((idx) => {
      const url = galleryImages[idx]?.url;
      if (!url || preloadedUrlsRef.current.has(url)) return;
      preloadedUrlsRef.current.add(url);
      const img = new Image();
      img.decoding = 'async';
      img.src = url;
    });
  }, [clampedIndex, galleryImages, total]);

  // Auto-center active thumbnail on arrow/button/click navigation (never yank under hover)
  useEffect(() => {
    if (navSourceRef.current === 'hover') return;
    const strip = dockStripRef.current;
    const activeThumb = thumbRefs.current[clampedIndex];
    if (!strip || !activeThumb) return;

    const targetLeft =
      activeThumb.offsetLeft - strip.clientWidth / 2 + activeThumb.offsetWidth / 2;

    strip.scrollTo({
      left: Math.max(0, targetLeft),
      behavior: 'smooth',
    });
  }, [clampedIndex]);

  // Smooth inertia wheel scrolling on the bottom-left thumbnail dock
  useEffect(() => {
    const strip = dockStripRef.current;
    if (!strip) return undefined;

    const animateScroll = () => {
      if (wheelTargetScrollRef.current === null) {
        wheelRafRef.current = null;
        return;
      }

      const current = strip.scrollLeft;
      const target = wheelTargetScrollRef.current;
      const delta = target - current;

      if (Math.abs(delta) < 0.6) {
        strip.scrollLeft = target;
        wheelTargetScrollRef.current = null;
        wheelRafRef.current = null;
        return;
      }

      strip.scrollLeft = current + delta * 0.18;
      wheelRafRef.current = requestAnimationFrame(animateScroll);
    };

    const handleWheel = (event) => {
      const dominantDelta =
        Math.abs(event.deltaY) >= Math.abs(event.deltaX) ? event.deltaY : event.deltaX;
      if (dominantDelta === 0) return;

      event.preventDefault();
      const maxScroll = Math.max(0, strip.scrollWidth - strip.clientWidth);
      const base =
        wheelTargetScrollRef.current !== null ? wheelTargetScrollRef.current : strip.scrollLeft;

      wheelTargetScrollRef.current = Math.min(maxScroll, Math.max(0, base + dominantDelta * 1.15));

      if (!wheelRafRef.current) {
        wheelRafRef.current = requestAnimationFrame(animateScroll);
      }
    };

    strip.addEventListener('wheel', handleWheel, { passive: false });

    return () => {
      strip.removeEventListener('wheel', handleWheel);
      if (wheelRafRef.current) {
        cancelAnimationFrame(wheelRafRef.current);
        wheelRafRef.current = null;
      }
      wheelTargetScrollRef.current = null;
    };
  }, []);

  // Global keyboard shortcuts (Left/Right arrows, Enter/Space to inspect, Escape to close)
  useEffect(() => {
    const handleKeyDown = (event) => {
      const tag = event.target?.tagName;
      const isFormField =
        tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || event.target?.isContentEditable;
      if (isFormField) return;

      if (event.key === 'ArrowLeft') {
        event.preventDefault();
        stepPrev();
      } else if (event.key === 'ArrowRight') {
        event.preventDefault();
        stepNext();
      } else if (event.key === 'Escape' && isLightboxOpen) {
        event.preventDefault();
        closeLightbox();
      } else if ((event.key === 'Enter' || event.key === ' ') && !isLightboxOpen) {
        if (tag === 'BUTTON' || tag === 'A') return;
        event.preventDefault();
        openLightbox();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [stepPrev, stepNext, isLightboxOpen, openLightbox, closeLightbox]);

  // Lightbox zoom & pan helpers
  const adjustZoom = (delta) => {
    setZoom((prev) => {
      const next = Math.min(3.5, Math.max(1, Number((prev + delta).toFixed(2))));
      if (next === 1) {
        setPan({ x: 0, y: 0 });
      }
      return next;
    });
  };

  const handleLightboxWheel = (event) => {
    event.preventDefault();
    adjustZoom(event.deltaY < 0 ? 0.25 : -0.25);
  };

  const handleLightboxDoubleClick = () => {
    if (zoom > 1) {
      setZoom(1);
      setPan({ x: 0, y: 0 });
    } else {
      setZoom(2.25);
    }
  };

  const handlePanPointerDown = (event) => {
    if (zoom <= 1) return;
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    setIsDraggingPan(true);
    panStartRef.current = {
      x: event.clientX,
      y: event.clientY,
      originX: pan.x,
      originY: pan.y,
    };
  };

  const handlePanPointerMove = (event) => {
    if (!isDraggingPan || zoom <= 1) return;
    const dx = event.clientX - panStartRef.current.x;
    const dy = event.clientY - panStartRef.current.y;
    setPan({
      x: panStartRef.current.originX + dx,
      y: panStartRef.current.originY + dy,
    });
  };

  const handlePanPointerUp = () => {
    setIsDraggingPan(false);
  };

  const formattedIndex = padNumber(clampedIndex + 1, 2);
  const formattedTotal = padNumber(total, 2);
  const progressPercent = total > 1 ? ((clampedIndex + 1) / total) * 100 : 100;

  return (
    <section
      className={`sg-viewport ${className}`.trim()}
      aria-label="Editorial image showcase gallery"
    >
      {/* Layer 0: Full-Bleed Crossfading Ambient Background */}
      <div className="sg-ambient-layer" aria-hidden="true">
        <div
          className={`sg-ambient-slot${bgState.activeSlot === 'A' ? ' is-active' : ''}`}
          style={{ backgroundImage: `url("${bgState.slotA}")` }}
        />
        <div
          className={`sg-ambient-slot${bgState.activeSlot === 'B' ? ' is-active' : ''}`}
          style={{ backgroundImage: `url("${bgState.slotB}")` }}
        />
        <div className="sg-ambient-vignette" />
        <div className="sg-ambient-grain" />
      </div>

      {/* Layer 1: Centerpiece Hero Stage */}
      <div className="sg-stage-layer">
        <div className="sg-centerpiece-wrapper">
          <div className="sg-hero-frame-shell">
            <button
              type="button"
              className="sg-hero-card"
              onClick={openLightbox}
              aria-label={`Inspect ${activeItem.title} in full resolution`}
            >
              <img
                key={activeItem.id}
                src={activeItem.url}
                alt={activeItem.title}
                className="sg-hero-img"
                decoding="async"
              />
              <span className="sg-inspect-pill" aria-hidden="true">
                INSPECT +
              </span>
            </button>

            <div className="sg-title-overlap-anchor" aria-live="polite">
              <div className="sg-title-mask">
                <h1 key={activeItem.id} className="sg-hero-title">
                  {activeItem.title}
                </h1>
              </div>
            </div>
          </div>

          <div className="sg-meta-bar">
            <span className="sg-meta-left">
              ITEM #{formattedIndex} / {formattedTotal}
              {activeItem.subtitle ? ` — ${activeItem.subtitle}` : ''}
            </span>
            <span className="sg-meta-right">{activeItem.meta || 'COLLECTION 2026'}</span>
          </div>
        </div>
      </div>

      {/* Layer 2: Side Navigation Controls */}
      <div className="sg-nav-layer">
        <button
          type="button"
          className="sg-side-btn sg-side-prev"
          onClick={stepPrev}
          aria-label="Previous image"
        >
          <svg viewBox="0 0 24 24" className="sg-side-icon" aria-hidden="true">
            <path d="M15.5 5.5L8 12l7.5 6.5" />
          </svg>
        </button>

        <button
          type="button"
          className="sg-side-btn sg-side-next"
          onClick={stepNext}
          aria-label="Next image"
        >
          <svg viewBox="0 0 24 24" className="sg-side-icon" aria-hidden="true">
            <path d="M8.5 5.5L16 12l-7.5 6.5" />
          </svg>
        </button>
      </div>

      {/* Layer 3: Bottom-Left Interactive 100-Image Thumbnail Dock */}
      <aside className="sg-dock-layer" aria-label="100-image thumbnail reel">
        <div className="sg-dock-header">
          <span className="sg-dock-label">
            REEL // {formattedIndex} OF {formattedTotal}
          </span>
          <div className="sg-dock-progress-track" aria-hidden="true">
            <div
              className="sg-dock-progress-fill"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>

        <div className="sg-dock-frame">
          <div ref={dockStripRef} className="sg-dock-strip" role="listbox" aria-label="Gallery thumbnails">
            {galleryImages.map((item, idx) => {
              const isActive = idx === clampedIndex;
              const badgeLabel = `#${padNumber(idx + 1, 2)}`;

              return (
                <button
                  key={item.id}
                  ref={(el) => {
                    thumbRefs.current[idx] = el;
                  }}
                  type="button"
                  role="option"
                  aria-selected={isActive}
                  aria-label={`${item.title} (${badgeLabel})`}
                  className={`sg-thumb${isActive ? ' is-active' : ''}`}
                  onMouseEnter={() => selectIndex(idx, 'hover')}
                  onFocus={() => selectIndex(idx, 'nav')}
                  onClick={() => selectIndex(idx, 'nav')}
                >
                  <span className="sg-thumb-badge" aria-hidden="true">
                    {badgeLabel}
                  </span>
                  <img
                    src={item.thumbUrl || item.url}
                    alt=""
                    className="sg-thumb-img"
                    loading="lazy"
                    decoding="async"
                    draggable={false}
                  />
                </button>
              );
            })}
          </div>
        </div>
      </aside>

      {/* Full-Resolution Inspection Lightbox */}
      {isLightboxOpen && (
        <div
          className="sg-lightbox"
          role="dialog"
          aria-modal="true"
          aria-label={`Full resolution view of ${activeItem.title}`}
          onWheel={handleLightboxWheel}
        >
          <div className="sg-lightbox-topbar">
            <div className="sg-lightbox-info">
              <span className="sg-lightbox-index">
                #{formattedIndex} / {formattedTotal}
              </span>
              <span className="sg-lightbox-title">{activeItem.title}</span>
              {activeItem.meta && <span className="sg-lightbox-meta">{activeItem.meta}</span>}
            </div>

            <div className="sg-lightbox-controls">
              <button
                type="button"
                className="sg-lb-btn"
                onClick={() => adjustZoom(-0.35)}
                disabled={zoom <= 1}
                aria-label="Zoom out"
              >
                &minus;
              </button>
              <span className="sg-lb-zoom-readout">{Math.round(zoom * 100)}%</span>
              <button
                type="button"
                className="sg-lb-btn"
                onClick={() => adjustZoom(0.35)}
                disabled={zoom >= 3.5}
                aria-label="Zoom in"
              >
                +
              </button>
              <button
                type="button"
                className="sg-lb-btn"
                onClick={() => {
                  setZoom(1);
                  setPan({ x: 0, y: 0 });
                }}
                disabled={zoom === 1 && pan.x === 0 && pan.y === 0}
              >
                RESET
              </button>
              <button
                type="button"
                className="sg-lb-btn sg-lb-close"
                onClick={closeLightbox}
                aria-label="Close full-resolution view"
              >
                ESC &times;
              </button>
            </div>
          </div>

          <div
            className={`sg-lightbox-canvas${zoom > 1 ? ' is-zoomed' : ''}${isDraggingPan ? ' is-dragging' : ''}`}
            onClick={(event) => {
              if (event.target === event.currentTarget && zoom === 1) {
                closeLightbox();
              }
            }}
            onDoubleClick={handleLightboxDoubleClick}
            onPointerDown={handlePanPointerDown}
            onPointerMove={handlePanPointerMove}
            onPointerUp={handlePanPointerUp}
            onPointerCancel={handlePanPointerUp}
          >
            <img
              src={activeItem.url}
              alt={activeItem.title}
              className="sg-lightbox-img"
              draggable={false}
              style={{
                transform: `translate3d(${pan.x}px, ${pan.y}px, 0) scale(${zoom})`,
              }}
            />

            <button
              type="button"
              className="sg-side-btn sg-side-prev sg-lb-arrow"
              onClick={(event) => {
                event.stopPropagation();
                stepPrev();
              }}
              aria-label="Previous image"
            >
              <svg viewBox="0 0 24 24" className="sg-side-icon" aria-hidden="true">
                <path d="M15.5 5.5L8 12l7.5 6.5" />
              </svg>
            </button>

            <button
              type="button"
              className="sg-side-btn sg-side-next sg-lb-arrow"
              onClick={(event) => {
                event.stopPropagation();
                stepNext();
              }}
              aria-label="Next image"
            >
              <svg viewBox="0 0 24 24" className="sg-side-icon" aria-hidden="true">
                <path d="M8.5 5.5L16 12l-7.5 6.5" />
              </svg>
            </button>
          </div>

          <div className="sg-lightbox-footer">
            <span>SCROLL OR DOUBLE-CLICK TO ZOOM &middot; DRAG TO PAN &middot; ARROWS TO NAVIGATE</span>
          </div>
        </div>
      )}
    </section>
  );
}
