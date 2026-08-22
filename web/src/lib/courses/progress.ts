"use client";

/**
 * Progress is a cursor into the course's linked lists, cached on this device.
 * The same object will sync through a backend once accounts exist.
 */

export interface QuizStats {
  right: number;
  wrong: number;
}

export interface CourseProgress {
  levelId: string | null;
  slideId: string | null;
  completedLevels: string[];
  quizStats: QuizStats;
}

const KEY = "jnana-learn-progress";

type ProgressMap = Record<string, CourseProgress>;

const EMPTY: CourseProgress = {
  levelId: null,
  slideId: null,
  completedLevels: [],
  quizStats: { right: 0, wrong: 0 },
};

function readAll(): ProgressMap {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(window.localStorage.getItem(KEY) ?? "{}") as ProgressMap;
  } catch {
    return {};
  }
}

function writeAll(map: ProgressMap): void {
  window.localStorage.setItem(KEY, JSON.stringify(map));
}

export function readProgress(courseId: string): CourseProgress {
  return readAll()[courseId] ?? { ...EMPTY, quizStats: { ...EMPTY.quizStats } };
}

export function saveCursor(courseId: string, levelId: string, slideId: string): void {
  const map = readAll();
  const current = map[courseId] ?? { ...EMPTY, quizStats: { ...EMPTY.quizStats } };
  map[courseId] = { ...current, levelId, slideId };
  writeAll(map);
}

export function recordQuiz(courseId: string, correct: boolean): void {
  const map = readAll();
  const current = map[courseId] ?? { ...EMPTY, quizStats: { ...EMPTY.quizStats } };
  const stats = { ...current.quizStats };
  if (correct) stats.right += 1;
  else stats.wrong += 1;
  map[courseId] = { ...current, quizStats: stats };
  writeAll(map);
}

export function completeLevel(courseId: string, levelId: string): void {
  const map = readAll();
  const current = map[courseId] ?? { ...EMPTY, quizStats: { ...EMPTY.quizStats } };
  if (!current.completedLevels.includes(levelId)) {
    current.completedLevels = [...current.completedLevels, levelId];
  }
  map[courseId] = { ...current, levelId, slideId: null };
  writeAll(map);
}

/** A level is reachable iff its predecessor is complete; heads are open. */
export function isLevelUnlocked(
  progress: CourseProgress,
  levelIndex: number,
  previousLevelId: string | null,
): boolean {
  if (levelIndex === 0 || previousLevelId === null) return true;
  return progress.completedLevels.includes(previousLevelId);
}
