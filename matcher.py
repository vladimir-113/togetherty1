"""
Алгоритм подбора групп для Forkies
Логика:
1. Считаем совместимость каждой пары по интересам
2. Балансируем темпераменты в группе
3. Учитываем возрастной диапазон (не более 15 лет)
4. Жадный алгоритм формирования групп по 6 человек
"""

from typing import List, Dict, Any
import random


INTERESTS_WEIGHT = 0.6
TEMPERAMENT_WEIGHT = 0.25
AGE_WEIGHT = 0.15

AGE_RANGES = {
    "18-24": (18, 24),
    "25-34": (25, 34),
    "35-44": (35, 44),
    "45+":   (45, 99),
}

TEMPERAMENT_BALANCE = {
    "introvert":  1,
    "extrovert":  3,
    "ambivert":   2,
    "life_soul":  4,
}

GROUP_SIZE = 6


def age_midpoint(age_range: str) -> int:
    lo, hi = AGE_RANGES.get(age_range, (25, 34))
    return (lo + hi) // 2


def interests_score(a: List[str], b: List[str]) -> float:
    if not a or not b:
        return 0.0
    common = len(set(a) & set(b))
    union  = len(set(a) | set(b))
    return common / union  # Jaccard similarity


def age_score(a: str, b: str) -> float:
    diff = abs(age_midpoint(a) - age_midpoint(b))
    if diff <= 5:  return 1.0
    if diff <= 10: return 0.7
    if diff <= 15: return 0.4
    return 0.1


def temperament_score(a: str, b: str) -> float:
    # Интроверты + экстраверты хорошо дополняют друг друга
    a_val = TEMPERAMENT_BALANCE.get(a, 2)
    b_val = TEMPERAMENT_BALANCE.get(b, 2)
    diff = abs(a_val - b_val)
    if diff == 0: return 0.6   # одинаковые — неплохо
    if diff == 1: return 0.8
    if diff == 2: return 1.0   # противоположности — отлично
    return 0.7


def pairwise_score(u1: Dict, u2: Dict) -> float:
    i_score = interests_score(
        u1.get("interests", []),
        u2.get("interests", [])
    )
    t_score = temperament_score(
        u1.get("temperament", "ambivert"),
        u2.get("temperament", "ambivert")
    )
    a_score = age_score(
        u1.get("age_range", "25-34"),
        u2.get("age_range", "25-34")
    )
    return (
        INTERESTS_WEIGHT   * i_score +
        TEMPERAMENT_WEIGHT * t_score +
        AGE_WEIGHT         * a_score
    )


def group_score(group: List[Dict]) -> float:
    if len(group) < 2:
        return 0.0
    pairs = [
        pairwise_score(group[i], group[j])
        for i in range(len(group))
        for j in range(i + 1, len(group))
    ]
    return sum(pairs) / len(pairs)


def group_temperament_ok(group: List[Dict]) -> bool:
    # Нежелательно более 4 интровертов или экстравертов подряд
    types = [u.get("temperament", "ambivert") for u in group]
    introverts = types.count("introvert")
    extroverts = types.count("extrovert") + types.count("life_soul")
    return introverts <= 4 and extroverts >= 1


def match_groups(users: List[Dict]) -> List[List[Dict]]:
    """
    Основная функция подбора групп.
    Возвращает список групп (каждая группа — список пользователей).
    Неполные группы (меньше GROUP_SIZE) добавляются в конце.
    """
    if not users:
        return []

    pool = users.copy()
    random.shuffle(pool)  # небольшая случайность чтобы избежать детерминизма

    groups: List[List[Dict]] = []

    while len(pool) >= GROUP_SIZE:
        best_group = _build_best_group(pool, GROUP_SIZE)
        groups.append(best_group)
        for u in best_group:
            pool.remove(u)

    # Остаток: если >= 3, формируем неполную группу
    if len(pool) >= 3:
        groups.append(pool[:])

    return groups


def _build_best_group(pool: List[Dict], size: int) -> List[Dict]:
    """
    Жадный алгоритм: берём первого пользователя,
    затем добавляем наиболее совместимых.
    """
    if len(pool) <= size:
        return pool.copy()

    # Стартуем с случайного пользователя из первой трети пула
    start_idx = random.randint(0, min(len(pool) // 3, len(pool) - 1))
    group = [pool[start_idx]]
    remaining = [u for i, u in enumerate(pool) if i != start_idx]

    while len(group) < size and remaining:
        best_user = None
        best_score = -1

        for candidate in remaining:
            # Средний score кандидата со всеми уже в группе
            scores = [pairwise_score(candidate, m) for m in group]
            avg = sum(scores) / len(scores)

            # Небольшой бонус за темпераментный баланс
            test_group = group + [candidate]
            if group_temperament_ok(test_group):
                avg += 0.05

            if avg > best_score:
                best_score = avg
                best_user = candidate

        if best_user:
            group.append(best_user)
            remaining.remove(best_user)

    return group


def get_compatibility_percent(user: Dict, group: List[Dict]) -> int:
    """Возвращает % совместимости пользователя с группой (для UI)."""
    if not group:
        return 100
    scores = [pairwise_score(user, m) for m in group]
    avg = sum(scores) / len(scores)
    return round(avg * 100)


if __name__ == "__main__":
    # Тест алгоритма
    test_users = [
        {"id": 1, "name": "Алиса",   "interests": ["кино", "путешествия", "йога"], "temperament": "introvert",  "age_range": "25-34"},
        {"id": 2, "name": "Михаил",  "interests": ["технологии", "бизнес", "кино"], "temperament": "extrovert",  "age_range": "25-34"},
        {"id": 3, "name": "Света",   "interests": ["книги", "искусство", "путешествия"], "temperament": "ambivert", "age_range": "18-24"},
        {"id": 4, "name": "Катя",    "interests": ["спорт", "зож", "путешествия"], "temperament": "life_soul",  "age_range": "18-24"},
        {"id": 5, "name": "Никита",  "interests": ["музыка", "кино", "игры"],     "temperament": "introvert",  "age_range": "25-34"},
        {"id": 6, "name": "Дима",    "interests": ["бизнес", "технологии", "спорт"], "temperament": "extrovert", "age_range": "35-44"},
        {"id": 7, "name": "Оля",     "interests": ["искусство", "книги", "музыка"], "temperament": "introvert", "age_range": "25-34"},
        {"id": 8, "name": "Андрей",  "interests": ["путешествия", "фото", "кино"], "temperament": "ambivert",  "age_range": "35-44"},
    ]

    groups = match_groups(test_users)
    print(f"Сформировано групп: {len(groups)}")
    for i, g in enumerate(groups):
        score = group_score(g)
        print(f"\nГруппа {i+1} (score={score:.2f}):")
        for u in g:
            compat = get_compatibility_percent(u, [m for m in g if m != u])
            print(f"  {u['name']:10} | {u['temperament']:10} | {u['age_range']} | совм. {compat}%")
