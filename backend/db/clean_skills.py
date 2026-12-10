"""清洗 skills 表：删除软技能，只保留硬技能。

用法：
  python -m backend.db.clean_skills                       # 干跑（只看会删哪些）
  python -m backend.db.clean_skills --apply               # 对 .env 里的库真实删除
  python -m backend.db.clean_skills --apply --db <url>    # 对指定库执行（如 Neon）
"""

from __future__ import annotations

import argparse

from sqlalchemy import create_engine, text

from backend.db.database import DATABASE_URL
from backend.extractor.soft_skills import is_soft_skill


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=DATABASE_URL, help="数据库 URL，默认 .env 里的")
    parser.add_argument("--apply", action="store_true", help="真实删除（默认只干跑）")
    args = parser.parse_args()

    engine = create_engine(args.db)
    with engine.begin() as conn:
        rows = conn.execute(text("SELECT id, name, category FROM skills")).all()
        soft = [(r[0], r[1], r[2]) for r in rows if is_soft_skill(r[1], r[2])]
        print(f"总技能 {len(rows)} 条，判定为软技能 {len(soft)} 条")
        for _, name, cat in soft[:20]:
            print(f"  - {name}（{cat}）")
        if len(soft) > 20:
            print(f"  ... 还有 {len(soft) - 20} 条")

        if not args.apply:
            print("（干跑，未删除；加 --apply 执行）")
            return

        if soft:
            conn.execute(
                text("DELETE FROM skills WHERE id = :id"),
                [{"id": r[0]} for r in soft],
            )
        total = conn.execute(text("SELECT count(*) FROM skills")).scalar()
        print(f"已删除 {len(soft)} 条，剩余 {total} 条")


if __name__ == "__main__":
    main()
