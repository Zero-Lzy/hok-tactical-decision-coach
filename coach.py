"""在指定的教学帧暂停，用此时可见的兵线、队友与敌方标记生成复盘建议。"""
import argparse
import hashlib
import json
from pathlib import Path

CASES = Path(__file__).resolve().parent / "cases"
LABELS = {
    "wave": {"near_tower": "敌兵近塔", "approaching": "敌兵向塔推进", "unknown": "兵线位置未知"},
    "ally": {"tower": "队友在塔旁", "river": "队友在河道", "returning": "队友正在回中", "unknown": "队友位置未知"},
    "enemy": {"river": "河道有可见敌人", "unseen": "画面中未看到敌方英雄", "unknown": "敌方信息未知"},
}


def load_case(path):
    sample = json.loads(path.read_text(encoding="utf-8"))
    if sample.get("version") != "annotations-v1":
        raise ValueError("需要 annotations-v1 教学帧标注")
    asset = path.parent / sample["image"]
    if hashlib.sha256(asset.read_bytes()).hexdigest() != sample["sha256"]:
        raise ValueError("教学图与标注中的 SHA-256 不一致")
    return sample


def decide(frame):
    if frame["wave"] == "near_tower":
        if frame["ally"] == "tower" and frame["enemy"] == "river":
            return ("hold_together", "与回到塔旁的队友协防，先处理塔前兵线。",
                    "河口敌人逼近时退到塔后，代价是放弃眼前补兵。",
                    "兵线已清、河口仍有视野且队友跟进时才向前观察。")
        return ("clear_from_tower", "先从塔侧清兵，保留撤回塔内的路线。",
                "技能未好时等兵进塔，代价是清线变慢。",
                "清线完成、队友能接应且支援路线可见时再转移。")
    if frame["wave"] == "approaching":
        return ("prepare_clear", "回到能接线的位置，观察下一帧兵线。",
                "队友先接线时可短暂观察河口，代价是晚一步清兵。",
                "敌兵抵达塔前时转为守线。")
    return ("seek_evidence", "补充兵线视野，再决定转线或支援。",
            "留在己方可见区域等待，代价是让出支援时间。",
            "看到兵线或队友接线后重新判断。")


def review(sample, cutoff):
    frames = sample["frames"]
    if not isinstance(frames, list) or not frames:
        raise ValueError("至少需要一帧标注")
    times = [f["t"] for f in frames]
    if any(type(t) is not int or t < 0 for t in times) or times != sorted(set(times)):
        raise ValueError("帧时间须为严格递增的非负整数秒")
    if cutoff is None:
        cutoff = times[-1]
    if cutoff not in times:
        raise ValueError(f"请选择实际标注的暂停点 {times}")
    visible = frames[:times.index(cutoff) + 1]
    evidence = []
    for frame in visible:
        facts = [values[frame[key]] for key, values in LABELS.items()]
        evidence.append({"t": frame["t"], "facts": facts})
    action, primary, alternative, change_if = decide(visible[-1])
    return {"task_id": sample["case_id"], "engine": "coach-rules-v1", "input_version": sample["version"],
            "source_kind": sample["source_kind"], "source_sha256": sample["sha256"],
            "cutoff_seconds": cutoff, "evidence": evidence, "action": action,
            "primary": primary, "alternative": alternative, "change_if": change_if,
            "unknown": "未露头敌人的数量和位置，以及河道深处的视野。"}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", choices=("GAME-01", "GAME-02"), help="使用仓库内的教学案例")
    source.add_argument("--input", type=Path, help="使用相同格式的帧标注 JSON")
    cli.add_argument("--at", type=int, help="暂停秒数，默认最后一帧")
    args = cli.parse_args()
    path = args.input or CASES / f"{args.demo}.json"
    try:
        result = review(load_case(path), args.at)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        cli.error(f"无法复盘：{exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
