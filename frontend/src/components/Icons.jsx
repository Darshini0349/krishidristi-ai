// Simple, bold icons readable at a glance.
const S = { fill: "none", stroke: "currentColor", strokeWidth: 2.2, strokeLinecap: "round", strokeLinejoin: "round" };

export const Drop = ({ filled, size = 28 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <path d="M12 2.5C9 7 5.5 10.5 5.5 14.5a6.5 6.5 0 0 0 13 0C18.5 10.5 15 7 12 2.5z" {...S} fill={filled ? "currentColor" : "none"} />
  </svg>
);
export const Leaf = ({ size = 28 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <path d="M5 19c0-8 5-13 15-14-1 10-6 15-14 15" {...S} /><path d="M5 19c3-4 6-7 10-9" {...S} />
  </svg>
);
export const Pin = ({ size = 30 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z" {...S} /><circle cx="12" cy="9.5" r="2.6" {...S} />
  </svg>
);
export const MapIcon = ({ size = 30 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2z" {...S} /><path d="M9 4v14M15 6v14" {...S} />
  </svg>
);
export const Speaker = ({ size = 28, off }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <path d="M4 9h4l5-4v14l-5-4H4z" {...S} />
    {off ? <path d="M17 9l4 6M21 9l-4 6" {...S} /> : <path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12" {...S} />}
  </svg>
);
export const Back = ({ size = 26 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" {...S} /></svg>
);
export const Check = ({ size = 26 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 12.5l5 5 10-11" {...S} /></svg>
);
export const Cross = ({ size = 26 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" {...S} /></svg>
);
export const Globe = ({ size = 22 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="12" cy="12" r="9" {...S} /><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18" {...S} />
  </svg>
);
export const Star = ({ size = 22 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z" {...S} />
  </svg>
);

export const Bell = ({ size = 28, on }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
    <path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z" {...S} fill={on ? "currentColor" : "none"} /><path d="M10 20.5a2.2 2.2 0 0 0 4 0" {...S} />
  </svg>
);

// Growth stages as a little plant that grows
export function StageIcon({ stage, size = 34 }) {
  const stem = <path d="M12 21v-6" {...S} />;
  const soil = <path d="M4 21h16" {...S} />;
  const parts = {
    pre_sowing: [soil, <circle key="s" cx="12" cy="19" r="1.4" fill="currentColor" />],
    initial: [soil, <path key="a" d="M12 21v-4" {...S} />, <path key="b" d="M12 17c-2-.2-3.2-1.4-3.4-3 2 .1 3.2 1.2 3.4 3zM12 17c2-.2 3.2-1.4 3.4-3-2 .1-3.2 1.2-3.4 3z" {...S} />],
    development: [soil, stem, <path key="b" d="M12 15c-3-.3-4.6-2.2-4.8-4.6 3 .2 4.6 2 4.8 4.6zM12 13c3-.3 4.6-2.2 4.8-4.6-3 .2-4.6 2-4.8 4.6z" {...S} />, <path key="c" d="M12 15V8" {...S} />],
    mid: [soil, stem, <path key="c" d="M12 15V9" {...S} />, <path key="l" d="M12 14c-3-.3-4.4-2-4.6-4.2 3 .2 4.4 1.9 4.6 4.2zM12 13c3-.3 4.4-2 4.6-4.2-3 .2-4.4 1.9-4.6 4.2z" {...S} />, <circle key="f" cx="12" cy="6.5" r="2.4" {...S} fill="currentColor" />],
    late: [soil, stem, <path key="c" d="M12 15c0-4 .8-7 3.5-9.5" {...S} />, <path key="g" d="M15.5 5.5l1.6-1M14.6 7.4l1.8-.6M13.8 9.4l1.9-.3" {...S} />],
    harvested: [soil, <path key="h" d="M8 21v-3M11 21v-3M14 21v-3M17 21v-3" {...S} />],
    no_crop: [soil],
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      {(parts[stage] || parts.no_crop).map((p, i) => (p.key ? p : <g key={i}>{p}</g>))}
    </svg>
  );
}
