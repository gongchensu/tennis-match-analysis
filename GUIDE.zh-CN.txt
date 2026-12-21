# Tennis Match Analysis · 网球单打复盘

给 Codex 的独立技能。输入单打录像、剪辑回合表或逐分记录，核对换边、发球、接发、相持与网前表现。输出可复查的 CSV、带分母的 JSON 和可筛选的离线 HTML 报告。

[English](README.en.md) · [下载安装包](https://github.com/gongchensu/tennis-match-analysis/releases/latest) · [完整标注约定](tennis-match-analysis/SKILL.md)

## v1.2.0 预览限量和断点恢复

本地生成的复核图和现场报分音频可能在多轮对话中累积，触发 HTTP 413。每批预览前预估用量，默认 30 MiB 起缩小批次，预计达到 45 MiB 时停止回传媒体。实际服务限制可能不同。没有可用会话记录时采用较小的本地额度。逐分结果按批保存，恢复时校验副本再复核未决项。只压缩预览，不改变原片或成片。详见[使用步骤](tennis-match-analysis/references/previews.md)。

## 安装

下载并解压 Release 中的 `tennis-match-analysis-v1.2.0.zip`，在 install.py 所在目录运行。需要 Python 3.10 以上，推荐 3.12。默认装到用户目录下的 `~/.agents/skills`。如果已有同名技能，安装器会停止。检查后可加 `--upgrade`，它会先备份现有版本。

macOS / Linux

```sh
python3 install.py --video
```

Windows

```powershell
py -3.12 install.py --video
```

只统计已有记录可省略 `--video` 离线安装。视频复核图依赖 OpenCV 与 NumPy，安装器在技能目录的 .venv 中安装，可加 `--offline 路径` 指定本地 wheel 目录。所有模式都会运行自检。要放到其他技能目录可指定 `--root 路径`。

## 在 Codex 中使用

新会话附上视频和回合表，说明球员称呼、开局站位、衣服特征及已知赛果。例如

> 用 $tennis-match-analysis 复盘这场单打。先核对双方和换边，再看接发、第三拍、相持和网前。给出有分母的技术统计、证据时间码、逐分表和 HTML 报告，无法确认的球留空。

可用 [tennis-rally-cut](https://github.com/gongchensu/tennis-rally-cut) 生成的成片与同名 CSV。也可用 point,start,end 三列记录，每段一行，同分连续排列。只有逐分记录也可使用 point 列和已知标注。视频和表格应使用同一时间轴。

## 命令行

在解压目录运行。生成初表后由分析者或 Codex 复核视频并填写 chart.csv。只有 sheets 需要使用装有视频依赖的 Python。

```sh
python3 tennis-match-analysis/scripts/match.py init cuts.csv chart.csv
python3 tennis-match-analysis/scripts/match.py sheets chart.csv match.mp4 frames --points 1 2
python3 tennis-match-analysis/scripts/match.py stats chart.csv stats.json --check-winners
python3 tennis-match-analysis/scripts/report.py chart.csv report.html --names A B
python3 tennis-match-analysis/scripts/test_match.py
```

双击报告可按发球人、比赛阶段、第三拍或得主筛选。选择本地录像后可点击时间定位。脚本本地读写，报告不请求外部资源。通过其他工具或模型查看私人素材前，请自行确认相关数据处理设置。


## 逐分计分、改判和比分条

v1.1.1 支持局内小分、占先、无占先、6 平抢七或抢十及盘分。输入从盘首开始的连续逐分表。先用 match.py init 合并同一分的多段，再核实 winner、evidence 和 server。可填 set、game 核对边界。以下命令假设采用无占先制。

```sh
python3 tennis-match-analysis/scripts/scoreboard.py chart.csv scores.json --names 甲 乙 --no-ad --review review.html
python3 tennis-match-analysis/scripts/scoreboard.py chart.csv new.json --names 甲 乙 --no-ad --changes changes.csv --save-chart new.csv --review new.html
```

打开核对页，选择同时间轴视频，点击回合定位，可复制改判或保存 point,winner,evidence 三列的 changes.csv。再次计分后用 new.csv 重新统计。未知得主留空。若需试排，可把有依据的待核对得主写在 provisional 列并显式加 --preview，正式统计排除这些暂判。参见 [计分约定](tennis-match-analysis/SKILL.md)。

[tennis-rally-cut 1.3.0 以上](https://github.com/gongchensu/tennis-rally-cut) 可用 render 的 --scoreboard scores.json 直接从原片叠加比分条。两个技能分别安装。只生成比分和核对页时不需要剪辑技能。

## 复核结束方式

发布前用 `--check-winners` 核对制胜分和 ACE 的末拍者 `last_hitter`、落点 `last_result=in`。已单独复核结束方式的分可加 `finish_checked=yes`，仍检查已有记录中的矛盾。仅确认得主不能代替分类复核。得主不变也可用改判表修正 `finish`。报告中制胜分含 ACE，非受迫失误含双误，总得分每分只加一次。JSON 保留独立原始分类和含子项的合计。

## 适用范围

脚本做分段合并、抽帧、数据校验和统计。击球是否入界、是否受迫、分末归属需要看画面或可靠逐分来源。缺帧、遮挡、卡顿删除及精选片段均会影响可判读覆盖。禁止由总比分补造逐分结果。分段数量无法直接说明发球次序。没有逐拍标注时不把秒数当作拍数。没有官方赛果依据时不换算正式评级。
