"""软技能识别：清洗时把「沟通/理解需求/团队协作」这类剔掉，只留硬技能。"""

from __future__ import annotations

# 命中任一关键词即视为软技能。
# 注意用「学习能力」而不是「学习」，避免误伤「深度学习」这种硬技能。
SOFT_KEYWORDS = [
    "沟通",
    "表达",
    "需求",
    "协调",
    "团队",
    "合作",
    "抗压",
    "责任",
    "学习能力",
    "逻辑思维",
    "思维",
    "独立",
    "服务意识",
    "合作意识",
    "意识",
    "执行",
    "文案",
    "问题解决",
    "洞察",
    "耐心",
    "细致",
    "踏实",
    "主动",
    "上进",
]


def is_soft_skill(name: str, category: str = "") -> bool:
    """判断是否软技能：抽取时标成「软技能」的，或名字命中软技能关键词的。"""
    if category == "软技能":
        return True
    return any(k in name for k in SOFT_KEYWORDS)
