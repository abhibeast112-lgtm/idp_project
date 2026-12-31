import { useEffect, useRef, useState, useCallback } from 'react';
import './IntroAnimation.css';

// Exact geometry of one MIRAGE pillar from logo.jpeg (viewBox 0 0 44 148)
const PILLAR_PATH =
  'M 0 0 L 19 0 C 35 0 44 9 44 26 L 44 148 C 40 127 22 113 0 110 Z';

// Generate 36 camouflaged swirling papers (mix of identical curved white pillars
// and crisp white/ivory sheets) so the 3 hero pillars blend into the storm
const SWIRL_PAPERS = Array.from({ length: 36 }, (_, i) => {
  const angle = (i / 36) * Math.PI * 2 + (i % 3) * 0.25;
  const startRadius = 26 + (i % 5) * 9;
  const sx = Math.cos(angle) * startRadius * 1.35;
  const sy = Math.sin(angle) * startRadius * 0.9 - 8;

  // Gentle Phase 1 drift
  const dx = sx + Math.cos(angle + 0.5) * 6;
  const dy = sy + 16 + (i % 4) * 3;

  // Vortex funnel orbits (Phase 2 cyclonic spiral around center)
  const orbit1Angle = angle + 1.95;
  const orbit1Radius = 14 + (i % 4) * 5;
  const vx1 = Math.cos(orbit1Angle) * orbit1Radius * 1.25;
  const vy1 = Math.sin(orbit1Angle) * orbit1Radius * 0.72;

  const orbit2Angle = orbit1Angle + 2.35;
  const orbit2Radius = 9 + (i % 3) * 4;
  const vx2 = Math.cos(orbit2Angle) * orbit2Radius * 1.2;
  const vy2 = Math.sin(orbit2Angle) * orbit2Radius * 0.65;

  // Centrifugal tornado ejection out of frame
  const exitAngle = orbit2Angle + 0.85;
  const ex = Math.cos(exitAngle) * 105;
  const ey = Math.sin(exitAngle) * 85 - 6;

  // Mostly identical crisp white curved pillar shapes + a few angled sheets
  const isPillarShape = i % 4 !== 3;
  const sizeScale = 0.76 + (i % 5) * 0.13;
  const w = Math.round((isPillarShape ? 32 : 38) * sizeScale);
  const h = Math.round((isPillarShape ? 96 : 56) * sizeScale);

  const tone = i % 6 === 0 ? 'ivory' : i % 9 === 0 ? 'frosted' : 'white';

  return {
    id: `swirl-${i}`,
    isPillarShape,
    tone,
    w,
    h,
    sx: `${sx.toFixed(1)}vw`,
    sy: `${sy.toFixed(1)}vh`,
    dx: `${dx.toFixed(1)}vw`,
    dy: `${dy.toFixed(1)}vh`,
    vx1: `${vx1.toFixed(1)}vw`,
    vy1: `${vy1.toFixed(1)}vh`,
    vx2: `${vx2.toFixed(1)}vw`,
    vy2: `${vy2.toFixed(1)}vh`,
    ex: `${ex.toFixed(1)}vw`,
    ey: `${ey.toFixed(1)}vh`,
    rx0: `${((i * 47) % 90) - 45}deg`,
    ry0: `${((i * 61) % 100) - 50}deg`,
    rz0: `${((i * 37) % 120) - 60}deg`,
    rx1: `${((i * 73) % 120) - 60}deg`,
    ry1: `${((i * 83) % 140) - 70}deg`,
    rz1: `${((i * 53) % 160) - 80}deg`,
    spin: `${380 + (i % 6) * 95}deg`,
    delay: `${((i % 9) * 0.028).toFixed(3)}s`,
    depthOpacity: (0.78 + (i % 4) * 0.06).toFixed(2),
  };
});

// 28 fine airborne vortex dust/ember specks spiraling in the tornado funnel
const VORTEX_SPECKS = Array.from({ length: 28 }, (_, i) => {
  const angle = (i / 28) * 360;
  const radius = 14 + (i % 7) * 5.5;
  return {
    id: `speck-${i}`,
    startAngle: `${angle.toFixed(1)}deg`,
    radius: `${radius.toFixed(1)}vmin`,
    size: `${2 + (i % 3)}px`,
    delay: `${(1.62 + (i % 8) * 0.045).toFixed(3)}s`,
    duration: `${(1.15 + (i % 4) * 0.12).toFixed(2)}s`,
    isGold: i % 3 === 0,
  };
});

const HERO_PILLARS = [
  { id: 'hero-1', slotClass: 'intro-hero-pillar--left' },
  { id: 'hero-2', slotClass: 'intro-hero-pillar--center' },
  { id: 'hero-3', slotClass: 'intro-hero-pillar--right' },
];

const getPrefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export default function IntroAnimation({ onComplete }) {
  const [isExiting, setIsExiting] = useState(false);
  const [shimmerSettled, setShimmerSettled] = useState(getPrefersReducedMotion);

  const turbulenceRef = useRef(null);
  const displacementRef = useRef(null);
  const completedRef = useRef(false);
  const exitTimerRef = useRef(null);
  const unmountTimerRef = useRef(null);

  const finishIntro = useCallback(() => {
    if (completedRef.current) return;
    completedRef.current = true;
    onComplete?.();
  }, [onComplete]);

  useEffect(() => {
    if (getPrefersReducedMotion()) {
      exitTimerRef.current = window.setTimeout(() => {
        setIsExiting(true);
      }, 1100);
      unmountTimerRef.current = window.setTimeout(finishIntro, 1550);

      return () => {
        window.clearTimeout(exitTimerRef.current);
        window.clearTimeout(unmountTimerRef.current);
      };
    }

    // Phase 3 heat-shimmer SVG filter driver (2.95s -> 4.20s)
    const shimmerStart = 2950;
    const shimmerDuration = 1250;
    let rafId = 0;
    const startPerf = performance.now();

    const animateShimmer = (now) => {
      const elapsed = now - startPerf;

      if (elapsed >= shimmerStart && elapsed <= shimmerStart + shimmerDuration) {
        const progress = (elapsed - shimmerStart) / shimmerDuration;
        const decay = Math.pow(1 - progress, 1.8);
        const scale = 30 * decay;
        const freqX = 0.012 + 0.011 * Math.sin(progress * Math.PI * 3.5) * decay;
        const freqY = 0.095 - 0.072 * progress;

        if (turbulenceRef.current && displacementRef.current) {
          turbulenceRef.current.setAttribute(
            'baseFrequency',
            `${freqX.toFixed(4)} ${freqY.toFixed(4)}`
          );
          displacementRef.current.setAttribute('scale', scale.toFixed(2));
        }
      }

      if (elapsed < shimmerStart + shimmerDuration) {
        rafId = window.requestAnimationFrame(animateShimmer);
      } else {
        if (displacementRef.current) {
          displacementRef.current.setAttribute('scale', '0');
        }
        setShimmerSettled(true);
      }
    };

    rafId = window.requestAnimationFrame(animateShimmer);

    // Phase 4 exit transition (~5.2s total)
    exitTimerRef.current = window.setTimeout(() => {
      setIsExiting(true);
    }, 4620);

    unmountTimerRef.current = window.setTimeout(finishIntro, 5240);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.clearTimeout(exitTimerRef.current);
      window.clearTimeout(unmountTimerRef.current);
    };
  }, [finishIntro]);

  return (
    <div
      className={`intro-overlay${isExiting ? ' is-exiting' : ''}`}
      role="dialog"
      aria-modal="true"
      aria-label="MIRAGE editorial intro"
    >
      {/* Inline SVG definitions for the optical heat-shimmer filter */}
      <svg className="intro-svg-defs" aria-hidden="true" focusable="false">
        <defs>
          <filter
            id="mirage-heat-shimmer"
            x="-14%"
            y="-38%"
            width="128%"
            height="176%"
            colorInterpolationFilters="sRGB"
          >
            <feTurbulence
              ref={turbulenceRef}
              type="fractalNoise"
              baseFrequency="0.0140 0.0950"
              numOctaves="2"
              seed="7"
              result="heatNoise"
            />
            <feDisplacementMap
              ref={displacementRef}
              in="SourceGraphic"
              in2="heatNoise"
              scale="30"
              xChannelSelector="R"
              yChannelSelector="G"
            />
          </filter>
        </defs>
      </svg>

      {/* Ambient obsidian backlight behind the frosted glass */}
      <div className="intro-ambient-backlight" aria-hidden="true" />

      {/* Architectural Frosted Glass Container */}
      <div className="intro-glass-panel">
        <div className="intro-glass-sheen" aria-hidden="true" />
        <div className="intro-film-grain" aria-hidden="true" />

        {/* Phase 2: Realistic Tornado / Cyclonic Wind Vortex */}
        <div className="intro-vortex-layer" aria-hidden="true">
          <div className="intro-vortex-mist" />
          <div className="intro-vortex-ring intro-vortex-ring--outer" />
          <div className="intro-vortex-ring intro-vortex-ring--inner" />

          <svg
            viewBox="0 0 1200 800"
            className="intro-tornado-svg"
            preserveAspectRatio="xMidYMid slice"
          >
            <defs>
              <linearGradient id="vortex-gold" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="rgba(224,154,30,0)" />
                <stop offset="45%" stopColor="rgba(245,158,11,0.52)" />
                <stop offset="85%" stopColor="rgba(255,248,220,0.68)" />
                <stop offset="100%" stopColor="rgba(255,255,255,0)" />
              </linearGradient>
              <linearGradient id="vortex-mist" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="rgba(245,245,245,0)" />
                <stop offset="50%" stopColor="rgba(245,245,245,0.42)" />
                <stop offset="100%" stopColor="rgba(245,245,245,0)" />
              </linearGradient>
            </defs>

            {/* Helical cyclonic air currents wrapping around the eye */}
            <path
              className="intro-tornado-stream intro-tornado-stream--1"
              d="M 80 540 C 260 660, 860 670, 1020 450 C 1130 295, 900 130, 620 150 C 370 168, 290 340, 440 430 C 560 500, 740 455, 725 365"
              stroke="url(#vortex-gold)"
            />
            <path
              className="intro-tornado-stream intro-tornado-stream--2"
              d="M 1130 260 C 960 110, 340 105, 195 310 C 80 475, 290 645, 585 620 C 835 598, 920 415, 760 320 C 640 250, 465 295, 485 388"
              stroke="url(#vortex-mist)"
            />
            <path
              className="intro-tornado-stream intro-tornado-stream--3"
              d="M 160 220 C 420 80, 960 150, 1050 370 C 1120 540, 820 690, 520 630 C 295 585, 240 410, 395 320 C 510 252, 690 295, 675 375"
              stroke="url(#vortex-gold)"
            />
            <path
              className="intro-tornado-stream intro-tornado-stream--4"
              d="M 1050 580 C 780 720, 240 650, 145 430 C 75 265, 365 115, 665 170 C 885 210, 935 385, 785 468 C 665 535, 500 490, 515 405"
              stroke="url(#vortex-mist)"
            />
            <path
              className="intro-tornado-stream intro-tornado-stream--5"
              d="M 280 650 C 520 715, 920 580, 910 380 C 902 220, 650 155, 460 235 C 330 290, 340 435, 485 470 C 595 496, 690 435, 660 365"
              stroke="url(#vortex-gold)"
            />
          </svg>

          {VORTEX_SPECKS.map((speck) => (
            <span
              key={speck.id}
              className={`intro-vortex-speck${speck.isGold ? ' is-gold' : ''}`}
              style={{
                '--angle': speck.startAngle,
                '--radius': speck.radius,
                '--size': speck.size,
                '--delay': speck.delay,
                '--duration': speck.duration,
              }}
            />
          ))}
        </div>

        {/* Phase 1 & 2: Dense Camouflaged Swirling Paper Swarm (36 papers) */}
        <div className="intro-papers-layer" aria-hidden="true">
          {SWIRL_PAPERS.map((paper) => (
            <div
              key={paper.id}
              className={`intro-swirl-paper intro-swirl-paper--${paper.tone}`}
              style={{
                '--w': `${paper.w}px`,
                '--h': `${paper.h}px`,
                '--sx': paper.sx,
                '--sy': paper.sy,
                '--dx': paper.dx,
                '--dy': paper.dy,
                '--vx1': paper.vx1,
                '--vy1': paper.vy1,
                '--vx2': paper.vx2,
                '--vy2': paper.vy2,
                '--ex': paper.ex,
                '--ey': paper.ey,
                '--rx0': paper.rx0,
                '--ry0': paper.ry0,
                '--rz0': paper.rz0,
                '--rx1': paper.rx1,
                '--ry1': paper.ry1,
                '--rz1': paper.rz1,
                '--spin': paper.spin,
                '--delay': paper.delay,
                '--depth-opacity': paper.depthOpacity,
              }}
            >
              {paper.isPillarShape ? (
                <svg
                  viewBox="0 0 44 148"
                  className="intro-swirl-svg"
                  preserveAspectRatio="xMidYMid meet"
                >
                  <path d={PILLAR_PATH} fill="currentColor" />
                </svg>
              ) : (
                <div className="intro-swirl-sheet" />
              )}
            </div>
          ))}
        </div>

        {/* Center Stage: Hero M-Lockup Badge + Large Heat-Shimmer Wordmark */}
        <div className="intro-center-stage">
          <div className="intro-badge-wrapper">
            {/* Shockwave pulse ring upon lockup */}
            <div className="intro-shockwave" aria-hidden="true" />

            {/* Warm amber-gold rounded square container */}
            <div className="intro-badge-plate" aria-hidden="true" />

            {/* 3 Hero Curved White Papers emerging from the vortex eye */}
            <div className="intro-pillars-stage" aria-hidden="true">
              {HERO_PILLARS.map((pillar) => (
                <div
                  key={pillar.id}
                  className={`intro-hero-pillar ${pillar.slotClass}`}
                >
                  <svg
                    viewBox="0 0 44 148"
                    className="intro-pillar-svg"
                    preserveAspectRatio="xMidYMid meet"
                  >
                    <path d={PILLAR_PATH} fill="#f5f5f5" />
                  </svg>
                </div>
              ))}
            </div>
          </div>

          {/* Phase 3: Large, High-Contrast "MIRAGE" Wordmark with Heat-Shimmer */}
          <div className="intro-wordmark-stage">
            <div className="intro-wordmark-stack">
              <span
                className="intro-wordmark-chroma intro-wordmark-chroma--amber"
                aria-hidden="true"
              >
                MIRAGE
              </span>
              <span
                className="intro-wordmark-chroma intro-wordmark-chroma--cyan"
                aria-hidden="true"
              >
                MIRAGE
              </span>
              <h1
                className={`intro-wordmark${shimmerSettled ? ' is-settled' : ''}`}
              >
                MIRAGE
              </h1>
            </div>
            <p className="intro-tagline"> Complete Improve Conquer</p>
          </div>
        </div>
      </div>
    </div>
  );
}
