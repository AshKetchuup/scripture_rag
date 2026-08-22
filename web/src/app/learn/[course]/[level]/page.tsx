import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getCourseData, listCourseData } from "@/lib/courses";
import LessonPlayer from "@/components/learn/LessonPlayer";

interface Props {
  params: Promise<{ course: string; level: string }>;
}

export function generateStaticParams() {
  return listCourseData().flatMap((course) =>
    course.levels.map((level) => ({ course: course.id, level: level.id })),
  );
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { course: courseId, level: levelId } = await params;
  const level = getCourseData(courseId)?.levels.find((entry) => entry.id === levelId);
  return { title: level ? `${level.name} · Jñāna` : "Learn · Jñāna" };
}

export default async function LevelPage({ params }: Props) {
  const { course: courseId, level: levelId } = await params;
  const course = getCourseData(courseId);
  const level = course?.levels.find((entry) => entry.id === levelId);
  if (!course || !level) notFound();

  return <LessonPlayer course={course} levelId={level.id} />;
}
