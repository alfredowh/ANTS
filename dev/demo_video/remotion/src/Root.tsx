import {HackathonIntro} from "./scenes/HackathonIntro";
import {Film, filmFrames, FilmData} from "./film/Film";
import filmData from "../public/film/film.json";
import dfilmData from "../public/dfilm/film.json";
import dfilm3Data from "../public/dfilm3/film.json";
import dfilmbData from "../public/dfilmb/film.json";
import dfilmbmeData from "../public/dfilmbme/film.json";
import {Composition} from "remotion";
import {Clip, clipDuration, ClipProps} from "./Clip";
import repairShots from "./shots/repair.json";
import repairTimeline from "../public/repair/timeline.json";
import repairVoice from "../public/repair/voice.json";
import {TitleCard} from "./scenes/TitleCard";
import {Problem, PROBLEM_SECONDS} from "./scenes/Problem";
import {LinkedInRecovery, LI_FRAMES} from "./linkedin/Recovery";

// One <Composition> per clip. Edit src/shots/<clip>.json; Studio reloads on save.
const clips: ClipProps[] = [{name: "repair", shots: repairShots, timeline: repairTimeline, voice: repairVoice} as ClipProps];

export const Root = () => (
  <>
    {clips.map((c) => (
      <Composition
        key={c.name}
        id={c.name}
        component={Clip}
        defaultProps={c}
        fps={c.timeline.fps}
        width={c.timeline.width}
        height={c.timeline.height}
        durationInFrames={clipDuration(c)}
      />
    ))}
    <Composition id="logo" component={TitleCard} defaultProps={{line: ""}} fps={30} width={1920} height={1080} durationInFrames={150} />
    <Composition id="problem" component={Problem} fps={30} width={1920} height={1080} durationInFrames={PROBLEM_SECONDS * 30} />
    <Composition id="hackathon" component={HackathonIntro} fps={30} width={1920} height={1080} durationInFrames={180} />
    <Composition id="film-voice" component={Film} defaultProps={{film: filmData as unknown as FilmData, withMusic: false}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(filmData as unknown as FilmData)} />
    <Composition id="film" component={Film} defaultProps={{film: filmData as unknown as FilmData, withMusic: true}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(filmData as unknown as FilmData)} />
    {/* film with scene 16 as the author-prompt version; render only that scene's frame range */}
    <Composition id="film-newtask-v2" component={Film} defaultProps={{film: {...(filmData as unknown as FilmData), scenes: (filmData as unknown as FilmData).scenes.map((s) => (s.id === "v16-newtask" ? {...s, kind: "author", voice: "film/voice/v16-newtask-v2.wav"} : s))}, withMusic: true}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(filmData as unknown as FilmData)} />
    {/* deployment film (part two); render the silent version with --muted */}
    <Composition id="dfilm-voice" component={Film} defaultProps={{film: dfilmData as unknown as FilmData, withMusic: false}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilmData as unknown as FilmData)} />
    <Composition id="dfilm" component={Film} defaultProps={{film: dfilmData as unknown as FilmData, withMusic: true}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilmData as unknown as FilmData)} />
    <Composition id="dfilm3-voice" component={Film} defaultProps={{film: dfilm3Data as unknown as FilmData, withMusic: false}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilm3Data as unknown as FilmData)} />
    <Composition id="dfilm3" component={Film} defaultProps={{film: dfilm3Data as unknown as FilmData, withMusic: true}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilm3Data as unknown as FilmData)} />
    <Composition id="dfilmb-voice" component={Film} defaultProps={{film: dfilmbData as unknown as FilmData, withMusic: false}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilmbData as unknown as FilmData)} />
    <Composition id="dfilmb" component={Film} defaultProps={{film: dfilmbData as unknown as FilmData, withMusic: true}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilmbData as unknown as FilmData)} />
    <Composition id="dfilmbme" component={Film} defaultProps={{film: dfilmbmeData as unknown as FilmData, withMusic: true}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilmbmeData as unknown as FilmData)} />
    <Composition id="dfilmbme-voice" component={Film} defaultProps={{film: dfilmbmeData as unknown as FilmData, withMusic: false}} fps={30} width={1920} height={1080} durationInFrames={filmFrames(dfilmbmeData as unknown as FilmData)} />
    {/* LinkedIn 4:5 motion cut of the autonomous recovery (footage: dev/demo_video/deploy/linkedin_prep.py) */}
    <Composition id="linkedin-recovery" component={LinkedInRecovery} fps={30} width={1080} height={1350} durationInFrames={LI_FRAMES} />
    <Composition id="linkedin-recovery-voice" component={LinkedInRecovery} defaultProps={{voice: true}} fps={30} width={1080} height={1350} durationInFrames={LI_FRAMES} />
    <Composition id="close"component={TitleCard} defaultProps={{line: "Show once. Break smart."}} fps={30} width={1920} height={1080} durationInFrames={150} />
  </>
);
