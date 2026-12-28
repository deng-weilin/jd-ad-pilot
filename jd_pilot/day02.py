"""Offline review of one store's 14 daily rows. Never calls the ad platform."""
import csv
from datetime import date, timedelta
from decimal import Decimal as D, InvalidOperation
from pathlib import Path
import sys


def read_value(row, field):
    try:
        x = D(str(row[field]).strip())
    except (InvalidOperation, KeyError) as err:
        raise ValueError(f"缺少或无法识别{field}") from err
    if not x.is_finite() or x < 0 or (field == "总访客" and x != x.to_integral_value()):
        raise ValueError(f"{field}需核实")
    return x


def review(rows):
    if len(rows) != 14:
        raise ValueError("请提供连续14天，每天一行")
    shops = {str(r.get("店铺") or "").strip() for r in rows}
    if len(shops) != 1 or "" in shops:
        raise ValueError("需同一家店铺")
    by_day = {}
    for r in rows:
        d = date.fromisoformat(str(r.get("日期")))
        if d in by_day:
            raise ValueError("同一天有多行，需先核对重复或分账户统计")
        by_day[d] = tuple(read_value(r, f) for f in ("销售额", "广告消耗", "总访客"))
    days = sorted(by_day)
    if days[-1] - days[0] != timedelta(days=13):
        raise ValueError("日期不连续")

    def week(period):
        sales, spend, uv = map(sum, zip(*(by_day[d] for d in period)))
        if not sales:
            raise ValueError("整周销售额为零，不能计算该周费率")
        return {"sales": sales, "cost": spend, "daily_uv": uv / 7, "rate": spend / sales}

    a, b = week(days[:7]), week(days[7:])
    flags = []
    if any(by_day[d][0] == 0 for d in days):
        flags.append("有单日销售为零，该日费率不可算，周汇总仍保留当天消耗")
    if b["rate"] < a["rate"]:
        if b["daily_uv"] < a["daily_uv"] or b["sales"] < a["sales"]:
            flags.append("费率降低但销售或访客回落，先查异常")
        else:
            flags.append("费率降低且销售与日均访客未下滑，继续核对自然流量、促销和利润")
    else:
        flags.append("费率未降低，先拆分各渠道消耗")
    return a, b, flags


def display(rows):
    a, b, flags = review(rows)
    for label, w in (("前7天", a), ("后7天", b)):
        print(f"{label}  销售额 {w['sales']:.2f}  消耗 {w['cost']:.2f}  "
              f"费率 {w['rate']:.2%}  日均访客 {w['daily_uv']:.1f}")
    print(f"费率变化 {(b['rate']-a['rate'])*100:+.2f} 个百分点")
    print("。".join(flags))


def example(shrinking):
    for i in range(14):
        sales, spend, uv = (10000, 1000, 1000)
        if i >= 7:
            sales, spend, uv = (8000, 640, 700) if shrinking else (11000, 880, 1050)
        yield {"店铺": "模拟店", "日期": (date(2026, 1, 1)+timedelta(days=i)).isoformat(),
               "销售额": sales, "广告消耗": spend, "总访客": uv}


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for label, shrinking in (("模拟A", False), ("模拟B", True)):
            print(label)
            display(list(example(shrinking)))
    else:
        try:
            with Path(sys.argv[1]).open(encoding="utf-8-sig", newline="") as f:
                display(list(csv.DictReader(f)))
        except (OSError, ValueError, csv.Error) as err:
            sys.exit(f"未生成结论，请检查原表。{err}")
