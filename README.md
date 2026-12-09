# 游戏战术决策教练

Python 项目根据教学帧的人工标注，在指定暂停点给出首选、备选及改判条件。程序校验图片哈希，输出带时间戳的可见事实和未知项。当前有两个教学案例，自录对局待补。

在仓库根目录使用 Python 3.9+ 离线运行。

```sh
python3 coach.py --demo GAME-02 --at 620
python3 coach.py --demo GAME-02 --at 624
python3 -m unittest discover -v
```

10:20 建议准备接线。10:24 队友已回塔旁、河口出现敌人，建议改为塔侧协防。回归测试修改未来一帧，确认较早时点的输出逐字段一致。自定义场景可用 `--input` 传入同格式标注。[Python 实现](coach.py) · [标注示例](cases/GAME-02.json) · [教学帧](assets/GAME-02-frames-v1.png)
