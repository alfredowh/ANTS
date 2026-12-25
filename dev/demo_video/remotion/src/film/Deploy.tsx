/* Scenes for the deployment film (part two): failure clips, recovery forms grid, gate table,
   code overlay. Same white look, type and colours as the development film (Motion.tsx). */
import React from "react";
import {AbsoluteFill, Audio, Easing, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {BLUE, FONT, GREEN, INK, Logo, MUTED, RED} from "../scenes/common";

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const AMBER = "#c27c0e";
const CYAN = "#0e8fb3";

/* ---------- title cards ---------- */
export const DeployCard: React.FC<{close?: boolean}> = ({close = false}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const pop = spring({frame, fps, config: {damping: 14, mass: 0.8}});
  const fade = (s: number) => interpolate(frame, [s * fps, (s + 0.6) * fps], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const out = interpolate(frame, [durationInFrames - 0.5 * fps, durationInFrames], [1, 0], clamp);
  return (
    <AbsoluteFill style={{background: "#fff", fontFamily: FONT, alignItems: "center", justifyContent: "center", opacity: out}}>
      <div style={{display: "flex", flexDirection: "column", alignItems: "center", gap: 34}}>
        <div style={{opacity: fade(0), transform: `scale(${0.6 + 0.4 * pop})`}}><Logo width={300} /></div>
        <div style={{opacity: fade(0.5), fontSize: 76, fontWeight: 700, color: INK, letterSpacing: "-0.01em"}}>Adversarial Agentic Task Synthesis</div>
        <div style={{opacity: fade(0.9), fontSize: 36, fontWeight: 500, color: MUTED}}>Making Agentic Physical AI Production-Ready</div>
        <div style={{marginTop: 30, opacity: fade(1.8), fontSize: 46, fontWeight: 600, color: BLUE}}>
          {close ? "Show once. Break smart. Recover safely." : "Part two · Deployment phase"}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------- problem: three failure clips appear one after another ---------- */
export const StillsScene: React.FC<{stills: [string, string][]; duration: number}> = ({stills, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const per = Math.min(2.6, (duration - 3) / stills.length);
  return (
    <AbsoluteFill style={{background: "#fff", fontFamily: FONT, alignItems: "center", justifyContent: "center", gap: 60}}>
      <div style={{font: `700 60px ${FONT}`, color: INK, opacity: interpolate(frame, [0, 15], [0, 1], clamp)}}>Production breaks what tests miss</div>
      <div style={{display: "flex", gap: 40}}>
        {stills.map(([src, label], i) => {
          const at = 0.8 + i * per;
          const p = spring({frame: frame - at * fps, fps, config: {damping: 16, mass: 0.7}});
          const tag = spring({frame: frame - (at + 1.0) * fps, fps, config: {damping: 200}});
          return (
            <div key={src} style={{width: 540, opacity: Math.min(1, p), transform: `translateY(${(1 - p) * 40}px) rotate(${(i - 1) * 1.2}deg)`}}>
              <Sequence from={Math.round(at * fps)} layout="none"><Audio src={staticFile("film/sfx/thud.wav")} volume={0.4} /></Sequence>
              <div style={{width: 540, height: 405, borderRadius: 18, overflow: "hidden", boxShadow: "0 30px 70px rgba(20,40,80,0.25)", background: "#000", position: "relative"}}>
                <Sequence from={Math.round(at * fps)} layout="none">
                  <OffthreadVideo src={staticFile(src)} muted style={{width: "100%", height: "100%", objectFit: "cover"}} />
                </Sequence>
                <div style={{position: "absolute", left: 18, top: 18, background: RED, color: "#fff", font: `700 30px ${FONT}`,
                  padding: "8px 18px", borderRadius: 10, opacity: tag, transform: `scale(${0.8 + 0.2 * tag})`}}>{label}</div>
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ---------- four forms of recovery: 2 x 2 grid plus the data source for VLAs ---------- */
export const GridScene: React.FC<{duration: number}> = ({duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cols = ["Edit the main policy", "Add a recovery policy"];
  const rows = [
    {label: "Code", cells: [["Rewrite the main program", "built", GREEN], ["Generator writes a recovery program", "built", GREEN]]},
    {label: "VLA", cells: [["Retrain the main checkpoint", "next", MUTED], ["Recovery checkpoint (SmolVLA)", "built", GREEN]]},
  ] as const;
  const cellAt = [1.2, 2.6, 5.0, 6.4];
  const dataIn = spring({frame: frame - 9.5 * fps, fps, config: {damping: 200}});
  const statIn = spring({frame: frame - 7.6 * fps, fps, config: {damping: 200}});
  return (
    <AbsoluteFill style={{background: "#fff", fontFamily: FONT, alignItems: "center", justifyContent: "center"}}>
      {cellAt.map((a, i) => <Sequence key={i} from={Math.round(a * fps)} layout="none"><Audio src={staticFile("film/sfx/tick.wav")} volume={0.45} /></Sequence>)}
      <div style={{font: `700 56px ${FONT}`, color: INK, marginBottom: 46, opacity: interpolate(t, [0, 0.5], [0, 1], clamp)}}>Four ways to recover</div>
      <div style={{display: "grid", gridTemplateColumns: "200px 560px 560px", gap: 26, alignItems: "center"}}>
        <div />
        {cols.map((c) => <div key={c} style={{font: `600 34px ${FONT}`, color: MUTED, textAlign: "center"}}>{c}</div>)}
        {rows.map((r, ri) => (
          <React.Fragment key={r.label}>
            <div style={{font: `700 50px ${FONT}`, color: ri ? CYAN : BLUE}}>{r.label}</div>
            {r.cells.map(([text, state, color], ci) => {
              const p = spring({frame: frame - cellAt[ri * 2 + ci] * fps, fps, config: {damping: 15, mass: 0.6}});
              return (
                <div key={text} style={{height: 170, borderRadius: 20, border: `4px solid ${state === "next" ? "#d5dde6" : ri ? CYAN : BLUE}`,
                  borderStyle: state === "next" ? "dashed" : "solid", background: state === "next" ? "#f6f8fb" : "#fff",
                  display: "flex", flexDirection: "column", justifyContent: "center", padding: "0 30px", gap: 12,
                  opacity: Math.min(1, p), transform: `scale(${0.85 + 0.15 * p})`, boxShadow: state === "next" ? "none" : "0 18px 40px rgba(20,40,80,0.10)"}}>
                  <div style={{font: `600 36px ${FONT}`, color: state === "next" ? MUTED : INK, lineHeight: 1.2}}>{text}</div>
                  <div style={{font: `700 24px ${FONT}`, color, letterSpacing: "0.08em", textTransform: "uppercase"}}>{state}</div>
                </div>
              );
            })}
          </React.Fragment>
        ))}
      </div>
      <div style={{display: "flex", gap: 30, marginTop: 44, minHeight: 80}}>
        <div style={{opacity: statIn, transform: `translateY(${(1 - statIn) * 20}px)`, background: "#eef7f1", color: INK, font: `600 32px ${FONT}`,
          padding: "16px 28px", borderRadius: 14}}>Recovery SmolVLA: <b style={{color: GREEN}}>18 of 20</b> held-out layouts done · asked a person 6 times</div>
      </div>
      <div style={{display: "flex", gap: 22, alignItems: "center", marginTop: 26, opacity: dataIn, transform: `translateY(${(1 - dataIn) * 20}px)`}}>
        <span style={{font: `600 32px ${FONT}`, color: MUTED}}>VLA recovery data from</span>
        {["User demonstrations", "Sim episodes after a failure"].map((x) => (
          <span key={x} style={{border: `3px solid ${CYAN}`, color: CYAN, font: `600 32px ${FONT}`, padding: "10px 26px", borderRadius: 999}}>{x}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ---------- gate: the logged catalog run with and without the saved recovery ---------- */
const GATE = [ // data/g1_studio/catalog/saved_clear_plate/catalog.md
  ["F01", "nominal", "3/3", "3/3"], ["F02", "bowl slips in the carry", "3/3", "3/3"],
  ["F03", "bowl shifted before the grasp", "3/3", "3/3"], ["F05", "bowl shoved after the survey", "2/3", "2/3"],
  ["F06", "plate pushed in the carry", "3/3", "3/3"], ["F08", "plate moved before the grasp", "1/3", "1/3"],
  ["F09", "slip, then plate pushed", "3/3", "3/3"], ["F10", "obstacle on the path", "1/1", "1/1"],
  ["F11", "bowl at the reach edge", "1/1", "1/1"], ["F26", "a box lies on the plate", "0/1", "1/1"],
];
export const GateScene: React.FC<{duration: number}> = ({duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const rowAt = (i: number) => 0.9 + i * 0.32;
  const verdict = spring({frame: frame - (rowAt(GATE.length) + 1.2) * fps, fps, config: {damping: 13, mass: 0.6}});
  const vAt = rowAt(GATE.length) + 1.2;
  const cell = (v: string, hi: boolean) => {
    const [a, b] = v.split("/").map(Number);
    const c = a === b ? GREEN : a === 0 ? RED : AMBER;
    return <div style={{font: `700 34px ${FONT}`, color: c, fontVariantNumeric: "tabular-nums", textAlign: "center",
      background: hi ? "#eef7f1" : "transparent", borderRadius: 10, padding: "4px 0"}}>{v}</div>;
  };
  return (
    <AbsoluteFill style={{background: "#fff", fontFamily: FONT, alignItems: "center", justifyContent: "center"}}>
      <Sequence from={Math.round(vAt * fps)} layout="none"><Audio src={staticFile("film/sfx/chime.wav")} volume={0.5} /></Sequence>
      <div style={{font: `700 54px ${FONT}`, color: INK, marginBottom: 12, opacity: interpolate(t, [0, 0.5], [0, 1], clamp)}}>Gate: nothing worse, one better</div>
      <div style={{font: `500 30px ${FONT}`, color: MUTED, marginBottom: 34}}>Failure catalog replayed with and without the saved recovery · logged, no model calls</div>
      <div style={{display: "grid", gridTemplateColumns: "110px 620px 230px 300px", rowGap: 6, columnGap: 20, alignItems: "center"}}>
        <div /><div />
        <div style={{font: `600 28px ${FONT}`, color: MUTED, textAlign: "center"}}>tree v2</div>
        <div style={{font: `600 28px ${FONT}`, color: BLUE, textAlign: "center"}}>v2 + clear_plate</div>
        {GATE.map(([id, label, a, b], i) => {
          const p = interpolate(t, [rowAt(i), rowAt(i) + 0.3], [0, 1], clamp);
          const hi = a !== b;
          return (
            <React.Fragment key={id}>
              <div style={{opacity: p, font: `700 30px ${FONT}`, color: INK}}>{id}</div>
              <div style={{opacity: p, font: `500 30px ${FONT}`, color: hi ? INK : MUTED}}>{label}</div>
              <div style={{opacity: p}}>{cell(a, false)}</div>
              <div style={{opacity: p}}>{cell(b, hi)}</div>
            </React.Fragment>
          );
        })}
      </div>
      <div style={{marginTop: 36, opacity: Math.min(1, verdict), transform: `scale(${0.8 + 0.2 * verdict})`, background: GREEN, color: "#fff",
        font: `700 40px ${FONT}`, padding: "14px 36px", borderRadius: 999}}>clear_plate admitted · reusable in any tree</div>
    </AbsoluteFill>
  );
};

/* ---------- code overlay on a screen scene: the generated recovery program ---------- */
export const CodeOverlay: React.FC<{code: string; title: string; at: number; dur: number}> = ({code, title, at, dur}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  if (t < at - 0.4 || t > at + dur + 0.4) return null;
  const o = Math.min(interpolate(t, [at - 0.3, at], [0, 1], clamp), interpolate(t, [at + dur - 0.3, at + dur], [1, 0], clamp));
  const lines = code.split("\n");
  const shown = Math.floor(interpolate(t, [at, at + dur * 0.6], [6, lines.length], clamp));
  const scroll = Math.max(0, shown - 24) * 30;
  const comment = (l: string) => l.trim().startsWith("#");
  return (
    <AbsoluteFill style={{opacity: o, background: "rgba(232,239,250,0.9)", alignItems: "center", justifyContent: "center", gap: 26}}>
      <div style={{width: 1300, height: 800, borderRadius: 20, background: "#0f1622", boxShadow: "0 40px 90px rgba(20,40,80,0.35)", overflow: "hidden", position: "relative"}}>
        <div style={{height: 54, background: "#172133", display: "flex", alignItems: "center", padding: "0 24px", gap: 12, font: `600 24px ${FONT}`, color: "#9fb0c6"}}>
          <span style={{width: 14, height: 14, borderRadius: 7, background: "#ef6b6b"}} /><span style={{width: 14, height: 14, borderRadius: 7, background: "#e0a84a"}} />
          <span style={{width: 14, height: 14, borderRadius: 7, background: "#3cc58a"}} /><span style={{marginLeft: 12}}>recovery_01.py</span>
        </div>
        <pre style={{margin: 0, padding: "18px 30px", font: `500 23px/30px 'JetBrains Mono', ui-monospace, monospace`, color: "#e3e9f2", transform: `translateY(${-scroll}px)`}}>
          {lines.slice(0, shown).map((l, i) => (
            <div key={i} style={{color: comment(l) ? "#5fd4a8" : "#e3e9f2", fontWeight: comment(l) ? 700 : 500}}>{l || " "}</div>
          ))}
        </pre>
      </div>
      <div style={{background: INK, color: "#fff", font: `600 34px ${FONT}`, padding: "12px 30px", borderRadius: 999}}>{title}</div>
    </AbsoluteFill>
  );
};

/* ---------- robot at work: speed-ramped run video, step list per station, speed badge ---------- */
export type JobStep = {t0: number; t1: number; label: string; station: string; speed: number};
export const RobotScene: React.FC<{src: string; steps: JobStep[]; duration: number}> = ({src, steps, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cur = steps.find((s) => t >= s.t0 && t < s.t1) ?? steps[steps.length - 1];
  const actions = steps.filter((s) => !s.label.startsWith("Look") && !s.label.startsWith("Check"));
  const stations = Array.from(new Set(actions.map((s) => s.station)));
  const inV = spring({frame, fps, config: {damping: 18, mass: 0.8}});
  const real = cur.speed === 1;
  const badgeKey = Math.round(cur.t0 * 10);
  const pop = spring({frame: frame - Math.round(cur.t0 * fps), fps, config: {damping: 12, mass: 0.5}});
  return (
    <AbsoluteFill style={{background: "linear-gradient(180deg,#f7f9fc 0%,#eef3fa 100%)", fontFamily: FONT}}>
      <div style={{position: "absolute", left: 70, top: 75, width: 1160, height: 870, borderRadius: 24, overflow: "hidden",
        boxShadow: "0 30px 80px rgba(20,40,80,0.22)", background: "#000", opacity: inV, transform: `translateY(${(1 - inV) * 30}px)`}}>
        <OffthreadVideo src={staticFile(src)} muted style={{width: "100%", height: "100%", objectFit: "cover"}} />
        <div key={badgeKey} style={{position: "absolute", right: 24, top: 24, padding: "10px 22px", borderRadius: 999,
          background: real ? GREEN : BLUE, color: "#fff", font: `800 34px ${FONT}`, transform: `scale(${0.85 + 0.15 * Math.min(1, pop)})`,
          boxShadow: "0 8px 24px rgba(0,0,0,0.25)"}}>
          {real ? "1× real time" : `${cur.speed}× ▸▸`}
        </div>
        <div style={{position: "absolute", left: 24, bottom: 24, padding: "12px 22px", borderRadius: 14,
          background: "rgba(255,255,255,0.92)", color: INK, font: `700 34px ${FONT}`}}>{cur.label}</div>
      </div>
      <div style={{position: "absolute", left: 1290, top: 95, width: 570, display: "flex", flexDirection: "column", gap: 34}}>
        {stations.map((st, si) => {
          const at = 0.4 + si * 0.3;
          const p = spring({frame: frame - at * fps, fps, config: {damping: 200}});
          const live = cur.station === st;
          return (
            <div key={st} style={{opacity: p * (live ? 1 : 0.55), transform: `translateX(${(1 - p) * 40}px)`}}>
              <div style={{font: `800 30px ${FONT}`, color: live ? BLUE : MUTED, marginBottom: 12}}>{st}</div>
              {actions.filter((s) => s.station === st).map((s) => {
                const done = t >= s.t1;
                const on = t >= s.t0 && t < s.t1;
                return (
                  <div key={s.t0} style={{display: "flex", alignItems: "center", gap: 14, padding: "9px 16px", marginBottom: 6, borderRadius: 12,
                    background: on ? (s.speed === 1 ? "#e3f6ea" : "#e6efff") : "transparent",
                    border: `2px solid ${on ? (s.speed === 1 ? GREEN : BLUE) : "transparent"}`}}>
                    <div style={{width: 26, height: 26, borderRadius: 13, flex: "none", display: "flex", alignItems: "center", justifyContent: "center",
                      background: done ? GREEN : on ? (s.speed === 1 ? GREEN : BLUE) : "#d5dce6", color: "#fff", font: `800 18px ${FONT}`}}>{done ? "✓" : ""}</div>
                    <div style={{font: `${on ? 700 : 500} 28px ${FONT}`, color: done || on ? INK : MUTED}}>{s.label}</div>
                    <div style={{marginLeft: "auto", font: `600 22px ${FONT}`, color: MUTED}}>{s.speed === 1 ? "1×" : `${s.speed}×`}</div>
                  </div>
                );
              })}
            </div>
          );
        })}
        <div style={{font: `500 24px ${FONT}`, color: MUTED, opacity: interpolate(t, [duration - 3, duration - 2.5], [0, 1], clamp)}}>
          Simulated G1 · logged run, steps from its event log
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------- opening: one line, then straight into the film ---------- */
export const MissionCard: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const pop = spring({frame, fps, config: {damping: 14, mass: 0.8}});
  const words = ["Making", "agentic", "physical AI", "production-ready"];
  const out = interpolate(frame, [durationInFrames - 0.4 * fps, durationInFrames], [1, 0], clamp);
  return (
    <AbsoluteFill style={{background: "#fff", fontFamily: FONT, alignItems: "center", justifyContent: "center", opacity: out}}>
      <div style={{display: "flex", flexDirection: "column", alignItems: "center", gap: 40}}>
        <div style={{opacity: Math.min(1, pop), transform: `scale(${0.7 + 0.3 * pop})`}}><Logo width={220} /></div>
        <div style={{display: "flex", gap: 24, font: `700 80px ${FONT}`, letterSpacing: "-0.015em"}}>
          {words.map((w, i) => {
            const k = spring({frame: frame - (0.35 + i * 0.22) * fps, fps, config: {damping: 16, mass: 0.6}});
            return <span key={w} style={{opacity: Math.min(1, k), transform: `translateY(${(1 - k) * 34}px)`,
              color: i === 3 ? BLUE : INK}}>{w}</span>;
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------- policy kinds: code or VLA, as the main policy or as a recovery policy ---------- */
const KINDS = [
  {col: 0, row: 0, title: "Code program", sub: "locate → grasp → place, every line readable"},
  {col: 1, row: 0, title: "VLA policy", sub: "camera + instruction → arm actions (SmolVLA)"},
  {col: 0, row: 1, title: "Recovery program", sub: "planned in the digital twin, then run"},
  {col: 1, row: 1, title: "Recovery VLA", sub: "a learned re-grasp after a failure"},
];
export const PolicyKindsScene: React.FC<{duration: number}> = ({duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const head = spring({frame, fps, config: {damping: 200}});
  const COLW = 600, ROWH = 250, CH = 160, X0 = 520, Y0 = 300;
  return (
    <AbsoluteFill style={{background: "#fff", fontFamily: FONT}}>
      <div style={{position: "absolute", top: 80, width: "100%", textAlign: "center", font: `700 58px ${FONT}`, color: INK, opacity: head}}>
        One node in the tree, two kinds of policy
      </div>
      {/* the node */}
      {(() => {
        const k = spring({frame: frame - 0.4 * fps, fps, config: {damping: 15}});
        return (
          <div style={{position: "absolute", left: 120, top: Y0 + ROWH - 70, width: 300, opacity: Math.min(1, k), transform: `scale(${0.8 + 0.2 * k})`}}>
            <div style={{border: `3px solid ${BLUE}`, borderRadius: 16, padding: "18px 22px", background: "#f2f7ff"}}>
              <div style={{font: `600 22px ${FONT}`, color: MUTED, letterSpacing: "0.06em"}}>BEHAVIOR TREE NODE</div>
              <div style={{font: `700 36px ${FONT}`, color: INK, marginTop: 6}}>run policy</div>
              <div style={{font: `500 24px ${FONT}`, color: MUTED, marginTop: 6}}>then the same check</div>
            </div>
          </div>
        );
      })()}
      {/* column and row heads */}
      {["Code", "VLA"].map((c, i) => (
        <div key={c} style={{position: "absolute", left: X0 + i * COLW, top: Y0 - 80, width: COLW - 40, textAlign: "center",
          font: `700 40px ${FONT}`, color: i ? GREEN : BLUE, opacity: interpolate(t, [0.8 + i * 0.3, 1.3 + i * 0.3], [0, 1], clamp)}}>{c}</div>
      ))}
      {["Main policy", "Recovery policy"].map((r, j) => (
        <div key={r} style={{position: "absolute", left: X0 - 40, top: Y0 + j * ROWH - 34, font: `600 24px ${FONT}`, color: MUTED,
          letterSpacing: "0.05em", opacity: interpolate(t, [1.2 + j * 1.6, 1.7 + j * 1.6], [0, 1], clamp)}}>{r.toUpperCase()}</div>
      ))}
      {KINDS.map((k, i) => {
        const at = 1.4 + k.row * 1.6 + k.col * 0.5;
        const p = spring({frame: frame - at * fps, fps, config: {damping: 16, mass: 0.7}});
        const color = k.col ? GREEN : BLUE;
        return (
          <div key={i} style={{position: "absolute", left: X0 + k.col * COLW, top: Y0 + k.row * ROWH, width: COLW - 40, height: CH,
            opacity: Math.min(1, p), transform: `translateY(${(1 - p) * 30}px)`, borderRadius: 18, background: "#fff",
            border: `2px solid ${k.row ? AMBER : color}`, boxShadow: "0 18px 40px rgba(20,40,80,0.12)", padding: "22px 26px"}}>
            <div style={{font: `700 36px ${FONT}`, color: INK}}>{k.title}</div>
            <div style={{font: `500 26px ${FONT}`, color: MUTED, marginTop: 8}}>{k.sub}</div>
          </div>
        );
      })}
      {/* connectors from the node to the four cells */}
      <svg style={{position: "absolute", inset: 0}} width={1920} height={1080}>
        {KINDS.map((k, i) => {
          const at = 1.4 + k.row * 1.6 + k.col * 0.5;
          const o = interpolate(t, [at, at + 0.4], [0, 1], clamp);
          const x1 = 420, y1 = Y0 + ROWH - 10, x2 = X0 + k.col * COLW, y2 = Y0 + k.row * ROWH + CH / 2;
          if (k.col) return null;
          return <path key={i} d={`M${x1},${y1} C${x1 + 50},${y1} ${x2 - 50},${y2} ${x2},${y2}`} stroke={MUTED} strokeWidth={3} fill="none" opacity={o * 0.6} strokeDasharray="8 8" />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

/* ---------- box on the plate: look, twin, rehearse, write, rehearse again, run ----------
   Media and numbers from data/g1_studio/runs/20261124-221939_bowl_cell_twin_v2_F26_s1000
   (bt_log.json: twin_rehearsal, generated_code, run_end truth_final). */
const RSTEPS = [
  {at: 0, label: "Look", kind: "robot", src: "dfilm/rehearse/look.png",
    head: "The head camera sees a box on the plate", tag: "", ok: null},
  {at: 3.5, label: "Rebuild the twin", kind: "twin", src: "dfilm/rehearse/rehearsal_main.mp4",
    head: "A digital twin is built from that image alone", tag: "main program in the twin: the bowl lands on the box", ok: false},
  {at: 13, label: "Write a recovery", kind: "plan", src: "",
    head: "The generator writes a recovery program", tag: "", ok: null},
  {at: 17, label: "Rehearse it", kind: "twin", src: "dfilm/rehearse/rehearsal_recovery.mp4",
    head: "Rehearsed in the twin first; the robot waits", tag: "box moved aside, bowl 0.4 cm from the plate centre", ok: true},
  {at: 23.6, label: "Run on the robot", kind: "robot", src: "dfilm/rehearse/robot.mp4",
    head: "Only then does the robot move", tag: "same program on the robot: bowl on the plate", ok: true},
];
const PLAN = [
  "1. Look, then pick the red box off the plate by its top face.",
  "2. Lift it and carry it to free table space, 28 cm from the plate.",
  "3. Lower it, release, retreat, look again.",
  "4. Move the bowl onto the plate centre with the reference grip.",
  "5. Open the hand, retreat, and check the final state.",
];
export const RehearseScene: React.FC<{duration: number}> = ({duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cur = RSTEPS.reduce((k, s, i) => (t >= s.at ? i : k), 0);
  const step = RSTEPS[cur];
  const next = RSTEPS[cur + 1]?.at ?? duration;
  const local = t - step.at;
  const inA = spring({frame: frame - step.at * fps, fps, config: {damping: 18, mass: 0.7}});
  const frameCol = step.kind === "twin" ? CYAN : step.kind === "robot" ? AMBER : BLUE;
  const MW = 1000, MH = 750;
  return (
    <AbsoluteFill style={{background: "#fff", fontFamily: FONT}}>
      <div style={{position: "absolute", top: 54, width: "100%", textAlign: "center", font: `700 54px ${FONT}`, color: INK}}>
        Box on the plate: rehearse before the robot moves
      </div>
      {/* stepper */}
      <div style={{position: "absolute", top: 150, left: 160, right: 160, display: "flex", justifyContent: "space-between"}}>
        {RSTEPS.map((s, i) => {
          const done = i < cur, on = i === cur;
          const col = on ? (s.kind === "twin" ? CYAN : s.kind === "robot" ? AMBER : BLUE) : done ? GREEN : "#c4cad3";
          return (
            <div key={s.label} style={{display: "flex", alignItems: "center", gap: 12, opacity: i <= cur ? 1 : 0.55}}>
              <div style={{width: 40, height: 40, borderRadius: 20, background: on || done ? col : "#fff", border: `3px solid ${col}`,
                color: "#fff", font: `700 22px ${FONT}`, display: "flex", alignItems: "center", justifyContent: "center"}}>{done ? "✓" : i + 1}</div>
              <div style={{font: `${on ? 700 : 500} 26px ${FONT}`, color: on ? INK : MUTED}}>{s.label}</div>
            </div>
          );
        })}
      </div>
      {/* media */}
      <div style={{position: "absolute", left: 120, top: 228, width: MW, height: MH, borderRadius: 20, overflow: "hidden",
        border: `5px solid ${frameCol}`, boxShadow: "0 30px 70px rgba(20,40,80,0.22)", background: step.kind === "plan" ? "#0f172a" : "#000",
        opacity: Math.min(1, 0.4 + inA), transform: `scale(${0.97 + 0.03 * inA})`}}>
        {step.kind === "plan" ? (
          <div style={{padding: "60px 56px", color: "#e2e8f0", font: `500 31px ui-monospace, Menlo, monospace`, lineHeight: 1.7}}>
            <div style={{color: "#7dd3fc", marginBottom: 18}}># recovery plan (written after the escalation)</div>
            {PLAN.map((l, i) => (
              <div key={i} style={{opacity: interpolate(local, [0.2 + i * 0.55, 0.6 + i * 0.55], [0, 1], clamp)}}>{l}</div>
            ))}
          </div>
        ) : step.src.endsWith(".png") ? (
          <Img src={staticFile(step.src)} style={{width: "100%", height: "100%", objectFit: "cover",
            transform: `scale(${1 + 0.06 * Math.min(1, local / 4)})`}} />
        ) : (
          <Sequence from={Math.round(step.at * fps)} layout="none">
            <OffthreadVideo src={staticFile(step.src)} muted style={{width: "100%", height: "100%", objectFit: "cover"}} />
          </Sequence>
        )}
        {step.kind !== "plan" && (
          <div style={{position: "absolute", left: 18, top: 16, background: frameCol, color: "#fff", font: `700 24px ${FONT}`,
            padding: "6px 16px", borderRadius: 8, letterSpacing: "0.04em"}}>
            {step.kind === "twin" ? "DIGITAL TWIN · rehearsal" : cur === 0 ? "ROBOT · head camera" : "ROBOT · simulated"}
          </div>
        )}
      </div>
      {/* explanation */}
      <div style={{position: "absolute", left: 1200, top: 300, width: 620}}>
        <div style={{font: `700 46px ${FONT}`, color: INK, lineHeight: 1.2, opacity: inA, transform: `translateY(${(1 - inA) * 20}px)`}}>{step.head}</div>
        {step.tag && (
          <div style={{marginTop: 34, display: "inline-block", font: `600 30px ${FONT}`, lineHeight: 1.35,
            color: step.ok ? GREEN : RED, border: `3px solid ${step.ok ? GREEN : RED}`, borderRadius: 14, padding: "12px 20px",
            background: step.ok ? "#effaf3" : "#fdeeee",
            opacity: interpolate(local, [Math.min(2.2, (next - step.at) * 0.55), Math.min(2.6, (next - step.at) * 0.55 + 0.4)], [0, 1], clamp)}}>
            {step.ok ? "✓ " : "✗ "}{step.tag}
          </div>
        )}
        {cur === 1 && (
          <div style={{marginTop: 28, font: `500 30px ${FONT}`, color: MUTED, opacity: interpolate(local, [3, 3.4], [0, 1], clamp)}}>
            Nothing ran on the robot. The tree escalates.
          </div>
        )}
        {cur === 2 && (
          <div style={{marginTop: 28, font: `500 28px ${FONT}`, color: MUTED}}>frozen model, one call · logged $0.04</div>
        )}
      </div>
      <div style={{position: "absolute", bottom: 40, width: "100%", textAlign: "center", font: `500 26px ${FONT}`, color: MUTED}}>
        Simulated G1 · one logged run, seed 1000
      </div>
    </AbsoluteFill>
  );
};

/* ---------- two workstations: the robot (speed-ramped) beside its live behavior tree ----------
   tree: the G1 studio replay of the same run, recorded at the same ramp (record_job_tree.py);
   offset aligns it, cam follows the highlighted block (film.py tree_camera). */
export type TreeCam = {src: string; offset: number; cam: [number, number, number][]; page: [number, number]};
export const JobTreeScene: React.FC<{src: string; steps: JobStep[]; tree: TreeCam; duration: number}> = ({src, steps, tree, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cur = steps.find((s) => t >= s.t0 && t < s.t1) ?? steps[steps.length - 1];
  const real = cur.speed === 1;
  const pop = spring({frame: frame - Math.round(cur.t0 * fps), fps, config: {damping: 12, mass: 0.5}});
  const inV = spring({frame, fps, config: {damping: 18, mass: 0.8}});
  const inT = spring({frame: frame - 0.3 * fps, fps, config: {damping: 18, mass: 0.8}});
  const cams = tree.cam;
  const nx = cams.findIndex((c) => c[0] > t);
  const k = nx < 0 ? cams.length - 1 : Math.max(0, nx - 1); // past the last point: hold it
  const a = cams[Math.min(k, cams.length - 1)], b = cams[Math.min(k + 1, cams.length - 1)];
  const u = b[0] > a[0] ? Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))) : 0;
  const ease = u * u * (3 - 2 * u);
  const cx = t < cams[0][0] ? cams[0][1] : a[1] + (b[1] - a[1]) * ease;
  const cy = t < cams[0][0] ? cams[0][2] : a[2] + (b[2] - a[2]) * ease;
  const PW = 700, PH = 830, Z = 2.4;
  const stationShort = cur.station.split(" · ")[0];
  return (
    <AbsoluteFill style={{background: "linear-gradient(180deg,#f7f9fc 0%,#eef3fa 100%)", fontFamily: FONT}}>
      <div style={{position: "absolute", left: 60, top: 125, width: 1100, height: 830, borderRadius: 24, overflow: "hidden",
        boxShadow: "0 30px 80px rgba(20,40,80,0.22)", background: "#000", opacity: inV, transform: `translateY(${(1 - inV) * 30}px)`}}>
        <OffthreadVideo src={staticFile(src)} muted style={{width: "100%", height: "100%", objectFit: "cover"}} />
        <div style={{position: "absolute", left: 24, top: 24, padding: "8px 18px", borderRadius: 10, background: "rgba(255,255,255,0.92)",
          color: BLUE, font: `800 30px ${FONT}`}}>{cur.station}</div>
        <div key={Math.round(cur.t0 * 10)} style={{position: "absolute", right: 24, top: 24, padding: "10px 22px", borderRadius: 999,
          background: real ? GREEN : BLUE, color: "#fff", font: `800 32px ${FONT}`, transform: `scale(${0.85 + 0.15 * Math.min(1, pop)})`,
          boxShadow: "0 8px 24px rgba(0,0,0,0.25)"}}>{real ? "1× real time" : `${cur.speed}× ▸▸`}</div>
        <div style={{position: "absolute", left: 24, bottom: 24, padding: "12px 22px", borderRadius: 14,
          background: "rgba(255,255,255,0.92)", color: INK, font: `700 32px ${FONT}`}}>{cur.label}</div>
      </div>
      <div style={{position: "absolute", left: 1190, top: 125, width: PW, height: PH, borderRadius: 24, overflow: "hidden",
        background: "#fff", boxShadow: "0 30px 80px rgba(20,40,80,0.18)", border: `3px solid ${BLUE}`,
        opacity: inT, transform: `translateY(${(1 - inT) * 30}px)`}}>
        <div style={{position: "absolute", left: PW / 2 - cx * Z, top: PH / 2 + 30 - cy * Z, width: tree.page[0] * Z, height: tree.page[1] * Z}}>
          <OffthreadVideo src={staticFile(tree.src)} muted startFrom={Math.max(0, Math.round(tree.offset * fps))}
            style={{width: "100%", height: "100%"}} />
        </div>
        <div style={{position: "absolute", left: 8, top: PH / 2 + 30 - 18, width: 0, height: 0, borderTop: "18px solid transparent",
          borderBottom: "18px solid transparent", borderLeft: `24px solid ${BLUE}`, filter: "drop-shadow(0 2px 4px rgba(0,0,0,0.25))"}} />
        <div style={{position: "absolute", left: 0, right: 0, top: 0, padding: "14px 22px", background: "rgba(255,255,255,0.95)",
          borderBottom: "1px solid #dfe3e8", display: "flex", justifyContent: "space-between", alignItems: "center"}}>
          <span style={{font: `800 28px ${FONT}`, color: INK}}>Behavior tree · live</span>
          <span style={{font: `600 24px ${FONT}`, color: MUTED}}>{stationShort}</span>
        </div>
      </div>
      <div style={{position: "absolute", left: 60, right: 60, bottom: 40, display: "flex", justifyContent: "space-between",
        font: `500 24px ${FONT}`, color: MUTED, opacity: interpolate(t, [1, 1.6], [0, 1], clamp)}}>
        <span>Simulated G1 · one logged run, seed 1000 · steps from its event log</span>
        <span>highlighted node = the step running now</span>
      </div>
    </AbsoluteFill>
  );
};

/* ---------- robot + live tree + process flow (three panels) ----------
   Flow blocks light up from the same run's event log (steps.json node names), nothing else. */
const FLOW_BLOCKS = [
  {id: "skill", t: "Skill from development"}, {id: "tree", t: "Job tree"}, {id: "run", t: "Run on the robot"},
  {id: "check", t: "Checks"}, {id: "recover", t: "Recovery in the tree"}, {id: "done", t: "Job done"},
];
const stageOf = (node: string): string => {
  if (!node) return "run";
  if (/saved|recover|rehearse|twin/.test(node)) return "recover";
  if (/^(look|task_look|scene_nominal|on_top_of|in_container|is_|survey)/.test(node)) return "check";
  return "run";
};
/** jobDone false: the clip is cut before the job ends, so "Job done" never lights. */
export const JobFlowScene: React.FC<{src: string; steps: JobStep[]; tree: TreeCam; duration: number; title?: string; jobDone?: boolean}> = ({src, steps, tree, duration, title, jobDone = true}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const cur = steps.find((s) => t >= s.t0 && t < s.t1) ?? steps[steps.length - 1];
  const ended = jobDone && t >= steps[steps.length - 1].t1 - 0.05;
  const stage = ended ? "done" : stageOf((cur as JobStep & {node?: string}).node ?? "");
  const seen = new Set(steps.filter((s) => s.t0 <= t).map((s) => stageOf((s as JobStep & {node?: string}).node ?? "")));
  const usedRecovery = steps.some((s) => stageOf((s as JobStep & {node?: string}).node ?? "") === "recover");
  const real = cur.speed === 1;
  const inV = spring({frame, fps, config: {damping: 18, mass: 0.8}});
  const cams = tree.cam;
  const nx = cams.findIndex((c) => c[0] > t);
  const k = nx < 0 ? cams.length - 1 : Math.max(0, nx - 1); // past the last point: hold it
  const a = cams[Math.min(k, cams.length - 1)], b = cams[Math.min(k + 1, cams.length - 1)];
  const u = b[0] > a[0] ? Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))) : 0;
  const e = u * u * (3 - 2 * u);
  const cx = t < cams[0][0] ? cams[0][1] : a[1] + (b[1] - a[1]) * e;
  const cy = t < cams[0][0] ? cams[0][2] : a[2] + (b[2] - a[2]) * e;
  const TW = 760, TH = 470, Z = 2.2;
  return (
    <AbsoluteFill style={{background: "linear-gradient(180deg,#f7f9fc 0%,#eef3fa 100%)", fontFamily: FONT, opacity: inV}}>
      {title && <div style={{position: "absolute", top: 34, left: 60, font: `700 40px ${FONT}`, color: INK}}>{title}</div>}
      <div style={{position: "absolute", left: 60, top: 110, width: 1040, height: 830, borderRadius: 22, overflow: "hidden",
        boxShadow: "0 30px 80px rgba(20,40,80,0.22)", background: "#000"}}>
        <OffthreadVideo src={staticFile(src)} muted style={{width: "100%", height: "100%", objectFit: "cover"}} />
        <div style={{position: "absolute", left: 22, top: 22, padding: "8px 18px", borderRadius: 10, background: "rgba(255,255,255,0.93)",
          color: BLUE, font: `800 28px ${FONT}`}}>{cur.station}</div>
        <div style={{position: "absolute", right: 22, top: 22, padding: "9px 20px", borderRadius: 999, background: real ? GREEN : BLUE,
          color: "#fff", font: `800 30px ${FONT}`}}>{real ? "1× real time" : `${cur.speed}× ▸▸`}</div>
        <div style={{position: "absolute", left: 22, bottom: 22, padding: "10px 20px", borderRadius: 12, background: "rgba(255,255,255,0.93)",
          color: INK, font: `700 30px ${FONT}`}}>{cur.label}</div>
      </div>
      {/* behavior tree */}
      <div style={{position: "absolute", left: 1120, top: 110, width: TW, height: TH, borderRadius: 20, overflow: "hidden", background: "#fff",
        border: `3px solid ${BLUE}`, boxShadow: "0 24px 60px rgba(20,40,80,0.15)"}}>
        <div style={{position: "absolute", left: TW / 2 - cx * Z, top: TH / 2 + 24 - cy * Z, width: tree.page[0] * Z, height: tree.page[1] * Z}}>
          <OffthreadVideo src={staticFile(tree.src)} muted startFrom={Math.max(0, Math.round(tree.offset * fps))} style={{width: "100%", height: "100%"}} />
        </div>
        <div style={{position: "absolute", left: 6, top: TH / 2 + 24 - 16, width: 0, height: 0, borderTop: "16px solid transparent",
          borderBottom: "16px solid transparent", borderLeft: `22px solid ${BLUE}`}} />
        <div style={{position: "absolute", left: 0, right: 0, top: 0, padding: "10px 18px", background: "rgba(255,255,255,0.95)",
          borderBottom: "1px solid #dfe3e8", font: `800 24px ${FONT}`, color: INK}}>Behavior tree · live</div>
      </div>
      {/* process flow */}
      <div style={{position: "absolute", left: 1120, top: 600, width: TW, height: 340, borderRadius: 20, background: "#fff",
        border: "1px solid #dfe3e8", boxShadow: "0 24px 60px rgba(20,40,80,0.12)", padding: "14px 18px"}}>
        <div style={{font: `800 24px ${FONT}`, color: INK, marginBottom: 12}}>Process flow · deployment</div>
        <div style={{display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12}}>
          {FLOW_BLOCKS.map((blk) => {
            const isPlan = blk.id === "skill" || blk.id === "tree";
            const on = !isPlan && stage === blk.id;
            const done = isPlan || (blk.id === "done" ? ended : blk.id === "run" ? !on : seen.has(blk.id) && !on);
            const idle = blk.id === "recover" && !usedRecovery;
            const col = on ? (blk.id === "recover" ? AMBER : BLUE) : done ? GREEN : "#c9cfd8";
            return (
              <div key={blk.id} style={{border: `3px solid ${col}`, borderRadius: 12, padding: "12px 12px", minHeight: 104,
                background: on ? (blk.id === "recover" ? "#fdf1e1" : "#e7f0fe") : done ? "#e3f4ea" : "#fff", opacity: idle ? 0.45 : 1,
                boxShadow: on ? `0 0 0 5px ${blk.id === "recover" ? "rgba(194,124,14,0.18)" : "rgba(24,119,242,0.16)"}` : "none"}}>
                <div style={{font: `600 18px ${FONT}`, color: on ? col : done ? GREEN : MUTED}}>{on ? "running" : done ? "done" : "waiting"}</div>
                <div style={{font: `700 24px ${FONT}`, color: INK, marginTop: 4, lineHeight: 1.15}}>{blk.t}</div>
              </div>
            );
          })}
        </div>
      </div>
      <div style={{position: "absolute", left: 60, bottom: 30, font: `500 22px ${FONT}`, color: MUTED,
        opacity: interpolate(t, [1, 1.6], [0, 1], clamp)}}>
        Simulated G1 · one logged run, seed 1000 · tree, flow and labels from its event log
      </div>
    </AbsoluteFill>
  );
};
