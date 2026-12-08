import { useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { extendPattern, type Pattern } from './pattern';
import './PatternGrid.css';

const coordinate = (index: number) => ({ x: 48 + (index % 3) * 102, y: 48 + Math.floor(index / 3) * 102 });
const coordinates = Array.from({ length: 9 }, (_, index) => coordinate(index));
// First dot is orange; each successive dot/segment has a distinct, numbered color.
const stepColors = ['#d97706', '#0d9488', '#0284c7', '#2563eb', '#6d28d9', '#a21caf', '#be185d', '#e11d48', '#0f766e'];

/** Build a persistent path with taps, clicks or drags. Reset is handled by the parent. */
export default function PatternGrid({ value, onChange, disabled = false, invalid = false, success = false, label = 'Pattern' }: {
  value: Pattern;
  onChange: (path: Pattern) => void;
  disabled?: boolean;
  invalid?: boolean;
  success?: boolean;
  label?: string;
}) {
  const svg = useRef<SVGSVGElement | null>(null);
  const drawing = useRef(false);
  const pathRef = useRef<Pattern>(value);
  const [cursor, setCursor] = useState<{ x: number; y: number } | null>(null);
  pathRef.current = value;

  function getPosition(event: ReactPointerEvent<SVGSVGElement>) {
    const bounds = svg.current?.getBoundingClientRect();
    if (!bounds || !bounds.width || !bounds.height) return null;
    return { x: (event.clientX - bounds.left) * (300 / bounds.width),
      y: (event.clientY - bounds.top) * (300 / bounds.height) };
  }
  function nearest(point: {x:number;y:number}) {
    const dist = coordinates.map(pos => Math.hypot(point.x - pos.x, point.y - pos.y));
    const best = dist.indexOf(Math.min(...dist));
    return dist[best] <= 28 ? best : -1;
  }
  function append(next: number) {
    if (next < 0) return;
    const updated = extendPattern(pathRef.current, next);
    if (updated !== pathRef.current) {
      pathRef.current = updated;
      onChange(updated);
    }
  }
  function start(event: ReactPointerEvent<SVGSVGElement>) {
    if (disabled || (event.pointerType === 'mouse' && event.button !== 0)) return;
    const point = getPosition(event);
    if (!point) return;
    const index = nearest(point);
    if (index < 0) return;
    event.preventDefault();
    // Keep the previous path when starting another drag or clicking a new dot.
    // Reset and successful pairing are the only actions that clear the pattern.
    drawing.current = true;
    svg.current?.setPointerCapture(event.pointerId);
    append(index);
    setCursor(point);
  }
  function move(event: ReactPointerEvent<SVGSVGElement>) {
    if (!drawing.current || disabled) return;
    const point = getPosition(event);
    if (!point) return;
    append(nearest(point));
    setCursor(point);
  }
  function stop(event: ReactPointerEvent<SVGSVGElement>) {
    if (!drawing.current) return;
    const point = getPosition(event);
    if (point) append(nearest(point));
    drawing.current = false;
    setCursor(null);
    if (svg.current?.hasPointerCapture(event.pointerId)) svg.current.releasePointerCapture(event.pointerId);
  }
  const line = value.map(index => coordinate(index));
  return <div className={`patternGridWrap ${disabled ? 'patternGridDisabled' : ''} ${invalid ? 'patternGridInvalid' : ''} ${success ? 'patternGridSuccess' : ''}`}>
    <svg ref={svg} className="patternGrid" viewBox="0 0 300 300" role="group" aria-label={label}
      onPointerDown={start} onPointerMove={move} onPointerUp={stop} onPointerCancel={stop}
      onLostPointerCapture={() => { drawing.current = false; setCursor(null); }}>
      {line.slice(1).map((point, segment) => <line key={`segment-${segment}`}
        x1={line[segment].x} y1={line[segment].y} x2={point.x} y2={point.y}
        className="patternTrace" style={{ stroke: stepColors[segment + 1] }}/>) }
      {cursor && line.length > 0 && <line x1={line[line.length-1].x} y1={line[line.length-1].y}
        x2={cursor.x} y2={cursor.y} className="patternTail"/>}
      {coordinates.map((point, index) => {
        const step = value.indexOf(index);
        return <g key={index}>
          <circle cx={point.x} cy={point.y} r={22} className="patternHitArea" />
          {step === 0 && <circle cx={point.x} cy={point.y} r={22}
            className="patternStartRing" style={{ stroke: stepColors[0] }}/>}
          <circle cx={point.x} cy={point.y} r={step >= 0 ? 15 : 9}
            className={`patternDot ${step >= 0 ? 'patternSelected' : ''}`}
            style={step >= 0 ? { fill: stepColors[step], stroke: stepColors[step] } : undefined}/>
          {step >= 0 && <text x={point.x} y={point.y} textAnchor="middle"
            dominantBaseline="central" className="patternStepNumber">{step + 1}</text>}
          {!disabled && <circle cx={point.x} cy={point.y} r={24} fill="transparent"
            role="button" tabIndex={0} aria-label={`Dot ${String.fromCharCode(65 + index % 3)}${1 + Math.floor(index / 3)}`}
            onKeyDown={event => {
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault(); append(index);
              }
            }}/>} 
        </g>;
      })}
    </svg>
  </div>;
}
