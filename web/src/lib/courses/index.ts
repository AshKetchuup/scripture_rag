import gita from "@/content/gita.json";
import upanishads from "@/content/upanishads.json";
import devotion from "@/content/devotion.json";
import type { Course, CourseData, LevelNode, SlideNode } from "./types";

/**
 * The serialized courses (ordered arrays). Pointers are materialized on the
 * client with `materialize`, since linked nodes are circular and cannot cross
 * the server/client boundary.
 */
const COURSES: CourseData[] = [
  gita as CourseData,
  upanishads as CourseData,
  devotion as CourseData,
];

export function listCourseData(): CourseData[] {
  return COURSES;
}

export function getCourseData(id: string): CourseData | undefined {
  return COURSES.find((course) => course.id === id);
}

/** Materialize the linked-list pointer structure from the serialized arrays. */
export function materialize(data: CourseData): Course {
  const levels: LevelNode[] = data.levels.map((level, index) => {
    const slides: SlideNode[] = level.slides.map((slide, slideIndex) => ({
      ...slide,
      prev: null,
      next: null,
      index: slideIndex,
    }));
    slides.forEach((slide, slideIndex) => {
      slide.prev = slides[slideIndex - 1] ?? null;
      slide.next = slides[slideIndex + 1] ?? null;
    });
    return {
      ...level,
      slides,
      head: slides[0] ?? null,
      next: null,
      index,
    };
  });
  levels.forEach((level, index) => {
    level.next = levels[index + 1] ?? null;
  });
  return { ...data, levels, head: levels[0] ?? null };
}
