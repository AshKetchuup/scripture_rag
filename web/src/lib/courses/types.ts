/**
 * The learning layer's data model.
 *
 * A course (one "path") is a singly linked list of LevelNodes; each level owns
 * a doubly linked list of SlideNodes. On disk the lists are serialized as
 * ordered JSON arrays and the pointers are materialized at load time, so the
 * same structures can later be served verbatim by the FastAPI backend.
 */

export type Tier = "beginner" | "advanced";

/** Info slides carry teaching content; quiz slides carry a one-tap check. */
export type SlideKind = "info" | "quiz";

export interface ReadingPayload {
  variant: "reading";
  heading: string;
  body: string;
}

export interface VersePayload {
  variant: "verse";
  ref: string;
  sanskrit: string;
  translation: string;
  note?: string;
}

export interface ReflectPayload {
  variant: "reflect";
  prompt: string;
  askJnana: string;
}

export interface QuizPayload {
  variant: "quiz";
  prompt: string;
  options: string[];
  answer: number;
  explain: string;
}

export type SlidePayload = ReadingPayload | VersePayload | ReflectPayload | QuizPayload;

/** Serialized form: arrays in JSON, pointers added at load time. */
export interface SlideData {
  id: string;
  kind: SlideKind;
  payload: SlidePayload;
}

export interface LevelData {
  id: string;
  name: string;
  book: string;
  tier: Tier;
  stage: string;
  reference: string;
  summary: string;
  slides: SlideData[];
}

export interface CourseData {
  id: string;
  title: string;
  subtitle: string;
  kicker: string;
  description: string;
  locked: boolean;
  lockedNote?: string;
  jnanaReady: boolean;
  levels: LevelData[];
}

/** Materialized doubly linked slide node. */
export interface SlideNode extends SlideData {
  prev: SlideNode | null;
  next: SlideNode | null;
  index: number;
}

/** Materialized singly linked level node. */
export interface LevelNode extends Omit<LevelData, "slides"> {
  slides: SlideNode[];
  head: SlideNode | null;
  next: LevelNode | null;
  index: number;
}

export interface Course extends Omit<CourseData, "levels"> {
  levels: LevelNode[];
  head: LevelNode | null;
}
