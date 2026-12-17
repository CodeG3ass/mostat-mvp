"""Reproducible plots and a Markdown report from the imported observations."""
import argparse
from collections import defaultdict
from pathlib import Path
from sqlalchemy import select
from mosstat_api.models import Observation, SessionLocal

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    args.output.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as session:
        rows = list(session.scalars(select(Observation).order_by(Observation.dataset, Observation.period, Observation.category)))
    if not rows:
        raise SystemExit("No observations. Import data first.")
    groups = defaultdict(list)
    for row in rows:
        groups[(row.dataset, row.unit)].append(row)
    report = ["# Анализ статистики Москвы", "", "Графики построены из БД. Единицы измерения разделены. Причинные выводы по этим рядам не делаются.", ""]
    for index, ((dataset, unit), observations) in enumerate(sorted(groups.items()), 1):
        fig, ax = plt.subplots(figsize=(11, 6))
        categories = defaultdict(list)
        for row in observations:
            categories[row.category].append(row)
        if dataset == "disease_incidence":
            latest = max(row.period for row in observations)
            data = sorted([row for row in observations if row.period == latest], key=lambda r:r.value)
            ax.barh([r.category for r in data], [r.value for r in data])
            ax.set_title(f"{dataset} · {latest}")
        else:
            for category, data in sorted(categories.items()):
                ax.plot([r.period for r in data], [r.value for r in data], marker=".", label=category)
            ax.legend(fontsize=7)
            ax.tick_params(axis="x", labelrotation=60)
            ax.set_title(dataset)
        ax.set_ylabel(unit)
        fig.tight_layout()
        filename = f"{index:02d}-{dataset}.png"
        fig.savefig(args.output / filename, dpi=160)
        plt.close(fig)
        report += [f"## {dataset} ({unit})", "", f"![{dataset}]({filename})", ""]
        for category, data in sorted(categories.items()):
            first, last = data[0], data[-1]
            change = f"; изменение {(last.value/first.value-1)*100:.2f}%" if first.value and first.period != last.period else ""
            report.append(f"- {category}: {first.period} = {first.value:g}, {last.period} = {last.value:g}{change}.")
        report += ["", "Источники: " + ", ".join(sorted({r.source_url for r in observations})), ""]
    report += ["## Ограничения", "", "Разные базы индексов, методологические изменения, абсолютные и относительные показатели не сопоставляются напрямую. Отсутствие значения не считается нулём. Составляющие и общий итог заболеваемости могут пересекаться. Изменения не объясняют причинность."]
    (args.output / "report.md").write_text("\n".join(report), encoding="utf-8")
    print(args.output / "report.md")

if __name__ == "__main__":
    main()
