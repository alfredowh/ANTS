/**
 * LinkedIn motion cut (1080x1350, 4:5): the autonomous-recovery story.
 *
 * Opening: the task in production (one robot, then a zoom out to a 4x4 wall of bowl-to-plate runs),
 * then the unseen scene (a box on the plate; the main policy fails three times). Then one flow: an
 * illustrated ask (tree, monitor, robot cell, operator choice), plan + code, twin rehearsal + result, robot, new tree. Footage and stills
 * come from dev/demo_video/deploy/linkedin_prep.py; the recovery is run
 * 20261125-095055_code_none_scene_s1000, the task shot is run 20261125-002722 of the same tree.
 * Code lines are verbatim from recovery_01.py; plan steps paraphrase the logged generator plan.
 */
import React from "react";
import {AbsoluteFill, Audio, Easing, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import gridData from "../../public/linkedin/grid.json";
import failData from "../../public/linkedin/fail.json";
import voiceData from "../../public/linkedin/vo/voice.json"; // written by dev/demo_video/tts_lines.py (lines in vo/lines.json)

/* ---------- design tokens ---------- */
const BG = "#070b16";
const PANEL = "rgba(15,23,42,0.92)";
const WHITE = "#f8fafc";
const SLATE = "#94a3b8";
const BLUE = "#3b82f6";
const CYAN = "#22d3ee";
const AMBER = "#f59e0b";
const GREEN = "#22c55e";
const VIOLET = "#a78bfa";
const RED = "#ef4444";
const TEAL = "#2dd4bf";
const SANS = "Lato, 'Liberation Sans', sans-serif";
const MONO = "'DejaVu Sans Mono', 'Liberation Mono', monospace";

const EO = Easing.bezier(0.16, 1, 0.3, 1);
const EIO = Easing.bezier(0.65, 0, 0.35, 1);
const cl = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const io = (f: number, a: number, b: number, from = 0, to = 1, easing = EO) =>
  interpolate(f, [a, b], [from, to], {...cl, easing});

/* ---------- timeline (frames @30) ---------- */
export const LI = {} as {[k: string]: [number, number]};
(() => { // chain the scenes with 10-frame overlaps
  const lens: [string, number][] = [["task", 180], ["unseen", 230], ["ask", 268], ["plan", 150], ["twin", 225], ["run", 180], ["tree", 200], ["end", 120]];
  let t = 0;
  for (const [k, n] of lens) { LI[k] = [t, t + n]; t += n - 10; }
})();
export const LI_FRAMES = LI.end[1];
const S = (k: string) => ({from: LI[k][0], durationInFrames: LI[k][1] - LI[k][0]});

/* ---------- building blocks ---------- */
const Words: React.FC<{text: string; at: number; size: number; color?: string; weight?: number; stagger?: number; style?: React.CSSProperties}> = ({text, at, size, color = WHITE, weight = 900, stagger = 3, style}) => {
  const f = useCurrentFrame();
  return (
    <div style={{font: `${weight} ${size}px ${SANS}`, color, lineHeight: 1.12, letterSpacing: "-0.01em", ...style}}>
      {text.split(" ").map((w, i) => {
        const p = io(f, at + i * stagger, at + i * stagger + 18);
        return (
          <span key={i} style={{display: "inline-block", overflow: "hidden", verticalAlign: "top", paddingBottom: size * 0.12, marginRight: size * 0.26}}>
            <span style={{display: "inline-block", transform: `translateY(${(1 - p) * 110}%)`, opacity: p}}>{w}</span>
          </span>
        );
      })}
    </div>
  );
};

const Fade: React.FC<{at: number; dur?: number; dy?: number; children: React.ReactNode; style?: React.CSSProperties}> = ({at, dur = 16, dy = 24, children, style}) => {
  const f = useCurrentFrame();
  const p = io(f, at, at + dur);
  return <div style={{opacity: p, transform: `translateY(${(1 - p) * dy}px)`, ...style}}>{children}</div>;
};

const Pop: React.FC<{at: number; children: React.ReactNode; style?: React.CSSProperties}> = ({at, children, style}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - at, fps, config: {damping: 13, stiffness: 120}});
  return <div style={{transform: `scale(${p})`, opacity: Math.min(1, p * 2), ...style}}>{children}</div>;
};

/** Scene envelope: zoom/blur in, slight push and blur out. */
const Scene: React.FC<{dur: number; children: React.ReactNode}> = ({dur, children}) => {
  const f = useCurrentFrame();
  const pin = io(f, 0, 14);
  const pout = io(f, dur - 10, dur, 0, 1, EIO);
  return (
    <AbsoluteFill style={{opacity: Math.min(pin, 1 - pout), transform: `scale(${1.05 - 0.05 * pin - 0.04 * pout})`, filter: `blur(${(1 - pin) * 10 + pout * 12}px)`}}>
      {children}
    </AbsoluteFill>
  );
};

const Backdrop: React.FC = () => {
  const f = useCurrentFrame();
  const a = f / 90;
  return (
    <AbsoluteFill style={{background: BG}}>
      <AbsoluteFill style={{background: `radial-gradient(700px 600px at ${25 + 8 * Math.sin(a)}% ${18 + 5 * Math.cos(a)}%, rgba(59,130,246,0.22), transparent 70%)`}} />
      <AbsoluteFill style={{background: `radial-gradient(800px 700px at ${78 + 6 * Math.cos(a * 0.8)}% ${82 + 4 * Math.sin(a)}%, rgba(34,211,238,0.14), transparent 70%)`}} />
      <AbsoluteFill style={{backgroundImage: "radial-gradient(rgba(148,163,184,0.16) 1.4px, transparent 1.4px)", backgroundSize: "34px 34px", maskImage: "radial-gradient(circle at 50% 45%, black 30%, transparent 85%)"}} />
    </AbsoluteFill>
  );
};

const Chip: React.FC<{text: string; color: string; solid?: boolean; style?: React.CSSProperties}> = ({text, color, solid = false, style}) => (
  <div style={{display: "inline-flex", alignItems: "center", gap: 10, padding: "8px 16px", borderRadius: 999, font: `800 22px ${SANS}`, letterSpacing: "0.12em", whiteSpace: "nowrap",
    color: solid ? BG : color, background: solid ? color : `${color}1f`, border: `1.5px solid ${color}88`, ...style}}>{text}</div>
);

const Check: React.FC<{size: number; color?: string}> = ({size, color = GREEN}) => (
  <div style={{width: size, height: size, borderRadius: size / 2, background: color, color: BG, display: "flex", alignItems: "center", justifyContent: "center", font: `900 ${size * 0.55}px ${SANS}`, flex: "none"}}>✓</div>
);

/* ---------- step tracker (same four steps in the idea and in the real run) ---------- */
const STEPS = [
  {n: 1, label: "Asks", color: AMBER},
  {n: 2, label: "Writes a fix", color: BLUE},
  {n: 3, label: "Twin, then robot", color: CYAN},
  {n: 4, label: "Keeps it", color: VIOLET},
];
const stepAt = (f: number): number => {
  if (f < LI.plan[0]) return 1;
  if (f < LI.twin[0]) return 2;
  if (f < LI.tree[0]) return 3;
  return 4;
};
const Tracker: React.FC = () => {
  const f = useCurrentFrame();
  const show = io(f, LI.ask[0] + 4, LI.ask[0] + 24) * (1 - io(f, LI.end[0], LI.end[0] + 12));
  if (show <= 0) return null;
  const cur = stepAt(f);
  return (
    <div style={{position: "absolute", top: 54, left: 0, right: 0, display: "flex", justifyContent: "center", gap: 12, opacity: show, transform: `translateY(${(1 - show) * -30}px)`}}>
      {STEPS.map((s) => {
        const active = s.n === cur;
        const done = s.n < cur;
        return (
          <div key={s.n} style={{display: "flex", alignItems: "center", gap: 10, height: 52, padding: "0 20px 0 8px", borderRadius: 999,
            background: active ? `${s.color}26` : "rgba(15,23,42,0.7)", border: `1.5px solid ${active ? s.color : "rgba(148,163,184,0.25)"}`,
            boxShadow: active ? `0 0 30px ${s.color}55` : "none"}}>
            <div style={{width: 36, height: 36, borderRadius: 18, display: "flex", alignItems: "center", justifyContent: "center",
              background: active || done ? s.color : "transparent", border: `2px solid ${active || done ? s.color : SLATE}`,
              color: active || done ? BG : SLATE, font: `900 19px ${SANS}`}}>{done ? "✓" : s.n}</div>
            <div style={{font: `${active ? 800 : 600} 22px ${SANS}`, color: active ? WHITE : SLATE, whiteSpace: "nowrap"}}>{s.label}</div>
          </div>
        );
      })}
    </div>
  );
};

/** Headline block below the tracker. */
const Heading: React.FC<{title: string; sub?: string; color: string; at?: number}> = ({title, sub, color, at = 4}) => (
  <div style={{position: "absolute", top: 160, left: 70, right: 70}}>
    <div style={{width: 64, height: 6, borderRadius: 3, background: color, marginBottom: 22}} />
    <Words text={title} at={at} size={64} />
    {sub && <Fade at={at + 12} style={{font: `400 34px ${SANS}`, color: "#cbd5e1", marginTop: 6, lineHeight: 1.3}}>{sub}</Fade>}
  </div>
);

/** A floating, tilted media frame that settles flat. */
const Frame: React.FC<{w: number; h: number; accent: string; label?: string; top: number; children: React.ReactNode; at?: number; tilt?: number; bg?: string}> = ({w, h, accent, label, top, children, at = 2, tilt = 14, bg = "#0b1220"}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - at, fps, config: {damping: 18, stiffness: 90, mass: 0.9}});
  const drift = Math.sin(f / 40) * 1.2;
  return (
    <div style={{position: "absolute", left: (1080 - w) / 2, top, width: w, height: h, perspective: 1800}}>
      <div style={{width: "100%", height: "100%", borderRadius: 26, overflow: "hidden", position: "relative", background: bg,
        transform: `translateY(${(1 - p) * 140}px) rotateX(${(1 - p) * tilt + drift * 0.3}deg) rotateY(${drift}deg) scale(${0.9 + 0.1 * p})`,
        opacity: Math.min(1, p * 1.6),
        boxShadow: `0 50px 120px rgba(0,0,0,0.6), 0 0 0 1.5px ${accent}aa, 0 0 90px ${accent}40`}}>
        {children}
        {label && <div style={{position: "absolute", top: 18, left: 18}}><Chip text={label} color={accent} solid /></div>}
      </div>
    </div>
  );
};

const BlurBg: React.FC<{src: string; startFrom?: number}> = ({src, startFrom = 0}) => (
  <AbsoluteFill style={{filter: "blur(30px) brightness(0.32)", transform: "scale(1.2)"}}>
    <OffthreadVideo src={staticFile(src)} muted startFrom={startFrom} style={{width: "100%", height: "100%", objectFit: "cover"}} />
  </AbsoluteFill>
);

/* ---------- illustration pieces ---------- */
const RobotGlyph: React.FC<{size: number; color?: string; fill?: string}> = ({size, color = WHITE, fill = "#1e293b"}) => (
  <svg width={size} height={size * 1.25} viewBox="0 0 200 250" fill="none" stroke={color} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round">
    <rect x="70" y="14" width="60" height="58" rx="22" fill={fill} />
    <rect x="80" y="32" width="40" height="18" rx="9" fill={color} stroke="none" opacity={0.9} />
    <path d="M100 72v12" />
    <rect x="58" y="84" width="84" height="92" rx="22" fill={fill} />
    <path d="M58 100c-22 10-30 36-26 62M142 100c22 10 30 36 26 62" />
    <path d="M78 176l-6 62M122 176l6 62" />
  </svg>
);

/** Table with plate, bowl (bowlOn 0 = beside, 1 = on the plate) and the red box. */
const TableScene: React.FC<{box: number; boxGone?: number; bowlOn?: number; tint?: string}> = ({box, boxGone = 0, bowlOn = 0, tint = WHITE}) => (
  <svg width={360} height={200} viewBox="0 0 360 200" fill="none" stroke={tint} strokeWidth={5} strokeLinecap="round">
    <path d="M20 110h320M60 110v80M300 110v80" />
    <ellipse cx="200" cy="98" rx="62" ry="12" fill="rgba(248,250,252,0.08)" />
    <path d="M110 96c0 18 12 28 26 28s26-10 26-28z" fill="rgba(248,250,252,0.12)" transform={`translate(${-60 + bowlOn * 124} ${-14 - bowlOn * 30 * Math.sin(bowlOn * Math.PI) - bowlOn * 10})`} />
    <rect x={180 + boxGone * 110} y={50 - (1 - box) * 160 + boxGone * 6} width="40" height="40" rx="6" fill={RED} stroke={RED} opacity={box > 0 ? 1 : 0} />
  </svg>
);

type NodeProps = {x: number; y: number; label: string; color: string; icon: string; scale?: number; alert?: number; glow?: number; caption?: string};
const Node: React.FC<NodeProps> = ({x, y, label, color, icon, scale = 1, alert = 0, glow = 0, caption}) => {
  const c = alert > 0.5 ? RED : color;
  const shake = alert > 0 && alert < 1 ? Math.sin(alert * 40) * 8 * (1 - alert) : 0;
  return (
    <div style={{position: "absolute", left: x - 125 + shake, top: y - 40, width: 250, height: 80, transform: `scale(${scale})`, opacity: Math.min(1, scale * 1.4)}}>
      {caption && <div style={{position: "absolute", top: -30, width: "100%", textAlign: "center", font: `700 17px ${SANS}`, letterSpacing: "0.18em", color: c}}>{caption}</div>}
      <div style={{width: "100%", height: "100%", borderRadius: 20, background: PANEL, border: `2.5px solid ${c}`, display: "flex", alignItems: "center", gap: 14, padding: "0 18px",
        boxShadow: `0 0 ${30 + glow * 50}px ${c}${glow > 0 ? "aa" : "55"}`}}>
        <div style={{width: 42, height: 42, borderRadius: 12, background: `${c}30`, color: c, display: "flex", alignItems: "center", justifyContent: "center", font: `900 22px ${MONO}`}}>{alert > 0.5 ? "✕" : icon}</div>
        <div style={{font: `800 25px ${SANS}`, color: WHITE, whiteSpace: "nowrap"}}>{label}</div>
      </div>
    </div>
  );
};

const CODE = [ // recovery_01.py lines 2-11, verbatim
  's = look()',
  'obj = None',
  'for o in s["others"]:',
  '    obj = o',
  'if obj is not None:',
  '    t = [obj["xy"][0], obj["xy"][1], obj["top_z"]]',
  '    hgt = obj["size_m"][2]',
  '    move(up(t), steps=20)',
  '    move(t, steps=10)',
  '    close_hand(6)',
];

const CodeCard: React.FC<{chars: number; width?: number; size?: number}> = ({chars, width = 860, size = 23}) => {
  let left = chars;
  return (
    <div style={{width, borderRadius: 22, background: "rgba(2,6,23,0.92)", border: `1.5px solid ${BLUE}88`, boxShadow: `0 30px 80px rgba(0,0,0,0.5), 0 0 60px ${BLUE}33`, overflow: "hidden"}}>
      <div style={{display: "flex", alignItems: "center", gap: 10, padding: "14px 20px", borderBottom: "1px solid rgba(148,163,184,0.18)", font: `700 20px ${SANS}`, color: SLATE}}>
        {[RED, AMBER, GREEN].map((c) => <div key={c} style={{width: 13, height: 13, borderRadius: 7, background: c, opacity: 0.8}} />)}
        <span style={{marginLeft: 10, fontFamily: MONO, color: "#cbd5e1"}}>recovery_01.py</span>
      </div>
      <div style={{padding: "16px 22px 20px", font: `400 ${size}px ${MONO}`, lineHeight: 1.55, whiteSpace: "pre"}}>
        {CODE.map((line, i) => {
          const n = Math.max(0, Math.min(line.length, left));
          left -= line.length + 1;
          const typing = n > 0 && n < line.length;
          return (
            <div key={i} style={{display: "flex", color: "#e2e8f0", opacity: n > 0 || i === 0 ? 1 : 0}}>
              <span style={{width: 40, color: "#475569"}}>{i + 2}</span>
              <span>{colorize(line.slice(0, n))}{typing && <span style={{background: BLUE, color: BLUE}}>▍</span>}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};
const colorize = (s: string) =>
  s.split(/(look|move|close_hand|up|for|in|if|is not|None|"[^"]*"|\d+(?:\.\d+)?)/g).map((p, i) => {
    const c = /^(look|move|close_hand|up)$/.test(p) ? CYAN : /^(for|in|if|is not|None)$/.test(p) ? VIOLET : /^"/.test(p) ? "#fbbf24" : /^\d/.test(p) ? "#f472b6" : undefined;
    return <span key={i} style={{color: c}}>{p}</span>;
  });

/* ---------- opening ---------- */
// footage from dev/demo_video/deploy/linkedin_prep.py (grid + fail runs recorded by linkedin_grid.py)
type GridCell = {file: string; done_s: number};
type FailRun = {file: string; fail_s: number; box: {x: number; y: number}};
const GRID = (gridData as {cells: GridCell[]}).cells; // 16 cells, 4:5 crops (576x720), 2x speed
const FAILS = (failData as {runs: FailRun[]}).runs; // 3 runs, 1280x720, 2x speed; box in source px

/** In production: one robot full screen, then a quick zoom out to a 4x4 wall cut at 3.2 cells. */
const CW = 1080 / 3.2, CH = 1350 / 3.2; // one cell; the frame shows 3.2 x 3.2 cells
const Task: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = io(f, 42, 74, 0, 1, EIO); // zoom out
  const s = 3.2 - 2.2 * p;
  const c = {x: CW * 1.5, y: CH * 1.5}; // centre of cell (1,1), the first shot
  const scr = {x: 540 + (c.x - 540) * p, y: 675 + (c.y - 675) * p};
  const tx = scr.x - c.x * s, ty = scr.y - c.y * s;
  const inset = 5 * p;
  const head = io(f, 70, 90);
  return (
    <AbsoluteFill style={{background: "#000", overflow: "hidden"}}>
      <div style={{position: "absolute", left: 0, top: 0, width: CW * 4, height: CH * 4, transformOrigin: "0 0", transform: `translate(${tx}px, ${ty}px) scale(${s})`}}>
        {GRID.slice(0, 16).map((g, i) => {
          const r = Math.floor(i / 4), k = i % 4;
          const first = r === 1 && k === 1;
          const start = first ? 0 : Math.round(((i * 37) % 60) + 10); // staggered: a line in production
          const doneAt = (g.done_s * fps) - start;
          const ok = first || p > 0.5 ? spring({frame: f - doneAt, fps, config: {damping: 12, stiffness: 160}}) : 0;
          return (
            <div key={i} style={{position: "absolute", left: k * CW + inset, top: r * CH + inset, width: CW - 2 * inset, height: CH - 2 * inset, borderRadius: 14 * p, overflow: "hidden", background: "#111"}}>
              <OffthreadVideo src={staticFile(g.file)} muted startFrom={start} style={{width: "100%", height: "100%", objectFit: "cover"}} />
              {ok > 0 && <div style={{position: "absolute", right: 14, top: 14, transform: `scale(${ok})`}}><Check size={52} /></div>}
            </div>
          );
        })}
      </div>
      <AbsoluteFill style={{background: "linear-gradient(180deg, rgba(7,11,22,0.92) 0%, rgba(7,11,22,0.6) 26%, transparent 46%)", opacity: head}} />
      <div style={{position: "absolute", top: 110, left: 70, right: 70, opacity: Math.min(1, head * 2)}}>
        <Fade at={70}><Chip text="IN PRODUCTION" color={GREEN} solid /></Fade>
        <Words text="Put the bowl on the plate." at={76} size={76} style={{marginTop: 24}} />
      </div>
    </AbsoluteFill>
  );
};

/** The unseen scene: a box on the plate; the main policy tries three times and fails each time. */
const FAIL = {split: 90}; // attempt 1 full screen until here, then three tiles
const Unseen: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = io(f, FAIL.split, FAIL.split + 28, 0, 1, EIO);
  const TW = 960, TH = 282, TOP = 372, GAP = 24;
  const tile = (i: number) => ({x: 60, y: TOP + i * (TH + GAP), w: TW, h: TH});
  return (
    <AbsoluteFill style={{background: BG, overflow: "hidden"}}>
      {FAILS.slice(0, 3).map((run, i) => {
        const t = tile(i);
        const rect = i === 0 ? {x: t.x * p, y: t.y * p, w: 1080 + (t.w - 1080) * p, h: 1350 + (t.h - 1350) * p} : t;
        const show = i === 0 ? 1 : io(f, FAIL.split + 4 + i * 6, FAIL.split + 22 + i * 6);
        const off = i === 0 ? 0 : FAIL.split + 4 + i * 6; // later tries start with the split
        const local = f - off;
        // video scale: fill the 4:5 frame at first, a wide crop in the tile; keep the box at a fixed spot
        const k = i === 0 ? 1.875 + (1.0 - 1.875) * p : 1.0;
        const fx = i === 0 ? rect.w * (0.5 + 0.1 * p) : rect.w * 0.6, fy = rect.h * 0.55;
        const vx = fx - run.box.x * k, vy = fy - run.box.y * k;
        const failed = spring({frame: local - run.fail_s * fps, fps, config: {damping: 12, stiffness: 150}});
        const ring = io(local, 12, 26) * (1 - io(local, run.fail_s * fps, run.fail_s * fps + 10));
        const ph = ((local / 22) % 1 + 1) % 1;
        return (
          <div key={i} style={{position: "absolute", left: rect.x, top: rect.y, width: rect.w, height: rect.h, overflow: "hidden", borderRadius: 24 * p,
            opacity: show, transform: `translateY(${(1 - show) * 40}px)`, boxShadow: p > 0 ? `0 20px 60px rgba(0,0,0,0.5), 0 0 0 2px ${failed > 0.5 ? RED : AMBER}aa` : "none"}}>
            <Sequence from={off} layout="none">
              <OffthreadVideo src={staticFile(run.file)} muted style={{position: "absolute", left: vx, top: vy, width: 1280 * k, height: 720 * k}} />
            </Sequence>
            {ring > 0 && [0, 0.5].map((o) => {
              const q = (ph + o) % 1;
              return <div key={o} style={{position: "absolute", left: fx - 60, top: fy - 60, width: 120, height: 120, borderRadius: 60, border: `5px solid ${AMBER}`, opacity: ring * (1 - q), transform: `scale(${0.5 + q})`, boxShadow: `0 0 24px ${AMBER}`}} />;
            })}
            {failed > 0 && (
              <div style={{position: "absolute", left: 18, bottom: 18, display: "flex", alignItems: "center", gap: 10, padding: "8px 18px 8px 8px", borderRadius: 999, background: "rgba(7,11,22,0.88)", border: `2px solid ${RED}`,
                transform: `scale(${failed})`, transformOrigin: "0 100%", font: `800 26px ${SANS}`, color: WHITE}}>
                <div style={{width: 34, height: 34, borderRadius: 17, background: RED, display: "flex", alignItems: "center", justifyContent: "center", font: `900 20px ${SANS}`}}>✕</div>Failed
              </div>
            )}
          </div>
        );
      })}
      <AbsoluteFill style={{background: "linear-gradient(180deg, rgba(7,11,22,0.92) 0%, rgba(7,11,22,0.55) 26%, transparent 44%)", opacity: 1 - p}} />
      <div style={{position: "absolute", top: 110, left: 70, right: 70}}>
        <Words text="Then someone puts a box on the plate." at={6} size={72} />
        <Pop at={40} style={{marginTop: 22, transformOrigin: "0 50%"}}><Chip text="UNSEEN SCENE" color={AMBER} solid /></Pop>
      </div>
    </AbsoluteFill>
  );
};

/* ---------- the tree (shared geometry) ---------- */
const MON = {x: 870, y: 190}; // monitor node
const DIAMOND = {x: 540, y: 190};

/** A feedback pulse from the monitor into the tree, with a verdict tag under the monitor. */
const Feedback: React.FC<{at: number; ok: boolean; label?: string}> = ({at, ok, label}) => {
  const f = useCurrentFrame();
  const p = io(f, at, at + 20, 0, 1, EIO);
  const tag = io(f, at + 14, at + 26) * (1 - io(f, at + 70, at + 82));
  if (f < at) return null;
  const c = ok ? GREEN : RED;
  const x0 = MON.x - 125, x1 = DIAMOND.x + 34;
  return (
    <>
      <div style={{position: "absolute", left: x0 + (x1 - x0) * p - 11, top: MON.y - 11, width: 22, height: 22, borderRadius: 11, background: c, boxShadow: `0 0 24px ${c}`, opacity: p < 1 ? 1 : 0}} />
      <div style={{position: "absolute", left: MON.x - 85, top: MON.y + 54, opacity: tag, transform: `translateY(${(1 - tag) * -10}px)`}}>
        <Chip text={label ?? (ok ? "✓ SUCCESS" : "✕ FAILED")} color={c} solid />
      </div>
    </>
  );
};

const HeadSwap: React.FC<{t: string; s?: string; c: string; dur: number}> = ({t, s, c, dur}) => {
  const f = useCurrentFrame();
  const out = io(f, dur - 10, dur, 0, 1, EIO);
  return (
    <div style={{opacity: 1 - out, transform: `translateY(${-out * 30}px)`, filter: `blur(${out * 6}px)`}}>
      <Heading title={t} sub={s} color={c} at={0} />
    </div>
  );
};

/* ---------- the ask, the fix, the robot ---------- */
/** Illustrated ask: tree + monitor + robot cell; the monitor flags the unseen scene, the tree asks a person, the operator picks autonomous recovery. */
// intro: the tree builds, then each block is spotlit in turn (main policy, monitor, ask a person) before the robot cell runs
const ASK = {intro: [14, 32, 50], cell: 68, fail: 112, ask: 146, card: 166, cursor: 190, click: 218};
const Spinner: React.FC<{size: number; color: string}> = ({size, color}) => {
  const f = useCurrentFrame();
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" style={{transform: `rotate(${f * 14}deg)`}}>
      <circle cx="20" cy="20" r="16" stroke={`${color}33`} strokeWidth="5" fill="none" />
      <circle cx="20" cy="20" r="16" stroke={color} strokeWidth="5" fill="none" strokeLinecap="round" strokeDasharray="30 101" />
    </svg>
  );
};
const Dots: React.FC<{color: string}> = ({color}) => {
  const f = useCurrentFrame();
  return (
    <div style={{display: "flex", gap: 9}}>
      {[0, 1, 2].map((i) => <div key={i} style={{width: 14, height: 14, borderRadius: 7, background: color, opacity: 0.35 + 0.65 * Math.max(0, Math.sin(f / 5 - i * 0.9))}} />)}
    </div>
  );
};
const ICONS: {[k: string]: React.ReactNode} = {
  auto: <path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5" />,
  hand: <path d="M8 13V6.5a1.5 1.5 0 0 1 3 0V12M11 11V4.5a1.5 1.5 0 0 1 3 0V11M14 11V5.5a1.5 1.5 0 0 1 3 0V12M17 12V8.5a1.5 1.5 0 0 1 3 0V14c0 4-3 7-7 7h-1c-3 0-5-2-6.5-4.5L4 13a1.5 1.5 0 0 1 2.5-1.6L8 13" />,
  tele: <><rect x="3" y="15" width="18" height="6" rx="2" /><path d="M12 15V8" /><circle cx="12" cy="6" r="3" /><path d="M7 18h2" /></>,
};
const OPTIONS = [
  {k: "auto", t: "Autonomous recovery", c: BLUE},
  {k: "hand", t: "Fix it by hand", c: SLATE},
  {k: "tele", t: "Teleoperate", c: SLATE},
];

const Ask: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const draw = io(f, 2, 14);
  const [I0, I1, I2] = ASK.intro;
  const bump = (at: number) => io(f, at, at + 8, 0, 1, EIO) * (1 - io(f, at + 12, at + 22, 0, 1, EIO)); // 0 -> 1 -> 0
  const grow = (at: number) => io(f, at, at + 12) * (1 + 0.16 * bump(at + 4));
  const focus = f < I1 ? 0 : f < I2 ? 1 : 2; // which block is spotlit during the intro
  const rest = io(f, ASK.cell - 8, ASK.cell + 4); // intro over: all blocks back to full
  const dim = (i: number) => (i === focus ? 1 : 0.4 + 0.6 * rest);
  const running = f >= ASK.cell && f < ASK.fail ? 0.5 + 0.5 * Math.sin(f / 5) : 0;
  const alert = io(f, ASK.fail + 16, ASK.fail + 30, 0, 1, Easing.linear);
  const askOn = io(f, ASK.ask, ASK.ask + 14);
  const failBadge = spring({frame: f - ASK.fail - 4, fps, config: {damping: 11, stiffness: 160}});
  const ring = io(f, ASK.fail, ASK.fail + 12);
  const card = spring({frame: f - ASK.card, fps, config: {damping: 16, stiffness: 120}});
  const cur = io(f, ASK.cursor, ASK.click - 4, 0, 1, EIO);
  const click = f - ASK.click;
  const press = click >= 0 && click < 7 ? 0.94 : 1;
  const chosen = io(f, ASK.click + 2, ASK.click + 12);
  const ripple = click >= 0 ? io(click, 0, 24) : 0;
  const edge = (x: number, p: number, color: string, width = 4) => (
    <path d={`M540 228 C540 270, ${x} 250, ${x} 290`} stroke={color} strokeWidth={width} fill="none" strokeDasharray="460" strokeDashoffset={460 * (1 - p)} />
  );
  // card geometry (scene px)
  const CARD = {x: 90, y: 985, w: 900};
  const TILE = {w: 262, h: 176, gap: 27, top: 92};
  const tileX = (i: number) => 32 + i * (TILE.w + TILE.gap);
  const target = {x: CARD.x + tileX(0) + TILE.w * 0.66, y: CARD.y + TILE.top + TILE.h * 0.34};
  return (
    <AbsoluteFill>
      <Sequence durationInFrames={ASK.fail} layout="none"><HeadSwap t="A monitor checks every step" c={TEAL} dur={ASK.fail} /></Sequence>
      <Sequence from={ASK.fail} durationInFrames={ASK.card - ASK.fail} layout="none"><HeadSwap t="Unseen scene: it fails" s="The camera check shows: task not done." c={RED} dur={ASK.card - ASK.fail} /></Sequence>
      <Sequence from={ASK.card} layout="none"><Heading title="It asks a person" color={AMBER} at={0} /></Sequence>
      {/* the tree */}
      <div style={{position: "absolute", left: 0, top: 330, width: 1080, height: 420, transform: "scale(0.9)", transformOrigin: "540px 0px"}}>
        <svg width={1080} height={420} style={{position: "absolute"}}>
          <path d="M540 108 V152" stroke={SLATE} strokeWidth={4} strokeDasharray="60" strokeDashoffset={60 * (1 - draw)} />
          {edge(310, io(f, I0, I0 + 14), alert > 0.5 ? RED : BLUE, 4 + 3 * running)}
          {edge(770, io(f, I2, I2 + 14), `${AMBER}66`)}
          {edge(770, askOn, AMBER, 6)}
          <path d={`M${MON.x - 125} ${MON.y} H${DIAMOND.x + 34}`} stroke={TEAL} strokeWidth={3} strokeDasharray="10 9" opacity={io(f, I1 + 4, I1 + 16) * dim(1)} strokeDashoffset={-f * 0.8} />
        </svg>
        <Node x={540} y={70} label="Job" color={SLATE} icon="▸" scale={io(f, 0, 12)} />
        <div style={{position: "absolute", left: 512, top: 162, width: 56, height: 56, borderRadius: 14, transform: `rotate(45deg) scale(${io(f, 3, 15)})`, background: PANEL, border: `2.5px solid ${SLATE}`}} />
        <div style={{position: "absolute", left: 512, top: 162, width: 56, height: 56, display: "flex", alignItems: "center", justifyContent: "center", font: `900 28px ${SANS}`, color: WHITE, opacity: io(f, 6, 15)}}>?</div>
        <div style={{opacity: dim(0)}}><Node x={310} y={330} label="Main policy" color={BLUE} icon="{}" scale={grow(I0) * (1 + 0.08 * running)} alert={alert} glow={Math.max(running, bump(I0 + 4))} /></div>
        <div style={{opacity: dim(2)}}><Node x={770} y={330} label="Ask a person" color={AMBER} icon="?" scale={grow(I2) * (1 + 0.16 * bump(ASK.ask))} glow={Math.max(bump(I2 + 4), askOn * (0.6 + 0.4 * Math.sin(f / 4)))} /></div>
        <div style={{opacity: dim(1)}}><Node x={MON.x} y={MON.y} label="Monitor" caption="TASK SUCCESS" color={TEAL} icon="◉" scale={grow(I1) * (1 + 0.16 * bump(ASK.fail - 4))} glow={f >= ASK.fail && f < ASK.fail + 20 ? 1 : Math.max(0.3, bump(I1 + 4))} /></div>
        <Feedback at={ASK.fail} ok={false} label="✕ UNSEEN SCENE" />
      </div>
      {/* the robot cell */}
      <Fade at={ASK.cell} dy={30} style={{position: "absolute", left: 110, top: 705, width: 860, height: 262}}>
        <div style={{position: "absolute", inset: 0, borderRadius: 28, overflow: "hidden", background: "linear-gradient(180deg, rgba(15,23,42,0.95), rgba(8,13,28,0.95))",
          border: `2px solid ${alert > 0.5 ? (askOn > 0.5 ? AMBER : RED) : "rgba(148,163,184,0.35)"}`, boxShadow: `0 30px 80px rgba(0,0,0,0.5), 0 0 60px ${alert > 0.5 ? (askOn > 0.5 ? AMBER : RED) : BLUE}33`}}>
          <svg width={860} height={268} style={{position: "absolute", opacity: 0.5}}>
            {Array.from({length: 13}, (_, i) => <path key={i} d={`M${430 + (i - 6) * 40} 200 L${430 + (i - 6) * 120} 268`} stroke="rgba(148,163,184,0.18)" strokeWidth={1.5} />)}
            {[200, 218, 240, 268].map((y) => <path key={y} d={`M0 ${y}H860`} stroke="rgba(148,163,184,0.18)" strokeWidth={1.5} />)}
          </svg>
          <div style={{position: "absolute", left: 18, top: 16}}><Chip text="ROBOT CELL" color={SLATE} style={{font: `800 17px ${SANS}`, padding: "6px 12px"}} /></div>
          <div style={{position: "absolute", left: 200, top: 34, transform: `translateY(${f < ASK.fail ? Math.sin(f / 4) * 4 : 0}px) rotate(${f < ASK.fail ? Math.sin(f / 6) * 2 : 0}deg)`}}><RobotGlyph size={150} /></div>
          <div style={{position: "absolute", left: 360, top: 70}}><TableScene box={1} /></div>
          {ring > 0 && [0, 1].map((r) => {
            const ph = (((f - ASK.fail) / 22 + r * 0.5) % 1 + 1) % 1;
            return <div key={r} style={{position: "absolute", left: 560 - 50, top: 140 - 50, width: 100, height: 100, borderRadius: 50, border: `4px solid ${AMBER}`, opacity: ring * (1 - ph), transform: `scale(${0.5 + ph})`}} />;
          })}
        </div>
        {/* status badge over the robot: spinner while running, fail mark, then waiting dots */}
        <div style={{position: "absolute", left: 300, top: -30, height: 64, display: "flex", alignItems: "center", gap: 12, padding: "0 20px 0 12px", borderRadius: 32,
          background: "rgba(7,11,22,0.92)", border: `2px solid ${f < ASK.fail ? BLUE : askOn > 0.5 ? AMBER : RED}`, boxShadow: `0 0 30px ${f < ASK.fail ? BLUE : askOn > 0.5 ? AMBER : RED}55`}}>
          {f < ASK.fail ? <Spinner size={42} color={BLUE} /> : askOn > 0.5 ? <div style={{padding: "0 6px"}}><Dots color={AMBER} /></div> :
            <div style={{transform: `scale(${failBadge})`}}><div style={{width: 42, height: 42, borderRadius: 21, background: RED, color: WHITE, display: "flex", alignItems: "center", justifyContent: "center", font: `900 24px ${SANS}`}}>✕</div></div>}
          <div style={{font: `800 26px ${SANS}`, color: WHITE, whiteSpace: "nowrap"}}>{f < ASK.fail ? "Running" : askOn > 0.5 ? "Waiting for help" : "Failed"}</div>
        </div>
      </Fade>
      {/* the choice card */}
      <div style={{position: "absolute", left: CARD.x, top: CARD.y, width: CARD.w, height: TILE.top + TILE.h + 32, borderRadius: 28, background: "rgba(15,23,42,0.97)",
        border: `2px solid ${AMBER}`, boxShadow: `0 40px 100px rgba(0,0,0,0.6), 0 0 70px ${AMBER}40`, opacity: Math.min(1, card * 1.5), transform: `translateY(${(1 - card) * 120}px) scale(${0.92 + 0.08 * card})`}}>
        <div style={{position: "absolute", left: 32, top: 26, display: "flex", alignItems: "center", gap: 14}}>
          <div style={{width: 40, height: 40, borderRadius: 20, background: AMBER, color: BG, display: "flex", alignItems: "center", justifyContent: "center", font: `900 26px ${SANS}`}}>!</div>
          <div style={{font: `900 32px ${SANS}`, color: WHITE}}>How should it recover?</div>
        </div>
        {OPTIONS.map((o, i) => {
          const sel = i === 0;
          const on = sel ? chosen : 0;
          const c = sel ? BLUE : SLATE;
          const pop = io(f, ASK.card + 6 + i * 5, ASK.card + 20 + i * 5);
          return (
            <div key={o.k} style={{position: "absolute", left: tileX(i), top: TILE.top, width: TILE.w, height: TILE.h, borderRadius: 22,
              background: sel ? `rgba(59,130,246,${0.14 + 0.7 * on})` : "rgba(30,41,59,0.6)", border: `2px solid ${sel ? BLUE : "rgba(148,163,184,0.3)"}`,
              boxShadow: sel ? `0 0 ${20 + 40 * on}px ${BLUE}${on > 0.5 ? "aa" : "55"}` : "none", opacity: pop * (sel ? 1 : 1 - 0.55 * chosen),
              transform: `translateY(${(1 - pop) * 24}px) scale(${sel ? press : 1})`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 16}}>
              <svg width={58} height={58} viewBox="0 0 24 24" fill="none" stroke={on > 0.5 ? WHITE : sel ? BLUE : "#cbd5e1"} strokeWidth={1.9} strokeLinecap="round" strokeLinejoin="round">{ICONS[o.k]}</svg>
              <div style={{font: `800 26px ${SANS}`, color: WHITE, textAlign: "center", lineHeight: 1.15, padding: "0 12px"}}>{o.t}</div>
              {sel && on > 0 && <div style={{position: "absolute", top: -16, right: -16, transform: `scale(${on})`}}><Check size={44} /></div>}
            </div>
          );
        })}
      </div>
      {ripple > 0 && <div style={{position: "absolute", left: target.x - 110, top: target.y - 110, width: 220, height: 220, borderRadius: 110, border: `6px solid ${BLUE}`, opacity: 1 - ripple, transform: `scale(${0.3 + ripple})`}} />}
      {f >= ASK.cursor - 6 && (
        <svg width={48} height={56} viewBox="0 0 22 26" style={{position: "absolute", left: interpolate(cur, [0, 1], [1000, target.x - 6]), top: interpolate(cur, [0, 1], [1340, target.y - 4]),
          filter: "drop-shadow(0 4px 8px rgba(0,0,0,0.5))", transform: `scale(${press})`, opacity: io(f, ASK.cursor - 6, ASK.cursor + 2)}}>
          <path d="M2 2l18 10-8 2-4 8z" fill={WHITE} stroke={BG} strokeWidth={1.6} strokeLinejoin="round" />
        </svg>
      )}
    </AbsoluteFill>
  );
};

const PLAN = [ // short form of the logged generator plan (recovery_01.json, attempt 1)
  {t: "Lift the box off the plate", c: RED},
  {t: "Set it aside", c: AMBER},
  {t: "Look again", c: CYAN},
  {t: "Bowl onto the plate", c: GREEN},
];
const Plan: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const chars = Math.floor(io(f, 50, 135, 0, 260, Easing.linear));
  const card = spring({frame: f - 2, fps, config: {damping: 18, stiffness: 90}});
  return (
    <AbsoluteFill>
      <Heading title="An LLM agent writes a recovery" sub="Plan, then code." color={BLUE} />
      <div style={{position: "absolute", left: 110, top: 410, width: 860, borderRadius: 26, padding: "28px 34px", background: PANEL, border: `1.5px solid ${BLUE}88`,
        boxShadow: `0 40px 100px rgba(0,0,0,0.5), 0 0 70px ${BLUE}33`, transform: `translateY(${(1 - card) * 80}px)`, opacity: Math.min(1, card * 1.6)}}>
        <div style={{display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18}}>
          {PLAN.map((s, i) => {
            const p = io(f, 10 + i * 8, 26 + i * 8);
            return (
              <div key={i} style={{display: "flex", alignItems: "center", gap: 16, padding: "16px 18px", borderRadius: 18, background: `${s.c}14`, border: `1.5px solid ${s.c}66`,
                opacity: p, transform: `translateY(${(1 - p) * 20}px) scale(${0.94 + 0.06 * p})`}}>
                <div style={{width: 46, height: 46, borderRadius: 23, background: s.c, color: BG, display: "flex", alignItems: "center", justifyContent: "center", font: `900 24px ${SANS}`, flex: "none"}}>{i + 1}</div>
                <div style={{font: `800 27px ${SANS}`, color: WHITE, lineHeight: 1.15}}>{s.t}</div>
              </div>
            );
          })}
        </div>
      </div>
      <Fade at={40} dy={50} style={{position: "absolute", left: 110, top: 760}}>
        <CodeCard chars={chars} width={860} size={22} />
      </Fade>
    </AbsoluteFill>
  );
};

const Twin: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const W = 960, H = 720;
  const res = spring({frame: f - 150, fps, config: {damping: 15, stiffness: 100}});
  const burst = io(f, 156, 186);
  return (
    <AbsoluteFill>
      <BlurBg src="linkedin/twin.mp4" />
      <Heading title="Rehearsed in a digital twin" sub="The robot waits." color={CYAN} />
      <Frame w={W} h={H} accent={CYAN} top={430} label="DIGITAL TWIN">
        <OffthreadVideo src={staticFile("linkedin/twin.mp4")} muted style={{width: W, height: H}} />
        <div style={{position: "absolute", inset: 0, backgroundImage: "repeating-linear-gradient(0deg, rgba(34,211,238,0.07) 0 2px, transparent 2px 5px)"}} />
      </Frame>
      {/* result: custom card, not the log text */}
      <div style={{position: "absolute", left: 140, top: 1060, width: 800, transform: `translateY(${(1 - res) * 140}px)`, opacity: Math.min(1, res * 1.5)}}>
        <div style={{display: "flex", alignItems: "center", gap: 26, padding: "26px 32px", borderRadius: 26, background: "rgba(5,46,22,0.92)",
          boxShadow: `0 30px 90px rgba(0,0,0,0.6), 0 0 0 2px ${GREEN}, 0 0 ${50 + 70 * (1 - burst)}px ${GREEN}88`}}>
          <div style={{transform: `scale(${res})`, borderRadius: 40, boxShadow: `0 0 0 ${burst * 34}px rgba(34,197,94,${0.35 * (1 - burst)})`}}><Check size={80} /></div>
          <div>
            <div style={{font: `900 42px ${SANS}`, color: WHITE}}>It works</div>
            <div style={{display: "flex", gap: 12, marginTop: 10}}>
              {["Bowl on the plate", "Plate clear"].map((t, i) => (
                <div key={t} style={{opacity: io(f, 166 + i * 8, 178 + i * 8), padding: "6px 14px", borderRadius: 999, border: `1.5px solid ${GREEN}`, color: "#bbf7d0", font: `700 22px ${SANS}`}}>{t}</div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Run: React.FC = () => {
  const f = useCurrentFrame();
  const W = 1000, H = 750;
  const checks = [
    {t: "Box off the plate", at: 60},
    {t: "Bowl onto the plate", at: 140},
  ];
  return (
    <AbsoluteFill>
      <BlurBg src="linkedin/run.mp4" />
      <Heading title="Then the robot does it" color={GREEN} />
      <Frame w={W} h={H} accent={WHITE} top={400} label="ROBOT">
        <div style={{width: W, height: H, overflow: "hidden"}}>
          <OffthreadVideo src={staticFile("linkedin/run.mp4")} muted style={{width: W * 1.12, height: H * 1.12, marginLeft: -W * 0.06, marginTop: -H * 0.03}} />
        </div>
      </Frame>
      <div style={{position: "absolute", left: 0, right: 0, top: 1190, display: "flex", justifyContent: "center", gap: 18}}>
        {checks.map((c) => {
          const p = io(f, c.at, c.at + 14);
          return (
            <div key={c.t} style={{display: "flex", alignItems: "center", gap: 12, padding: "12px 22px 12px 12px", borderRadius: 999, background: `${GREEN}22`, border: `2px solid ${GREEN}`,
              opacity: p, transform: `scale(${0.8 + 0.2 * p})`, font: `800 28px ${SANS}`, color: WHITE}}>
              <Check size={38} />{c.t}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Tree: React.FC = () => {
  const f = useCurrentFrame();
  const W = 960, H = 900;
  const IW = 1500; // tree.png width (height 1560)
  const NODE = {x: 135, y: 609, w: 510, h: 231};
  const z = io(f, 30, 100, 0, 1, EIO);
  const s0 = W / IW, s1 = 1.15;
  const s = s0 + (s1 - s0) * z;
  const cx = NODE.x + NODE.w / 2, cy = NODE.y + NODE.h / 2;
  const tx0 = 0, ty0 = (H - 1560 * s0) / 2;
  const tx1 = W / 2 - cx * s1, ty1 = H / 2 - cy * s1 + 60;
  const tx = tx0 + (tx1 - tx0) * z, ty = ty0 + (ty1 - ty0) * z;
  const draw = io(f, 96, 130, 0, 1, EIO);
  const per = 2 * (NODE.w + NODE.h) * s1 + 60;
  const tag = io(f, 120, 136);
  return (
    <AbsoluteFill>
      <Heading title="Saved into the tree" sub="Tried first, next time." color={VIOLET} />
      <Frame w={W} h={H} accent={VIOLET} top={400} label="BEHAVIOR TREE">
        <div style={{position: "absolute", inset: 0, background: "#f1f5f9"}} />
        <Img src={staticFile("linkedin/tree.png")} style={{position: "absolute", left: tx, top: ty, width: IW * s}} />
        <AbsoluteFill style={{background: `radial-gradient(380px 260px at ${tx + cx * s}px ${ty + cy * s}px, transparent 60%, rgba(7,11,22,${0.45 * draw}) 100%)`}} />
        <svg width={W} height={H} style={{position: "absolute", left: 0, top: 0}}>
          <rect x={tx + (NODE.x - 14) * s} y={ty + (NODE.y - 14) * s} width={(NODE.w + 28) * s} height={(NODE.h + 28) * s} rx={18} fill="none" stroke={VIOLET} strokeWidth={6}
            strokeDasharray={per} strokeDashoffset={per * (1 - draw)} style={{filter: `drop-shadow(0 0 12px ${VIOLET})`}} />
        </svg>
        <div style={{position: "absolute", left: tx + (NODE.x - 14) * s, top: ty + (NODE.y - 14) * s - 66, opacity: tag, transform: `translateY(${(1 - tag) * 16}px)`}}>
          <Chip text="NEW RECOVERY" color={VIOLET} solid />
        </div>
      </Frame>
    </AbsoluteFill>
  );
};

const End: React.FC = () => {
  const lines = [
    {t: "Fails on something new.", c: AMBER},
    {t: "Writes its own fix.", c: BLUE},
    {t: "Tests it in a twin first.", c: CYAN},
    {t: "Keeps it for next time.", c: VIOLET},
  ];
  return (
    <AbsoluteFill style={{justifyContent: "center", padding: "0 80px"}}>
      {lines.map((l, i) => (
        <div key={i} style={{display: "flex", alignItems: "center", gap: 26, marginBottom: 26}}>
          <Fade at={4 + i * 12} dy={0}><div style={{width: 16, height: 70, borderRadius: 8, background: l.c, boxShadow: `0 0 24px ${l.c}`}} /></Fade>
          <Words text={l.t} at={4 + i * 12} size={66} />
        </div>
      ))}
    </AbsoluteFill>
  );
};

/* ---------- the composition ---------- */
const SCENES: [string, React.FC][] = [["task", Task], ["unseen", Unseen], ["ask", Ask], ["plan", Plan], ["twin", Twin], ["run", Run], ["tree", Tree], ["end", End]];
/** Voice-over: one line per scene, starting VO_LEAD frames into it (silent cut: voice={false}). */
const VO_LEAD = 8;
const VOICE = (voiceData as {lines: {id: string; file: string; seconds: number}[]}).lines;
export const LinkedInRecovery: React.FC<{voice?: boolean}> = ({voice = false}) => (
  <AbsoluteFill style={{background: BG, fontFamily: SANS}}>
    <Backdrop />
    {SCENES.map(([k, C]) => {
      const s = S(k);
      return <Sequence key={k} {...s}><Scene dur={s.durationInFrames}><C /></Scene></Sequence>;
    })}
    <Tracker />
    {voice && VOICE.filter((v) => LI[v.id]).map((v) => (
      <Sequence key={`vo-${v.id}`} from={LI[v.id][0] + VO_LEAD} layout="none"><Audio src={staticFile(v.file)} /></Sequence>
    ))}
  </AbsoluteFill>
);
