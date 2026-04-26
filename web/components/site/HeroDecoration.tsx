import type { CSSProperties } from "react";

interface Particle {
  x: number;
  y: number;
  size: number;
  opacity: number;
  rotate: number;
}

interface DitherPixel {
  x: number;
  y: number;
  size: number;
  opacity: number;
  tone: number;
  phase: number;
  drift: number;
  delay: number;
  duration: number;
}

function generateParticles(): Particle[] {
  const particles: Particle[] = [];
  const cx = 600;
  const cy = 380;
  const rings = [
    { rx: 540, ry: 120, count: 110, tilt: -22 },
    { rx: 470, ry: 95, count: 95, tilt: -22 },
    { rx: 400, ry: 75, count: 85, tilt: -22 },
    { rx: 330, ry: 58, count: 70, tilt: -22 },
    { rx: 260, ry: 42, count: 55, tilt: -22 },
    { rx: 195, ry: 30, count: 40, tilt: -22 },
    { rx: 135, ry: 20, count: 26, tilt: -22 },
  ];

  for (const ring of rings) {
    for (let i = 0; i < ring.count; i++) {
      const t = (i / ring.count) * Math.PI * 2;
      const baseX = ring.rx * Math.cos(t);
      const baseY = ring.ry * Math.sin(t);
      const tilt = (ring.tilt * Math.PI) / 180;
      const x = cx + baseX * Math.cos(tilt) - baseY * Math.sin(tilt);
      const y = cy + baseX * Math.sin(tilt) + baseY * Math.cos(tilt);

      // pseudo-random drop & jitter (deterministic via index)
      const seed = (i * 9301 + ring.rx * 7) % 233280;
      const rand = seed / 233280;
      if (rand < 0.18) continue; // gaps

      const jitterX = (rand - 0.5) * 12;
      const jitterY = ((rand * 7) % 1 - 0.5) * 12;

      const size = 2 + Math.floor(rand * 4);
      const opacity = 0.18 + rand * 0.45;
      particles.push({
        x: x + jitterX,
        y: y + jitterY,
        size,
        opacity,
        rotate: (rand * 90) | 0,
      });
    }
  }

  // sprinkle stragglers in lower-right
  for (let i = 0; i < 220; i++) {
    const seed = (i * 1103515245 + 12345) % 2147483647;
    const rand = seed / 2147483647;
    const rand2 = ((seed * 16807) % 2147483647) / 2147483647;
    const x = 200 + rand * 1000;
    const y = 500 + rand2 * 600;
    particles.push({
      x,
      y,
      size: 2 + Math.floor(rand2 * 3),
      opacity: 0.08 + rand * 0.18,
      rotate: 0,
    });
  }

  return particles;
}

function generateDitherWave(): DitherPixel[] {
  const pixels: DitherPixel[] = [];
  const startX = 100;
  const endX = 1160;
  const step = 10;
  const bandHalfHeight = 165;
  const centerY = 610;
  const baseOpacity = 0.06;
  const bayer4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
  ];

  for (let x = startX; x <= endX; x += step) {
    const normalizedX = (x - startX) / (endX - startX);
    const waveY =
      centerY +
      Math.sin(normalizedX * Math.PI * 2.2) * 44 +
      Math.sin(normalizedX * Math.PI * 7.4) * 10;

    for (let y = waveY - bandHalfHeight; y <= waveY + bandHalfHeight; y += step) {
      const distance = Math.abs(y - waveY);
      const coverage = Math.max(0, 1 - distance / bandHalfHeight);
      const threshold = bayer4[(Math.floor(y / step) % 4 + 4) % 4][(Math.floor(x / step) % 4 + 4) % 4] / 16;

      if (coverage <= threshold) continue;

      const horizontalFade = Math.min(1, Math.max(0, (x - startX - 70) / (endX - startX - 220)));
      const edgeFade = Math.min(1, Math.max(0, 1 - Math.pow((normalizedX - 0.52) / 0.62, 2)));
      const bandOpacity = (baseOpacity + coverage * 0.2) * horizontalFade * edgeFade;
      const tone = 26 + Math.round(coverage * 20);
      const seed = Math.abs((x * 73856093 + y * 19349663) | 0);
      const rand = (seed % 1000) / 1000;
      const phase = normalizedX * 2.8 + ((y - waveY) / bandHalfHeight) * 0.35 + rand * 0.25;
      pixels.push({
        x,
        y,
        size: distance < 36 ? 4 : 3,
        opacity: bandOpacity,
        tone,
        phase,
        drift: 0.6 + coverage * 1.6,
        delay: phase * 1.05,
        duration: 4.8 + rand * 1.8,
      });
    }
  }

  return pixels;
}

export default function HeroDecoration() {
  const particles = generateParticles();
  const ditherWave = generateDitherWave();
  return (
    <div
      aria-hidden
      className="pointer-events-none absolute inset-0 overflow-hidden"
    >
      <svg
        viewBox="0 0 1200 900"
        preserveAspectRatio="xMaxYMid slice"
        className="absolute inset-y-0 right-0 h-full w-[120%] max-w-none translate-x-[15%] opacity-90"
      >
        <defs>
          <radialGradient id="fade" cx="50%" cy="42%" r="55%">
            <stop offset="0%" stopColor="#000" stopOpacity="0" />
            <stop offset="55%" stopColor="#000" stopOpacity="0.25" />
            <stop offset="100%" stopColor="#000" stopOpacity="1" />
          </radialGradient>
          <mask id="ringMask">
            <rect width="1200" height="900" fill="url(#fade)" />
          </mask>
        </defs>
        <g mask="url(#ringMask)">
          {particles.map((p, i) => (
            <rect
              key={i}
              x={p.x}
              y={p.y}
              width={p.size}
              height={p.size + 1}
              fill="#1a1a1a"
              opacity={p.opacity}
              transform={`rotate(${p.rotate} ${p.x + p.size / 2} ${p.y + p.size / 2})`}
            />
          ))}
        </g>
        <g className="dither-wave-layer">
          {ditherWave.map((p, i) => (
            <rect
              key={`w-${i}`}
              className="dither-pixel"
              x={p.x}
              y={p.y}
              width={p.size}
              height={p.size}
              fill={`rgb(${p.tone}, ${p.tone}, ${p.tone})`}
              style={
                {
                  "--dither-base-opacity": p.opacity.toFixed(3),
                  "--dither-min-opacity": Math.max(0.02, p.opacity * 0.72).toFixed(3),
                  "--dither-peak-opacity": Math.min(0.3, p.opacity * 1.12).toFixed(3),
                  "--dither-drift": `${p.drift.toFixed(2)}px`,
                  animationDelay: `-${p.delay.toFixed(2)}s`,
                  animationDuration: `${p.duration.toFixed(2)}s`,
                } as CSSProperties
              }
            />
          ))}
        </g>
      </svg>
      {/* faint grid */}
      <div
        className="absolute inset-0 opacity-[0.12]"
        style={{
          backgroundImage:
            "linear-gradient(to right, #00000018 1px, transparent 1px), linear-gradient(to bottom, #00000018 1px, transparent 1px)",
          backgroundSize: "120px 120px",
        }}
      />
    </div>
  );
}
