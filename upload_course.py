"""Upload back-health qigong course to the production server."""

import os
import sys
import requests
import urllib3

# Host, admin key and asset paths differ per machine and must not live in the
# repository — they come from the environment.
BASE_URL = os.environ.get("QIGONG_BASE_URL", "").rstrip("/")
ADMIN_KEY = os.environ.get("QIGONG_ADMIN_KEY", "")
ASSETS_DIR = os.environ.get("QIGONG_ASSETS_DIR", "")
VERIFY_SSL = os.environ.get("QIGONG_VERIFY_SSL", "1") != "0"

_missing = [
    name
    for name, value in (
        ("QIGONG_BASE_URL", BASE_URL),
        ("QIGONG_ADMIN_KEY", ADMIN_KEY),
        ("QIGONG_ASSETS_DIR", ASSETS_DIR),
    )
    if not value
]
if _missing:
    sys.exit(
        "Missing environment variables: "
        + ", ".join(_missing)
        + "\n\n"
        "  QIGONG_BASE_URL    API address, e.g. https://api.example.com\n"
        "  QIGONG_ADMIN_KEY   ADMIN_API_KEY value from the server\n"
        "  QIGONG_ASSETS_DIR  directory holding videos/, posters/, lessons/\n"
        "  QIGONG_VERIFY_SSL  set to 0 to skip certificate verification"
    )

if not VERIFY_SSL:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HEADERS = {
    "X-Admin-Key": ADMIN_KEY,
    "Content-Type": "application/json",
}

COURSE = {
    "title": "Цигун для спины",
    "description": (
        "12 мягких упражнений цигун для здоровья спины, шеи и позвоночника. "
        "Курс снимает накопившееся напряжение, улучшает подвижность и восстанавливает "
        "внутреннее равновесие. Подходит для начинающих и тех, кто хочет заботиться "
        "о себе без интенсивных нагрузок."
    ),
    "for_whom": (
        "Для тех, кто проводит много времени за компьютером, испытывает напряжение "
        "в шее, спине или плечах, а также для всех, кто хочет вернуть лёгкость "
        "движений и спокойное состояние."
    ),
    "how_to_practice": (
        "Выполняйте курс ежедневно или через день. Каждое занятие занимает 15–20 минут. "
        "Наденьте удобную одежду, выберите тихое место. Движения должны быть мягкими — "
        "без боли и напряжения. Слушайте своё тело."
    ),
    "is_free": True,
    "order_index": 0,
}

EXERCISES = [
    {"title": "Диафрагмальное дыхание",       "repetitions": "4–5 минут"},
    {"title": "Ладони и внутреннее пространство", "repetitions": "6 повторений"},
    {"title": "Черепаха",                       "repetitions": "6 раз в каждую сторону"},
    {"title": "Взгляд и шея",                   "repetitions": "6 повторений"},
    {"title": "Наклоны головы",                 "repetitions": "6 повторений"},
    {"title": "Восьмёрка",                      "repetitions": "6 циклов"},
    {"title": "Раскрытие грудной клетки",       "repetitions": "6 повторений"},
    {"title": "Скручивание позвоночника",        "repetitions": "6 повторений"},
    {"title": "Раскрытие груди с дыханием",     "repetitions": "6 повторений"},
    {"title": "Вытяжение спины",                "repetitions": "6 повторений"},
    {"title": "Прохлопывание тела",             "repetitions": "1–2 минуты"},
    {"title": "Умывание энергией",              "repetitions": "30–60 секунд"},
]


def log(msg):
    print(msg, flush=True)


def load_description(n):
    path = os.path.join(ASSETS_DIR, "lessons", "ru", f"lesson_{n:02d}.md")
    with open(path, encoding="utf-8") as f:
        return f.read()


def presign(resource_type, resource_id, content_type):
    resp = requests.post(
        f"{BASE_URL}/api/v1/admin/upload/presign",
        headers=HEADERS,
        json={"resource_type": resource_type, "resource_id": resource_id, "content_type": content_type},
        verify=VERIFY_SSL,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def upload_to_s3(presign_data, file_path, content_type):
    size_mb = os.path.getsize(file_path) / 1024 / 1024
    log(f"    Uploading {os.path.basename(file_path)} ({size_mb:.1f} MB)...")
    with open(file_path, "rb") as f:
        resp = requests.put(
            presign_data["upload_url"],
            data=f,
            headers={"Content-Type": content_type},
            verify=VERIFY_SSL,
            timeout=300,
        )
    resp.raise_for_status()
    return presign_data["object_key"]


def delete_test_courses():
    courses = requests.get(f"{BASE_URL}/api/v1/courses", verify=VERIFY_SSL, timeout=60).json()
    for c in courses:
        if c["title"] == "test":
            log(f"Deleting test course {c['id']}...")
            requests.delete(
                f"{BASE_URL}/api/v1/admin/courses/{c['id']}",
                headers={"X-Admin-Key": ADMIN_KEY},
                verify=VERIFY_SSL,
                timeout=60,
            ).raise_for_status()


def create_course():
    resp = requests.post(
        f"{BASE_URL}/api/v1/admin/courses",
        headers=HEADERS,
        json=COURSE,
        verify=VERIFY_SSL,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()


def upload_course_preview(course_id):
    poster_path = os.path.join(ASSETS_DIR, "posters", "lesson_01.jpg")
    log("  Uploading course preview image...")
    presign_data = presign("course_image", course_id, "image/jpeg")
    key = upload_to_s3(presign_data, poster_path, "image/jpeg")
    requests.patch(
        f"{BASE_URL}/api/v1/admin/courses/{course_id}",
        headers=HEADERS,
        json={"preview_image_key": key},
        verify=VERIFY_SSL,
        timeout=60,
    ).raise_for_status()
    log(f"  Preview image set: {key}")


def create_exercise(course_id, data):
    resp = requests.post(
        f"{BASE_URL}/api/v1/admin/courses/{course_id}/exercises",
        headers=HEADERS,
        json={
            "title": data["title"],
            "description": data["description"],
            "repetitions": data["repetitions"],
            "order_index": data["order_index"],
        },
        verify=VERIFY_SSL,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def upload_exercise_video(exercise_id, lesson_num):
    video_path = os.path.join(ASSETS_DIR, "videos", f"lesson_{lesson_num:02d}.mp4")
    presign_data = presign("exercise_video", exercise_id, "video/mp4")
    key = upload_to_s3(presign_data, video_path, "video/mp4")
    requests.patch(
        f"{BASE_URL}/api/v1/admin/exercises/{exercise_id}",
        headers=HEADERS,
        json={"video_object_key": key},
        verify=VERIFY_SSL,
        timeout=60,
    ).raise_for_status()
    log(f"    Video key set: {key}")


def main():
    log("=== Qigong course upload ===\n")

    delete_test_courses()

    log("Creating course...")
    course = create_course()
    course_id = course["id"]
    log(f"Course created: {course_id}\n")

    upload_course_preview(course_id)

    for i, ex in enumerate(EXERCISES):
        n = i + 1
        log(f"\n[{n}/12] {ex['title']}")
        ex["description"] = load_description(n)
        ex["order_index"] = i
        exercise_id = create_exercise(course_id, ex)
        log(f"  Exercise created: {exercise_id}")
        upload_exercise_video(exercise_id, n)

    log("\n=== DONE ===")
    log(f"Course ID : {course_id}")
    log(f"Exercises : {len(EXERCISES)}")
    log(f"Preview at: {BASE_URL}/api/v1/courses/{course_id}/preview")


if __name__ == "__main__":
    main()
