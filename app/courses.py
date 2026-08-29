"""Course delivery endpoints for the learning layer.

Serves the same course JSON the frontend currently bundles at build time
(web/src/content/*.json), so the client can switch from a static import to a
fetch without any schema change. Files are read once and cached in memory,
mirroring the shared-content-plus-cache pattern used by large course platforms.

    GET /courses                              -> every course, levels included
    GET /courses/{course_id}                  -> one course
    GET /courses/{course_id}/levels/{level_id} -> one level of a course
"""

import json
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException

CONTENT_DIR = Path(__file__).resolve().parent.parent / "web" / "src" / "content"
COURSE_IDS = ("gita", "upanishads", "devotion")

router = APIRouter()


@lru_cache(maxsize=1)
def load_courses() -> dict[str, dict]:
    courses: dict[str, dict] = {}
    for course_id in COURSE_IDS:
        path = CONTENT_DIR / f"{course_id}.json"
        if path.exists():
            courses[course_id] = json.loads(path.read_text(encoding="utf-8"))
    return courses


@router.get("/courses")
def list_courses() -> list[dict]:
    return list(load_courses().values())


@router.get("/courses/{course_id}")
def get_course(course_id: str) -> dict:
    course = load_courses().get(course_id)
    if course is None:
        raise HTTPException(status_code=404, detail=f"Unknown course: {course_id}")
    return course


@router.get("/courses/{course_id}/levels/{level_id}")
def get_level(course_id: str, level_id: str) -> dict:
    course = get_course(course_id)
    for level in course["levels"]:
        if level["id"] == level_id:
            return level
    raise HTTPException(status_code=404, detail=f"Unknown level: {level_id}")
