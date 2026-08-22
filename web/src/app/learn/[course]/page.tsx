import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getCourseData, listCourseData } from "@/lib/courses";
import LevelMap from "@/components/learn/LevelMap";

interface Props {
  params: Promise<{ course: string }>;
}

export function generateStaticParams() {
  return listCourseData()
    .filter((course) => !course.locked)
    .map((course) => ({ course: course.id }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { course: courseId } = await params;
  const course = getCourseData(courseId);
  return { title: course ? `${course.title} · Jñāna` : "Learn · Jñāna" };
}

export default async function CoursePage({ params }: Props) {
  const { course: courseId } = await params;
  const course = getCourseData(courseId);
  if (!course || course.locked) notFound();

  return <LevelMap course={course} />;
}
